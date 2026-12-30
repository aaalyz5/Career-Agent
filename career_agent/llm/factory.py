"""按服务商创建 LangChain ChatModel；配置来自当前会话，不在用户间共享客户端。"""

from typing import Any

from langchain_core.language_models import BaseChatModel

from career_agent.llm.providers import PROVIDERS


class LLMConfigError(ValueError):
    """配置不完整，尚未向模型服务发送请求。"""


def create_chat_model(config: dict) -> BaseChatModel:
    """根据会话配置创建对应的 LangChain 模型。

    接口地址由 ``providers.PROVIDERS`` 中对应集成固定，不接受配置里的
    ``base_url``，也不把它传给模型客户端。
    """
    if not isinstance(config, dict):
        raise LLMConfigError("模型配置不完整，请重新保存配置。")

    provider = str(config.get("provider") or "").strip()
    spec = PROVIDERS.get(provider)
    if spec is None:
        raise LLMConfigError("请选择支持的模型服务商，并保存配置。")

    model_name = str(config.get("model") or "").strip()
    if not model_name:
        raise LLMConfigError("请填写模型名称。")

    api_key = str(config.get("api_key") or "").strip()
    if spec.requires_api_key and not api_key:
        raise LLMConfigError(f"请填写 {spec.label} 的 API Key。")

    kwargs: dict[str, Any] = {"model": model_name}
    if spec.requires_api_key:
        kwargs["api_key"] = api_key
    kwargs.update(spec.extra_kwargs)
    kwargs.update(spec.request_options)
    return spec.chat_model(**kwargs)
