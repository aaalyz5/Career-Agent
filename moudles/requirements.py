import json

PROFICIENCY_LEVELS = {"了解": 1, "掌握": 2, "熟练": 3}


def parse_job_requirements(raw_requirements):
    """Parse and validate a role name and its required skill levels."""
    try:
        requirements = json.loads(raw_requirements)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("岗位需求必须是合法 JSON。") from exc

    if not isinstance(requirements, dict):
        raise ValueError("岗位需求 JSON 顶层必须是对象。")
    role = requirements.get("岗位名称")
    skills = requirements.get("技能要求")
    if not isinstance(role, str) or not role.strip():
        raise ValueError("岗位需求必须填写非空的‘岗位名称’。")
    if not isinstance(skills, dict) or not skills:
        raise ValueError("‘技能要求’必须是至少包含一项技能的对象。")

    normalized = {}
    for skill, level in skills.items():
        if not isinstance(skill, str) or not skill.strip():
            raise ValueError("技能名称必须是非空文本。")
        if not isinstance(level, str) or level not in PROFICIENCY_LEVELS:
            raise ValueError(f"技能‘{skill}’的要求等级须为：了解、掌握或熟练。")
        normalized[skill.strip()] = level
    return {"岗位名称": role.strip(), "技能要求": normalized}


