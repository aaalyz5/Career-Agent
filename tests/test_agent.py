import json
import unittest
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.runnables import RunnableLambda

from career_agent.chains.report import parse_report_response
from career_agent.services.report import (
    format_profile_markdown,
    generate_career_report,
)


class CareerReportTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "configured": True,
            "base_url": " https://model.example/v1/ ",
            "model": " test-model ",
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
        model = FakeListChatModel(responses=[json.dumps(response)])
        with patch("career_agent.llm.factory.ChatOpenAI", return_value=model):
            report = generate_career_report(self.profile, self.config)
        fallback = generate_career_report(self.profile, {})
        self.assertEqual(report["source"], "llm")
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

    def test_chain_uses_session_model_and_only_expected_fields(self):
        calls = []

        def reply(prompt, **kwargs):
            calls.append((prompt.to_messages(), kwargs))
            return '{"development_advice":" 建议 ","learning_roadmap":" 路线 "}'

        profile = {**self.profile, "经历概览": "项目 {demo}", "学号": "private-id"}
        with patch("career_agent.llm.factory.ChatOpenAI", return_value=RunnableLambda(reply)) as factory:
            result = generate_career_report(profile, self.config)
        self.assertEqual(result["source"], "llm")
        self.assertEqual(result["development_advice"], "建议")
        self.assertEqual(result["learning_roadmap"], "路线")
        self.assertEqual(factory.call_args.kwargs["base_url"], "https://model.example/v1")
        self.assertEqual(factory.call_args.kwargs["model"], "test-model")
        self.assertEqual(factory.call_args.kwargs["api_key"], "test-key")
        self.assertEqual(len(calls), 1)
        messages, options = calls[0]
        self.assertEqual(options["response_format"], {"type": "json_object"})
        self.assertEqual([message.type for message in messages], ["system", "human"])
        self.assertIn("项目 {demo}", messages[1].content)
        self.assertIn("数据科学家", messages[1].content)
        for value in ("张三", "private-id", "test-key"):
            self.assertNotIn(value, messages[1].content)

    def test_invalid_output_falls_back_without_exposing_content(self):
        for content in (
            "用户隐私",
            '{"development_advice":"用户隐私","learning_roadmap":"路线"',
            '{"development_advice":"用户隐私","learning_roadmap":"  "}',
            '{"development_advice":"用户隐私","learning_roadmap":4}',
            '{"development_advice":"用户隐私"}',
        ):
            model = FakeListChatModel(responses=[content])
            with self.subTest(content=content), patch("career_agent.llm.factory.ChatOpenAI", return_value=model):
                result = generate_career_report(self.profile, self.config)
                self.assertEqual(result["source"], "fallback")
                self.assertNotIn("用户隐私", result["error"])
                self.assertEqual(result["profile"], format_profile_markdown(self.profile))

    def test_incomplete_config_does_not_create_a_client(self):
        with patch("career_agent.llm.factory.ChatOpenAI") as factory:
            for field in ("api_key", "base_url", "model"):
                with self.subTest(field=field):
                    result = generate_career_report(self.profile, {**self.config, field: "  "})
                    self.assertEqual(result["source"], "fallback")
                    self.assertIn("API Key", result["error"])
            self.assertNotIn("error", generate_career_report(self.profile, {}))
            factory.assert_not_called()

    def test_model_failure_does_not_display_raw_error(self):
        with patch("career_agent.llm.factory.ChatOpenAI", side_effect=RuntimeError("test-key")):
            result = generate_career_report(self.profile, self.config)
        self.assertEqual(result["source"], "fallback")
        self.assertNotIn("test-key", result["error"])

    def test_timeout_during_invoke_preserves_local_report(self):
        def fail(prompt, **kwargs):
            raise TimeoutError("test-key")

        with patch("career_agent.llm.factory.ChatOpenAI", return_value=RunnableLambda(fail)):
            result = generate_career_report(self.profile, self.config)
        expected = generate_career_report(self.profile, None)
        self.assertIn("TimeoutError", result["error"])
        self.assertNotIn("test-key", result.pop("error"))
        self.assertEqual(result, expected)

    def test_model_is_built_from_each_sessions_config(self):
        models = [
            FakeListChatModel(responses=[json.dumps({"development_advice": value, "learning_roadmap": "计划"})])
            for value in ("A", "B")
        ]
        second = {**self.config, "api_key": "second-key", "base_url": "https://second.example/v1"}
        with patch("career_agent.llm.factory.ChatOpenAI", side_effect=models) as factory:
            first_report = generate_career_report(self.profile, self.config)
            next_report = generate_career_report(self.profile, second)
        self.assertEqual(first_report["development_advice"], "A")
        self.assertEqual(next_report["development_advice"], "B")
        self.assertEqual([c.kwargs["api_key"] for c in factory.call_args_list], ["test-key", "second-key"])
        self.assertEqual(factory.call_args.kwargs["base_url"], second["base_url"])


if __name__ == "__main__":
    unittest.main()
