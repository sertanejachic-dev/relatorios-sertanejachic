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
// imagem do relatório executivo (a mesma do Telegram), no branch "imagens"; vira data: URL por causa da CSP da janela
async function imagemExecutivo() {
  const url = 'https://raw.githubusercontent.com/' + REPO + '/imagens/executivo.png?t=' + Date.now();
  const base = { 'User-Agent': 'sertaneja-painel' };
  let r = await fetch(url, { headers: base, cache: 'no-store' });
  const t = getToken();
  if (!r.ok && t) r = await fetch(url, { headers: { ...base, Authorization: 'Bearer ' + t }, cache: 'no-store' });
  if (!r.ok) return null;
  return 'data:image/png;base64,' + Buffer.from(await r.arrayBuffer()).toString('base64');
}
ipcMain.handle('token:set', (_e, t) => { fs.writeFileSync(cfgFile(), safeStorage.encryptString(t.trim())); return true; });
const hojeStr = () => new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
const API = 'https://api.github.com/repos/' + REPO;
const cab = t => ({ Authorization: 'Bearer ' + t, Accept: 'application/vnd.github+json', 'User-Agent': 'sertaneja-painel' });
// Botão Atualizar: quem aciona o GitHub é o Worker do Cloudflare (ele guarda o token); o app não precisa de token.
const WORKER = 'https://sertaneja-tiktok.sertanejachic.workers.dev/atualizar';
async function viaToken() {
  const t = getToken(); if (!t) return null;
  const desde = Date.now();
  const r = await fetch(API + '/actions/workflows/atualizar.yml/dispatches', { method: 'POST',
    headers: { ...cab(t), 'Content-Type': 'application/json' }, body: JSON.stringify({ ref: 'main' }) });
  return r.status === 204 ? { ok: true, desde, via: 'token' } : null;
}
ipcMain.handle('disparar', async () => {
  let motivo = 'worker';
  try {
    const r = await fetch(WORKER, { method: 'POST', headers: { 'User-Agent': 'sertaneja-painel' } });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.ok) return { ok: true, desde: j.desde, via: 'worker' };
    motivo = j.motivo || 'worker-' + r.status;
  } catch (e) { motivo = 'sem-internet'; }
  try { const t = await viaToken(); if (t) return t; } catch {}
  return { ok: false, motivo };
});
ipcMain.handle('status', async (_e, desde, via) => {
  try {
    if (via === 'token') {
      const t = getToken();
      const r = await fetch(API + '/actions/workflows/atualizar.yml/runs?event=workflow_dispatch&per_page=5', { headers: cab(t), cache: 'no-store' });
      if (!r.ok) return { estado: 'erro', motivo: 'http-' + r.status };
      const run = ((await r.json()).workflow_runs || []).find(x => Date.parse(x.created_at) >= desde - 20000);
      if (!run) return { estado: 'aguardando' };
      return run.status === 'completed' ? { estado: 'concluido', ok: run.conclusion === 'success', conclusao: run.conclusion } : { estado: 'andando' };
    }
    const r = await fetch(WORKER + '?desde=' + desde, { headers: { 'User-Agent': 'sertaneja-painel' } });
    if (!r.ok) return { estado: 'erro', motivo: 'worker-' + r.status };
    return await r.json();
  } catch (e) { return { estado: 'erro', motivo: 'sem-internet' }; }
});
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
    executivo: await tentar('data/executivo.json'),
    executivoImg: await imagemExecutivo().catch(() => null),
    videosHist: await tentar('data/videos_hist.json'),
    facebook: await tentar('data/facebook.json'),
    vendas: await tentar('data/vendas.json'),
    audiencia: await tentar('data/audiencia.json'),
    cliques: await tentar('data/cliques.json'),
    ctr: await tentar('data/ctr.json'),
    abandono: await tentar('data/abandono.json'),
    aoVivo: await tentar('data/ao_vivo.json'),
    atualizadoEm: ((await tentar('data/atualizado.json')) || {}).gerado_em,
    threads: await tentar('data/threads.json'),
    thAgenda: await tentar('data/threads_agenda.json'),
    thPostados: await tentar('data/threads_postados.json'),
    agendaVideos: await tentar('data/agenda_videos.json'),
    respondidos: ((await tentar('data/tiktok_respondidos.json')) || []).map(x => ({ ...x, rede: 'TikTok' }))
      .concat(((await tentar('data/instagram_respondidos.json')) || []).map(x => ({ ...x, rede: 'Instagram' })))
      .concat(((await tentar('data/youtube_respondidos.json')) || []).map(x => ({ ...x, rede: 'YouTube' })))
      .concat(((await tentar('data/threads_respondidos.json')) || []).map(x => ({ ...x, rede: 'Threads' }))),
    vistos: ((await tentar('data/tiktok_comentarios_vistos.json')) || [])
      .concat((await tentar('data/instagram_comentarios_vistos.json')) || [])
      .concat((await tentar('data/youtube_comentarios_vistos.json')) || [])
      .concat((await tentar('data/threads_comentarios_vistos.json')) || []),
    atualizado: new Date().toISOString()
  };
});
app.whenReady().then(() => {
  const w = new BrowserWindow({ width: 1280, height: 860, title: 'Sertaneja Chic Painel', icon: path.join(__dirname, 'src', 'icon.png'), autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false } });
  w.setMenuBarVisibility(false);
  w.loadFile(path.join(__dirname, 'src', 'index.html'));
});
app.on('window-all-closed', () => app.quit());
