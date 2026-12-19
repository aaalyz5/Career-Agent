"""读取项目中的小规模职业样例。"""

import json
from pathlib import Path

from moudles.requirements import validate_job_requirements

OCCUPATIONS_PATH = Path(__file__).resolve().parent.parent / "data" / "occupations.json"


def load_occupations(path=OCCUPATIONS_PATH):
    with Path(path).open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict) or not isinstance(data.get("职业"), list) or not data["职业"]:
        raise ValueError("职业数据必须包含非空的‘职业’列表。")

    occupations = []
    seen = set()
    for entry in data["职业"]:
        role = validate_job_requirements(entry)
        name = role["岗位名称"].casefold()
        if name in seen:
            raise ValueError(f"职业‘{role['岗位名称']}’重复。")
        source = entry.get("来源")
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"职业‘{role['岗位名称']}’缺少来源。")
        seen.add(name)
        occupations.append({**role, "来源": source.strip()})
    return occupations
