# 第一阶段重构记录

基于原版 `11267a5`，保留首次 LangChain 改造 `c11fd0a` 的历史。以下步骤在同一重构分支上逐步完成。使用 Python 3.12、Streamlit 1.69 和 unittest。测试命令见 [README](README.md)。

1. 在独立目录解出原版 11267a5，复用项目虚拟环境，依赖检查正常，14 项原始测试全部通过。首次改造后 18 项通过。保留画像字段、报告字段、会话配置、失败回退和按等级逐项匹配的规则。
2. 将 JSON 数据和读取器迁到 data，校验迁到 schemas，岗位匹配迁到 services，技能编辑器迁到 ui。页面和测试同步更新引用，18 项测试通过。
3. 将模型工厂放进 llm，报告类型放进 schemas，提示词、模型调用与严格解析放进 chains。保留 Chat Completions 的 JSON 模式，18 项测试通过。
4. 页面通过 services.report.generate_career_report 生成报告。服务负责配置检查、调用链执行、合并本地画像和异常回退。增加模型调用超时和不同配置隔离测试，20 项通过。
5. 配置页通过 llm.config 生成会话配置，画像页通过 schemas.profile 整理用户资料。所有页面均已迁出 moudles。同步更新 README，20 项测试通过。
6. 全套 22 项自动化测试通过，pip check 无依赖冲突。临时启动本地 Streamlit 服务，留空配置生成本地报告，再带入 Python 熟练匹配软件开发工程师，结果为 1/5（20%）。通过模拟 HTTP 响应核对 ChatOpenAI 请求路径、JSON 模式和返回解析。尚未连接团队的真实模型服务。
