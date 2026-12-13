import streamlit as st


st.set_page_config(page_title="用户画像生成器", page_icon="👤", layout="centered")


def build_profile(name, current_role, target_role, skills, experience, goals):
    """根据表单内容生成第一版本地结构化画像。"""
    return {
        "姓名": name.strip(),
        "当前身份": current_role.strip() or "暂未填写",
        "目标岗位": target_role.strip(),
        "核心技能": skills.strip() or "待补充",
        "经历概览": experience.strip() or "待补充",
        "职业目标": goals.strip() or "待补充",
    }


def render_profile(profile):
    st.subheader("用户画像")
    st.success("画像已生成（当前为本地规则版本）")
    left, right = st.columns(2)
    left.metric("姓名", profile["姓名"])
    right.metric("目标岗位", profile["目标岗位"])
    st.markdown(f"**当前身份**：{profile['当前身份']}")
    st.markdown(f"**核心技能**：{profile['核心技能']}")
    st.markdown(f"**经历概览**：{profile['经历概览']}")
    st.markdown(f"**职业目标**：{profile['职业目标']}")


st.title("用户画像生成器")
st.caption("填写基本信息，快速生成一份结构化职业画像。")

with st.form("profile_form"):
    name = st.text_input("姓名 *")
    current_role = st.text_input("当前职位或身份")
    target_role = st.text_input("目标岗位 *")
    skills = st.text_area("核心技能")
    experience = st.text_area("工作经历 / 教育经历")
    goals = st.text_area("个人目标")
    submitted = st.form_submit_button("生成用户画像", type="primary", use_container_width=True)

if submitted:
    if not name.strip() or not target_role.strip():
        st.error("请至少填写“姓名”和“目标岗位”。")
    else:
        st.session_state.profile = build_profile(
            name, current_role, target_role, skills, experience, goals
        )

if "profile" in st.session_state:
    st.divider()
    render_profile(st.session_state.profile)
