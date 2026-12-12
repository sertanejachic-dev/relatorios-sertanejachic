const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('api', {
  dados: () => ipcRenderer.invoke('dados'),
  setToken: t => ipcRenderer.invoke('token:set', t),
  disparar: () => ipcRenderer.invoke('disparar'),
  statusRun: (d, via) => ipcRenderer.invoke('status', d, via),
  hasToken: () => ipcRenderer.invoke('token:has')
});
