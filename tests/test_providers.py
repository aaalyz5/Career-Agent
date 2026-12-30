import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from langchain_anthropic import ChatAnthropic
from langchain_deepseek import ChatDeepSeek
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mistralai import ChatMistralAI
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_qwq import ChatQwen
from langchain_xai import ChatXAI

from career_agent.llm.config import build_session_config
from career_agent.llm.factory import LLMConfigError, create_chat_model
from career_agent.llm.providers import PROVIDERS, QWEN_DASHSCOPE_BASE_URL


def secret_value(value):
    return value.get_secret_value() if hasattr(value, "get_secret_value") else value


class ProviderFactoryTests(unittest.TestCase):
    def test_supported_providers_include_deepseek_qwen_and_others(self):
        self.assertIn("deepseek", PROVIDERS)
        self.assertIn("qwen", PROVIDERS)
        self.assertGreaterEqual(len(PROVIDERS), 6)
        self.assertEqual(len({spec.label for spec in PROVIDERS.values()}), len(PROVIDERS))
        self.assertTrue(all(spec.label and spec.model_example for spec in PROVIDERS.values()))

    def test_session_config_stores_provider_and_not_base_url(self):
        config = build_session_config(" deepseek ", " deepseek-chat ", " sk-test ")
        self.assertEqual(config, {
            "provider": "deepseek",
            "model": "deepseek-chat",
            "api_key": " sk-test ",
            "configured": True,
        })
        self.assertNotIn("base_url", config)

    def test_session_config_rejects_unknown_provider(self):
        for provider in ("", "   ", "openai-compatible", "not-a-provider"):
            with self.subTest(provider=provider), self.assertRaises(ValueError):
                build_session_config(provider, "demo-model", "demo-key")

    def test_each_provider_builds_its_langchain_chat_model(self):
        expected = {
            "deepseek": ChatDeepSeek,
            "qwen": ChatQwen,
            "openai": ChatOpenAI,
            "anthropic": ChatAnthropic,
            "google": ChatGoogleGenerativeAI,
            "mistral": ChatMistralAI,
            "xai": ChatXAI,
            "ollama": ChatOllama,
        }
        key_attributes = {
            "deepseek": "openai_api_key",
            "qwen": "openai_api_key",
            "openai": "openai_api_key",
            "anthropic": "anthropic_api_key",
            "google": "google_api_key",
            "mistral": "mistral_api_key",
            "xai": "xai_api_key",
        }
        for provider, expected_class in expected.items():
            with self.subTest(provider=provider):
                model = create_chat_model({
                    "configured": True,
                    "provider": provider,
                    "model": "demo-model",
                    "api_key": "" if provider == "ollama" else "demo-key",
                })
                self.assertIsInstance(model, expected_class)
                model_name = getattr(model, "model_name", None) or getattr(model, "model", None)
                self.assertEqual(model_name, "demo-model")
                if provider in key_attributes:
                    self.assertEqual(
                        secret_value(getattr(model, key_attributes[provider])), "demo-key"
                    )

    def test_qwen_uses_fixed_dashscope_mainland_endpoint(self):
        model = create_chat_model({
            "configured": True,
            "provider": "qwen",
            "model": "qwen-plus",
            "api_key": "demo-key",
        })
        self.assertIsInstance(model, ChatQwen)
        self.assertEqual(model.api_base, QWEN_DASHSCOPE_BASE_URL)
        self.assertEqual(model.openai_api_base, QWEN_DASHSCOPE_BASE_URL)
        self.assertTrue(QWEN_DASHSCOPE_BASE_URL.startswith("https://dashscope.aliyuncs.com/"))

    def test_user_supplied_base_url_is_ignored(self):
        config = {
            "configured": True,
            "provider": "openai",
            "model": "demo-model",
            "api_key": "demo-key",
            "base_url": "https://attacker.example/v1",
        }
        model = create_chat_model(config)
        self.assertIsNone(model.openai_api_base)

        deepseek = create_chat_model({**config, "provider": "deepseek"})
        self.assertEqual(deepseek.api_base, "https://api.deepseek.com/v1")
        self.assertNotEqual(deepseek.api_base, config["base_url"])

    def test_missing_values_raise_before_instantiating_a_model(self):
        fake_class = MagicMock()
        with patch.dict(PROVIDERS, {
            "deepseek": replace(PROVIDERS["deepseek"], chat_model=fake_class),
        }):
            cases = [
                (None, "不完整"),
                ({}, "服务商"),
                ({"provider": "openai-compatible", "model": "m", "api_key": "k"}, "服务商"),
                ({"provider": "deepseek", "model": "  ", "api_key": "k"}, "模型名称"),
                ({"provider": "deepseek", "model": "m", "api_key": "  "}, "API Key"),
            ]
            for config, fragment in cases:
                with self.subTest(config=config):
                    with self.assertRaisesRegex(LLMConfigError, fragment):
                        create_chat_model(config)
        fake_class.assert_not_called()

    def test_ollama_needs_no_api_key_and_has_timeout(self):
        model = create_chat_model({
            "configured": True,
            "provider": "ollama",
            "model": "qwen3:8b",
            "api_key": "",
        })
        self.assertIsInstance(model, ChatOllama)
        self.assertEqual(model.client_kwargs.get("timeout"), 45)
        self.assertEqual(model.model, "qwen3:8b")


if __name__ == "__main__":
    unittest.main()
