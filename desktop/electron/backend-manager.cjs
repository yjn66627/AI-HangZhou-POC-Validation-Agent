'use strict';

const { spawn, execFileSync } = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const net = require('node:net');
const path = require('node:path');

function allocateLoopbackPort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const addr = srv.address();
      if (!addr || typeof addr === 'string') {
        srv.close(() => reject(new Error('LOOPBACK_PORT_ALLOCATION_FAILED')));
        return;
      }
      const port = addr.port;
      srv.close((err) => (err ? reject(err) : resolve(port)));
    });
  });
}

function resolveAppPayloadRoot() {
  // Packaged layout: <installDir>/resources/app/desktop/electron/backend-manager.cjs
  // Dev layout:      <repoRoot>/desktop/electron/backend-manager.cjs
  const desktopDir = path.resolve(__dirname, '..');
  const candidateRoot = path.resolve(desktopDir, '..');
  if (fs.existsSync(path.join(candidateRoot, 'backend', 'app.py'))) {
    return candidateRoot;
  }
  if (process.resourcesPath && fs.existsSync(path.join(process.resourcesPath, 'app-payload', 'backend', 'app.py'))) {
    return path.join(process.resourcesPath, 'app-payload');
  }
  throw new Error(`BACKEND_PAYLOAD_NOT_FOUND_FROM_${__dirname}`);
}

function resolvePythonExecutable(payloadRoot) {
  if (process.env.POC_PYTHON_EXE && fs.existsSync(process.env.POC_PYTHON_EXE)) {
    return process.env.POC_PYTHON_EXE;
  }
  const candidates = [
    path.join(payloadRoot, 'runtime', 'python-win64', 'python.exe'),
    process.resourcesPath ? path.join(process.resourcesPath, 'python-win64', 'python.exe') : '',
    path.join(payloadRoot, '.venv', 'Scripts', 'python.exe'),
    path.join(payloadRoot, '.venv', 'bin', 'python'),
  ].filter(Boolean);

  for (const exe of candidates) {
    if (fs.existsSync(exe)) {
      return exe;
    }
  }
  return process.platform === 'win32' ? 'python.exe' : 'python3';
}

function redactLogLine(line, sessionToken) {
  let out = String(line || '');
  if (sessionToken && out.includes(sessionToken)) {
    out = out.split(sessionToken).join('[REDACTED_SESSION_TOKEN]');
  }
  out = out.replace(/\bsk-[A-Za-z0-9_-]{10,}\b/g, 'sk-[REDACTED]');
  out = out.replace(/\bAIza[0-9A-Za-z_-]{20,}\b/g, 'AIza[REDACTED]');
  return out;
}

function waitForHealth(origin, timeoutMs, getExitReason) {
  const deadline = Date.now() + timeoutMs;
  return new Promise((resolve, reject) => {
    const attempt = () => {
      const exitReason = getExitReason();
      if (exitReason) {
        reject(new Error(`BACKEND_EXITED_EARLY: ${exitReason}`));
        return;
      }
      if (Date.now() > deadline) {
        reject(new Error('BACKEND_HEALTH_TIMEOUT'));
        return;
      }
      const req = http.get(`${origin}/backend-health`, { timeout: 1500 }, (res) => {
        res.resume();
        if (res.statusCode === 200) {
          resolve();
        } else {
          setTimeout(attempt, 250);
        }
      });
      req.on('error', () => setTimeout(attempt, 250));
      req.on('timeout', () => {
        req.destroy();
        setTimeout(attempt, 250);
      });
    };
    attempt();
  });
}

async function startLocalBackend({ userDataDir }) {
  const payloadRoot = resolveAppPayloadRoot();
  const pythonExe = resolvePythonExecutable(payloadRoot);
  const frontendDist = path.join(payloadRoot, 'frontend', 'dist');
  const port = await allocateLoopbackPort();
  const sessionToken = crypto.randomBytes(32).toString('base64url');
  const origin = `http://127.0.0.1:${port}`;

  const logsDir = path.join(userDataDir, 'logs');
  fs.mkdirSync(logsDir, { recursive: true });
  const logFile = path.join(logsDir, 'desktop-backend.log');
  const logStream = fs.createWriteStream(logFile, { flags: 'a', encoding: 'utf8' });

  const childEnv = {
    ...process.env,
    API_KEY: sessionToken,
    POC_APP_DATA_DIR: userDataDir,
    POC_FRONTEND_DIST: frontendDist,
    POC_DESKTOP_PERSIST_LEGACY: '1',
    PYTHONPATH: payloadRoot,
    PYTHONUTF8: '1',
    PYTHONIOENCODING: 'utf-8',
    PYTHONDONTWRITEBYTECODE: '1',
    NO_PROXY: '127.0.0.1,localhost',
  };

  const args = [
    '-m',
    'uvicorn',
    'backend.app:app',
    '--host',
    '127.0.0.1',
    '--port',
    String(port),
    '--workers',
    '1',
    '--no-access-log',
  ];

  const child = spawn(pythonExe, args, {
    cwd: payloadRoot,
    env: childEnv,
    windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  let exitedReason = null;
  let stopping = false;

  const writeSanitized = (chunk) => {
    try {
      logStream.write(redactLogLine(chunk.toString('utf8'), sessionToken));
    } catch {
      // ignore log write failure
    }
  };

  child.stdout?.on('data', writeSanitized);
  child.stderr?.on('data', writeSanitized);
  child.on('error', (err) => {
    exitedReason = err.message || String(err);
  });
  child.on('exit', (code, signal) => {
    exitedReason = `code=${code}, signal=${signal}`;
  });

  const stop = async () => {
    if (stopping) return;
    stopping = true;
    if (child.exitCode === null && !child.killed) {
      try {
        child.kill('SIGTERM');
      } catch {
        // ignore
      }
      await new Promise((resolve) => {
        const timer = setTimeout(() => {
          if (child.exitCode === null && process.platform === 'win32' && child.pid) {
            try {
              execFileSync('taskkill.exe', ['/PID', String(child.pid), '/T', '/F'], {
                windowsHide: true,
                stdio: 'ignore',
              });
            } catch {
              // ignore if already exited
            }
          } else if (child.exitCode === null) {
            try {
              child.kill('SIGKILL');
            } catch {
              // ignore
            }
          }
          resolve();
        }, 1500);
        child.once('exit', () => {
          clearTimeout(timer);
          resolve();
        });
      });
    }
    try {
      logStream.end();
    } catch {
      // ignore
    }
  };

  try {
    await waitForHealth(origin, 25000, () => exitedReason);
  } catch (err) {
    await stop();
    throw err;
  }

  return {
    origin,
    port,
    sessionToken,
    pythonExe,
    payloadRoot,
    pid: child.pid,
    stop,
  };
}

module.exports = {
  allocateLoopbackPort,
  redactLogLine,
  resolveAppPayloadRoot,
  resolvePythonExecutable,
  startLocalBackend,
};
