import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def widget_with_label(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


class StreamlitFlowTests(unittest.TestCase):
    def test_profile_skills_flow_into_matching(self):
        report = {
            "profile": "测试画像",
            "development_advice": "测试建议",
            "learning_roadmap": "测试路线",
            "source": "llm",
        }
        with patch("moudles.agent.create_client") as create_client:
            create_client.return_value.chat.completions.create.return_value = SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(report, ensure_ascii=False)))]
            )
            app = AppTest.from_file(Path(__file__).resolve().parents[1] / "config.py").run()
            app.session_state["llm_config"] = {"configured": True}
            app.switch_page("pages/01_User_Profile.py").run()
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
            create_client.return_value.chat.completions.create.assert_called_once()

            app.switch_page("pages/02_Job_Match.py").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key="match_skills_1_name_0").value, "Python")
            widget_with_label(app.button, "匹配岗位").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["job_match"]["匹配率"], 40)

            app.switch_page("pages/01_User_Profile.py").run()
            widget_with_label(app.button, "重新开始").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_input(key="profile_name").value, "")
            self.assertNotIn("profile", app.session_state)
            self.assertNotIn("report", app.session_state)
            self.assertNotIn("job_match", app.session_state)
            self.assertTrue(app.session_state["llm_config"]["configured"])

    def test_missing_required_fields_keep_form(self):
        app = AppTest.from_file(Path(__file__).resolve().parents[1] / "config.py").run()
        app.session_state["llm_config"] = {"configured": True}
        app.switch_page("pages/01_User_Profile.py").run()
        widget_with_label(app.button, "生成用户画像").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn("profile_configured", app.session_state)

    def test_config_to_local_report_and_restart(self):
        app = AppTest.from_file(Path(__file__).resolve().parents[1] / "config.py").run()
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
