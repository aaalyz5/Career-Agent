"""受支持的 LangChain 模型服务商。

这里集中保存每个服务商对应的 ChatModel 类、默认端点和参数。页面只展示
``label``，不接收用户填写的接口地址；新增服务商时在 ``PROVIDERS`` 中登记即可。
"""

from dataclasses import dataclass, field
from typing import Any, Mapping

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mistralai import ChatMistralAI
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_qwq import ChatQwen
from langchain_xai import ChatXAI

REQUEST_TIMEOUT = 45
MAX_RETRIES = 1

# langchain-qwq 默认指向国际站。本项目面向国内用户，固定使用阿里云百炼
# 中国内地兼容模式端点；这里不是页面输入项。
QWEN_DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


@dataclass(frozen=True)
class ProviderSpec:
    """一个模型服务商在工厂中所需的全部信息。"""

    label: str
    chat_model: type[BaseChatModel]
    model_example: str
    requires_api_key: bool = True
    extra_kwargs: Mapping[str, Any] = field(default_factory=dict)
    request_options: Mapping[str, Any] = field(
        default_factory=lambda: {"timeout": REQUEST_TIMEOUT, "max_retries": MAX_RETRIES}
    )


PROVIDERS: dict[str, ProviderSpec] = {
    "deepseek": ProviderSpec("DeepSeek", ChatDeepSeek, "deepseek-chat"),
    "qwen": ProviderSpec(
        "通义千问 Qwen",
        ChatQwen,
        "qwen-plus",
        extra_kwargs={"base_url": QWEN_DASHSCOPE_BASE_URL},
    ),
    "openai": ProviderSpec("OpenAI", ChatOpenAI, "gpt-4o-mini"),
    "anthropic": ProviderSpec("Anthropic Claude", ChatAnthropic, "claude-sonnet-4-5"),
    "google": ProviderSpec("Google Gemini", ChatGoogleGenerativeAI, "gemini-2.5-flash"),
    "mistral": ProviderSpec("Mistral AI", ChatMistralAI, "mistral-small-latest"),
    "xai": ProviderSpec("xAI Grok", ChatXAI, "grok-4"),
    "ollama": ProviderSpec(
        "Ollama（本地）",
        ChatOllama,
        "qwen3:8b",
        requires_api_key=False,
        extra_kwargs={"client_kwargs": {"timeout": REQUEST_TIMEOUT}},
        request_options={},
    ),
}

DEFAULT_PROVIDER = "deepseek"
PROVIDER_LABELS = [spec.label for spec in PROVIDERS.values()]
PROVIDER_BY_LABEL = {spec.label: provider for provider, spec in PROVIDERS.items()}
