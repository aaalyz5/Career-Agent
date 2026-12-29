"""读取技能名称和按熟练程度排列的等级选项。"""

import json
from pathlib import Path

SKILL_OPTIONS_PATH = Path(__file__).resolve().parent.parent / "data" / "skill_options.json"


def load_skill_options(path=SKILL_OPTIONS_PATH):
    with Path(path).open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("技能选项必须是对象。")
    options = {}
    for field in ("技能名称", "等级"):
        values = data.get(field)
        if not isinstance(values, list) or not values:
            raise ValueError(f"‘{field}’必须是非空列表。")
        cleaned = []
        seen = set()
        for value in values:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"‘{field}’的选项必须是非空文本。")
            value = value.strip()
            if value.casefold() in seen:
                raise ValueError(f"‘{field}’中存在重复选项：{value}。")
            seen.add(value.casefold())
            cleaned.append(value)
        options[field] = tuple(cleaned)
    return options


SKILL_OPTIONS = load_skill_options()
