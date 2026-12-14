# 项目公开状态

更新日期：2026-12-14（V2.0 / 2.0.0 最终冻结版）。此页记录公开源码、Windows 本地桌面版和历史演示的适用范围，历史设计文档保留其原有日期与署名。

## V2.0 (2.0.0) Windows 本地桌面正式冻结版

以已完成 Windows 本机正式验收的 V1.3.1 为唯一功能基线升级至 V2.0（工程版本号 `2.0.0`）。集成 Electron 安全隔离桌面外壳、内嵌 Python 3.12 + FastAPI + SQLite WAL 本地持久化引擎、Windows DPAPI 本机密钥保险箱、多品牌多版本同规格对比实验台、公开来源 AI 识别以及一键安装 / 一键卸载增强发行包。真实商业模型 LIVE 付费推理评测需由使用者自行配置授权 API Key 与自有授权样本，本次发布未代替用户执行付费商业模型实测。

## 2026 年 9 月比赛提交版

包含团队前端控制台、Backend API、Executor Gateway、Tool Runtime、Case Registry、Schema、Evaluator、Decision Engine 和演示主页。受控 Fixture 链路和预置回放用于展示流程，不表示对任意企业数据进行实时测量。

## 赛后 P2 CloudBase 演示

腾讯元器通过 CloudBase HTTP Gateway 调用 Python HTTP 云函数，读取冻结响应。它不实时执行本地 Backend 或任意模型实验。仓库 `cloudfunction/` 提供兼容契约的公开复现实现，使用明确标记为 SYNTHETIC_DEMO_DATA 的虚构数据，不包含线上原始冻结响应或凭据。

## 公开源码验证与限制

- Agent intake 路由复用既有收案服务与运行链；本地回归通过不表示本次已部署到线上。
- 公开安全测试、CloudFunction 契约和前端构建可在独立环境验证；具体命令见 [测试说明](docs/TESTING.md)。
- 完整测试仍有 22 项需要受限评测资源，公开测试显式排除并报告数量；不补入私有答案、不把失败改成通过。
- 任意企业数据接入、通用权限接入、任意模型实时比较及完整商业 SaaS 不属于当前已验证成果。
- 当前仅公开展示，未统一授予通用开源许可；第三方依赖和既有素材分别保留其权利边界。

现行分工见 [README 团队贡献](README.md)；许可与素材说明见 [权利边界](docs/RIGHTS_AND_LICENSING.md)。
