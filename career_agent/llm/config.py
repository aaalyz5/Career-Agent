"""配置数据仅由页面保存在当前会话，模块不持有密钥。"""


def build_session_config(base_url: str, model: str, api_key: str) -> dict:
    return {
        "provider": "OpenAI-compatible",
        "base_url": base_url.strip(),
        "model": model.strip(),
        "api_key": api_key,
        "configured": True,
    }
