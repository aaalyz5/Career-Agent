# 本模块用于解析和校验岗位需求 JSON，确保岗位名称非空、技能要求至少包含一项技能，
# 并验证每项技能等级只能是“了解”“掌握”或“熟练”。校验通过后，模块会去除岗位名称和
# 技能名称首尾空白，并返回规范化的岗位名称及技能要求数据；对于格式错误或内容不合法的
# 岗位需求，会抛出包含具体原因的 ValueError 异常。
"""解析和校验岗位需求及技能等级。"""

import json

from moudles.skill_options import SKILL_OPTIONS

PROFICIENCY_LEVELS = {
    level: rank for rank, level in enumerate(SKILL_OPTIONS["等级"], start=1)
}


def validate_skills(skills, *, allow_empty=False):
    """校验技能字典，去除名称和等级两端的空白。"""
    if not isinstance(skills, dict) or (not skills and not allow_empty):
        raise ValueError("技能必须是字典" + ("。" if allow_empty else "，且至少包含一项。"))

    normalized = {}
    seen = set()
    for name, level in skills.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("技能名称必须是非空文本。")
        name = name.strip()
        if name.casefold() in seen:
            raise ValueError(f"技能‘{name}’重复。")
        if not isinstance(level, str) or level.strip() not in PROFICIENCY_LEVELS:
            raise ValueError(f"技能‘{name}’的等级须为：{'、'.join(PROFICIENCY_LEVELS)}。")
        seen.add(name.casefold())
        normalized[name] = level.strip()
    return normalized


def validate_job_requirements(requirements):
    if not isinstance(requirements, dict):
        raise ValueError("岗位需求必须是对象。")
    role = requirements.get("岗位名称")
    if not isinstance(role, str) or not role.strip():
        raise ValueError("岗位需求必须填写非空的‘岗位名称’。")
    return {
        "岗位名称": role.strip(),
        "技能要求": validate_skills(requirements.get("技能要求")),
    }


def parse_job_requirements(raw_requirements):
    """解析手动输入的岗位 JSON。"""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"岗位 JSON 中的字段‘{key}’重复。")
            result[key] = value
        return result

    try:
        requirements = json.loads(raw_requirements, object_pairs_hook=unique_object)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("岗位需求必须是合法 JSON。") from exc
    return validate_job_requirements(requirements)
