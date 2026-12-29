"""比较用户自评技能与岗位要求。"""

from career_agent.schemas.requirements import (
    PROFICIENCY_LEVELS,
    validate_job_requirements,
    validate_skills,
)


def match_job_requirements(profile, requirements):
    """仅接收包含技能字典的画像，按等级逐项比较。"""
    if not isinstance(profile, dict):
        raise ValueError("用户画像必须是对象。")
    skills = validate_skills(profile.get("核心技能"), allow_empty=True)
    requirements = validate_job_requirements(requirements)
    user_skills = {name.casefold(): level for name, level in skills.items()}
    results = []
    met = 0
    for skill, required_level in requirements["技能要求"].items():
        user_level = user_skills.get(skill.casefold())
        meets = (
            user_level is not None
            and PROFICIENCY_LEVELS[user_level] >= PROFICIENCY_LEVELS[required_level]
        )
        met += int(meets)
        results.append({
            "技能": skill,
            "岗位要求": required_level,
            "当前水平": user_level or "未填写",
            "匹配": "符合" if meets else "待提升",
        })
    total = len(results)
    return {
        "岗位名称": requirements["岗位名称"],
        "匹配数量": met,
        "技能总数": total,
        "匹配率": round(met / total * 100),
        "技能明细": results,
    }
