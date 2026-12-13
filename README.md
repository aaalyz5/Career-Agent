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
streamlit run main.py
```

浏览器打开终端显示的本地地址，通常是 `http://localhost:8501`。

### 3. 使用页面

- 主页填写姓名、目标岗位和其他职业信息。
- 点击“生成用户画像”，查看结构化画像卡片。
- 左侧导航进入“LLM 配置”，填写未来接入模型所需的 Provider、Base URL、模型名和 API Key。
- 当前版本使用本地规则生成画像，不会调用真实大模型；配置只保存在当前会话中。

## 项目结构

```text
Career-Agent/
├─ main.py                    # 主页面与本地画像生成逻辑
├─ pages/01_LLM_config.py     # LLM 配置页面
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
