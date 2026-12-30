# 本次改动：LangChain 多服务商与岗位需求提取

基于 `aaalyz5/Career-Agent` 的 `main`（2026-12-29）在本地修改，未向 GitHub 推送。

## 1. 配置页：模型服务商下拉框，删除 Base URL

- 新增 `career_agent/llm/providers.py`：`PROVIDERS` 注册表统一维护服务商名称、对应的 LangChain ChatModel 类、模型示例、默认参数和固定端点。
- 支持的选项：DeepSeek、通义千问 Qwen、OpenAI、Anthropic Claude、Google Gemini、Mistral AI、xAI Grok、Ollama（本地）。
- `config.py` 中原有的“OpenAI 兼容接口”和“Base URL”输入框已替换为“模型服务商”下拉框；只保留模型名称和 API Key 输入框。Ollama 无需 API Key。
- `career_agent/llm/config.py`：`build_session_config(provider, model, api_key)` 不再保存 `base_url`，`provider` 保存内部 ID（如 `deepseek`、`qwen`）。
- `career_agent/llm/factory.py`：`create_chat_model` 根据 `provider` 创建相应 ChatModel，不接受配置中的 `base_url`；配置错误异常 `ReportConfigError` 改为 `LLMConfigError`。
- 通义千问通过 `langchain-qwq` 接入，默认固定为阿里云百炼中国内地兼容模式端点；不再允许用户在页面填写接口地址。
- `career_agent/chains/report.py`：报告链从 OpenAI 专属的 `response_format={"type": "json_object"}` + `StrOutputParser` 改为 Provider 无关的 `model.with_structured_output(CareerAdvice)`，使自定义服务商都能使用同一套链。
- `career_agent/services/report.py`：适配新的配置异常和错误提示。
- `requirements.txt`：加入各 LangChain Provider 依赖包。

## 2. 岗位需求提取

新增以下模块：

- `career_agent/schemas/requirement_extraction.py`：`ExtractedSkill`（`name`、`level`）与 `ExtractedJobRequirements`（`job_title`、`skills`）Pydantic 输出结构。
- `career_agent/chains/requirement_extraction.py`：`REQUIREMENT_EXTRACTION_PROMPT` 提示词和 `build_requirement_extraction_chain`；将岗位描述当作待处理数据，使用 `with_structured_output(ExtractedJobRequirements)`。
- `career_agent/services/requirement_extraction.py`：`extract_job_requirements(job_description, llm_config)` 作为后续爬虫/导入/扩展数据库可复用的入口。
  - 返回与现有岗位需求一致的格式：`{"岗位名称": "...", "技能要求": {"Python": "熟练", ...}}`。
  - 转换后复用现有 `validate_job_requirements` 校验：岗位名称非空、至少一项技能、等级只能是“了解/掌握/熟练”、技能名称去空白并忽略大小写去重。
  - 校验失败抛出包含原因的 `RequirementExtractionError`；模型调用异常只显示安全提示，不暴露原始异常、密钥或粘贴原文。
  - 空描述直接拒绝；超过 30000 字符拒绝。

等级抽取规则（写在提示词中）：了解＝了解/接触过/知道基本概念；掌握＝熟悉/掌握/能实际应用；熟练＝熟练/精通/深入理解/能独立设计或主导。只是罗列技能而没有明确程度线索时保守标为“了解”。

## 3. 新试验页

- `pages/03_Requirement_Extraction.py`：粘贴岗位描述 → 点击“提取岗位需求” → 展示岗位名称、技能名称/等级表格以及规范化 JSON，并提示已通过 `validate_job_requirements` 校验。
- 未配置模型时提示并跳转配置；提取失败时显示安全错误且清除上次结果。
- 结果只保存在当前 Streamlit 会话，不写入 `occupations.json` 或数据库。

## 测试与文档

- 新增 `tests/fake_models.py`（仅用于测试的结构化输出替身）、`tests/test_providers.py`、`tests/test_requirement_extraction.py`、`tests/__init__.py`。
- 更新 `tests/test_agent.py`、`tests/test_streamlit_flow.py` 适配新 Provider 配置、结构化输出及新页面。
- `README.md` 更新配置步骤、Provider 表、提取试验说明、复用示例和迁移说明。
- 在全新虚拟环境中仅按 `requirements.txt` 安装后运行：

  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```

  结果：**42 项测试全部通过**。
- 另启动本地 Streamlit 服务做过健康检查（`/_stcore/health` 返回 `ok`，首页 HTTP 200）。
- 自动化测试均使用模拟模型，**没有调用任何真实模型 API**；真实服务的可用性取决于账号、API Key、所选模型和网络。
