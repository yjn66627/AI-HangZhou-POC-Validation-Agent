# V2.0 (2.0.0) Windows x64 构建与打包说明

## 1. 基线与版本冻结原则

V2.0（工程版本号 `2.0.0`）以已完成 Windows 本机正式验收的 **V1.3.1**（源码归档权威 SHA256：`c91ed80e4ed420d1aeee1fd4d851121fc63352cda37ce00c15d960d30ce1c3b9`，原一键增强发行包权威 SHA256：`79fd8dc3dcc879a485f57cd0e764b8fc7219ee5d105bc77f245c9d632ed6c7b6`）为唯一功能基线，仅同步正式版本号 `V2.0` / `2.0.0`、发行脚本配置、产品文档与版本标识，不改变任何业务逻辑与数据 Schema（SQLite WAL 仍兼容既有 `V1.0`–`V1.3.1` 本地数据无损升级）。

## 2. 构建流程

1. **前端生产构建**：
   ```powershell
   npm.cmd ci --prefix frontend --ignore-scripts
   npm.cmd run build --prefix frontend
   ```
2. **Windows 运行目录组装（`win-unpacked`）**：
   - 将 Electron 运行外壳与 `locales` 放入 `desktop/release/win-unpacked`，内嵌 Python 3.12 运行时放入 `resources/app/runtime`。
   - 顶层 `resources/app/package.json` 版本设为 `"2.0.0"`，入口指向 `desktop/electron/main.cjs`。
   - 将源码的 `backend`、`adapters`、`contracts`、`datasets`、`demo_cases`、`executor_gateway`、`experiment`、`desktop/electron`、`desktop/assets`、`frontend/dist` 及 `README_DESKTOP_APP.md` 按相对路径复制入 `resources/app`，剔除任何 `__pycache__`、本地数据库或用户目录。
3. **NSIS 官方安装器与一键启动器编译**：
   - 主安装器：`makensis.exe /V2 /NOCD /INPUTCHARSET UTF8 build/installer.nsh` -> 生成 `AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe`。
   - 一键部署启动器：编译 `oneclick_install.nsi`（严格校验 `payload\AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe`）与 `oneclick_uninstall.nsi`（严格委托官方 `Uninstall.exe /S` 默认保留 `%APPDATA%\AIPOCValidationDesktop` 用户数据），与 `使用与一键部署说明.txt`、`SHA256SUMS.txt` 共同封装为 `AI-POC-Desktop-App-2.0.0-Windows-x64-OneClick-ReleaseBundle.zip`。

## 3. 隔离回归验证

- 使用内嵌 Python 执行 `python.exe -X utf8 -B tests/check_v131.py` 验证公开目录发现（OpenRouter 实时探测与离线缓存回退）、未知品牌待确认保护、DEMO / LIVE 模式双向隔离及零外部付费模型调用。
- 执行 `node --test desktop/tests/desktop-lifecycle.test.mjs` 验证随机回环端口、HttpOnly 会话鉴权、`version == "2.0.0"`、SQLite 冷重启恢复与零孤儿进程。
