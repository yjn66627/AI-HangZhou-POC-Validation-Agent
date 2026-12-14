'use strict';

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld(
  'POCDesktopBridge',
  Object.freeze({
    openPath: (targetPath) => ipcRenderer.invoke('poc-open-user-data-path', String(targetPath || '')),
    getAppVersion: () => '2.0.0',
  })
);
