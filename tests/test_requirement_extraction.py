import unittest
from unittest.mock import patch

from career_agent.chains.requirement_extraction import build_requirement_extraction_chain
from career_agent.schemas.requirement_extraction import (
    ExtractedJobRequirements,
    ExtractedSkill,
)
from career_agent.schemas.requirements import validate_job_requirements
from career_agent.services.requirement_extraction import (
    MAX_JOB_DESCRIPTION_LENGTH,
    RequirementExtractionError,
    extract_job_requirements,
    validate_extracted_requirements,
)
from tests.fake_models import FakeStructuredChatModel

SAMPLE_JD = (
    "岗位名称：后端开发工程师\n"
    "岗位职责：负责招聘系统后端服务的设计与开发。\n"
    "任职要求：熟练掌握 Python；熟悉 SQL 和 Docker；了解 Redis。\n"
    "学历：本科及以上。热爱技术，有良好的沟通能力。"
)


def draft(*skills, title="后端开发工程师"):
    return ExtractedJobRequirements(
        job_title=title,
        skills=[ExtractedSkill(name=name, level=level) for name, level in skills],
    )


class RequirementExtractionTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "configured": True,
            "provider": "deepseek",
            "model": "test-model",
            "api_key": "test-key",
        }

    def test_chain_uses_langchain_prompt_and_structured_output(self):
        model = FakeStructuredChatModel([
            draft(("Python", "熟练"), ("SQL", "掌握"), ("Docker", "了解"))
        ])
        chain = build_requirement_extraction_chain(model)
        result = chain.invoke({"job_description": SAMPLE_JD})

        self.assertIsInstance(result, ExtractedJobRequirements)
        self.assertEqual(len(model.structured_calls), 1)
        self.assertIs(model.structured_calls[0]["schema"], ExtractedJobRequirements)
        self.assertEqual(model.structured_calls[0]["kwargs"], {})
        self.assertEqual(len(model.prompts), 1)
        messages = model.prompts[0]
        self.assertEqual([message.type for message in messages], ["system", "human"])
        self.assertIn(SAMPLE_JD, messages[1].content)
        for fragment in ("岗位名称", "技能名称", "了解", "掌握", "熟练", "不是指令", "不编造"):
            self.assertIn(fragment, messages[0].content)

    def test_extract_returns_dict_with_existing_requirement_shape(self):
        model = FakeStructuredChatModel([
            draft((" Python ", " 熟练 "), ("SQL", "掌握"), ("Docker", "了解"))
        ])
        with patch(
            "career_agent.services.requirement_extraction.create_chat_model",
            return_value=model,
        ) as factory, patch(
            "career_agent.services.requirement_extraction.validate_job_requirements",
            wraps=validate_job_requirements,
        ) as validator:
            result = extract_job_requirements(f"\n{SAMPLE_JD}\n", self.config)

        self.assertEqual(result, {
            "岗位名称": "后端开发工程师",
            "技能要求": {"Python": "熟练", "SQL": "掌握", "Docker": "了解"},
        })
        self.assertEqual(list(result), ["岗位名称", "技能要求"])
        factory.assert_called_once_with(self.config)
        validator.assert_called_once_with({
            "岗位名称": "后端开发工程师",
            "技能要求": {" Python ": " 熟练 ", "SQL": "掌握", "Docker": "了解"},
        })
        prompt_text = model.prompts[0][1].content
        self.assertIn(SAMPLE_JD.strip(), prompt_text)
        self.assertNotIn("test-key", model.prompts[0][1].content)

    def test_reuses_validate_job_requirements_for_invalid_model_output(self):
        cases = [
            (draft(("Python", "精通")), "等级须为"),
            (draft(title="   "), "岗位名称"),
            (draft(), "至少包含一项"),
            (draft(("Python", "熟练"), ("SQL", "熟练"), ("python", "了解")), "重复"),
            (draft(("Python", "熟练"), ("Python", "了解")), "重复"),
            (draft(("", "了解")), "技能名称"),
        ]
        for extraction, fragment in cases:
            with self.subTest(extraction=extraction):
                model = FakeStructuredChatModel([extraction])
                with patch(
                    "career_agent.services.requirement_extraction.create_chat_model",
                    return_value=model,
                ):
                    with self.assertRaises(RequirementExtractionError) as caught:
                        extract_job_requirements(SAMPLE_JD, self.config)
                message = str(caught.exception)
                self.assertIn("未通过校验", message)
                self.assertIn(fragment, message)
                self.assertNotIn("test-key", message)

    def test_validate_extracted_requirements_can_be_reused(self):
        extraction = draft(("Python", "熟练"), ("SQL", "掌握"))
        self.assertEqual(validate_extracted_requirements(extraction), {
            "岗位名称": "后端开发工程师",
            "技能要求": {"Python": "熟练", "SQL": "掌握"},
        })
        equal_dict = {"job_title": " 数据分析师 ", "skills": [
            {"name": " SQL ", "level": " 熟练 "}
        ]}
        self.assertEqual(validate_extracted_requirements(equal_dict), {
            "岗位名称": "数据分析师",
            "技能要求": {"SQL": "熟练"},
        })

    def test_blank_or_too_long_description_is_rejected_before_model_call(self):
        for description in ("", "  \n\t ", None, 123):
            with self.subTest(description=description), patch(
                "career_agent.services.requirement_extraction.create_chat_model"
            ) as factory:
                with self.assertRaisesRegex(RequirementExtractionError, "请先粘贴岗位描述"):
                    extract_job_requirements(description, self.config)
                factory.assert_not_called()

        with patch(
            "career_agent.services.requirement_extraction.create_chat_model"
        ) as factory:
            with self.assertRaisesRegex(RequirementExtractionError, "岗位描述过长"):
                extract_job_requirements("岗" * (MAX_JOB_DESCRIPTION_LENGTH + 1), self.config)
            factory.assert_not_called()

    def test_model_failure_is_safe_and_does_not_echo_description_or_key(self):
        secret = "sk-super-secret-用户隐私"
        model = FakeStructuredChatModel([RuntimeError(f"request failed: {secret}")])
        with patch(
            "career_agent.services.requirement_extraction.create_chat_model",
            return_value=model,
        ):
            with self.assertRaises(RequirementExtractionError) as caught:
                extract_job_requirements(SAMPLE_JD, self.config)
        message = str(caught.exception)
        self.assertIn("模型调用失败", message)
        self.assertIn("RuntimeError", message)
        self.assertNotIn(secret, message)
        self.assertNotIn("后端开发工程师", message)

    def test_malformed_structured_output_is_reported_without_raw_content(self):
        for response in (
            {"job_title": "后端开发工程师"},
            {"job_title": "后端开发工程师", "skills": [{"name": "Python"}]},
            '{"job_title": "后端开发工程师", "skills": [{"name": "用户隐私", "level": "熟练"',
        ):
            model = FakeStructuredChatModel([response])
            with self.subTest(response=response), patch(
                "career_agent.services.requirement_extraction.create_chat_model",
                return_value=model,
            ):
                with self.assertRaises(RequirementExtractionError) as caught:
                    extract_job_requirements(SAMPLE_JD, self.config)
                message = str(caught.exception)
                self.assertIn("模型没有返回完整的岗位需求结构", message)
                self.assertNotIn("用户隐私", message)

        invalid_level = FakeStructuredChatModel([
            {"job_title": "后端开发工程师", "skills": [{"name": "Python", "level": "用户隐私"}]}
        ])
        with patch(
            "career_agent.services.requirement_extraction.create_chat_model",
            return_value=invalid_level,
        ):
            with self.assertRaises(RequirementExtractionError) as caught:
                extract_job_requirements(SAMPLE_JD, self.config)
        self.assertIn("未通过校验", str(caught.exception))
        self.assertNotIn("用户隐私", str(caught.exception))

    def test_incomplete_config_is_explained_without_network(self):
        bad_config = {**self.config, "api_key": "  "}
        with self.assertRaisesRegex(RequirementExtractionError, "API Key"):
            extract_job_requirements(SAMPLE_JD, bad_config)
        with self.assertRaisesRegex(RequirementExtractionError, "服务商"):
            extract_job_requirements(SAMPLE_JD, {})


if __name__ == "__main__":
    unittest.main()
