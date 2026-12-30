"""岗位需求提取入口：调用模型、转换结果并复用现有岗位需求校验。"""

from pydantic import ValidationError

from career_agent.chains.requirement_extraction import build_requirement_extraction_chain
from career_agent.llm.factory import LLMConfigError, create_chat_model
from career_agent.schemas.requirement_extraction import ExtractedJobRequirements
from career_agent.schemas.requirements import validate_job_requirements

MAX_JOB_DESCRIPTION_LENGTH = 30000


class RequirementExtractionError(ValueError):
    """可安全显示在页面上的提取错误，不包含原始请求或模型回复。"""


def validate_extracted_requirements(extracted: ExtractedJobRequirements) -> dict:
    """把模型草稿转成现有岗位需求格式，并交给 validate_job_requirements 校验。"""
    if not isinstance(extracted, ExtractedJobRequirements):
        extracted = ExtractedJobRequirements.model_validate(extracted)

    skills = {}
    for skill in extracted.skills:
        # 列表里的完全同名项转成字典前会互相覆盖，因此先检查；大小写和空白
        # 造成的重名仍由 validate_job_requirements 统一发现。
        if skill.name in skills:
            raise ValueError(f"技能‘{skill.name.strip()}’重复。")
        skills[skill.name] = skill.level
    return validate_job_requirements({"岗位名称": extracted.job_title, "技能要求": skills})


def extract_job_requirements(job_description: str, llm_config: dict) -> dict:
    """从一段岗位描述中提取并校验 ``岗位名称`` 与 ``技能要求``。

    返回格式与手动输入岗位 JSON 相同，便于以后接入爬虫或扩展岗位数据库。
    失败时抛出 ``RequirementExtractionError``，异常消息不含用户粘贴的原文。
    """
    if not isinstance(job_description, str) or not job_description.strip():
        raise RequirementExtractionError("请先粘贴岗位描述。")
    description = job_description.strip()
    if len(description) > MAX_JOB_DESCRIPTION_LENGTH:
        raise RequirementExtractionError(
            f"岗位描述过长，请控制在 {MAX_JOB_DESCRIPTION_LENGTH} 个字符以内。"
        )

    try:
        model = create_chat_model(llm_config)
        chain = build_requirement_extraction_chain(model)
        result = chain.invoke({"job_description": description})
    except LLMConfigError as exc:
        raise RequirementExtractionError(str(exc)) from None
    except ValidationError:
        raise RequirementExtractionError("模型没有返回完整的岗位需求结构，请重试。") from None
    except Exception as exc:
        # 原始异常可能带有密钥、请求内容或用户粘贴的岗位描述。
        raise RequirementExtractionError(
            f"模型调用失败，请检查模型服务商、模型名称、API Key 或网络后重试（{type(exc).__name__}）。"
        ) from None

    try:
        return validate_extracted_requirements(result)
    except ValidationError:
        raise RequirementExtractionError("模型没有返回完整的岗位需求结构，请重试。") from None
    except ValueError as exc:
        raise RequirementExtractionError(f"模型返回的岗位需求未通过校验：{exc}") from None
