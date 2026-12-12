const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('api', {
  dados: () => ipcRenderer.invoke('dados'),
  setToken: t => ipcRenderer.invoke('token:set', t),
  disparar: () => ipcRenderer.invoke('disparar'),
  statusRun: d => ipcRenderer.invoke('status', d),
  hasToken: () => ipcRenderer.invoke('token:has'),
  abrir: u => ipcRenderer.invoke('abrir', u)
});
