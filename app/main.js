const { app, BrowserWindow, ipcMain, safeStorage } = require('electron');
const path = require('path');
const fs = require('fs');
const REPO = 'sertanejachic-dev/relatorios-sertanejachic';
const cfgFile = () => path.join(app.getPath('userData'), 'token.bin');

function getToken() {
  try { return safeStorage.decryptString(fs.readFileSync(cfgFile())); } catch { return ''; }
}
async function gh(p) {
  const t = getToken();
  const h = { Accept: 'application/vnd.github+json', 'User-Agent': 'sertaneja-painel' };
  if (t) h.Authorization = 'Bearer ' + t;
  const r = await fetch('https://api.github.com/repos/' + REPO + p, { headers: h });
  if (!r.ok) throw new Error('GitHub ' + r.status);
  return r.json();
}
async function arquivo(p) {
  const j = await gh('/contents/' + p);
  return JSON.parse(Buffer.from(j.content, 'base64').toString('utf8'));
}
ipcMain.handle('token:set', (_e, t) => { fs.writeFileSync(cfgFile(), safeStorage.encryptString(t.trim())); return true; });
ipcMain.handle('token:has', () => !!getToken());
ipcMain.handle('dados', async () => {
  const lista = await gh('/contents/relatorios');
  const nomes = lista.map(x => x.name).filter(n => n.endsWith('.json')).sort().slice(-30);
  const relatorios = [];
  for (const n of nomes) relatorios.push(await arquivo('relatorios/' + n));
  const tentar = async p => { try { return await arquivo(p); } catch { return null; } };
  return {
    relatorios,
    vendas: await tentar('data/vendas.json'),
    audiencia: await tentar('data/audiencia.json'),
    respondidos: ((await tentar('data/tiktok_respondidos.json')) || []).map(x => ({ ...x, rede: 'TikTok' }))
      .concat(((await tentar('data/instagram_respondidos.json')) || []).map(x => ({ ...x, rede: 'Instagram' })))
      .concat(((await tentar('data/youtube_respondidos.json')) || []).map(x => ({ ...x, rede: 'YouTube' }))),
    vistos: ((await tentar('data/tiktok_comentarios_vistos.json')) || [])
      .concat((await tentar('data/instagram_comentarios_vistos.json')) || [])
      .concat((await tentar('data/youtube_comentarios_vistos.json')) || []),
    atualizado: new Date().toISOString()
  };
});
app.whenReady().then(() => {
  const w = new BrowserWindow({ width: 1280, height: 860, title: 'Sertaneja Chic Painel',
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false } });
  w.setMenuBarVisibility(false);
  w.loadFile(path.join(__dirname, 'src', 'index.html'));
});
app.on('window-all-closed', () => app.quit());
