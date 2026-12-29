#配置未完成给需要配置的提示，配置已完成就可以填写Profile,然后调用generate_career_report函数
#（模型生成或者fallback的兜底版同时输出错误信息）
import streamlit as st

from moudles.agent import generate_career_report
from moudles.skill_editor import render_skill_editor, skills_from_rows


def build_profile(name, current_role, target_role, skills, experience, goals):
    return {
        "姓名": name.strip(),
        "当前身份": current_role.strip() or "暂未填写",
        "目标岗位": target_role.strip(),
        "核心技能": skills,
        "经历概览": experience.strip() or "待补充",
        "职业目标": goals.strip() or "待补充",
    }

def render_report(report):
    source = "模型生成" if report.get("source") == "llm" else "本地降级结果"
    st.caption(f"报告来源：{source}")
    st.subheader("格式化用户画像")
    st.markdown(report["profile"])
    st.subheader("后续发展建议")
    st.markdown(report["development_advice"])
    st.subheader("学习路线建议")
    st.markdown(report["learning_roadmap"])

st.set_page_config(page_title="用户画像生成器", page_icon="👤", layout="centered")


def restart_profile():
    for key in list(st.session_state):
        if key in ("profile", "report", "job_match") or key.startswith(("profile_", "match_skills_")):
            del st.session_state[key]


if not st.session_state.get("llm_config", {}).get("configured"):
    st.warning("请先完成 LLM 配置。")
    if st.button("前往配置", type="primary"):
        st.switch_page("config.py")
    st.stop()
if not (
    st.session_state.get("profile_configured", False)
    and "profile" in st.session_state
    and "report" in st.session_state
):
    st.title("用户画像生成器")
    st.caption("填写基本信息，快速生成一份结构化职业画像。")


    with st.form("profile_entry_form", enter_to_submit=False):
        name = st.text_input("姓名 *", key="profile_name")
        current_role = st.text_input("当前职位或身份", key="profile_current_role")
        target_role = st.text_input("目标岗位 *", key="profile_target_role")
        st.subheader("核心技能")
        skill_rows = render_skill_editor("profile_skills", form_mode=True)
        experience = st.text_area("工作经历 / 教育经历", key="profile_experience")
        goals = st.text_area("个人目标", key="profile_goals")
        submitted = st.form_submit_button("生成用户画像", type="primary", use_container_width=True)

    if submitted:
        if not name.strip() or not target_role.strip():
            st.error("请至少填写“姓名”和“目标岗位”。")
        else:
            try:
                skills = skills_from_rows(skill_rows)
            except ValueError as exc:
                st.error(str(exc))
                st.stop()
            profile = build_profile(name, current_role, target_role, skills, experience, goals)
            with st.spinner("正在生成职业发展报告..."):
                report = generate_career_report(
                    profile, st.session_state.get("llm_config", {})
                )
            st.session_state.profile = profile
            st.session_state.report = report
            st.session_state.profile_configured = True
            st.session_state.profile_revision = st.session_state.get("profile_revision", 0) + 1
            st.session_state.pop("job_match", None)
            st.rerun()

else:
    if "report" in st.session_state:
        st.title("生成结果")
        if st.session_state.report.get("source") == "fallback" and st.session_state.report.get("error"):
            error_detail = st.session_state.report["error"]
            st.warning(
                f"模型调用失败，已使用本地规则生成报告。具体原因：{error_detail}"
            )
        render_report(st.session_state.report)
        if st.button("重新开始", type="primary", use_container_width=True):
            restart_profile()
            st.rerun()
