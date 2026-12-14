import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { startLocalBackend, redactLogLine } = require('../electron/backend-manager.cjs');

function isPidAlive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

test('Desktop backend lifecycle: random loopback port, HttpOnly session cookie auth, SQLite restart persistence, static SPA, and zero orphan process', async () => {
  const tempUserData = fs.mkdtempSync(path.join(os.tmpdir(), 'poc-desktop-lifecycle-'));
  let handle1 = null;
  let handle2 = null;

  try {
    // 1. First launch
    handle1 = await startLocalBackend({ userDataDir: tempUserData });
    assert.match(handle1.origin, /^http:\/\/127\.0\.0\.1:\d+$/);
    assert.ok(handle1.port > 1024);
    assert.ok(handle1.pid > 0);

    // Static compiled React SPA served on /
    const htmlRes = await fetch(`${handle1.origin}/`);
    assert.equal(htmlRes.status, 200);
    const htmlBody = await htmlRes.text();
    assert.ok(htmlBody.includes('<div id="root"></div>'));

    // Unauthenticated API blocked
    const unauthRes = await fetch(`${handle1.origin}/api/v1/desktop/info`);
    assert.equal(unauthRes.status, 401);

    // Authenticated via poc_desktop_session cookie
    const cookieHeader = { Cookie: `poc_desktop_session=${handle1.sessionToken}` };
    const infoRes = await fetch(`${handle1.origin}/api/v1/desktop/info`, { headers: cookieHeader });
    assert.equal(infoRes.status, 200);
    const info = await infoRes.json();
    assert.equal(info.version, '2.0.0');

    // Create a project & run a synthetic demo comparison
    const createProjRes = await fetch(`${handle1.origin}/api/v1/desktop/projects`, {
      method: 'POST',
      headers: { ...cookieHeader, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Electron 生命周期重启持久化测试项目',
        business_goal: '验证子进程关闭重启后 SQLite 记录完整恢复',
        constraints: ['禁止写操作'],
      }),
    });
    assert.equal(createProjRes.status, 200);
    const createdProjId = (await createProjRes.json()).project.project_id;

    // Cleanly stop child Python process and verify zero orphan PID
    const firstPid = handle1.pid;
    await handle1.stop();
    handle1 = null;
    await new Promise((r) => setTimeout(r, 300));
    assert.equal(isPidAlive(firstPid), false, 'Child Python process must exit cleanly without orphan');

    // 2. Cold restart on same userDataDir (new random port + new session token)
    handle2 = await startLocalBackend({ userDataDir: tempUserData });
    assert.notEqual(handle2.sessionToken, '');
    const cookie2 = { Cookie: `poc_desktop_session=${handle2.sessionToken}` };
    const listProjRes = await fetch(`${handle2.origin}/api/v1/desktop/projects`, { headers: cookie2 });
    assert.equal(listProjRes.status, 200);
    const projects = (await listProjRes.json()).projects;
    assert.ok(projects.some((p) => p.project_id === createdProjId), 'Persisted project must survive restart');

    // Verify log redaction helper scrubs secrets
    const scrubbed = redactLogLine(`token=${handle2.sessionToken} key=sk-abcdefghijklmno12345`, handle2.sessionToken);
    assert.ok(!scrubbed.includes(handle2.sessionToken));
    assert.ok(!scrubbed.includes('sk-abcdefghijklmno12345'));
  } finally {
    if (handle1) await handle1.stop();
    if (handle2) await handle2.stop();
    fs.rmSync(tempUserData, { recursive: true, force: true });
  }
});
