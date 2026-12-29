"""用独立字段收集技能名称和自评等级。"""

from career_agent.schemas.requirements import PROFICIENCY_LEVELS, validate_skills
from career_agent.data.skill_options import SKILL_OPTIONS

SKILL_NAMES = SKILL_OPTIONS["技能名称"]
SKILL_NAMES_BY_KEY = {name.casefold(): name for name in SKILL_NAMES}


def skills_from_rows(rows):
    skills = {}
    seen = set()
    for name, level in rows:
        name = name.strip()
        if not name and not level:
            continue
        if not name or not level:
            raise ValueError("每项技能都需要填写名称并选择等级。")
        canonical_name = SKILL_NAMES_BY_KEY.get(name.casefold())
        if canonical_name is None:
            raise ValueError(f"技能‘{name}’不在技能选项中。")
        if name.casefold() in seen:
            raise ValueError(f"技能‘{name}’重复。")
        seen.add(name.casefold())
        skills[canonical_name] = level
    return validate_skills(skills, allow_empty=True)


def render_skill_editor(key, initial=None, *, form_mode=False):
    """返回待提交的行；调用方在提交时用 skills_from_rows 校验。"""
    import streamlit as st

    button = st.form_submit_button if form_mode else st.button

    ids_key = f"{key}_ids"
    next_key = f"{key}_next"
    values_key = f"{key}_values"
    if ids_key not in st.session_state:
        initial = initial if isinstance(initial, dict) else {}
        entries = list(initial.items()) or [("", "")]
        st.session_state[ids_key] = list(range(len(entries)))
        st.session_state[next_key] = len(entries)
        st.session_state[values_key] = dict(enumerate(entries))

    st.caption("逐项选择技能名称和自评等级。")
    rows = []
    for position, index in enumerate(st.session_state[ids_key], start=1):
        saved_name, saved_level = st.session_state[values_key].get(index, ("", ""))
        name_key = f"{key}_name_{index}"
        level_key = f"{key}_level_{index}"
        if name_key not in st.session_state:
            st.session_state[name_key] = SKILL_NAMES_BY_KEY.get(str(saved_name).strip().casefold(), "")
            if saved_name and not st.session_state[name_key]:
                st.caption(f"原技能‘{saved_name}’未收录，请重新选择。")
        if level_key not in st.session_state:
            st.session_state[level_key] = saved_level if saved_level in ("", *PROFICIENCY_LEVELS) else ""
        name_column, level_column, remove_column = st.columns([4, 2, 1])
        with name_column:
            name = st.selectbox(
                f"技能 {position}",
                ["", *SKILL_NAMES],
                format_func=lambda value: value or "请选择技能",
                key=name_key,
            )
        with level_column:
            level = st.selectbox(
                f"等级 {position}",
                ["", *PROFICIENCY_LEVELS],
                format_func=lambda value: value or "请选择",
                key=level_key,
            )
        st.session_state[values_key][index] = (name, level)
        with remove_column:
            if button("删除", key=f"{key}_remove_{index}"):
                st.session_state[ids_key] = [
                    item for item in st.session_state[ids_key] if item != index
                ]
                st.rerun()
        rows.append((name, level))

    if button("添加技能", key=f"{key}_add"):
        index = st.session_state[next_key]
        st.session_state[next_key] = index + 1
        st.session_state[ids_key] = [*st.session_state[ids_key], index]
        st.rerun()
    return rows
