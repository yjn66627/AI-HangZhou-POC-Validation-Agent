<div align="center">

<img src="docs/assets/v2.0/logo.png" alt="AI POC验证与技术决策智能体 专属产品 Logo" width="128" height="128" />

# AI POC验证与技术决策智能体 V2.0

**面向企业 AI 技术选型的同规格对照实验、R6 独立契约审计与技术决策工作台**

[![大赛身份](https://img.shields.io/badge/AI杭州·超级智能体大赛-群贤智研同盟-1D4ED8?style=flat-square)](#大赛与团队身份说明)
[![正式版本](https://img.shields.io/badge/正式版本-V2.0%20(2.0.0%20Frozen)-059669?style=flat-square)](https://github.com/yjn66627/AI-HangZhou-POC-Validation-Agent/releases/tag/v2.0.0)
[![运行平台](https://img.shields.io/badge/Windows%2010%2F11%20x64-一键安装%20·%20零外部依赖-0F172A?style=flat-square)](#windows-本地桌面版一键部署与卸载)
[![密钥隔离](https://img.shields.io/badge/API%20Key%20保护-Windows%20DPAPI%20本机保险箱-047857?style=flat-square)](#安全与数据治理机制)
[![授权边界](https://img.shields.io/badge/公开展示-PUBLIC__SHOWCASE__NO__GENERAL__LICENSE-64748B?style=flat-square)](#公开范围已知限制与权利边界)

[**下载 Windows V2.0 一键部署发行包 (GitHub Releases)**](https://github.com/yjn66627/AI-HangZhou-POC-Validation-Agent/releases/tag/v2.0.0) · [**快速上手指南**](README_DESKTOP_APP.md) · [**架构与构建说明**](BUILD_V200.md) · [**测试与验证边界**](docs/TESTING.md) · [**权利与依赖声明**](docs/RIGHTS_AND_LICENSING.md)

</div>

---

## 大赛与团队身份说明

本项目系 **《AI杭州·超级智能体大赛》参赛团队「群贤智研同盟」** 核心参赛作品 **《AI POC验证与技术决策智能体》** 的持续工程化迭代成果。

- **赛事与团队归属**：AI杭州·超级智能体大赛 · **群贤智研同盟**（核心成员：小杨、小刘、小林）。
- **版本演进定位**：**V2.0（工程版本号 `2.0.0`）** 为本项目最新正式冻结发布版。在完整继承大赛冻结的 **R6 平台无关评估契约与决策引擎**（权威基底 `b29844785e6b`）基础上，全面完成 Windows x64 本地独立桌面化架构改造，以已经通过 Windows 本机闭环验收的 V1.3.1 为唯一功能基线统一升级冻结。
- **历史线上演示说明**：
  - 静态演示主页：[https://just-wxtx.upma.site/](https://just-wxtx.upma.site/)（及仓库内 [`demo-site/`](demo-site/) 比赛路演录屏）。
  - 赛后 P2 曾验证「腾讯元器 → CloudBase HTTP Gateway → Python HTTP 云函数 → 冻结 Fixture 响应」只读展示链路（原在线对话入口已于 2026 年 11 月停服归档；仓库 [`cloudfunction/`](cloudfunction/) 保留明确标记为 `SYNTHETIC_DEMO_DATA` 的公开合成复现示例）。

---

## 产品核心能力与企业应用价值

企业在落地大模型与智能体（Agent）应用时，普遍面临 **“演示效果好、上线无依据”、“多模型横向对比口径不统一”、“厂商自评缺乏中立审计”、“企业测试样本与 API Key 不敢外发第三方 SaaS”** 四大选型痛点。

《AI POC验证与技术决策智能体》V2.0 将零散的模型试用转化为**契约驱动、同规格对照、证据可追溯、数据不出本机**的标准化 POC 工程闭环：

| 核心能力模块 | 关键工程特性 | 企业应用价值 |
| :--- | :--- | :--- |
| **1. 业务契约与准入门槛定义** | 结构化设定业务目标、安全红线约束、最低独立质量分、最大容忍时延（ms）、单次调用成本上限、最低通过率及单轮预算熔断阈值。 | 在实验启动前冻结验收标准，杜绝“先看结果再改标准”的主观选型偏差。 |
| **2. 授权样本库与模式硬隔离** | 支持导入企业自有授权 `.csv` / `.json` 测试批次；内置 **离线 DEMO（合成数据）** 与 **LIVE（真实模型）** 双向 422 硬隔离校验，严禁混选或以合成样本冒充真实评测。 | 既支持免密钥零成本开箱体验完整审计阻断流程，又确保真实选型数据的纯粹性与合规性。 |
| **3. 多品牌多版本模型库与公开规范识别** | 内置 **DeepSeek、豆包（火山方舟）、Kimi、GLM** 四大平台多版本目录，兼容保留通义千问、OpenAI、Gemini、Claude 及本地 Ollama/vLLM；支持 OpenRouter 等公开来源实时规范探测与本地离线缓存回退，未知参数诚实标注「待确认」。 | 既支持跨品牌横向选型，也支持同一品牌不同模型版本（如 Pro vs Flash）的性价比对照，拒绝编造未经核实的模型参数与单价。 |
| **4. Windows DPAPI 本机密钥保险箱** | 第三方模型 API Key 全程通过 Windows 原生 `CryptProtectData`（`win32_dpapi`）加密存储于当前系统用户目录，本地后端仅绑定 `127.0.0.1` 随机回环端口并采用 `HttpOnly` 随机动态会话鉴权。 | 密钥绝不写入前端构建产物、SQLite 明文、运行日志或导出报告，满足企业内网与本地桌面安全审计要求。 |
| **5. R6 独立契约评估与可追溯报告** | 不采信大模型“自我打分”，由确定性 R6 Evaluator / Decision Engine 按「安全违规一票否决 → 强制人工升级 → 证据充分性 → 质量/成本/P50·P95 时延」排序判定，一键导出 **HTML 审计报告** 与 **UTF-8 BOM CSV 证据表**。 | 当所有候选均未达标时诚实输出“当前无可推荐候选”及具体阻塞原因，为技术委员会签字留存逐样本原始调用证据。 |

---

## V2.0 产品真实高清截图

> 以下截图均采自 **V2.0 (`2.0.0`) Windows 本地桌面工作台真实运行画面**（2x 高清渲染）。

### 1. 同规格对比实验台（离线 DEMO 开箱体验与模式隔离）
![V2.0 同规格对比实验台 - 离线 DEMO 模式](docs/assets/v2.0/01-workbench-demo.png)

### 2. 多品牌与同品牌多版本真实候选配置（LIVE 实验模式）
![V2.0 真实 LIVE 候选模型库与多版本对照](docs/assets/v2.0/02-live-candidates.png)

### 3. 公开来源 AI 自动识别与本地模型库入库（OpenRouter 实时规范核实）
![V2.0 公开来源识别与本地模型库入库](docs/assets/v2.0/03-ai-discovery-openrouter.png)

### 4. R6 独立契约决策对比矩阵、安全护栏阻断与可追溯审计报告
![V2.0 决策对比矩阵与可追溯审计报告](docs/assets/v2.0/04-decision-report.png)

### 5. 工作台版本标识、本机 DPAPI 密钥隔离与团队权利声明
![V2.0 关于本工作台与权利合规声明](docs/assets/v2.0/05-about-compliance-v20.png)

---

## 完整业务流程图

```mermaid
flowchart TD
    A["1. 定义 POC 实验项目与验收契约<br/>业务目标 · 安全禁令 · 质量/延迟/成本/通过率门槛 · 预算熔断上限"] --> B{"选择实验运行模式"}
    
    B -->|"离线开箱体验 (零密钥)"| C1["DEMO / SYNTHETIC 隔离通道<br/>锁定内置 4 条合成样本 + 2 个离线合成候选"]
    B -->|"企业真实选型 (需自备授权)"| C2["LIVE 真实对照通道<br/>导入企业授权 CSV/JSON 样本 + 勾选 ≥2 个已配密钥候选模型"]
    
    C2 --> C3["候选 AI 模型库与本机 DPAPI 保险箱<br/>内置四大平台 / OpenRouter 公开规范识别 / 同品牌多版本对照"]
    
    C1 --> D["模式双向硬隔离网关 (HTTP 422 防混选)<br/>冻结实验启动瞬间的模型版本、温度、Max Tokens、目录单价与验收门槛快照"]
    C3 --> D
    
    D --> E["同规格并发/顺序执行引擎<br/>逐样本调用并采集响应文本、耗时、输入/输出 Token 与脱敏追踪 ID"]
    
    E --> F["R6 独立契约评估引擎 (Evaluator & Decision Engine)<br/>确定性校验动作合规性 · 必含要素 · 文档证据引用 · 安全护栏违规"]
    
    F --> G{"准入资格 (Eligibility) 判定"}
    G -->|"触发安全违规 / 低于硬门槛"| H1["判定 INELIGIBLE (不达标阻断)<br/>列明具体阻塞原因并标记待人工复核项"]
    G -->|"全部硬门禁通过"| H2["判定 ELIGIBLE (达标候选)<br/>按通过率↓ · 独立质量↓ · 证据率↓ · 失败率↑ · 同币种成本↑ · 时延↑ 排序"]
    
    H1 --> I["技术决策结论输出与人工复核签字<br/>有条件支持受控试用 / 全部未达标时诚实输出『无可推荐候选』"]
    H2 --> I
    
    I --> J["可追溯审计归档与报告导出<br/>SQLite WAL 本机持久化 · 一键导出独立 HTML 审计报告与 UTF-8 BOM CSV 证据表"]
```

---

## 技术架构与安全设计

```mermaid
flowchart LR
    subgraph DesktopShell["Electron 安全隔离桌面容器 (Windows x64)"]
        UI["React 18 + TypeScript + Vite 工作台<br/>contextIsolation=true · sandbox=true · nodeIntegration=false"]
        Guard["渲染层网络白名单拦截器<br/>仅放行 127.0.0.1 随机回环端口 + HttpOnly 动态会话 Cookie"]
        Preload["最小只读 Preload 桥接<br/>仅允许打开受控 UserData 子路径"]
        UI --- Guard
        UI --- Preload
    end

    subgraph LocalEngine["内置 Python 3.12 本地服务引擎 (127.0.0.1:<random_port>)"]
        API["FastAPI 本地工作台路由 & 原赛制 API<br/>HMAC 会话鉴权 · DEMO/LIVE 422 隔离守卫"]
        Coord["ExperimentCoordinator & Provider Adapters<br/>OpenAI 兼容 / 火山方舟 / Gemini / Anthropic / Ollama"]
        Discovery["公开来源规范识别器<br/>OpenRouter 实时探测 · 离线缓存回退 · 防密钥误贴拦截"]
        R6["R6 独立契约核心 (experiment/ & contracts/)<br/>8 套冻结 JSON Schema · Evaluator · Decision Engine"]
        Exporter["审计报告导出器<br/>自包含 HTML 报告 + UTF-8 BOM CSV"]
        API --> Coord
        API --> Discovery
        Coord --> R6
        API --> Exporter
    end

    subgraph UserData["Windows 用户数据隔离目录 (%APPDATA%\\AIPOCValidationDesktop)"]
        DB[("SQLite 3 (WAL 模式)<br/>项目 · 样本 · 模型配置 · 冻结实验快照")]
        Vault[["Windows DPAPI 密钥保险箱<br/>CryptProtectData 本机加密存储"]]
        Reports["reports/ & backups/<br/>HTML/CSV 审计报告与热备份"]
    end

    Guard ==>|"HTTP Loopback Only"| API
    Coord --> DB
    Discovery --> DB
    Coord --> Vault
    Exporter --> Reports
```

### 安全与数据治理机制

1. **零全局环境污染**：安装包内嵌独立 Electron 运行外壳与 Windows x64 Python 3.12 运行时，无需目标机器预装 Python 或 Node.js，启动与退出全程无黑框终端弹窗，退出后零孤儿进程残留。
2. **渲染进程零外联**：Electron 主进程通过 `webRequest.onBeforeRequest` 将前端渲染层网络访问严格锁定在本机 `127.0.0.1:<随机端口>`，前端不接触任何第三方 API Key。
3. **DPAPI 原生密钥加密**：所有 API Key 经 Windows 系统级 `CryptProtectData` 加密后存入 `%APPDATA%\AIPOCValidationDesktop\vault\credentials.vault.json`，并内置防误贴检测（禁止在公开品牌搜索框粘贴 `sk-` / `AIza` / `Bearer` 等密钥串）。
4. **卸载默认保留数据**：无论是通过一键卸载器还是 Windows「已安装的应用」卸载，仅清理 `%LOCALAPPDATA%\Programs\AI-POC-Desktop-App` 下的程序二进制文件与快捷方式，**默认 100% 保留 `%APPDATA%\AIPOCValidationDesktop` 下的 SQLite 实验库、报告与加密保险箱**。

---

## 源码目录结构说明

| 目录 / 文件 | 模块职责与说明 |
| :--- | :--- |
| `desktop/` | Windows 本地桌面容器工程：Electron 主进程安全隔离 (`electron/main.cjs`)、后端生命周期管理 (`backend-manager.cjs`)、专属产品图标 (`assets/icon.png`、`icon.ico`)、NSIS 安装脚本 (`build/installer.nsh`) 及桌面生命周期回归测试。 |
| `backend/` | FastAPI 本地后端与原赛制 API 服务：桌面端路由 (`desktop_routes.py`)、SQLite WAL 本地持久化与无损迁移 (`local_db.py`)、Windows DPAPI 密钥保险箱 (`key_vault.py`)、多厂商协议适配器 (`provider_adapters.py`)、公开来源识别 (`model_discovery.py`)、审计报告导出 (`report_exporter.py`) 及 Agent 收案模块 (`agent/`)。 |
| `frontend/` | React 18 + TypeScript + Vite 前端工程：包含 V2.0 本地桌面五步式实验工作台 (`src/pages/DesktopWorkbenchPage.tsx`) 及完整保留的原比赛前端控制台页面。 |
| `experiment/` | R6 独立评估与决策核心：Case Registry、实验流水线编排 (`pipeline.py`)、确定性契约评估器 (`evaluator.py`) 与多候选横向决策引擎 (`decision_engine.py`)。 |
| `contracts/` | 8 套平台无关冻结 JSON Schema（Task、候选配置、评估契约、执行结果、横向对比决策等）及 `CONTRACT_FREEZE.sha256`。 |
| `executor_gateway/` & `adapters/` | 原比赛架构中的执行网关、Tool Runtime 及腾讯元器响应映射适配器模板。 |
| `cloudfunction/` | 赛后 P2 CloudBase 只读云函数公开复现示例（使用明确标注 `SYNTHETIC_DEMO_DATA` 的合成数据，不含云端凭据）。 |
| `datasets/`、`demo_cases/`、`examples/` | 公开合成测试输入、脱敏演示数据包与离线 Sandbox 示例。 |
| `demo-site/` | 大赛静态演示主页与历史运行录屏素材。 |
| `tests/` & `tools/` | 公开安全回归测试套件、V2.0 隔离校验脚本 (`tests/check_v131.py`、`tests/test_v130_dynamic_ai_catalog.py`) 与契约字段审计工具。 |
| `docs/` | 测试边界 (`TESTING.md`)、环境变量 (`ENV.md`)、发布状态 (`PUBLICATION_READINESS.md`)、权利边界 (`RIGHTS_AND_LICENSING.md`)、第三方依赖许可证声明 (`THIRD_PARTY_NOTICES.md`) 及 V2.0 高清截图资源 (`assets/v2.0/`)。 |

---

## Windows 本地桌面版一键部署与卸载

### 方式一：直接下载正式发行包（推荐企业用户与评审专家使用）

1. 前往 [**GitHub Releases V2.0.0**](https://github.com/yjn66627/AI-HangZhou-POC-Validation-Agent/releases/tag/v2.0.0) 下载：
   - **`AI-POC-Desktop-App-2.0.0-Windows-x64-OneClick-ReleaseBundle.zip`**（含一键安装、一键卸载启动器与官方 Setup 载荷）
   - **`AI-POC-Desktop-App-2.0.0-Windows-x64-OneClick-ReleaseBundle.zip.sha256.txt`**（SHA256 校验文件）
2. **校验完整性**（PowerShell）：
   ```powershell
   Get-FileHash .\AI-POC-Desktop-App-2.0.0-Windows-x64-OneClick-ReleaseBundle.zip -Algorithm SHA256
   ```
3. **一键安装 / 覆盖升级**：
   - 将 ZIP 完整解压到本地任意文件夹，双击运行 **`一键安装.exe`**。
   - 程序无需管理员 UAC 提权，默认安装至 `%LOCALAPPDATA%\Programs\AI-POC-Desktop-App`，自动创建桌面与开始菜单快捷方式 **《AI POC验证与技术决策智能体》** 并启动工作台（若已安装旧版，将自动无损覆盖升级并保留全部历史数据库与密钥库）。
   - *提示：安装包未附加商业代码签名证书，若 Windows SmartScreen 弹出未知发布者提示，请点击「更多信息」→「仍要运行」。*
4. **一键卸载（默认保护用户数据）**：
   - 双击解压目录中的 **`一键卸载.exe`**（或通过 Windows「设置 → 应用 → 已安装的应用」卸载）。
   - 卸载器严格委托官方 `Uninstall.exe` 清理程序主体与快捷方式，默认完整保留 `%APPDATA%\AIPOCValidationDesktop` 中的实验记录、报告与加密保险箱。

详细图文操作流程请参阅 [**Windows 本地桌面版使用与回退说明 (`README_DESKTOP_APP.md`)**](README_DESKTOP_APP.md)。

---

### 方式二：开发者源码本地运行与回归测试

#### 1. Python 后端与公开回归测试（Python 3.11 / 3.12）

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 1) 桌面端核心能力回归（公开来源识别、离线缓存回退、DEMO/LIVE 双向 422 隔离、同品牌多版本对照、零付费外联）
.\.venv\Scripts\python.exe -X utf8 -B tests/check_v131.py
.\.venv\Scripts\python.exe -m pytest tests/test_v130_dynamic_ai_catalog.py -q

# 2) 原赛制公开安全回归测试（显式排除 22 项依赖未公开受限评测 registry 的历史测试）
.\.venv\Scripts\python.exe -m pytest tests -m "not requires_restricted_registry" -q
.\.venv\Scripts\python.exe -m pytest cloudfunction/tests -q
```

> **关于测试报告边界的诚实说明**：原赛制测试集中保留了 22 项标记为 `requires_restricted_registry` 的历史测试，因其依赖未公开随仓分发的受限评测标准答案库，未筛选全量运行 `pytest tests cloudfunction/tests -q` 时该 22 项预期失败。公开验证须区分公开测试集（`deselected`）与受限测试集，详见 [`docs/TESTING.md`](docs/TESTING.md)。

#### 2. 前端开发构建（Node.js 18+）

```powershell
npm.cmd ci --prefix frontend --ignore-scripts
npm.cmd run build --prefix frontend
```

#### 3. 独立启动本地 Web 工作台（开发调试模式）

```powershell
$env:API_KEY = 'local-dev-session-only'
$env:EXECUTOR_MODE = 'FIXTURE'
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --workers 1
```

浏览器访问 `http://127.0.0.1:8000/` 并输入上述本机 `API_KEY` 即可进入工作台。完整 Windows 安装包打包步骤见 [`BUILD_V200.md`](BUILD_V200.md)。

---

## 原参赛团队贡献说明与版本迭代记录

### 团队贡献说明（群贤智研同盟）

| 成员 | 角色定位 | 主要贡献范围 |
| :--- | :--- | :--- |
| **小杨** | Project Lead / Architecture & Desktop Integration | 项目负责人；后端核心链路、R6 评估决策集成、真实系统联调、演示主页及 Windows 本地桌面版（V1.0 → V2.0）全栈架构与打包工程。 |
| **小刘** | Frontend Development | 大赛版前端实验控制台开发、业务交互界面与可视化展示基础。 |
| **小林** | Product Materials / Documentation / Coordination | 产品选型方案材料、大赛文档体系撰写与项目统筹对接。 |

*注：本表用于如实记录参赛团队贡献来源，不替代 Git 历史提交记录，亦不构成版权转让或统一开源授权声明。*

### 版本迭代记录

| 版本号 | 阶段里程碑 | 核心演进内容 |
| :--- | :--- | :--- |
| **大赛提交版 & R6 基线** (`2026.09 - 2026.10`) | 赛事冻结与云函数复现 | 完成 Task/Schema 八套契约冻结、Evaluator & Decision Engine、团队前端实验控制台、Agent 收案接口及赛后 P2 CloudBase 合成复现示例（权威冻结提交 `b29844785e6b`）。 |
| **V1.0.0 - V1.2.1** (`2026.12`) | Windows 本地桌面化首版与升级保护 | 构建 Electron 安全隔离桌面外壳 + 内嵌 Python 3.12 + SQLite WAL 本地数据库 + Windows DPAPI 密钥保险箱；确立专属产品品牌 Logo、HTML/CSV 审计报告导出及 NSIS 卸载默认保留用户数据机制。 |
| **V1.3.0 - V1.3.1** (`2026.12`) | 多品牌模型目录、公开发现与一键部署基线 | 内置四大 AI 品牌多版本目录并无损兼容历史通义千问配置；新增 OpenRouter 公开规范实时识别与离线缓存回退、未知品牌全字段「待确认」防编造机制、DEMO/LIVE 双向 422 严格隔离，以及零黑框「一键安装 / 一键卸载」增强部署套件，完成 Windows 实机闭环验收。 |
| **V2.0 (`2.0.0`)** (`2026.12.14`) | **最终正式冻结发布版** | 以已完成 Windows 本机正式验收的 V1.3.1 为唯一功能基线统一升级为正式版 **V2.0 (`2.0.0`)**；完成原仓库私有归档保护、新版公开源码安全审计、2x 高清实机运行截图集与一键安装/卸载正式发行包构建发布。 |

---

## 公开范围、已知限制与权利边界

为确保技术诚信与工程可审计性，V2.0 正式冻结版如实披露以下已知边界与限制：

1. **真实商业模型 LIVE 付费评测边界**：V2.0 已完整实现多厂商 LIVE 协议适配、DPAPI 密钥加密存取、本机回环桩 12 次多模型模拟核验及连通性探测链路；但**受限于商业付费 API 成本与企业自有数据授权边界，发布工程未代替终端用户执行真实商业付费大模型的在线 LIVE 推理压测**。使用者在接入自有 API Key 与授权样本进行真实选型时，实际可用性与计费以各模型厂商实时接口及账单为准。
2. **公开来源自动识别范围**：按品牌名完整联网核实官方快速入门与公开模型列表的实时探测当前已接入 OpenRouter（及内置参考目录/本地缓存回退），未实现任意未知品牌名称的通用全网搜索引擎抓取；未知来源参数与单价均显式标注「待确认」，需由用户核对后手动确认。
3. **无任何私有凭据与本机数据随仓分发**：本公开仓库及 Release 发行包不包含任何真实 API Key、`.env` 私密环境文件、企业私有评测数据集、本机 SQLite 数据库或内部交接文档。
4. **授权与许可证边界（`PUBLIC_SHOWCASE_WITHOUT_GENERAL_LICENSE`）**：本项目以公开技术作品展示与成果验证方式提供，**维持原有公开展示授权边界，未授予 MIT、Apache-2.0 等覆盖全项目的统一通用开源许可证**。仓库内第三方依赖及内置运行时组件遵循其各自上游许可证条款，历史演示录屏保持原始权利状态。详见 [`docs/RIGHTS_AND_LICENSING.md`](docs/RIGHTS_AND_LICENSING.md)、[`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md) 与 [`demo-site/assets/ASSET_RIGHTS.md`](demo-site/assets/ASSET_RIGHTS.md)。
