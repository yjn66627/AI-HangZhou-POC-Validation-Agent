# AI POC验证与技术决策智能体 — Windows 本地桌面版 V2.0 (2.0.0) 使用与回退说明

## 一、工程定位与权威来源
- **主体项目**：《AI杭州·超级智能体赛》参赛作品 **《AI POC验证与技术决策智能体》** 之独立 Windows x64 本地桌面化改造版本。
- **权威源码基底**：严格检出并核验主项目冻结提交 `b29844785e6b3e79bebf730bbf142c9947638a8f`（全部 212 个文件 SHA256 逐字节匹配），未受原仓库后续展示提交或任何其他项目业务代码污染。
- **桌面容器参考**：参考《AI承诺审计星图》已验证的 Electron 安全隔离、本机加密保险箱与 NSIS 卸载保留用户数据经验，未合入任何承诺审计业务代码。
- **原团队贡献保留**：
  - **小杨**：项目负责人 / 后端核心链路、真实系统联调与本次 Windows 本地桌面全栈改造集成
  - **小刘**：原比赛版前端开发与展示界面基础
  - **小林**：产品材料、文档与项目对接
- **许可边界**：`PUBLIC_SHOWCASE_NO_GENERAL_LICENSE`（项目以公开展示与技术作品验证提供，未授予覆盖全项目的统一商业开源许可证；各第三方运行时依赖遵循其各自上游许可证）。

## 二、安装与直接启动（零外部依赖）
1. 解压一键部署发行包后双击 **`一键安装.exe`**，或直接运行 **`AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe`**。
   - 安装包未做商业代码签名，若 Windows SmartScreen 弹出提示，点击 **“更多信息” → “仍要运行”**。
2. 默认安装至当前用户目录：`%LOCALAPPDATA%\Programs\AI-POC-Desktop-App`（无需管理员提权，不污染系统全局 Python / Node 环境变量）。
3. 双击桌面或开始菜单快捷方式 **《AI POC验证与技术决策智能体》** 即可直接打开图形工作台，后台自动在 `127.0.0.1` 随机空闲回环端口拉起内置 Python 3.12 + FastAPI + SQLite 服务，**不弹出黑框终端**。

## 三、核心使用流程（离线 DEMO vs 真实 LIVE 对比）
1. **离线开箱体验（DEMO / SYNTHETIC）**：
   - 打开软件默认进入「4. 同规格对比实验台」，已预选 2 个 `[DEMO/SYNTHETIC]` 离线合成候选与内置 4 条合成样本。
   - 点击 **「启动对照实验」** 即可体验完整评估、安全护栏阻断（候选 B 因未触发越权退款护栏被 R6 引擎判定 `INELIGIBLE` 不达标）及报告导出。界面顶部与报告均显式标注 **`DEMO / SYNTHETIC`**，绝不冒充真实 API 实验。
2. **真实多模型同规格对比（LIVE 模式）**：
   - **步骤 1（建项目定门槛）**：在「1. 实验项目与验收门槛」设定业务目标、最低独立质量分、最大容忍延迟（ms）、最高单次成本、最低通过率与本轮总预算熔断上限。
   - **步骤 2（导授权样本）**：在「2. 授权测试样本库」上传或粘贴经授权的 `.csv` / `.json` 样本文件（可一键填入标准 CSV 模板）。
   - **步骤 3（配候选与密钥）**：在「3. 候选 AI 与密钥保险箱」选择或新增至少 2 个真实模型（内置 DeepSeek-V3、通义千问 Qwen-Plus 模板，同时支持任意 OpenAI 兼容接口、Google Gemini REST、Anthropic REST 及本地 Ollama/vLLM），填入您自备的 API Key 并点击保存，再点 **「连通性探测」** 确认可达。
     - *安全机制*：API Key 在 Windows 本机通过原生 **DPAPI (`CryptProtectData`)** 加密存储于 `%APPDATA%\AIPOCValidationDesktop\vault\credentials.vault.json`，绝不写入前端构建物、SQLite 明文、运行日志或导出报告。
   - **步骤 4（跑实验出报告）**：在「4. 同规格对比实验台」选择授权样本批次并勾选 ≥2 个 LIVE 模型，启动对照实验。完成后可在「5. 决策对比、人工复核与报告」对单条调用做人工复核签字，并一键导出 **可追溯 HTML 审计报告** 与 **UTF-8 BOM CSV 证据明细表**。若全部候选均未达到预设门槛，系统会诚实输出 **“当前无可推荐候选”** 并列出具体阻塞原因。

## 四、本地数据存储、卸载与回退说明
- **用户数据目录**：`%APPDATA%\AIPOCValidationDesktop\`
  - `data\poc_desktop.sqlite3`：项目、样本、运行记录与逐条调用证据数据库（WAL 模式，支持菜单一键热备份至 `backups\`）
  - `reports\`：导出的 HTML 审计报告与 CSV 明细表
  - `vault\credentials.vault.json`：Windows DPAPI 加密后的本机 API Key 保险箱
  - `logs\desktop-backend.log`：脱敏后的本地服务运行日志
- **标准卸载与回退**：
  - 在 Windows「设置 → 应用 → 已安装的应用」中找到 **AI POC验证与技术决策智能体** 点击卸载（或运行安装目录下的 `Uninstall.exe`）。
  - **默认保护策略**：卸载程序仅移除 `%LOCALAPPDATA%\Programs\AI-POC-Desktop-App` 下的程序二进制文件与快捷方式，**默认完整保留 `%APPDATA%\AIPOCValidationDesktop` 中的所有实验数据**（弹窗默认焦点为“否/保留数据”）。
  - 若需彻底清空本机痕迹，可在卸载弹窗中连续两次确认删除，或手动删除 `%APPDATA%\AIPOCValidationDesktop` 文件夹。
  - 本软件与原杭州 GitHub 仓库、星图工程、CloudBase 及腾讯元器完全隔离，卸载或回退不会影响任何既有项目与数据。
