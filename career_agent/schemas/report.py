"""职业报告的模型输出格式。"""

from pydantic import BaseModel, ConfigDict


class CareerAdvice(BaseModel):
    """只接受两项非空建议，忽略模型额外返回的画像等字段。"""

    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1, strict=True)

    development_advice: str
    learning_roadmap: str
