import json
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from career_agent.schemas.requirement_extraction import (
    ExtractedJobRequirements,
    ExtractedSkill,
)
from career_agent.schemas.report import CareerAdvice
from tests.fake_models import FakeStructuredChatModel

JOB_DESCRIPTION = "招聘后端开发工程师。任职要求：熟练掌握 Python，熟悉 SQL。"


def widget_with_label(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


def start_app():
    # Windows 首次导入表格组件可能超过 AppTest 默认的 3 秒。
    entry = Path(__file__).resolve().parents[1] / "config.py"
    return AppTest.from_file(entry, default_timeout=20).run()


class StreamlitFlowTests(unittest.TestCase):
    def test_config_lists_langchain_providers_without_base_url(self):
        app = start_app()
        self.assertFalse(app.exception)
        provider = widget_with_label(app.selectbox, "模型服务商")
        self.assertIn("DeepSeek", provider.options)
        self.assertIn("通义千问 Qwen", provider.options)
        self.assertIn("Ollama（本地）", provider.options)
        self.assertGreaterEqual(len(provider.options), 6)
        self.assertFalse(any(widget.label == "Base URL" for widget in app.text_input))

    def test_profile_skills_flow_into_matching(self):
        report = {
            "profile": "测试画像",
            "development_advice": "测试建议",
            "learning_roadmap": "测试路线",
            "source": "llm",
        }
        model = FakeStructuredChatModel([json.dumps(report, ensure_ascii=False)])
        with patch(
            "career_agent.services.report.create_chat_model", return_value=model
        ) as create_model:
            app = start_app()
            widget_with_label(app.selectbox, "模型服务商").select("通义千问 Qwen")
            widget_with_label(app.text_input, "模型名称").set_value("qwen-plus")
            widget_with_label(app.text_input, "API Key").set_value("demo-key")
            widget_with_label(app.button, "保存配置").click().run()
            self.assertFalse(app.exception)
            saved_config = app.session_state["llm_config"]
            self.assertEqual(saved_config["provider"], "qwen")
            self.assertEqual(saved_config["model"], "qwen-plus")
            self.assertNotIn("base_url", saved_config)

            widget_with_label(app.text_input, "姓名 *").set_value("测试用户")
            widget_with_label(app.text_input, "目标岗位 *").set_value("软件开发工程师")
            app.selectbox(key="profile_skills_name_0").select("Python")
            app.selectbox(key="profile_skills_level_0").select("熟练")
            app.button(key="profile_skills_add").click().run()
            app.selectbox(key="profile_skills_name_1").select("SQL")
            app.selectbox(key="profile_skills_level_1").select("掌握")
            widget_with_label(app.button, "生成用户画像").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["profile"]["核心技能"], {"Python": "熟练", "SQL": "掌握"})
            self.assertFalse(app.text_input)
            self.assertEqual(app.title[0].value, "生成结果")
            self.assertIn("**姓名**：测试用户", app.session_state["report"]["profile"])
            self.assertEqual(app.session_state["report"]["source"], "llm")
            self.assertEqual(app.session_state["report"]["development_advice"], "测试建议")
            create_model.assert_called_once_with(saved_config)
            self.assertIs(model.structured_calls[0]["schema"], CareerAdvice)

            app.switch_page("pages/02_Job_Match.py").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key="match_skills_1_name_0").value, "Python")
            widget_with_label(app.button, "匹配岗位").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["job_match"]["匹配率"], 40)
            create_model.assert_called_once()

            app.switch_page("pages/01_User_Profile.py").run()
            widget_with_label(app.button, "重新开始").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_input(key="profile_name").value, "")
            self.assertNotIn("profile", app.session_state)
            self.assertNotIn("report", app.session_state)
            self.assertNotIn("job_match", app.session_state)
            self.assertTrue(app.session_state["llm_config"]["configured"])

    def test_missing_required_fields_keep_form(self):
        app = start_app()
        app.session_state["llm_config"] = {"configured": True}
        app.switch_page("pages/01_User_Profile.py").run()
        widget_with_label(app.button, "生成用户画像").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn("profile_configured", app.session_state)

    def test_custom_requirements_run_locally_without_profile(self):
        app = start_app()
        with patch("career_agent.services.report.create_chat_model") as report_factory, patch(
            "career_agent.services.requirement_extraction.create_chat_model"
        ) as extraction_factory:
            app.switch_page("pages/02_Job_Match.py").run()
            app.radio[0].set_value("手动输入 JSON").run()
            app.selectbox(key="match_skills_0_name_0").select("Python")
            app.selectbox(key="match_skills_0_level_0").select("掌握")
            app.text_area[0].set_value('{"岗位名称":"开发实习","技能要求":{"Python":"了解"}}')
            widget_with_label(app.button, "匹配岗位").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["job_match"]["匹配率"], 100)
            app.text_area[0].set_value('{"岗位名称":')
            widget_with_label(app.button, "匹配岗位").click().run()
            self.assertTrue(app.error)
            self.assertNotIn("job_match", app.session_state)
            self.assertNotIn("profile", app.session_state)
            report_factory.assert_not_called()
            extraction_factory.assert_not_called()

    def test_config_to_local_report_and_restart(self):
        app = start_app()
        widget_with_label(app.button, "保存配置").click().run()
        self.assertFalse(app.exception)
        saved_config = app.session_state["llm_config"]
        self.assertEqual(saved_config["provider"], "deepseek")
        self.assertNotIn("base_url", saved_config)
        widget_with_label(app.text_input, "姓名 *").set_value("测试用户")
        widget_with_label(app.text_input, "目标岗位 *").set_value("数据科学家")
        widget_with_label(app.button, "生成用户画像").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["report"]["source"], "fallback")
        self.assertEqual(app.title[0].value, "生成结果")
        self.assertTrue(app.warning)
        widget_with_label(app.button, "重新开始").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text_input(key="profile_name").value, "")

    def test_requirement_extraction_page_flow(self):
        extraction = ExtractedJobRequirements(
            job_title="后端开发工程师",
            skills=[
                ExtractedSkill(name="Python", level="熟练"),
                ExtractedSkill(name="SQL", level="掌握"),
            ],
        )
        model = FakeStructuredChatModel([extraction])
        with patch(
            "career_agent.services.requirement_extraction.create_chat_model",
            return_value=model,
        ) as create_model:
            app = start_app()
            widget_with_label(app.text_input, "模型名称").set_value("deepseek-chat")
            widget_with_label(app.text_input, "API Key").set_value("demo-key")
            widget_with_label(app.button, "保存配置").click().run()
            self.assertFalse(app.exception)

            app.switch_page("pages/03_Requirement_Extraction.py").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, "岗位需求提取试验")
            widget_with_label(app.text_area, "岗位描述").set_value(JOB_DESCRIPTION)
            widget_with_label(app.button, "提取岗位需求").click().run()
            self.assertFalse(app.exception)

            expected = {
                "岗位名称": "后端开发工程师",
                "技能要求": {"Python": "熟练", "SQL": "掌握"},
            }
            self.assertEqual(app.session_state["requirement_extraction_result"], expected)
            create_model.assert_called_once()
            self.assertEqual(create_model.call_args.args[0]["provider"], "deepseek")
            self.assertIs(model.structured_calls[0]["schema"], ExtractedJobRequirements)
            self.assertIn(JOB_DESCRIPTION, model.prompts[0][1].content)
            self.assertTrue(app.success)
            self.assertIn("validate_job_requirements", app.success[0].value)
            self.assertIn("后端开发工程师", [item.value for item in app.subheader])
            self.assertIn('"岗位名称": "后端开发工程师"', app.code[0].value)

    def test_requirement_extraction_requires_config(self):
        app = start_app()
        app.switch_page("pages/03_Requirement_Extraction.py").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.warning)
        self.assertIn("请先完成 LLM 配置", app.warning[0].value)
        self.assertIn("前往配置", [button.label for button in app.button])
        self.assertFalse(app.text_area)

    def test_requirement_extraction_rejects_blank_and_shows_safe_error(self):
        app = start_app()
        app.session_state["llm_config"] = {
            "configured": True,
            "provider": "deepseek",
            "model": "deepseek-chat",
            "api_key": "demo-key",
        }
        app.switch_page("pages/03_Requirement_Extraction.py").run()
        self.assertFalse(app.exception)
        widget_with_label(app.button, "提取岗位需求").click().run()
        self.assertTrue(app.error)
        self.assertIn("请先粘贴岗位描述", app.error[0].value)
        self.assertNotIn("requirement_extraction_result", app.session_state)

        model = FakeStructuredChatModel([RuntimeError("请求失败 demo-key 用户隐私")])
        with patch(
            "career_agent.services.requirement_extraction.create_chat_model",
            return_value=model,
        ):
            widget_with_label(app.text_area, "岗位描述").set_value(JOB_DESCRIPTION)
            widget_with_label(app.button, "提取岗位需求").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertIn("模型调用失败", app.error[0].value)
        self.assertNotIn("demo-key", app.error[0].value)
        self.assertNotIn("用户隐私", app.error[0].value)
        self.assertNotIn("requirement_extraction_result", app.session_state)


if __name__ == "__main__":
    unittest.main()
