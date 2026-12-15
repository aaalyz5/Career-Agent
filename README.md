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
- 点击“生成用户画像”，查看结构化画像卡片。
- 可通过侧边栏返回配置入口修改接口配置。

## 项目结构

```text
Career-Agent/
├─ config.py                  # Streamlit 主入口和 LLM 配置
├─ pages/01_User_Profile.py   # 用户画像与职业发展报告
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
