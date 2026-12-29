"""职业报告入口。模型只生成建议，画像排版和故障回退均在本地完成。"""

import html
import re

from pydantic import ValidationError

from career_agent.llm.factory import ReportConfigError, create_chat_model
from career_agent.chains.report import (
    build_report_chain,
    parse_report_response as parse_report_response,
    report_inputs,
)


def markdown_text(value, default="待补充"):
    """将用户填写的文本作为 Markdown 中的普通文字显示。"""
    if value is None or not str(value).strip():
        return default
    text = html.escape(str(value).strip(), quote=False)
    text = re.sub(r"([\\`*_\[\]|])", r"\\\1", text)
    text = re.sub(r"(?m)^(\s*)([#>+\-])", r"\1\\\2", text)
    return text.replace("\n", "  \n")


def format_profile_markdown(profile):
    """按画像中的原始字段生成 Markdown。"""
    lines = [
        "### 基本信息",
        f"- **姓名**：{markdown_text(profile.get('姓名'), '暂未填写')}",
        f"- **当前身份**：{markdown_text(profile.get('当前身份'), '暂未填写')}",
        f"- **目标岗位**：{markdown_text(profile.get('目标岗位'), '暂未填写')}",
        "",
        "### 核心技能",
    ]
    skills = profile.get("核心技能")
    if isinstance(skills, dict) and skills:
        lines.extend(["| 技能 | 自评等级 |", "| --- | --- |"])
        lines.extend(
            f"| {markdown_text(name)} | {markdown_text(level)} |"
            for name, level in skills.items()
        )
    else:
        lines.append(markdown_text(skills if not isinstance(skills, dict) else None))
    lines.extend([
        "",
        "### 经历概览",
        markdown_text(profile.get("经历概览")),
        "",
        "### 职业目标",
        markdown_text(profile.get("职业目标")),
    ])
    return "\n".join(lines)


def build_fallback_report(profile):
    target_role = profile.get("目标岗位", "目标岗位")
    return {
        "profile": format_profile_markdown(profile),
        "source": "fallback",
        "development_advice": (
            f"围绕{target_role}补齐岗位核心能力，优先把已有技能转化为可展示的项目成果；"
            "通过作品集、项目复盘和面试演练持续验证能力，并根据岗位要求定期调整重点。"
        ),
        "learning_roadmap": (
            "短期：梳理岗位要求，补齐基础知识并完成一个可运行的小项目。\n"
            "中期：完成一个接近真实业务的完整项目，补充测试、部署和文档。\n"
            "长期：形成稳定的技术方向，积累可量化成果，并持续关注行业实践。"
        ),
    }


def generate_career_report(profile, llm_config):
    """保持页面使用的报告字典格式，未配置时不创建模型。"""
    if not llm_config.get("configured"):
        return build_fallback_report(profile)

    try:
        model = create_chat_model(llm_config)
        chain = build_report_chain(model)
        advice = chain.invoke(report_inputs(profile))
    except ReportConfigError as exc:
        error = str(exc)
    except ValidationError:
        error = "模型未返回完整的发展建议和学习路线，请重试。"
    except Exception as exc:
        # 服务端错误原文可能包含密钥、请求内容或用户资料。
        error = f"请检查接口地址、模型名称和密钥，或稍后重试（{type(exc).__name__}）。"
    else:
        return {**advice, "profile": format_profile_markdown(profile), "source": "llm"}

    return {**build_fallback_report(profile), "error": error}
