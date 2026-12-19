import re

from moudles.requirements import PROFICIENCY_LEVELS


def match_job_requirements(profile, requirements):
    """Compare listed user skills with role requirements using self-reported levels."""
    user_skills = profile.get("核心技能", "")
    if isinstance(user_skills, str):
        user_skills = dict(re.findall(r"([^,，;；\n:：]+)\s*[:：]\s*(了解|掌握|熟练)", user_skills))
    elif not isinstance(user_skills, dict):
        user_skills = {}

    user_skills = {str(name).strip().casefold(): level for name, level in user_skills.items()}
    results = []
    met = 0
    for skill, required_level in requirements["技能要求"].items():
        user_level = user_skills.get(skill.casefold())
        meets = user_level in PROFICIENCY_LEVELS and PROFICIENCY_LEVELS[user_level] >= PROFICIENCY_LEVELS[required_level]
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


