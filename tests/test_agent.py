import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from moudles.agent import (
    format_profile_markdown,
    generate_career_report,
    parse_report_response,
)


class CareerReportTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "姓名": "张三",
            "当前身份": "学生",
            "目标岗位": "数据科学家",
            "核心技能": {"Python": "熟练", "SQL": "掌握"},
            "经历概览": "第一行\n第二行",
            "职业目标": "完成项目",
        }

    def test_profile_is_structured_markdown(self):
        result = format_profile_markdown(self.profile)
        self.assertIn("- **姓名**：张三", result)
        self.assertIn("- **当前身份**：学生", result)
        self.assertIn("- **目标岗位**：数据科学家", result)
        self.assertIn("| 技能 | 自评等级 |", result)
        self.assertIn("| Python | 熟练 |", result)
        self.assertIn("| SQL | 掌握 |", result)
        self.assertIn("### 经历概览\n第一行  \n第二行", result)
        self.assertIn("### 职业目标\n完成项目", result)

    def test_markdown_characters_and_empty_skills(self):
        profile = {"姓名": "A*B", "核心技能": {"A|B": "了解"}, "经历概览": "# 标题"}
        result = format_profile_markdown(profile)
        self.assertIn(r"A\*B", result)
        self.assertIn(r"| A\|B | 了解 |", result)
        self.assertIn(r"\# 标题", result)
        self.assertIn("待补充", format_profile_markdown({"核心技能": {}}))

    def test_model_profile_is_ignored_and_fallback_uses_same_profile(self):
        response = {
            "profile": "模型生成的画像",
            "development_advice": "建议",
            "learning_roadmap": "路线",
        }
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
            create=lambda **kwargs: SimpleNamespace(choices=[
                SimpleNamespace(message=SimpleNamespace(content=json.dumps(response)))
            ])
        )))
        with patch("moudles.agent.create_client", return_value=client):
            report = generate_career_report(self.profile, {"configured": True})
        fallback = generate_career_report(self.profile, {})
        self.assertEqual(report["profile"], format_profile_markdown(self.profile))
        self.assertEqual(report["profile"], fallback["profile"])
        self.assertNotIn("模型生成的画像", report["profile"])
        self.assertEqual(report["development_advice"], "建议")
        self.assertEqual(report["learning_roadmap"], "路线")

    def test_model_only_needs_advice_and_roadmap(self):
        content = json.dumps({"development_advice": "建议", "learning_roadmap": "路线"})
        self.assertEqual(parse_report_response(content)["learning_roadmap"], "路线")
        with self.assertRaises(ValueError):
            parse_report_response('{"development_advice": "建议"}')


if __name__ == "__main__":
    unittest.main()
