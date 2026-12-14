'use strict';

const electron = require('electron');
if (!electron || !electron.app) {
  throw new Error('ELECTRON_MAIN_RUNTIME_REQUIRED');
}

const fs = require('node:fs');
const path = require('node:path');
const { startLocalBackend } = require('./backend-manager.cjs');

const { app, BrowserWindow, Menu, dialog, ipcMain, session, shell } = electron;

// Quit immediately on legacy Squirrel hooks if ever invoked
if (process.platform === 'win32' && process.argv.some((arg) => arg.startsWith('--squirrel-'))) {
  app.quit();
  process.exit(0);
}

// Store all SQLite DBs, encrypted key vault, logs, and reports outside installation directory
const userDataProfile = app.commandLine.hasSwitch('isolated-qa')
  ? path.join(app.getPath('temp'), 'AIPOC-QA-200-test')
  : path.join(app.getPath('appData'), 'AIPOCValidationDesktop');
fs.mkdirSync(userDataProfile, { recursive: true });
app.setPath('userData', userDataProfile);

if (process.platform === 'win32') {
  app.setAppUserModelId('com.yjn.aipocvalidation.desktop');
}

let backendHandle = null;
let mainWindow = null;
let quitting = false;

function isInsideUserData(candidatePath) {
  if (!candidatePath) return false;
  const base = path.resolve(userDataProfile);
  const resolved = path.resolve(candidatePath);
  return resolved === base || resolved.startsWith(base + path.sep);
}

function buildHardenedWebPreferences(partition) {
  return {
    preload: path.resolve(__dirname, 'preload.cjs'),
    partition,
    nodeIntegration: false,
    contextIsolation: true,
    sandbox: true,
    webSecurity: true,
    webviewTag: false,
    allowRunningInsecureContent: false,
    spellcheck: false,
  };
}

async function shutdownCleanly() {
  if (quitting) return;
  quitting = true;
  if (backendHandle) {
    const handle = backendHandle;
    backendHandle = null;
    await handle.stop();
  }
}

async function createWorkbenchWindow() {
  backendHandle = await startLocalBackend({ userDataDir: userDataProfile });
  const { origin, sessionToken } = backendHandle;

  const partition = 'poc-desktop-isolated';
  const localSession = session.fromPartition(partition);

  // Deny arbitrary media/geolocation/notifications permissions in renderer
  localSession.setPermissionRequestHandler((_wc, _permission, callback) => callback(false));

  // Lock renderer network access strictly to local 127.0.0.1 backend; all LLM calls happen in Python backend
  localSession.webRequest.onBeforeRequest((details, callback) => {
    const url = details.url || '';
    const allowed =
      url.startsWith(origin + '/') ||
      url === origin ||
      url.startsWith('blob:' + origin + '/') ||
      url.startsWith('devtools://');
    callback({ cancel: !allowed });
  });

  // Inject per-launch random session token as HttpOnly + SameSite=Strict cookie
  await localSession.cookies.set({
    url: origin,
    name: 'poc_desktop_session',
    value: sessionToken,
    path: '/',
    httpOnly: true,
    sameSite: 'strict',
  });

  const iconPath = path.resolve(__dirname, '../assets/icon.ico');
  mainWindow = new BrowserWindow({
    title: 'AI POC验证与技术决策智能体 · V2.0',
    width: 1440,
    height: 900,
    minWidth: 1080,
    minHeight: 700,
    show: false,
    backgroundColor: '#081225',
    icon: fs.existsSync(iconPath) ? iconPath : undefined,
    webPreferences: buildHardenedWebPreferences(partition),
  });

  const isLocalOrigin = (targetUrl) => {
    try {
      return new URL(targetUrl).origin === origin;
    } catch {
      return false;
    }
  };

  mainWindow.webContents.on('will-navigate', (event, targetUrl) => {
    if (!isLocalOrigin(targetUrl)) {
      event.preventDefault();
    }
  });
  mainWindow.webContents.on('will-redirect', (event, targetUrl) => {
    if (!isLocalOrigin(targetUrl)) {
      event.preventDefault();
    }
  });

  // Allow opening local HTML audit reports in a hardened preview window; deny external URLs
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (isLocalOrigin(url)) {
      return {
        action: 'allow',
        overrideBrowserWindowOptions: {
          title: 'AI POC 可追溯实验审计报告预览',
          width: 1200,
          height: 840,
          autoHideMenuBar: true,
          icon: fs.existsSync(iconPath) ? iconPath : undefined,
          webPreferences: buildHardenedWebPreferences(partition),
        },
      };
    }
    return { action: 'deny' };
  });

  const menu = Menu.buildFromTemplate([
    {
      label: '工作台',
      submenu: [
        {
          label: '返回本地 POC 实验主工作台',
          click: () => {
            if (mainWindow && !mainWindow.isDestroyed()) {
              void mainWindow.loadURL(`${origin}/`);
            }
          },
        },
        {
          label: '打开本地数据与导出报告目录',
          click: () => {
            void shell.openPath(userDataProfile);
          },
        },
        { type: 'separator' },
        {
          label: '重新载入界面',
          accelerator: 'CmdOrCtrl+R',
          click: () => mainWindow?.reload(),
        },
        { type: 'separator' },
        { label: '退出应用', role: 'quit' },
      ],
    },
    {
      label: '帮助与合规声明',
      submenu: [
        {
          label: '数据存储、密钥隔离与团队贡献说明',
          click: () => {
            if (!mainWindow || mainWindow.isDestroyed()) return;
            void dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: 'AI POC验证与技术决策智能体 V2.0 (2.0.0)',
              message: '本地数据边界与项目来源说明',
              detail:
                `1. 主体来源：《AI杭州·超级智能体赛》参赛作品《AI POC验证与技术决策智能体》（权威 R6 基底 b29844785e6b）。\n` +
                `2. 原团队贡献：小杨（项目负责人/后端核心链路与桌面端全栈集成）、小刘（原比赛前端开发）、小林（产品材料与对接）。\n` +
                `3. 本地数据目录：${userDataProfile}（常规卸载默认保留用户项目、SQLite 数据库与报告）。\n` +
                `4. 安全边界：本地后端仅监听 127.0.0.1 随机回环端口；第三方 API Key 由 Windows DPAPI 加密保存在本机保险箱，不写入前端构建或报告。`,
            });
          },
        },
      ],
    },
  ]);
  Menu.setApplicationMenu(menu);

  let shown = false;
  const showOnce = () => {
    if (!shown && mainWindow && !mainWindow.isDestroyed()) {
      shown = true;
      mainWindow.show();
    }
  };
  mainWindow.once('ready-to-show', showOnce);
  mainWindow.webContents.once('did-finish-load', showOnce);

  await mainWindow.loadURL(`${origin}/`);

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

ipcMain.handle('poc-open-user-data-path', async (_event, targetPath) => {
  if (!isInsideUserData(targetPath) || !fs.existsSync(targetPath)) {
    return { ok: false, error: 'PATH_OUTSIDE_USER_DATA_OR_MISSING' };
  }
  const errMsg = await shell.openPath(path.resolve(targetPath));
  return errMsg ? { ok: false, error: errMsg } : { ok: true };
});

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(async () => {
    try {
      await createWorkbenchWindow();
    } catch (err) {
      dialog.showErrorBox(
        'AI POC 本地服务启动失败',
        `内置 FastAPI 后端未能正常就绪：${err && err.message ? err.message : String(err)}\n请查看日志目录：${path.join(userDataProfile, 'logs')}`
      );
      await shutdownCleanly();
      app.quit();
    }
  });

  app.on('before-quit', (event) => {
    if (!quitting && backendHandle) {
      event.preventDefault();
      shutdownCleanly().finally(() => app.quit());
    }
  });

  app.on('window-all-closed', () => {
    shutdownCleanly().finally(() => app.quit());
  });
}
