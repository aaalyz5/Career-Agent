# Career-Agent--Version1.0

一个用于生成结构化职业用户画像的 Streamlit 原型。

## 快速开始

### 1. 安装依赖

在项目根目录打开终端，执行：

```powershell
pip install -r requirements.txt
```

### 2. 启动应用

```powershell
python -m streamlit run config.py
```

浏览器打开终端显示的本地地址，通常是 `http://localhost:8501`。

### 3. 使用页面

- 首次打开配置页，填写 OpenAI 兼容接口的 Base URL、模型名和 API Key。
- 配置完成后进入用户画像页面，填写姓名、目标岗位和其他职业信息。
- 在“核心技能”中选择技能名称和等级，可添加或删除技能。
- 点击“生成用户画像”，在同一页面查看报告。点击“重新开始”可清空画像和报告，保留接口配置。
- 进入“岗位匹配”，选择本地职业样例或输入自定义岗位 JSON。已有画像的技能会自动带入，在匹配页的修改仅用于匹配。
- 可通过侧边栏返回配置入口修改接口配置。

## 职业样例与匹配规则

`data/occupations.json` 保存三个试用职业。技能选自 O*NET 的美国招聘信息，每个职业附有来源链接。技能要求等级由项目为试用设定，尚未经过岗位专家验证。

技能名称和等级选项保存在 `data/skill_options.json`。等级按从低到高排列，修改文件后需重启应用。

画像的 `核心技能` 为字典，例如 `{"Python": "熟练", "SQL": "掌握"}`。匹配按去除首尾空白且忽略大小写的技能名称比较，等级顺序为“了解 < 掌握 < 熟练”。匹配率为满足要求的技能数除以岗位要求的技能总数。未填写的技能计为未匹配。系统暂不处理技能别名或权重。

运行测试

```powershell
python -m unittest discover -s tests
```

## 项目结构

```text
Career-Agent/
├─ config.py                  # Streamlit 主入口和 LLM 配置
├─ pages/01_User_Profile.py   # 用户画像与职业发展报告
├─ pages/02_Job_Match.py      # 岗位技能匹配
├─ data/occupations.json      # 带来源的职业样例
├─ data/skill_options.json    # 技能名称和等级选项
├─ moudles/job_match.py       # 技能匹配逻辑
├─ moudles/agent.py           # OpenAI 兼容 Agent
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

修改后重新启动 Streamlit 即可生效。API Key 不应放进 `config.toml`，应使用配置页面的会话状态或环境变量，并避免提交到 Git。

## 当前状态

项目仍处于原型阶段。Git 用于记录代码版本，README 用于说明项目用途、运行方式和当前状态；两者职责不同，可以同时使用。
