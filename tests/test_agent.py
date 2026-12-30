import json
import unittest
from unittest.mock import patch

from career_agent.chains.report import parse_report_response
from career_agent.schemas.report import CareerAdvice
from career_agent.services.report import (
    format_profile_markdown,
    generate_career_report,
)
from tests.fake_models import FakeStructuredChatModel


class CareerReportTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "configured": True,
            "provider": "deepseek",
            "model": "test-model",
            "api_key": "test-key",
        }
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
        model = FakeStructuredChatModel([response])
        with patch("career_agent.services.report.create_chat_model", return_value=model):
            report = generate_career_report(self.profile, self.config)
        fallback = generate_career_report(self.profile, {})
        self.assertEqual(report["source"], "llm")
        self.assertEqual(report["profile"], format_profile_markdown(self.profile))
        self.assertEqual(report["profile"], fallback["profile"])
        self.assertNotIn("模型生成的画像", report["profile"])
        self.assertEqual(report["development_advice"], "建议")
        self.assertEqual(report["learning_roadmap"], "路线")
        self.assertIs(model.structured_calls[0]["schema"], CareerAdvice)

    def test_model_only_needs_advice_and_roadmap(self):
        content = json.dumps({"development_advice": "建议", "learning_roadmap": "路线"})
        self.assertEqual(parse_report_response(content)["learning_roadmap"], "路线")
        with self.assertRaises(ValueError):
            parse_report_response('{"development_advice": "建议"}')

    def test_chain_uses_session_model_and_only_expected_fields(self):
        model = FakeStructuredChatModel([
            '{"development_advice":" 建议 ","learning_roadmap":" 路线 "}'
        ])
        profile = {**self.profile, "经历概览": "项目 {demo}", "学号": "private-id"}
        with patch(
            "career_agent.services.report.create_chat_model", return_value=model
        ) as factory:
            result = generate_career_report(profile, self.config)
        self.assertEqual(result["source"], "llm")
        self.assertEqual(result["development_advice"], "建议")
        self.assertEqual(result["learning_roadmap"], "路线")
        factory.assert_called_once_with(self.config)
        self.assertEqual(len(model.prompts), 1)
        messages = model.prompts[0]
        self.assertEqual([message.type for message in messages], ["system", "human"])
        self.assertIn("项目 {demo}", messages[1].content)
        self.assertIn("数据科学家", messages[1].content)
        for value in ("张三", "private-id", "test-key"):
            self.assertNotIn(value, messages[1].content)
        # 使用各 Provider 通用的 with_structured_output，没有绑定 OpenAI 专属 JSON 模式。
        self.assertEqual(len(model.structured_calls), 1)
        self.assertIs(model.structured_calls[0]["schema"], CareerAdvice)
        self.assertEqual(model.structured_calls[0]["kwargs"], {})

    def test_invalid_output_falls_back_without_exposing_content(self):
        for content in (
            "用户隐私",
            '{"development_advice":"用户隐私","learning_roadmap":"路线"',
            '{"development_advice":"用户隐私","learning_roadmap":"  "}',
            '{"development_advice":"用户隐私","learning_roadmap":4}',
            '{"development_advice":"用户隐私"}',
        ):
            model = FakeStructuredChatModel([content])
            with self.subTest(content=content), patch(
                "career_agent.services.report.create_chat_model", return_value=model
            ):
                result = generate_career_report(self.profile, self.config)
                self.assertEqual(result["source"], "fallback")
                self.assertNotIn("用户隐私", result["error"])
                self.assertEqual(result["profile"], format_profile_markdown(self.profile))

    def test_incomplete_config_uses_fallback_without_leaking_or_network(self):
        cases = [
            ({**self.config, "api_key": "  "}, "API Key"),
            ({**self.config, "model": "  "}, "模型名称"),
            ({**self.config, "provider": "  "}, "服务商"),
            ({**self.config, "provider": "unknown"}, "服务商"),
        ]
        for config, fragment in cases:
            with self.subTest(config=config):
                result = generate_career_report(self.profile, config)
                self.assertEqual(result["source"], "fallback")
                self.assertIn(fragment, result["error"])
                self.assertNotIn("test-key", result["error"])
        self.assertNotIn("error", generate_career_report(self.profile, {}))

    def test_model_failure_does_not_display_raw_error(self):
        model = FakeStructuredChatModel([RuntimeError("test-key and private data")])
        with patch("career_agent.services.report.create_chat_model", return_value=model):
            result = generate_career_report(self.profile, self.config)
        self.assertEqual(result["source"], "fallback")
        self.assertIn("RuntimeError", result["error"])
        self.assertNotIn("test-key", result["error"])
        self.assertNotIn("private data", result["error"])

    def test_timeout_during_invoke_preserves_local_report(self):
        model = FakeStructuredChatModel([TimeoutError("test-key")])
        with patch("career_agent.services.report.create_chat_model", return_value=model):
            result = generate_career_report(self.profile, self.config)
        expected = generate_career_report(self.profile, None)
        self.assertIn("TimeoutError", result["error"])
        self.assertNotIn("test-key", result.pop("error"))
        self.assertEqual(result, expected)

    def test_model_is_built_from_each_sessions_config(self):
        models = [
            FakeStructuredChatModel([
                json.dumps({"development_advice": value, "learning_roadmap": "计划"})
            ])
            for value in ("A", "B")
        ]
        second = {
            **self.config,
            "provider": "qwen",
            "api_key": "second-key",
            "model": "qwen-plus",
        }
        with patch(
            "career_agent.services.report.create_chat_model", side_effect=models
        ) as factory:
            first_report = generate_career_report(self.profile, self.config)
            next_report = generate_career_report(self.profile, second)
        self.assertEqual(first_report["development_advice"], "A")
        self.assertEqual(next_report["development_advice"], "B")
        self.assertEqual(
            [call.args[0]["api_key"] for call in factory.call_args_list],
            ["test-key", "second-key"],
        )
        self.assertEqual(factory.call_args.args[0]["provider"], "qwen")
        self.assertEqual(factory.call_args.args[0]["model"], "qwen-plus")
        self.assertNotIn("base_url", factory.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
