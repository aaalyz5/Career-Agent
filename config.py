import streamlit as st
import json

from moudles.requirements import parse_job_requirements
from moudles.job_match import match_job_requirements


st.set_page_config(page_title="LLM 配置", page_icon="⚙️")
st.title("欢迎使用 Career-Agent")
st.caption("第一步：完成 OpenAI 兼容接口配置。配置仅保存在当前 Streamlit 会话中，不会写入项目文件。")

st.markdown("""
### 配置向导

1. 填写 OpenAI 兼容接口的 Base URL。
2. 填写模型名称和 API Key。
3. 点击“保存配置”后，系统会自动进入用户画像页面。

只要服务支持 OpenAI Chat Completions 格式，通常都可以使用。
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

st.divider()
st.header("岗位需求匹配")
st.caption("可先生成用户画像，也可以直接填写技能自评进行匹配。")
profile = st.session_state.get("profile", {})
example_requirements = {
    "岗位名称": "Python开发工程师",
    "技能要求": {
        "Python": "熟练", "SQL": "掌握", "数据结构与算法": "掌握",
        "Django": "了解", "Git": "掌握",
    },
}
with st.form("job_match_form"):
    skill_text = st.text_area(
        "技能自评", value=profile.get("核心技能", ""),
        help="每行填写一项，例如 Python: 熟练",
    )
    requirements_text = st.text_area(
        "岗位需求（JSON）",
        value=json.dumps(example_requirements, ensure_ascii=False, indent=2),
        height=220,
    )
    match_submitted = st.form_submit_button("匹配岗位")

if match_submitted:
    try:
        requirements = parse_job_requirements(requirements_text)
        result = match_job_requirements({"核心技能": skill_text}, requirements)
    except ValueError as exc:
        st.session_state.pop("job_match", None)
        st.error(str(exc))
    else:
        st.session_state.job_match = result

if "job_match" in st.session_state:
    result = st.session_state.job_match
    st.subheader(result["岗位名称"])
    st.metric("技能匹配率", f'{result["匹配率"]}%')
    st.write(f'{result["匹配数量"]}/{result["技能总数"]} 项符合')
    st.table(result["技能明细"])
