import json
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from streamlit.testing.v1 import AppTest


def widget_with_label(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


def start_app():
    # Windows 首次导入表格组件可能超过 AppTest 默认的 3 秒。
    entry = Path(__file__).resolve().parents[1] / "config.py"
    return AppTest.from_file(entry, default_timeout=20).run()


class StreamlitFlowTests(unittest.TestCase):
    def test_profile_skills_flow_into_matching(self):
        report = {
            "profile": "测试画像",
            "development_advice": "测试建议",
            "learning_roadmap": "测试路线",
            "source": "llm",
        }
        model = FakeListChatModel(responses=[json.dumps(report, ensure_ascii=False)])
        with patch("career_agent.llm.factory.ChatOpenAI", return_value=model) as create_model:
            app = start_app()
            widget_with_label(app.text_input, "Base URL").set_value("https://model.example/v1")
            widget_with_label(app.text_input, "模型名称").set_value("demo-model")
            widget_with_label(app.text_input, "API Key").set_value("demo-key")
            widget_with_label(app.button, "保存配置").click().run()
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
            create_model.assert_called_once()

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
        with patch("career_agent.llm.factory.ChatOpenAI") as factory:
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
            factory.assert_not_called()

    def test_config_to_local_report_and_restart(self):
        app = start_app()
        widget_with_label(app.button, "保存配置").click().run()
        self.assertFalse(app.exception)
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


if __name__ == "__main__":
    unittest.main()
