const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('api', {
  dados: () => ipcRenderer.invoke('dados'),
  setToken: t => ipcRenderer.invoke('token:set', t),
  disparar: () => ipcRenderer.invoke('disparar'),
  geradoEm: () => ipcRenderer.invoke('geradoEm'),
  hasToken: () => ipcRenderer.invoke('token:has')
});
