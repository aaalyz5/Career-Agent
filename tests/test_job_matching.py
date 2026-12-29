import unittest

from career_agent.services.job_match import match_job_requirements
from career_agent.data.occupations import load_occupations
from career_agent.schemas.requirements import PROFICIENCY_LEVELS, parse_job_requirements
from career_agent.ui.skill_editor import skills_from_rows


class JobMatchingTests(unittest.TestCase):
    def setUp(self):
        self.requirements = {
            "岗位名称": "开发工程师",
            "技能要求": {"Python": "熟练", "SQL": "掌握", "Git": "了解"},
        }

    def test_matches_by_name_and_level(self):
        profile = {"核心技能": {" python ": "熟练", "sql": "了解", "GIT": "掌握"}}
        result = match_job_requirements(profile, self.requirements)
        self.assertEqual(result["匹配数量"], 2)
        self.assertEqual(result["匹配率"], 67)
        self.assertEqual([row["匹配"] for row in result["技能明细"]], ["符合", "待提升", "符合"])

    def test_empty_profile_skills_are_unfilled(self):
        result = match_job_requirements({"核心技能": {}}, self.requirements)
        self.assertEqual(result["匹配率"], 0)
        self.assertTrue(all(row["当前水平"] == "未填写" for row in result["技能明细"]))

    def test_repeated_matching_is_stable_and_preserves_inputs(self):
        skills = {"SQL": "了解", " Python ": "熟练"}
        profile = {"核心技能": dict(skills)}
        requirements = {"岗位名称": "实习", "技能要求": {"Python": "掌握", "Git": "了解"}}
        first = match_job_requirements(profile, requirements)
        second = match_job_requirements(profile, requirements)
        self.assertEqual(first, second)
        self.assertEqual(first["匹配率"], 50)
        self.assertEqual(profile["核心技能"], skills)
        self.assertEqual(requirements["技能要求"], {"Python": "掌握", "Git": "了解"})

    def test_rejects_text_and_invalid_levels(self):
        for skills in ("Python: 熟练", None, [], {"Python": "精通"}, {"Python": []}):
            with self.subTest(skills=skills), self.assertRaises(ValueError):
                match_job_requirements({"核心技能": skills}, self.requirements)

    def test_rejects_duplicate_names_and_invalid_requirements(self):
        with self.assertRaises(ValueError):
            match_job_requirements({"核心技能": {"Python": "了解", " python ": "熟练"}}, self.requirements)
        for requirements in (
            {"岗位名称": "", "技能要求": {"Python": "了解"}},
            {"岗位名称": "开发", "技能要求": {}},
            {"岗位名称": "开发", "技能要求": {"Python": "未知"}},
        ):
            with self.subTest(requirements=requirements), self.assertRaises(ValueError):
                match_job_requirements({"核心技能": {}}, requirements)

    def test_editor_builds_dictionary_and_rejects_incomplete_rows(self):
        self.assertEqual(skills_from_rows([(" Python ", "熟练"), ("", "")]), {"Python": "熟练"})
        for rows in ([("Python", "")], [("", "了解")], [("SQL", "了解"), ("sql", "掌握")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                skills_from_rows(rows)

    def test_manual_json_rejects_duplicate_fields(self):
        raw = '{"岗位名称":"开发","技能要求":{"SQL":"了解","SQL":"熟练"}}'
        with self.assertRaises(ValueError):
            parse_job_requirements(raw)

    def test_local_occupations_are_valid_and_attributed(self):
        occupations = load_occupations()
        self.assertEqual(len(occupations), 3)
        for occupation in occupations:
            with self.subTest(role=occupation["岗位名称"]):
                self.assertTrue(occupation["来源"].startswith("https://www.onetonline.org/"))
                self.assertTrue(all(level in PROFICIENCY_LEVELS for level in occupation["技能要求"].values()))
                result = match_job_requirements({"核心技能": occupation["技能要求"]}, occupation)
                self.assertEqual(result["匹配率"], 100)


if __name__ == "__main__":
    unittest.main()
