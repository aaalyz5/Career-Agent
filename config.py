"""配置当前 Streamlit 会话使用的 LangChain 模型服务商。"""

import streamlit as st

from career_agent.llm.config import build_session_config
from career_agent.llm.providers import (
    DEFAULT_PROVIDER,
    PROVIDER_BY_LABEL,
    PROVIDER_LABELS,
    PROVIDERS,
)


st.set_page_config(page_title="LLM 配置", page_icon="⚙️")
st.title("欢迎使用 Career-Agent")
st.caption("第一步：选择模型服务商并完成配置。配置仅保存在当前 Streamlit 会话中，不会写入项目文件。")

st.markdown("""
### 配置向导

1. 在“模型服务商”中选择 LangChain 已适配的服务商（DeepSeek、通义千问 Qwen、OpenAI、Anthropic Claude、Google Gemini、Mistral AI、xAI Grok 或本地 Ollama）。
2. 填写该服务商的模型名称和 API Key。模型名称需填写服务商支持的模型 ID，例如 DeepSeek 的 `deepseek-chat`、通义千问的 `qwen-plus`。
3. 点击“保存配置”后，系统会自动进入用户画像页面。

接口地址由各服务商的 LangChain 集成固定，不再需要填写 Base URL。Ollama 使用本机默认地址，无需 API Key。
只想体验用户画像流程时，可以留空模型名称和 API Key 并保存，报告会使用本地模板生成。岗位需求提取试验需要完整的模型配置。岗位匹配始终在本地计算。
""")

saved = st.session_state.get("llm_config", {})
saved_label = (
    PROVIDERS[saved["provider"]].label
    if saved.get("provider") in PROVIDERS
    else PROVIDERS[DEFAULT_PROVIDER].label
)

with st.form("llm_config_form"):
    provider_label = st.selectbox(
        "模型服务商",
        PROVIDER_LABELS,
        index=PROVIDER_LABELS.index(saved_label),
    )
    provider = PROVIDER_BY_LABEL[provider_label]
    model = st.text_input(
        "模型名称",
        value=saved.get("model", ""),
        # 不要让 placeholder 随服务商变化：控件参数变化会重置表单中已填写的模型名。
        placeholder="例如 deepseek-chat、qwen-plus、gpt-4o-mini",
    )
    api_key = st.text_input(
        "API Key", value=saved.get("api_key", ""), type="password"
    )
    st.caption("Ollama 为本地模型，无需 API Key。其他服务商的 API Key 请妥善保管，不要提交到 Git。")
    submitted = st.form_submit_button("保存配置", type="primary")

if submitted:
    st.session_state.llm_config = build_session_config(provider, model, api_key)
    st.success("配置已保存到当前会话。")
    st.switch_page("pages/01_User_Profile.py")
