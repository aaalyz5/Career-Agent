"""配置来自当前会话，避免在用户间共享模型客户端。"""

from langchain_openai import ChatOpenAI


class ReportConfigError(ValueError):
    """配置不完整，尚未向模型服务发送请求。"""


def create_chat_model(config: dict) -> ChatOpenAI:
    base_url = (config.get("base_url") or "").strip().rstrip("/")
    model_name = (config.get("model") or "").strip()
    api_key = (config.get("api_key") or "").strip()
    if not (base_url and model_name and api_key):
        raise ReportConfigError("请填写 Base URL、模型名称和 API Key。")

    return ChatOpenAI(
        base_url=base_url,
        model=model_name,
        api_key=api_key,
        use_responses_api=False,
        timeout=45,
        max_retries=1,
    )
