#职业发展报告生成模块。
#负责构建职业发展报告提示词、调用大语言模型生成报告，
#并在模型未配置或调用失败时提供本地兜底报告。
import html
import json
import re

REPORT_FIELDS = ("development_advice", "learning_roadmap")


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


def build_prompt(profile):
    return f"""
请根据以下用户资料，生成职业发展报告。

用户资料：
{json.dumps(profile, ensure_ascii=False, indent=2)}

只返回合法 JSON，不要返回 Markdown、代码块或其他解释文字。
JSON 必须包含以下两个字符串字段：
development_advice：结合目标岗位给出的后续发展建议；
learning_roadmap：按短期、中期、长期组织的学习路线建议。
请使用中文，内容具体、务实，并结合用户已有技能和经历。
""".strip()


def create_client(llm_config):
    from openai import OpenAI

    base_url = (llm_config.get("base_url") or "").strip().rstrip("/")
    if not base_url:
        raise ValueError("请先填写 Base URL。")
    return OpenAI(api_key=llm_config.get("api_key") or "", base_url=base_url)


def parse_report_response(content):
    try:
        report = json.loads(content)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("模型返回的内容不是合法 JSON。") from exc

    if not isinstance(report, dict) or any(
        not isinstance(report.get(field), str) or not report[field].strip()
        for field in REPORT_FIELDS
    ):
        raise ValueError("模型返回的 JSON 缺少必要字段。")

    return {field: report[field].strip() for field in REPORT_FIELDS}


def build_fallback_report(profile):
    target_role = profile.get("目标岗位", "目标岗位")
    return {
        "profile": format_profile_markdown(profile),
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
    if not llm_config.get("configured"):
        fallback = build_fallback_report(profile)
        fallback["source"] = "fallback"
        return fallback

    try:
        client = create_client(llm_config)
        response = client.chat.completions.create(
            model=(llm_config.get("model") or "").strip(),
            messages=[
                {"role": "system", "content": "你是一名专业、务实的职业发展顾问。"},
                {"role": "user", "content": build_prompt(profile)},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        report = parse_report_response(content)
        report["profile"] = format_profile_markdown(profile)
        report["source"] = "llm"
        return report
    except Exception as exc:
        fallback = build_fallback_report(profile)
        fallback["source"] = "fallback"
        fallback["error"] = f"{type(exc).__name__}: {exc}"
        return fallback
