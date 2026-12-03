const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('api', {
  dados: () => ipcRenderer.invoke('dados'),
  setToken: t => ipcRenderer.invoke('token:set', t),
  hasToken: () => ipcRenderer.invoke('token:has')
});
