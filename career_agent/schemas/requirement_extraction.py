"""岗位需求提取的模型输出结构。

这里只描述模型需要填写的字段；岗位名称是否非空、技能是否至少一项、
等级是否合法、技能名是否重复等业务规则仍由
``career_agent.schemas.requirements.validate_job_requirements`` 统一校验。
"""

from pydantic import BaseModel, Field


class ExtractedSkill(BaseModel):
    """从岗位描述中提取的一项技能要求。"""

    name: str = Field(
        description="技能名称，使用简洁通用的写法，如 Python、SQL、Docker；不要带等级词或解释。"
    )
    level: str = Field(
        description="岗位对该技能的要求等级，只能是：了解、掌握、熟练。"
    )


class ExtractedJobRequirements(BaseModel):
    """岗位描述的结构化输出草稿，尚未经过业务校验。"""

    job_title: str = Field(
        description="岗位名称；岗位描述没有明确名称时返回空字符串，不要猜测。"
    )
    skills: list[ExtractedSkill] = Field(
        description="岗位明确要求的技能列表；同一技能只出现一次，没有技能时返回空列表。"
    )
