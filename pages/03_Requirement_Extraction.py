"""岗位需求提取试验页：粘贴岗位描述 → 提取岗位名称、技能名称和等级。"""

import json

import streamlit as st

from career_agent.llm.providers import PROVIDERS
from career_agent.services.requirement_extraction import (
    RequirementExtractionError,
    extract_job_requirements,
)

st.set_page_config(page_title="岗位需求提取试验", page_icon="🧪")
st.title("岗位需求提取试验")
st.caption("粘贴岗位描述 → 提取需求：用 LangChain 提示词和结构化输出识别岗位名称、技能名称和等级，并复用现有 validate_job_requirements 校验。")

llm_config = st.session_state.get("llm_config", {})
if not llm_config.get("configured"):
    st.warning("请先完成 LLM 配置，再开始提取岗位需求。")
    if st.button("前往配置", type="primary"):
        st.switch_page("config.py")
    st.stop()

provider = PROVIDERS.get(llm_config.get("provider"))
provider_label = provider.label if provider else "未知服务商"
st.caption(f"当前模型：{provider_label} / {llm_config.get('model') or '未填写模型名称'}")

with st.form("requirement_extraction_form", enter_to_submit=False):
    job_description = st.text_area(
        "岗位描述",
        height=320,
        placeholder="在此粘贴招聘页面上的岗位职责、任职要求等原文……",
        key="requirement_extraction_job_description",
    )
    st.caption("岗位描述会发送给当前配置的模型。请只使用公开的招聘信息，不要粘贴个人敏感信息。")
    submitted = st.form_submit_button("提取岗位需求", type="primary", width="stretch")

if submitted:
    if not job_description.strip():
        st.session_state.pop("requirement_extraction_result", None)
        st.error("请先粘贴岗位描述。")
    else:
        with st.spinner("正在提取岗位需求..."):
            try:
                result = extract_job_requirements(job_description, llm_config)
            except RequirementExtractionError as exc:
                st.session_state.pop("requirement_extraction_result", None)
                st.error(str(exc))
            else:
                st.session_state["requirement_extraction_result"] = result

result = st.session_state.get("requirement_extraction_result")
if result:
    st.divider()
    st.success("已提取岗位需求，并通过 validate_job_requirements 校验。")
    st.subheader(result["岗位名称"])
    st.metric("技能数量", len(result["技能要求"]))
    st.table([
        {"技能名称": name, "等级": level}
        for name, level in result["技能要求"].items()
    ])
    st.caption("规范化 JSON（可复制到“岗位匹配”的手动输入 JSON 中试用）")
    st.code(json.dumps(result, ensure_ascii=False, indent=2), language="json")
    st.caption("这是试验页，结果只保存在当前会话，不会修改职业样例或数据库。")
