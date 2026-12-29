# Career-Agent

基于 Streamlit 和 LangChain 的职业规划原型。用户填写资料后，应用在本地整理画像，通过模型生成发展建议和学习路线。岗位匹配由本地规则计算。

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

- 首次打开配置页，填写 OpenAI 兼容接口的 Base URL（通常以 `/v1` 结尾）、模型名和 API Key。所选模型需支持 Chat Completions 的 `response_format={"type":"json_object"}`。
- 只想本地体验时，将三个配置项留空，点击“保存配置”。配置不完整时应用直接使用本地模板，无需调用模型。
- 配置完成后进入用户画像页面，填写姓名、目标岗位和其他职业信息。
- 在“核心技能”中选择技能名称和等级，可添加或删除技能。
- 点击“生成用户画像”，在同一页面查看报告。点击“重新开始”可清空画像和报告，保留接口配置。
- 进入“岗位匹配”，选择本地职业样例或输入自定义岗位 JSON。已有画像的技能会自动带入，在匹配页的修改仅用于匹配。
- 可通过侧边栏返回配置入口修改接口配置。

## 报告如何生成

页面仍通过 `generate_career_report(profile, llm_config)` 获取报告。LangChain 链由 `langchain-core` 和 `langchain-openai` 组成。

1. `report_inputs` 只选取当前身份、目标岗位、技能、经历和职业目标。姓名字段由本地页面展示。使用外部模型时，请勿把个人敏感信息写入经历等自由文本。
2. `ChatPromptTemplate` 分开组织系统指令和用户资料。每次生成时，`ChatOpenAI` 使用本次会话的接口配置，不跨用户缓存模型客户端。
3. `StrOutputParser` 提取模型回复，Pydantic 严格检查完整 JSON 中的发展建议和学习路线。模型返回的额外字段不会覆盖用户原始画像。
4. 页面用 `source` 区分模型结果（`llm`）和本地模板（`fallback`）。调用失败或输出不合格时，页面提示原因，不展示包含请求内容的原始异常。

## 职业样例与匹配规则

`career_agent/data/occupations.json` 保存三个试用职业。技能选自 O*NET 的美国招聘信息，每个职业附有来源链接。技能要求等级由项目为试用设定，尚未经过岗位专家验证。

技能名称和等级选项保存在 `career_agent/data/skill_options.json`。等级按从低到高排列，修改文件后需重启应用。

画像的 `核心技能` 为字典，例如 `{"Python": "熟练", "SQL": "掌握"}`。匹配按去除首尾空白且忽略大小写的技能名称比较，等级顺序为“了解 < 掌握 < 熟练”。匹配率为满足要求的技能数除以岗位要求的技能总数。未填写的技能计为未匹配。系统暂不处理技能别名或权重。

## 运行测试

测试使用模拟模型，无需真实密钥。覆盖报告生成、异常回退、岗位匹配和 Streamlit 多页面操作。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 项目结构

```text
Career-Agent/
├─ config.py                  # Streamlit 主入口和 LLM 配置
├─ pages/01_User_Profile.py   # 用户画像与职业发展报告
├─ pages/02_Job_Match.py      # 岗位技能匹配
├─ career_agent/
│  ├─ schemas/                # 画像字段、岗位需求、模型输出校验
│  ├─ llm/                    # 会话配置、模型工厂
│  ├─ chains/report.py        # LangChain 提示词与报告生成链
│  ├─ services/report.py      # 画像排版、报告入口与本地模板
│  ├─ services/job_match.py   # 技能匹配规则
│  ├─ data/                   # 职业样例、技能选项及 JSON 读取器
│  └─ ui/                     # 共享技能编辑器
├─ REFACTOR.md                # 迁移步骤和测试结果
├─ tests/                     # 单元测试与页面流程测试
├─ .streamlit/config.toml     # Streamlit 全局配置
└─ requirements.txt            # Python 依赖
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

项目内的导入已从 `moudles` 迁到 `career_agent`。如有独立脚本，请同步调整导入和 JSON 路径。报告和岗位匹配的调用参数、返回字段均保持原样。

```python
from career_agent.services.report import generate_career_report
from career_agent.services.job_match import match_job_requirements
from career_agent.data.occupations import load_occupations
```

完整的分步测试记录见 [REFACTOR.md](REFACTOR.md)。
