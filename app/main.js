const { app, BrowserWindow, ipcMain, safeStorage } = require('electron');
const path = require('path');
const fs = require('fs');
const REPO = 'sertanejachic-dev/relatorios-sertanejachic';
const cfgFile = () => path.join(app.getPath('userData'), 'token.bin');

function getToken() {
  try { return safeStorage.decryptString(fs.readFileSync(cfgFile())); } catch { return ''; }
}
async function raw(p) {
  const url = 'https://raw.githubusercontent.com/' + REPO + '/main/' + p + '?t=' + Date.now();
  const base = { 'User-Agent': 'sertaneja-painel' };
  let r = await fetch(url, { headers: base, cache: 'no-store' });
  const t = getToken();
  if (!r.ok && t) r = await fetch(url, { headers: { ...base, Authorization: 'Bearer ' + t }, cache: 'no-store' }); // repositório privado
  if (!r.ok) throw new Error('GitHub ' + r.status + ' em ' + p);
  return JSON.parse(await r.text());
}
const arquivo = raw;
ipcMain.handle('token:set', (_e, t) => { fs.writeFileSync(cfgFile(), safeStorage.encryptString(t.trim())); return true; });
ipcMain.handle('token:has', () => !!getToken());
ipcMain.handle('dados', async () => {
  // sem a API do GitHub (que bloqueia após 60 consultas por hora): lê os últimos 30 dias direto pelos arquivos
  const dias = [];
  for (let i = 0; i < 30; i++) { const d = new Date(Date.now() - 3 * 3600e3 - i * 86400e3); dias.push(d.toISOString().slice(0, 10)); }
  const lidos = await Promise.all(dias.map(d => raw('relatorios/' + d + '.json').catch(() => null)));
  const relatorios = lidos.filter(Boolean).reverse();
  if (!relatorios.length) throw new Error('Nenhum relatório encontrado (GitHub fora do ar ou sem acesso)');
  const tentar = async p => { try { return await arquivo(p); } catch { return null; } };
  return {
    relatorios,
    vendas: await tentar('data/vendas.json'),
    audiencia: await tentar('data/audiencia.json'),
    cliques: await tentar('data/cliques.json'),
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
