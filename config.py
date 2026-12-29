"""配置当前 Streamlit 会话的模型连接。"""
import streamlit as st


st.set_page_config(page_title="LLM 配置", page_icon="⚙️")
st.title("欢迎使用 Career-Agent")
st.caption("第一步：完成 OpenAI 兼容接口配置。配置仅保存在当前 Streamlit 会话中，不会写入项目文件。")

st.markdown("""
### 配置向导

1. 填写 OpenAI 兼容接口的 Base URL。
2. 填写模型名称和 API Key。
3. 点击“保存配置”后，系统会自动进入用户画像页面。

模型服务需要支持 OpenAI Chat Completions 和 JSON 对象输出。
只想体验流程时，可以留空并保存，系统会使用本地模板生成建议。岗位匹配始终在本地计算。
""")

saved = st.session_state.get("llm_config", {})

with st.form("llm_config_form"):
    st.text_input("API Provider", value="OpenAI 兼容接口", disabled=True)
    base_url = st.text_input("Base URL", value=saved.get("base_url", ""))
    model = st.text_input("模型名称", value=saved.get("model", ""))
    api_key = st.text_input(
        "API Key", value=saved.get("api_key", ""), type="password"
    )
    submitted = st.form_submit_button("保存配置", type="primary")

if submitted:
    st.session_state.llm_config = {
        "provider": "OpenAI-compatible",
        "base_url": base_url.strip(),
        "model": model.strip(),
        "api_key": api_key,
        "configured": True,
    }
    st.success("配置已保存到当前会话。")
    st.switch_page("pages/01_User_Profile.py")
