// Sertaneja Chic - coletor de vendas do TikTok Shop (Affiliate Creator API)
// Cloudflare Worker. Segredos (Settings > Variables and secrets): APP_KEY, APP_SECRET, SYNC_KEY
// Cofre KV (binding): TOKENS
// Rotas: /auth?k=SYNC_KEY  /callback  /status  /vendas?dias=30  /atualizar (botão Atualizar dos apps)
//        /p/<produto>/<rede> (link por produto; rede fba/iga = anúncio pago, fora do relatório)  /produtos (só o GitHub privado)
// Nunca registra tokens, chaves nem URLs com segredos.

const API = "https://open-api.tiktokglobalshop.com";
const AUTH = "https://auth.tiktok-shops.com";
const CREATOR_AUTH = "https://shop.tiktok.com/alliance/creator/auth";
const ORDERS_PATH = "/affiliate_creator/202410/orders/search";

// ---------- utilidades ----------
export function parseMoney(s) {
  if (s === null || s === undefined) return 0;
  if (typeof s === "number") return s;
  let t = String(s).replace(/[^0-9,.\-]/g, "");
  if (!t) return 0;
  const lc = t.lastIndexOf(","), ld = t.lastIndexOf(".");
  if (lc >= 0 && ld >= 0) {
    // o separador que aparece por último é o decimal
    if (lc > ld) t = t.replace(/\./g, "").replace(",", ".");
    else t = t.replace(/,/g, "");
  } else if (lc >= 0) {
    t = /,\d{1,2}$/.test(t) ? t.replace(",", ".") : t.replace(/,/g, "");
  } else if (ld >= 0) {
    if (!/\.\d{1,2}$/.test(t)) t = t.replace(/\./g, "");
  }
  const n = parseFloat(t);
  return Number.isFinite(n) ? n : 0;
}

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");

// Assinatura: segredo + caminho + (chave+valor dos parâmetros em ordem, sem sign/access_token) + corpo + segredo, HMAC-SHA256.
export async function sign(path, params, body, secret) {
  const keys = Object.keys(params).filter((k) => k !== "sign" && k !== "access_token").sort();
  let str = path + keys.map((k) => k + params[k]).join("");
  if (body) str += body;
  str = secret + str + secret;
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(str)));
}

function autorizado(request, env) {
  const h = request.headers.get("Authorization") || "";
  const tok = h.startsWith("Bearer ") ? h.slice(7) : "";
  return !!env.SYNC_KEY && tok.length === env.SYNC_KEY.length && tok === env.SYNC_KEY;
}

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const html = (txt, status = 200) =>
  new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="font-family:sans-serif;padding:24px"><p>${txt}</p>`, { status, headers: { "content-type": "text/html; charset=utf-8" } });

// ---------- tokens ----------
async function trocarCodigo(env, code) {
  const u = new URL(AUTH + "/api/v2/token/get");
  u.search = new URLSearchParams({ app_key: env.APP_KEY, app_secret: env.APP_SECRET, auth_code: code, grant_type: "authorized_code" });
  const r = await fetch(u, { method: "GET" });
  return r.json();
}
async function renovar(env, refresh) {
  const u = new URL(AUTH + "/api/v2/token/refresh");
  u.search = new URLSearchParams({ app_key: env.APP_KEY, app_secret: env.APP_SECRET, refresh_token: refresh, grant_type: "refresh_token" });
  const r = await fetch(u, { method: "GET" });
  return r.json();
}
async function salvar(env, d) {
  const antigo = JSON.parse((await env.TOKENS.get("tokens")) || "{}");
  const t = {
    access_token: d.access_token,
    access_expire: d.access_token_expire_in,
    refresh_token: d.refresh_token || antigo.refresh_token,
    refresh_expire: d.refresh_token_expire_in || antigo.refresh_expire,
    user_type: d.user_type ?? antigo.user_type,
    scopes: d.granted_scopes || antigo.scopes || [],
    salvo_em: Math.floor(Date.now() / 1000),
  };
  await env.TOKENS.put("tokens", JSON.stringify(t));
  return t;
}
export async function tokenValido(env, margemSeg = 12 * 3600) {
  const raw = await env.TOKENS.get("tokens");
  if (!raw) throw new Error("sem_autorizacao");
  let t = JSON.parse(raw);
  const agora = Math.floor(Date.now() / 1000);
  if (t.access_expire - agora < margemSeg) {
    const r = await renovar(env, t.refresh_token);
    if (r.code !== 0 || !r.data) throw new Error("falha_renovar:" + r.code + ":" + (r.message || ""));
    t = await salvar(env, r.data);
  }
  return t;
}

// ---------- pedidos ----------
async function buscarPedidos(env, accessToken, de, ate) {
  const orders = [];
  let pageToken = "";
  for (let i = 0; i < 50; i++) {
    const params = { app_key: env.APP_KEY, timestamp: String(Math.floor(Date.now() / 1000)), page_size: "100" };
    if (pageToken) params.page_token = pageToken;
    const body = JSON.stringify({ create_time_ge: de, create_time_lt: ate });
    params.sign = await sign(ORDERS_PATH, params, body, env.APP_SECRET);
    const u = new URL(API + ORDERS_PATH);
    u.search = new URLSearchParams(params);
    const r = await fetch(u, { method: "POST", headers: { "content-type": "application/json", "x-tts-access-token": accessToken }, body });
    const j = await r.json();
    if (j.code !== 0) throw new Error("api:" + j.code + ":" + (j.message || ""));
    orders.push(...(j.data?.orders || []));
    pageToken = j.data?.next_page_token || "";
    if (!pageToken) break;
  }
  return orders;
}

const r2 = (n) => Math.round(n * 100) / 100;

export function agregar(orders, desde) {
  const lista = orders.filter((o) => (o.create_time || 0) >= desde);
  const porStatus = {};
  const prod = new Map();
  let un = 0, est = 0, real = 0, moeda = "";
  for (const o of lista) {
    porStatus[o.status] = (porStatus[o.status] || 0) + 1;
    for (const s of o.skus || []) {
      const q = s.quantity || 0;
      const e = parseMoney(s.estimated_commission?.amount);
      const a = parseMoney(s.actual_commission?.amount);
      moeda = moeda || s.estimated_commission?.currency || s.price?.currency || "";
      un += q; est += e; real += a;
      const k = s.product_id || s.product_name;
      const p = prod.get(k) || { nome: s.product_name, product_id: s.product_id, pedidos: 0, unidades: 0, devolvidas: 0, comissao_estimada: 0, comissao_real: 0, origens: {}, conteudos: new Set() };
      p.pedidos += 1; p.unidades += q; p.devolvidas += (s.returned_quantity || 0) + (s.refunded_quantity || 0);
      p.comissao_estimada += e; p.comissao_real += a;
      const ct = s.content_type || "DESCONHECIDO";
      p.origens[ct] = (p.origens[ct] || 0) + 1;
      if (s.content_id) p.conteudos.add(s.content_id);
      prod.set(k, p);
    }
  }
  return {
    pedidos: lista.length, unidades: un, moeda,
    comissao_estimada: r2(est), comissao_real: r2(real), por_status: porStatus,
    produtos: [...prod.values()].map((p) => ({ ...p, comissao_estimada: r2(p.comissao_estimada), comissao_real: r2(p.comissao_real), conteudos: [...p.conteudos].slice(0, 10) }))
      .sort((a, b) => b.unidades - a.unidades),
  };
}

// ---------- rotas ----------
async function rotaAuth(request, env) {
  const url = new URL(request.url);
  const k = url.searchParams.get("k") || "";
  if (!env.SYNC_KEY || k !== env.SYNC_KEY) return html("Acesso negado.", 403);
  const state = crypto.randomUUID().replace(/-/g, "");
  await env.TOKENS.put("state:" + state, "1", { expirationTtl: 600 });
  const dest = new URL(CREATOR_AUTH);
  dest.search = new URLSearchParams({ app_key: env.APP_KEY, state });
  return Response.redirect(dest.toString(), 302);
}

async function rotaCallback(request, env) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  const state = url.searchParams.get("state") || "";
  if (!code || code === "null") return html("Autorização negada ou sem código. Tente de novo.", 400);
  const okState = state && (await env.TOKENS.get("state:" + state));
  if (!okState) return html("Link expirado ou inválido. Comece de novo em /auth.", 400);
  await env.TOKENS.delete("state:" + state);
  const r = await trocarCodigo(env, code);
  if (r.code !== 0 || !r.data) return html("A TikTok recusou a troca do código (erro " + Number(r.code) + "). Tente de novo.", 502);
  if (r.data.user_type !== 1) return html("A autorização não veio de uma conta de criadora (tipo " + Number(r.data.user_type) + "). Nada foi salvo.", 400);
  const t = await salvar(env, r.data);
  return html("Autorizado com sucesso. Escopos: " + (t.scopes || []).map((s) => String(s).replace(/[<>&]/g, "")).join(", ") + ". Pode fechar esta página.");
}

async function rotaStatus(request, env) {
  if (!autorizado(request, env)) return json({ erro: "nao_autorizado" }, 401);
  const raw = await env.TOKENS.get("tokens");
  if (!raw) return json({ autorizado: false });
  const t = JSON.parse(raw);
  return json({ autorizado: true, acesso_expira: new Date(t.access_expire * 1000).toISOString(), renovacao_expira: new Date(t.refresh_expire * 1000).toISOString(), escopos: t.scopes });
}

async function rotaVendas(request, env) {
  if (!autorizado(request, env)) return json({ erro: "nao_autorizado" }, 401);
  const url = new URL(request.url);
  const dias = Math.min(Math.max(parseInt(url.searchParams.get("dias") || "30", 10) || 30, 1), 90);
  try {
    const t = await tokenValido(env);
    const agora = Math.floor(Date.now() / 1000);
    const orders = await buscarPedidos(env, t.access_token, agora - dias * 86400, agora);
    const out = {
      gerado_em: new Date().toISOString(), dias,
      ultimos_7_dias: agregar(orders, agora - 7 * 86400),
      periodo: agregar(orders, agora - dias * 86400),
    };
    if (url.searchParams.get("debug") === "1" && orders[0]?.skus?.[0]) {
      const s = orders[0].skus[0];
      out.amostra_formato = { estimada: s.estimated_commission?.amount, real: s.actual_commission?.amount, preco: s.price?.amount, moeda: s.price?.currency, status: orders[0].status };
    }
    return json(out);
  } catch (e) {
    const msg = String(e.message || e);
    return json({ erro: msg.startsWith("sem_autorizacao") ? "sem_autorizacao" : msg.slice(0, 200) }, msg.startsWith("sem_autorizacao") ? 409 : 502);
  }
}

// ---------- links rastreados ----------
// Destino padrão da vitrine. O link de compartilhamento antigo da vitrine (vt.tiktok.com/ZS9fEq8Whwf8d-FSqml)
// parou de funcionar em 12/2026 e passou a abrir só a página inicial do TikTok. Agora o padrão é o perfil,
// que não expira, e o link da vitrine vem do banco privado (código "vitrine" e "vitrine-shopee" no produtos.csv),
// trocado sem mexer neste código.
const DESTINOS = {
  tiktok: "https://www.tiktok.com/@sertanejachic",
  shopee: "https://collshp.com/sertanejachic?view=storefront",
};
async function destinoVitrine(env, destino) {
  const padrao = DESTINOS[destino];
  if (!padrao || !env.TOKENS) return padrao;
  try {
    const lista = JSON.parse((await env.TOKENS.get("produtos", { cacheTtl: 60 })) || "{}");
    const it = lista[destino === "shopee" ? "vitrine-shopee" : "vitrine"];
    if (it && it.ativo !== false && destinoOk(it.u)) return it.u;
  } catch (e) { /* sem lista: usa o padrão */ }
  return padrao;
}
const ROTULOS = { tiktok: "TikTok Shop", shopee: "Shopee" };
const BOT = /bot|crawl|spider|preview|facebookexternalhit|slurp|headless/i;
const dataBR = (d = new Date()) => new Date(d.getTime() - 3 * 3600 * 1000).toISOString().slice(0, 10);

async function rotaGo(request, env, p) {
  const [, , origemRaw, destinoRaw] = p.split("/");
  const origem = (origemRaw || "").toLowerCase();
  const destino = destinoRaw || "tiktok"; // sem destino, vai sempre para a vitrine do TikTok Shop
  if (!DESTINOS[destino] || !/^[a-z0-9_-]{1,40}$/.test(origem)) return html("Link inválido.", 404);
  const url = await destinoVitrine(env, destino);
  const ua = request.headers.get("user-agent") || "";
  if (request.method === "GET" && !BOT.test(ua) && env.TOKENS) {
    try {
      const k = `c:${dataBR()}:${origem}:${destino}`;
      const n = parseInt((await env.TOKENS.get(k)) || "0", 10) || 0;
      await env.TOKENS.put(k, String(n + 1), { expirationTtl: 400 * 86400 });
    } catch (e) { /* contagem é opcional: nunca bloqueia o redirecionamento */ }
  }
  return new Response(null, { status: 302, headers: { location: url, "cache-control": "no-store" } });
}

function rotaVitrine(request, env) {
  // Sem página de escolha: tudo vai direto para a vitrine do TikTok Shop.
  // ?o=<origem> identifica de onde veio o clique (ex.: ig-bio). Sem ?o=, conta como "vitrine".
  const o = ((new URL(request.url).searchParams.get("o") || "vitrine").toLowerCase());
  const origem = /^[a-z0-9_-]{1,40}$/.test(o) ? o : "vitrine";
  return rotaGo(request, env, `/go/${origem}/tiktok`);
}

async function rotaCliques(request, env) {
  if (!autorizado(request, env)) return json({ erro: "nao_autorizado" }, 401);
  const dias = Math.min(Math.max(parseInt(new URL(request.url).searchParams.get("dias") || "7", 10) || 7, 1), 90);
  const desde = dataBR(new Date(Date.now() - (dias - 1) * 86400000));
  const total = {}, porOrigem = {}, porDestino = {}, porDia = {};
  let cursor;
  do {
    const r = await env.TOKENS.list({ prefix: "c:", cursor });
    for (const { name } of r.keys) {
      const [, dia, origem, destino] = name.split(":");
      if (dia < desde) continue;
      const n = parseInt((await env.TOKENS.get(name)) || "0", 10) || 0;
      porOrigem[origem] = (porOrigem[origem] || 0) + n;
      porDestino[destino] = (porDestino[destino] || 0) + n;
      porDia[dia] = (porDia[dia] || 0) + n;
      total[`${origem}>${destino}`] = (total[`${origem}>${destino}`] || 0) + n;
    }
    cursor = r.list_complete ? undefined : r.cursor;
  } while (cursor);
  return json({ gerado_em: new Date().toISOString(), dias, desde, total_cliques: Object.values(porDia).reduce((a, b) => a + b, 0), por_origem: porOrigem, por_destino: porDestino, por_dia: porDia, detalhe: total });
}

// Links curtos: /ig, /yt, /pin... -> origem + destino. Tudo vai para o TikTok Shop, exceto /shopee (Shopee Vídeo).
// ---------- botão Atualizar dos apps ----------
// POST /atualizar: o Worker pede ao GitHub a atualização do painel (atualizar.yml) com o segredo GH_TOKEN.
// O app não guarda token nenhum. Proteção: 1 pedido a cada 3 minutos (pedidos repetidos seguem o mesmo)
// e no máximo 60 por dia. Só este fluxo pode ser acionado por aqui.
// GET /atualizar?desde=<ms>: diz se a atualização pedida já terminou.
const REPO_GH = "sertanejachic-dev/relatorios-sertanejachic";
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type" };
const jsonCors = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...CORS } });
const cabGh = env => ({ Authorization: "Bearer " + env.GH_TOKEN, "User-Agent": "sertaneja-worker", Accept: "application/vnd.github+json" });
async function rotaAtualizar(request, env) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  if (!env.GH_TOKEN) return jsonCors({ ok: false, motivo: "sem-gh-token" }, 503);
  const agora = Date.now();
  if (request.method === "POST") {
    const ult = parseInt((await env.TOKENS.get("atualizar:ultimo")) || "0", 10) || 0;
    if (agora - ult < 3 * 60e3) return jsonCors({ ok: true, desde: ult, repetido: true });
    const kd = "atualizar:dia:" + new Date(agora - 3 * 3600e3).toISOString().slice(0, 10);
    const n = parseInt((await env.TOKENS.get(kd)) || "0", 10) || 0;
    if (n >= 60) return jsonCors({ ok: false, motivo: "limite-do-dia" }, 429);
    const r = await fetch(`https://api.github.com/repos/${REPO_GH}/actions/workflows/atualizar.yml/dispatches`, {
      method: "POST", headers: { ...cabGh(env), "Content-Type": "application/json" }, body: JSON.stringify({ ref: "main" }),
    });
    if (r.status !== 204) return jsonCors({ ok: false, motivo: "github-" + r.status }, 502);
    await env.TOKENS.put("atualizar:ultimo", String(agora), { expirationTtl: 86400 });
    await env.TOKENS.put(kd, String(n + 1), { expirationTtl: 2 * 86400 });
    return jsonCors({ ok: true, desde: agora });
  }
  if (request.method !== "GET") return jsonCors({ ok: false, motivo: "metodo" }, 405);
  const desde = parseInt(new URL(request.url).searchParams.get("desde") || "0", 10) || 0;
  if (!desde) return jsonCors({ rota: "atualizar", pronto: true });
  const r = await fetch(`https://api.github.com/repos/${REPO_GH}/actions/workflows/atualizar.yml/runs?event=workflow_dispatch&per_page=5`, { headers: cabGh(env) });
  if (!r.ok) return jsonCors({ estado: "erro", motivo: "github-" + r.status });
  const run = ((await r.json()).workflow_runs || []).find(x => Date.parse(x.created_at) >= desde - 20000);
  if (!run) return jsonCors({ estado: "aguardando" });
  return jsonCors(run.status === "completed" ? { estado: "concluido", ok: run.conclusion === "success", conclusao: run.conclusion } : { estado: "andando" });
}

// ---------- links por produto (banco privado no GitHub links-sertanejachic) ----------
// /p/<produto>/<rede>  ex.: /p/fatiador/ig  -> link de afiliado do produto.
// O clique soma na origem da rede (mesmo relatório de hoje, sem separar por produto)
// e fica guardado também por produto (pc:...), visto só pelo GitHub privado.
// A lista de produtos fica no KV ("produtos"), gravada pelo GitHub privado via POST /produtos.
// Quem pode gravar/ler a lista: só o GitHub Actions do repositório privado, provado pelo token OIDC do GitHub
// (assinado pelo GitHub, sem senha guardada em lugar nenhum).
const OIDC_ISS = "https://token.actions.githubusercontent.com";
const OIDC_AUD = "sertaneja-worker";
const REPO_LINKS = "sertanejachic-dev/links-sertanejachic";
const b64url = (t) => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), (c) => c.charCodeAt(0));
async function chaveLinks(request) {
  try {
    const h = request.headers.get("Authorization") || "";
    const jwt = h.startsWith("Bearer ") ? h.slice(7) : "";
    const [cab, corpo, ass] = jwt.split(".");
    if (!cab || !corpo || !ass) return false;
    const head = JSON.parse(new TextDecoder().decode(b64url(cab)));
    const c = JSON.parse(new TextDecoder().decode(b64url(corpo)));
    const agora = Math.floor(Date.now() / 1000);
    if (head.alg !== "RS256" || c.iss !== OIDC_ISS || c.aud !== OIDC_AUD || c.repository !== REPO_LINKS) return false;
    if (!(c.exp > agora) || (c.nbf && c.nbf > agora + 60)) return false;
    const jwks = await (await fetch(OIDC_ISS + "/.well-known/jwks", { cf: { cacheTtl: 3600 } })).json();
    const jwk = (jwks.keys || []).find((k) => k.kid === head.kid);
    if (!jwk) return false;
    const chave = await crypto.subtle.importKey("jwk", { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true }, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    return await crypto.subtle.verify("RSASSA-PKCS1-v1_5", chave, b64url(ass), new TextEncoder().encode(cab + "." + corpo));
  } catch (e) { return false; }
}
const REDE_ORIGEM = {
  yt: "yt-comentario", ig: "ig-comentario", fb: "fb-post", th: "threads",
  pin: "pin", tt: "tt-comentario", zap: "whatsapp", sv: "shopee-video",
};
// Anúncios pagos: o clique fica só por produto (pc:...), fora da soma por origem do relatório diário,
// para não misturar cliques pagos com a taxa de cliques orgânica.  ex.: /p/copo/fba
const REDE_ANUNCIO = { fba: "anuncio-fb", iga: "anuncio-ig" };
const HOSTS_OK = /(^|\.)(tiktok\.com|shopee\.com\.br|shope\.ee|collshp\.com)$/i;
function destinoOk(u) {
  try { const x = new URL(u); return x.protocol === "https:" && HOSTS_OK.test(x.hostname); } catch (e) { return false; }
}
async function rotaProduto(request, env, p) {
  const [, , codRaw, redeRaw] = p.split("/");
  const cod = (codRaw || "").toLowerCase();
  const rede = (redeRaw || "").toLowerCase();
  const anuncio = REDE_ANUNCIO[rede];
  const origem = anuncio || REDE_ORIGEM[rede] || "vitrine";
  let item = null;
  if (/^[a-z0-9-]{1,40}$/.test(cod) && env.TOKENS) {
    try { item = (JSON.parse((await env.TOKENS.get("produtos", { cacheTtl: 60 })) || "{}"))[cod] || null; } catch (e) { item = null; }
  }
  const ok = item && item.ativo !== false && destinoOk(item.u);
  const loja = ok && item.loja === "shopee" ? "shopee" : "tiktok";
  const url = ok ? item.u : await destinoVitrine(env, "tiktok"); // produto sem cadastro cai na vitrine do TikTok Shop
  const ua = request.headers.get("user-agent") || "";
  if (request.method === "GET" && !BOT.test(ua) && env.TOKENS) {
    try {
      const dia = dataBR();
      if (!anuncio) {
        const k = `c:${dia}:${origem}:${loja}`;
        const n = parseInt((await env.TOKENS.get(k)) || "0", 10) || 0;
        await env.TOKENS.put(k, String(n + 1), { expirationTtl: 400 * 86400 });
      }
      const kp = `pc:${dia}:${ok ? cod : "sem-cadastro"}:${origem}`;
      const m = parseInt((await env.TOKENS.get(kp)) || "0", 10) || 0;
      await env.TOKENS.put(kp, String(m + 1), { expirationTtl: 400 * 86400 });
    } catch (e) { /* contagem é opcional: nunca bloqueia o redirecionamento */ }
  }
  return new Response(null, { status: 302, headers: { location: url, "cache-control": "no-store" } });
}
async function rotaProdutos(request, env) {
  if (!(await chaveLinks(request))) return json({ erro: "nao_autorizado" }, 401);
  if (request.method === "POST") {
    let lista;
    try { lista = await request.json(); } catch (e) { return json({ erro: "json_invalido" }, 400); }
    const out = {}, recusados = [];
    for (const [cod, it] of Object.entries(lista || {})) {
      if (/^[a-z0-9-]{1,40}$/.test(cod) && it && destinoOk(it.u)) out[cod] = { u: it.u, loja: it.loja === "shopee" ? "shopee" : "tiktok", ativo: it.ativo !== false };
      else recusados.push(cod);
    }
    await env.TOKENS.put("produtos", JSON.stringify(out));
    return json({ ok: true, gravados: Object.keys(out).length, recusados });
  }
  // GET: cliques por produto e por origem nos últimos N dias (só para o GitHub privado)
  const dias = Math.min(Math.max(parseInt(new URL(request.url).searchParams.get("dias") || "30", 10) || 30, 1), 400);
  const desde = dataBR(new Date(Date.now() - (dias - 1) * 86400000));
  const porProduto = {};
  let cursor;
  do {
    const r = await env.TOKENS.list({ prefix: "pc:", cursor });
    for (const { name } of r.keys) {
      const [, dia, cod, origem] = name.split(":");
      if (dia < desde) continue;
      const n = parseInt((await env.TOKENS.get(name)) || "0", 10) || 0;
      porProduto[cod] = porProduto[cod] || { total: 0, por_origem: {}, por_dia: {} };
      porProduto[cod].total += n;
      porProduto[cod].por_origem[origem] = (porProduto[cod].por_origem[origem] || 0) + n;
      porProduto[cod].por_dia[dia] = (porProduto[cod].por_dia[dia] || 0) + n;
    }
    cursor = r.list_complete ? undefined : r.cursor;
  } while (cursor);
  const cadastrados = Object.keys(JSON.parse((await env.TOKENS.get("produtos")) || "{}")).length;
  return json({ gerado_em: new Date().toISOString(), dias, desde, cadastrados, por_produto: porProduto });
}

const CURTOS = {
  ig: ["ig-bio", "tiktok"], igc: ["ig-comentario", "tiktok"],
  yt: ["yt-descricao", "tiktok"], ytc: ["yt-comentario", "tiktok"],
  pin: ["pin", "tiktok"], tt: ["tt-bio", "tiktok"], ttc: ["tt-comentario", "tiktok"],
  th: ["threads", "tiktok"], fb: ["fb-post", "tiktok"], fbc: ["fb-comentario", "tiktok"], zap: ["whatsapp", "tiktok"], shopee: ["shopee-video", "shopee"],
};

export default {
  async fetch(request, env) {
    const p = new URL(request.url).pathname;
    const curto = CURTOS[p.slice(1).toLowerCase()];
    if (curto) return rotaGo(request, env, `/go/${curto[0]}/${curto[1]}`);
    if (p === "/auth") return rotaAuth(request, env);
    if (p === "/callback") return rotaCallback(request, env);
    if (p === "/status") return rotaStatus(request, env);
    if (p === "/vendas") return rotaVendas(request, env);
    if (p === "/cliques") return rotaCliques(request, env);
    if (p === "/atualizar") return rotaAtualizar(request, env);
    if (p.startsWith("/go/")) return rotaGo(request, env, p);
    if (p.startsWith("/p/")) return rotaProduto(request, env, p);
    if (p === "/produtos") return rotaProdutos(request, env);
    if (p === "/") return rotaVitrine(request, env);
    return html("Página não encontrada.", 404);
  },
  // Gatilhos: "0 9 * * *" renova o token; "*/30 * * * *" acorda as respostas automáticas no GitHub
  // (relógio mais confiável que o do GitHub). Segredo opcional: GH_TOKEN (acesso só a Actions deste repositório).
  async scheduled(event, env) {
    if (event.cron === "*/30 * * * *") {
      if (!env.GH_TOKEN) return;
      const repo = "sertanejachic-dev/relatorios-sertanejachic";
      const fluxos = ["instagram_comentarios.yml", "fb_comentarios.yml", "threads_respostas.yml", "tiktok_comentarios.yml", "comentarios.yml"];
      for (const f of fluxos) {
        try {
          await fetch(`https://api.github.com/repos/${repo}/actions/workflows/${f}/dispatches`, {
            method: "POST",
            headers: { Authorization: "Bearer " + env.GH_TOKEN, "User-Agent": "sertaneja-worker", Accept: "application/vnd.github+json", "Content-Type": "application/json" },
            body: JSON.stringify({ ref: "main" }),
          });
        } catch (e) { /* sem log de segredos */ }
      }
      return;
    }
    try { await tokenValido(env, 2 * 86400); } catch (e) { /* sem log de segredos */ }
  },
};
