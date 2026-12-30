"""配置数据仅由页面保存在当前会话，模块不持有密钥。"""

from career_agent.llm.providers import PROVIDERS


def build_session_config(provider: str, model: str, api_key: str) -> dict:
    """保存服务商 ID、模型名和密钥；接口地址由 Provider 集成内置。"""
    provider = (provider or "").strip()
    if provider not in PROVIDERS:
        raise ValueError("请选择支持的模型服务商。")
    return {
        "provider": provider,
        "model": model.strip(),
        "api_key": api_key,
        "configured": True,
    }
