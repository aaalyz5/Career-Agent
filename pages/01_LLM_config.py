import streamlit as st


st.set_page_config(page_title="LLM 配置", page_icon="⚙️")
st.title("LLM 配置")
st.caption("配置仅保存在当前 Streamlit 会话中，不会写入项目文件。")

saved = st.session_state.get("llm_config", {})

with st.form("llm_config_form"):
    provider = st.selectbox(
        "API Provider",
        options=["Ollama", "OpenAI兼容", "Antheropic",  "Gemini"],
        index=0,
    )
    base_url = st.text_input(
        "Base URL",
        value=saved.get("base_url"),
    )
    model = st.text_input("模型名称", value=saved.get("model", ""))
    api_key = st.text_input(
        "API Key", value=saved.get("api_key", ""), type="password"
    )
    submitted = st.form_submit_button("保存配置", type="primary")

if submitted:
    st.session_state.llm_config = {
        "provider": provider.strip(),
        "base_url": base_url.strip(),
        "model": model.strip(),
        "api_key": api_key,
    }
    st.success("配置已保存到当前会话。")

if st.session_state.get("llm_config"):
    st.info("配置已就绪；当前主页仍使用本地规则生成，不会调用模型。")
