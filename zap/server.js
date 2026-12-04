// Zap Chic: automação de WhatsApp (NÃO OFICIAL, usa o protocolo do WhatsApp Web via Baileys).
// Primeira função: postar no Status. Use de preferência num número reserva: o WhatsApp pode banir números que automatizam.
import makeWASocket, { useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } from '@whiskeysockets/baileys';
import express from 'express';
import pino from 'pino';
import QRCode from 'qrcode';
import fs from 'fs';
import path from 'path';

const DATA = process.env.DATA_DIR || './data';
const KEY = process.env.PANEL_KEY || '';           // senha do painel (obrigatória)
const MAX_STATUS_DIA = Number(process.env.MAX_STATUS_DIA || 5); // limite diário de segurança
const AGENDA_URL = process.env.AGENDA_URL || '';    // opcional: JSON com posts agendados
fs.mkdirSync(DATA, { recursive: true });
if (!KEY) { console.error('Defina PANEL_KEY (senha do painel).'); process.exit(1); }

const log = pino({ level: 'warn' });
const arq = n => path.join(DATA, n);
const ler = (n, v) => { try { return JSON.parse(fs.readFileSync(arq(n), 'utf8')); } catch { return v; } };
const gravar = (n, v) => fs.writeFileSync(arq(n), JSON.stringify(v, null, 1));

let sock = null, qr = '', estado = 'desconectado';
const contatos = new Set(ler('contatos.json', []));   // quem pode ver o Status
const salvarContatos = () => gravar('contatos.json', [...contatos]);
const dorme = ms => new Promise(r => setTimeout(r, ms));
const humano = () => dorme(2000 + Math.random() * 4000);

async function conectar() {
  const { state, saveCreds } = await useMultiFileAuthState(arq('auth'));
  const { version } = await fetchLatestBaileysVersion();
  sock = makeWASocket({ version, auth: state, logger: log, printQRInTerminal: false, markOnlineOnConnect: false, syncFullHistory: false });
  sock.ev.on('creds.update', saveCreds);
  const add = l => { for (const c of l || []) if (c.id && c.id.endsWith('@s.whatsapp.net')) contatos.add(c.id); salvarContatos(); };
  sock.ev.on('contacts.upsert', add);
  sock.ev.on('contacts.update', add);
  sock.ev.on('messaging-history.set', ({ contacts }) => add(contacts));
  sock.ev.on('connection.update', async ({ connection, lastDisconnect, qr: q }) => {
    if (q) { qr = await QRCode.toDataURL(q); estado = 'aguardando leitura do QR'; }
    if (connection === 'open') { qr = ''; estado = 'conectado'; console.log('WhatsApp conectado'); }
    if (connection === 'close') {
      estado = 'desconectado';
      const code = lastDisconnect?.error?.output?.statusCode;
      if (code === DisconnectReason.loggedOut) { console.log('Sessão encerrada no celular. Apague a pasta auth e leia o QR de novo.'); fs.rmSync(arq('auth'), { recursive: true, force: true }); }
      setTimeout(conectar, 5000);
    }
  });
}

// ---- Status ----
function contaHoje() { const h = ler('status_log.json', []); const d = new Date().toISOString().slice(0, 10); return h.filter(x => x.em.startsWith(d)).length; }
async function postarStatus({ tipo = 'texto', url, texto = '', legenda = '' }) {
  if (estado !== 'conectado') throw new Error('WhatsApp não está conectado');
  if (contaHoje() >= MAX_STATUS_DIA) throw new Error(`Limite de ${MAX_STATUS_DIA} Status por dia atingido (proteção do número)`);
  const lista = [...contatos];
  if (!lista.length) throw new Error('Ainda não há contatos sincronizados. Aguarde alguns minutos após conectar.');
  let msg;
  if (tipo === 'video') msg = { video: { url }, caption: legenda };
  else if (tipo === 'imagem') msg = { image: { url }, caption: legenda };
  else msg = { text: texto, backgroundColor: '#E5127D', font: 1 };
  await humano();
  await sock.sendMessage('status@broadcast', msg, { statusJidList: lista });
  const h = ler('status_log.json', []); h.push({ em: new Date().toISOString(), tipo, url: url || null, legenda: legenda || texto }); gravar('status_log.json', h.slice(-200));
  return { ok: true, contatos: lista.length };
}

// ---- Agenda opcional (arquivo JSON público: [{id, quando:"2026-12-05T17:00:00-03:00", tipo, url, legenda|texto}]) ----
async function rodarAgenda() {
  if (!AGENDA_URL || estado !== 'conectado') return;
  try {
    const r = await fetch(AGENDA_URL + '?t=' + Date.now()); if (!r.ok) return;
    const itens = await r.json(); const feitos = new Set(ler('agenda_feitos.json', []));
    for (const it of itens) {
      if (feitos.has(it.id) || new Date(it.quando) > new Date()) continue;
      try { await postarStatus(it); feitos.add(it.id); gravar('agenda_feitos.json', [...feitos]); } catch (e) { console.log('Agenda:', e.message); break; }
    }
  } catch (e) { console.log('Agenda falhou:', e.message); }
}
setInterval(rodarAgenda, 5 * 60 * 1000);

// ---- Painel web ----
const app = express(); app.use(express.json());
const auth = (req, res, next) => (req.query.k === KEY || req.headers['x-key'] === KEY) ? next() : res.status(401).send('Acesso negado');
app.get('/', auth, (req, res) => res.send(`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Zap Chic</title>
<body style="font:16px system-ui;max-width:560px;margin:20px auto;padding:0 14px"><h2>Zap Chic</h2><p>Estado: <b>${estado}</b> · contatos: ${contatos.size} · Status hoje: ${contaHoje()}/${MAX_STATUS_DIA}</p>
${qr ? `<p>No WhatsApp do celular: Aparelhos conectados, Conectar aparelho, e leia:</p><img src="${qr}" width=280>` : ''}
<h3>Postar no Status</h3><form id=f><select name=tipo><option value=texto>Texto</option><option value=imagem>Imagem (link)</option><option value=video>Vídeo (link)</option></select><br><br>
<input name=url placeholder="Link público do vídeo ou imagem" style="width:100%"><br><br><textarea name=texto placeholder="Texto ou legenda" rows=3 style="width:100%"></textarea><br><br><button>Postar agora</button></form><pre id=r></pre>
<script>f.onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(f));d.legenda=d.texto;r.textContent='Enviando...';const x=await fetch('/status?k=${KEY}',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(d)});r.textContent=await x.text()}</script>
<script>setTimeout(()=>location.reload(),${qr ? 20000 : 60000})</script></body>`));
app.post('/status', auth, async (req, res) => { try { res.json(await postarStatus(req.body)); } catch (e) { res.status(400).send(e.message); } });
app.get('/saude', (req, res) => res.send(estado));
app.listen(process.env.PORT || 3000, () => console.log('Painel no ar'));
conectar();
