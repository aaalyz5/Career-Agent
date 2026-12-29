"""将用户表单转换为固定的画像字段。"""


def build_profile(name, current_role, target_role, skills, experience, goals):
    return {
        "姓名": name.strip(),
        "当前身份": current_role.strip() or "暂未填写",
        "目标岗位": target_role.strip(),
        "核心技能": skills,
        "经历概览": experience.strip() or "待补充",
        "职业目标": goals.strip() or "待补充",
    }
