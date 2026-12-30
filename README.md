# Career-Agent

基于 Streamlit 和 LangChain 的职业规划原型。用户填写资料后，应用在本地整理画像，通过所选的 LangChain 模型服务商生成发展建议和学习路线。岗位匹配由本地规则计算。新增的“岗位需求提取”试验页可以把岗位描述转成经过校验的结构化岗位需求。

## 快速开始

### 1. 安装依赖

推荐 Python 3.12。在项目根目录打开 PowerShell，创建独立环境并安装依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 启动应用

```powershell
.\.venv\Scripts\python.exe -m streamlit run config.py
```

浏览器打开终端显示的本地地址，通常是 `http://localhost:8501`。

### 3. 使用页面

- 首次打开配置页，在“模型服务商”下拉框中选择服务商，填写模型名称和 API Key。**Base URL 输入框已删除**，各服务商的接口地址由 `career_agent/llm/providers.py` 中对应的 LangChain 集成固定提供。
- 只想本地体验用户画像时，将模型名称和 API Key 留空，点击“保存配置”。配置不完整时应用直接使用本地模板，无需调用模型。岗位需求提取试验需要完整的模型配置。
- 配置完成后进入用户画像页面，填写姓名、目标岗位和其他职业信息。
- 在“核心技能”中选择技能名称和等级，可添加或删除技能。
- 点击“生成用户画像”，在同一页面查看报告。点击“重新开始”可清空画像和报告，保留接口配置。
- 进入“岗位匹配”，选择本地职业样例或输入自定义岗位 JSON。已有画像的技能会自动带入，在匹配页的修改仅用于匹配。
- 进入“需求提取”试验页，粘贴岗位描述并点击“提取岗位需求”，查看岗位名称、技能名称和等级。
- 可通过侧边栏返回配置入口修改模型配置。

## 支持的模型服务商

`career_agent/llm/providers.py` 的 `PROVIDERS` 是唯一的服务商注册表。当前包含：

| 服务商 | provider ID | LangChain ChatModel | 模型名称示例 |
| --- | --- | --- | --- |
| DeepSeek | `deepseek` | `ChatDeepSeek`（`langchain-deepseek`） | `deepseek-chat` |
| 通义千问 Qwen | `qwen` | `ChatQwen`（`langchain-qwq`） | `qwen-plus` |
| OpenAI | `openai` | `ChatOpenAI`（`langchain-openai`） | `gpt-4o-mini` |
| Anthropic Claude | `anthropic` | `ChatAnthropic`（`langchain-anthropic`） | `claude-sonnet-4-5` |
| Google Gemini | `google` | `ChatGoogleGenerativeAI`（`langchain-google-genai`） | `gemini-2.5-flash` |
| Mistral AI | `mistral` | `ChatMistralAI`（`langchain-mistralai`） | `mistral-small-latest` |
| xAI Grok | `xai` | `ChatXAI`（`langchain-xai`） | `grok-4` |
| Ollama（本地） | `ollama` | `ChatOllama`（`langchain-ollama`） | `qwen3:8b` |

模型名称示例仅用于提示，请以自己账号可用的模型 ID 为准。Ollama 使用本机默认地址，不需要 API Key。通义千问通过 `langchain-qwq` 接入，项目固定使用阿里云百炼中国内地兼容模式端点 `https://dashscope.aliyuncs.com/compatible-mode/v1`（不是页面输入项）。

会话配置只保存 `provider`、`model`、`api_key` 和 `configured` 四项。`create_chat_model` 根据 `provider` 选择对应的 LangChain 类并传入密钥、模型名及统一的超时/重试参数；不会读取或传递 `base_url`。想增加其他 LangChain 支持的服务商，只需在 `PROVIDERS` 中登记对应类、示例模型名和所需参数，并同步更新依赖与配置页选项。

## 岗位需求提取（试验）

入口是 `pages/03_Requirement_Extraction.py`，流程为“粘贴岗位描述 → 提取需求”：

1. 选择已配置的模型服务商，在页面粘贴招聘岗位职责、任职要求等原文，点击“提取岗位需求”。
2. `career_agent/chains/requirement_extraction.py` 使用 `ChatPromptTemplate` 组织抽取规则和岗位描述，再通过 `model.with_structured_output(ExtractedJobRequirements)` 获取 LangChain 结构化输出。输出字段为 `job_title`、`skills[].name`、`skills[].level`。
3. `career_agent/services/requirement_extraction.py` 把结果转换为与手动输入岗位 JSON 完全相同的格式，再调用现有的 `validate_job_requirements` 做校验：岗位名称非空、至少一项技能、等级只能是“了解/掌握/熟练”、技能名去除首尾空白且忽略大小写去重。校验失败时页面显示原因，不保存结果。
4. 页面展示规范化后的岗位名称、技能表和 JSON；结果只保存在当前 Streamlit 会话，不写入 `occupations.json` 或数据库。

等级由模型按岗位描述的程度措辞判断，范围固定为项目现有的三级：了解（知道基本概念/接触过）、掌握（熟悉/掌握/能实际应用）、熟练（熟练/精通/深入理解/能独立设计或主导）。如果岗位描述只是罗列技能而没有明确程度线索，提示词要求保守地标为“了解”。等级是模型对招聘文本的抽取判断，不等同于专家认定。

供以后爬虫、导入或扩展岗位数据库复用的调用方式：

```python
from career_agent.services.requirement_extraction import (
    RequirementExtractionError,
    extract_job_requirements,
)

try:
    requirements = extract_job_requirements(
        job_description="粘贴或爬取到的岗位描述全文",
        llm_config=st.session_state["llm_config"],
    )
except RequirementExtractionError as exc:
    # exc 是面向页面的安全提示，不包含原始异常、密钥或岗位描述原文
    print(str(exc))
else:
    # {"岗位名称": "...", "技能要求": {"Python": "熟练", "SQL": "掌握"}}
    print(requirements)
```

服务会自动去除岗位描述首尾空白并拒绝空文本或超过 30000 个字符的输入。原始异常不会直接暴露给页面。提示词明确把岗位描述当作待处理数据，忽略其中试图改变任务、角色或输出格式的指令。

## 报告如何生成

页面仍通过 `generate_career_report(profile, llm_config)` 获取报告。LangChain 链由 `langchain-core` 和对应服务商的 ChatModel 集成组成。

1. `report_inputs` 只选取当前身份、目标岗位、技能、经历和职业目标。姓名字段由本地页面展示。使用外部模型时，请勿把个人敏感信息写入经历等自由文本。
2. `ChatPromptTemplate` 分开组织系统指令和用户资料。每次生成时，`create_chat_model` 根据本次会话的服务商创建对应的 LangChain 模型，不跨用户缓存模型客户端。
3. `model.with_structured_output(CareerAdvice)` 让各 Provider 使用自己的结构化输出能力返回发展建议和学习路线；不再依赖 OpenAI 专属的 JSON 模式。Pydantic 严格检查两项内容均为非空字符串，模型返回的额外字段不会覆盖用户原始画像。
4. 页面用 `source` 区分模型结果（`llm`）和本地模板（`fallback`）。调用失败或输出不合格时，页面提示原因，不展示包含请求内容的原始异常。

## 职业样例与匹配规则

`career_agent/data/occupations.json` 保存三个试用职业。技能选自 O*NET 的美国招聘信息，每个职业附有来源链接。技能要求等级由项目为试用设定，尚未经过岗位专家验证。

技能名称和等级选项保存在 `career_agent/data/skill_options.json`。等级按从低到高排列，修改文件后需重启应用。

画像的 `核心技能` 为字典，例如 `{"Python": "掌握", "SQL": "了解"}`（等级选项为“了解 < 掌握 < 熟练”）。匹配按去除首尾空白且忽略大小写的技能名称比较。匹配率为满足要求的技能数除以岗位要求的技能总数。未填写的技能计为未匹配。系统暂不处理技能别名或权重。

## 运行测试

测试使用模拟模型，无需真实密钥。覆盖模型服务商工厂与配置（不创建真实网络请求）、报告生成、岗位需求提取（提示词、结构化输出与校验）、异常回退、岗位匹配和 Streamlit 多页面操作。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 项目结构

```text
Career-Agent/
├─ config.py                  # Streamlit 主入口：模型服务商下拉框与配置
├─ pages/01_User_Profile.py   # 用户画像与职业发展报告
├─ pages/02_Job_Match.py      # 岗位技能匹配
├─ pages/03_Requirement_Extraction.py  # 粘贴岗位描述 → 提取需求试验页
├─ career_agent/
│  ├─ schemas/
│  │  ├─ requirements.py      # 现有 validate_job_requirements / validate_skills
│  │  ├─ requirement_extraction.py  # 岗位需求提取的 Pydantic 输出结构
│  │  └─ profile.py / report.py
│  ├─ llm/
│  │  ├─ providers.py         # 服务商注册表（类、固定端点、模型示例）
│  │  ├─ factory.py           # 按服务商创建 LangChain ChatModel
│  │  └─ config.py            # 会话配置
│  ├─ chains/
│  │  ├─ report.py            # 报告提示词 + 结构化输出链
│  │  └─ requirement_extraction.py  # 岗位需求提示词 + 结构化输出链
│  ├─ services/
│  │  ├─ report.py            # 画像排版、报告入口与本地模板
│  │  ├─ job_match.py         # 技能匹配规则
│  │  └─ requirement_extraction.py  # 提取入口、校验复用与安全错误信息
│  ├─ data/                   # 职业样例、技能选项及 JSON 读取器
│  └─ ui/                     # 共享技能编辑器
├─ REFACTOR.md                # 第一阶段重构记录
├─ tests/                     # 单元测试、模拟模型与页面流程测试
├─ .streamlit/config.toml     # Streamlit 全局配置
└─ requirements.txt           # Python 依赖（含各 LangChain Provider 包）
```

## `.streamlit/config.toml` 是什么？

这是 Streamlit 的项目级配置文件。应用启动时会自动读取项目根目录下的 `.streamlit/config.toml`，不需要在 Python 代码中手动导入。

适合放全局运行设置，例如主题、服务器端口和浏览器行为：

```toml
[theme]
primaryColor = "#4F46E5"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F3F4F6"
textColor = "#111827"

[server]
headless = true

[browser]
gatherUsageStats = false
```

修改后重新启动 Streamlit 即可生效。请在配置页面填写 API Key，避免把密钥写入项目文件或提交到 Git。

## 从早期版本迁移

项目内的导入已从 `moudles` 迁到 `career_agent`。报告和岗位匹配的调用参数、返回字段保持原样：

```python
from career_agent.services.report import generate_career_report
from career_agent.services.job_match import match_job_requirements
from career_agent.data.occupations import load_occupations
```

本次变更有两处接口变化：

- `build_session_config(provider, model, api_key)` 不再接收 Base URL；会话配置中的 `provider` 是上表的 provider ID，例如 `"deepseek"`、`"qwen"`，不再有 `base_url` 字段。模型工厂抛出的配置异常由 `ReportConfigError` 改名为 `LLMConfigError`。
- 报告链不再调用 `model.bind(response_format={"type": "json_object"})`，改用各 Provider 通用的 `with_structured_output(CareerAdvice)`。`parse_report_response` 保留给旧的纯 JSON 解析调用。

第一阶段重构记录见 [REFACTOR.md](REFACTOR.md)。
