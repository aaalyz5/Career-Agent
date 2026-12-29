"""使用本地职业样例或手动输入的岗位需求进行技能匹配。"""

import json

import streamlit as st

from career_agent.services.job_match import match_job_requirements
from career_agent.data.occupations import load_occupations
from career_agent.schemas.requirements import parse_job_requirements
from career_agent.ui.skill_editor import render_skill_editor, skills_from_rows

st.set_page_config(page_title="岗位匹配", page_icon="📋")
st.title("岗位匹配")
st.caption("匹配率表示满足等级要求的技能占比。")

profile = st.session_state.get("profile", {})
initial_skills = profile.get("核心技能", {})
st.subheader("技能自评")
st.caption("已有画像时会带入技能。在此修改仅用于本次匹配。")
revision = st.session_state.get("profile_revision", 0)
rows = render_skill_editor(f"match_skills_{revision}", initial_skills)

st.subheader("岗位需求")
try:
    occupations = load_occupations()
except (OSError, ValueError) as exc:
    st.error(f"职业样例加载失败：{exc}")
    occupations = []

mode = st.radio("需求来源", ["职业样例", "手动输入 JSON"], horizontal=True)
requirements = None
if mode == "职业样例":
    if occupations:
        by_name = {item["岗位名称"]: item for item in occupations}
        name = st.selectbox("选择职业", list(by_name))
        requirements = by_name[name]
        st.table([{"技能": skill, "要求": level} for skill, level in requirements["技能要求"].items()])
        st.markdown(f"[查看 O*NET 技能来源]({requirements['来源']})")
        st.caption("技能来自美国招聘信息，等级为项目试用设定。")
else:
    example = {"岗位名称": "自定义岗位", "技能要求": {"Python": "掌握", "SQL": "了解"}}
    raw_requirements = st.text_area(
        "岗位需求（JSON）", value=json.dumps(example, ensure_ascii=False, indent=2), height=180
    )

if st.button("匹配岗位", type="primary"):
    st.session_state.pop("job_match", None)
    try:
        skills = skills_from_rows(rows)
        if mode == "手动输入 JSON":
            requirements = parse_job_requirements(raw_requirements)
        if requirements is None:
            raise ValueError("请选择可用的职业样例。")
        st.session_state.job_match = match_job_requirements({"核心技能": skills}, requirements)
    except ValueError as exc:
        st.error(str(exc))

if "job_match" in st.session_state:
    result = st.session_state.job_match
    st.divider()
    st.subheader(f"上次匹配 · {result['岗位名称']}")
    st.metric("技能匹配率", f"{result['匹配率']}%")
    st.write(f"{result['匹配数量']}/{result['技能总数']} 项符合")
    st.table(result["技能明细"])
