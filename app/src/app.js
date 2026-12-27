const $ = s => document.querySelector(s);
const abas = ['Executivo', 'Views', 'Vídeos', 'Threads', 'Retenção', 'Cliques', 'Taxa de cliques', 'Nosso Público', 'Vendas', 'Comentários', 'Nicho', 'Agenda', 'Links', 'Integrações'];
let D = null, aba = 'Executivo';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = n => Number(n || 0).toLocaleString('pt-BR');
const brl = n => Number(n || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
// paleta única (14/12/2026), a mesma do paleta.py dos relatórios do Telegram
const CORES_REDE = { tiktok: '#111111', instagram: '#E1306C', youtube: '#E52D27', facebook: '#1877F2', threads: '#F2B400', pinterest: '#2E9E44' };
const NOME_REDE = { tiktok: 'TikTok', instagram: 'Instagram', youtube: 'YouTube', facebook: 'Facebook', threads: 'Threads', pinterest: 'Pinterest' };
const SIGLA_REDE = { tiktok: 'TT', instagram: 'IG', youtube: 'YT', facebook: 'FB', threads: 'TH', pinterest: 'PI' };
const ORDEM_REDES = ['tiktok', 'instagram', 'youtube', 'facebook', 'threads', 'pinterest'];
const legendaRedes = () => `<div class="leg">${ORDEM_REDES.map(k => `<span><i style="background:${CORES_REDE[k]}"></i>${NOME_REDE[k]}</span>`).join('')}</div>`;
const corOrigem = k => { const o = String(k).split('-')[0]; return CORES_REDE[{ tt: 'tiktok', ig: 'instagram', yt: 'youtube', pin: 'pinterest', threads: 'threads', th: 'threads', fb: 'facebook' }[o]] || '#b9ada6'; };
const delta = n => `<span class="${n > 0 ? 'up' : n < 0 ? 'dn' : 'mut'}">${n > 0 ? '+' : ''}${n || 0}</span>`;
function linha(pontos, rot, cor = '#b5651d') {
  if (!pontos.length) return '<p class="mut">Sem dados.</p>';
  const w = 600, h = 140, max = Math.max(...pontos, 1);
  const pts = pontos.map((v, i) => `${(i / Math.max(pontos.length - 1, 1)) * (w - 20) + 10},${h - 10 - (v / max) * (h - 30)}`).join(' ');
  return `<svg viewBox="0 0 ${w} ${h}"><polyline fill="none" stroke="${cor}" stroke-width="2.5" points="${pts}"/></svg><div class="mut">${esc(rot)} · máx ${fmt(max)}</div>`;
}
function ultimo() {
  const r = D.relatorios[D.relatorios.length - 1] || {}, v = D.aoVivo;
  if (!v || !v.gerado_em) return r;
  const dia = new Date(Date.parse(v.gerado_em) - 3 * 3600e3).toISOString().slice(0, 10).split('-').reverse().join('/');
  const iso = x => String(x || '').split('/').reverse().join('-');
  if (iso(dia) < iso(r.date)) return r; // leitura ao vivo mais velha que o relatório
  const c = JSON.parse(JSON.stringify(r));
  c.followers = Object.assign(c.followers || {}, v.followers || {});
  (c.videos || []).forEach(x => { const y = (v.videos || []).find(z => z.nome === x.nome && z.data === x.data);
    if (y) { ['tiktok', 'instagram', 'youtube'].forEach(k => { if (y[k] != null) x[k] = y[k]; }); } });
  return c;
}
const telas = {
  Executivo() {
    const e = D.executivo || {};
    if (D.executivoImg) return `<p class="mut">${esc(e.data || '')}${e.hora ? ' · dados de ' + esc(e.hora) : ''} · a mesma imagem do Telegram (toque para ampliar)</p>
    <img class="exec" src="${D.executivoImg}" alt="Relatório executivo">`;
    return telas.ExecutivoTexto();
  },
  ExecutivoTexto() {
    const e = D.executivo;
    if (!e || !e.kpis) return '<div class="card"><p class="mut">Resumo executivo ainda não gerado. Toque em Atualizar.</p></div>';
    const k = e.kpis, n = v => v == null ? '–' : fmt(v), sinal = v => v == null ? '<span class="mut">–</span>' : delta(v);
    const tile = (t, v, s) => `<div class="card"><div class="mut">${esc(t)}</div><div class="big">${v}</div><div class="mut">${s}</div></div>`;
    const r = e.resumo || {};
    return `<p class="mut">${esc(e.data)} · dados de ${esc(e.hora)}</p>
    <div class="grid">${tile('Seguidores', n(k.seguidores), sinal(k.seguidores_semana) + ' na semana')}${tile('Views dos vídeos', n(k.views_semana), esc(k.videos_semana) + ' vídeos da semana')}${tile('Cliques 7 dias', n(k.cliques_7d), 'média ' + String(k.cliques_dia).replace('.', ',') + ' por dia')}
    ${tile('Pedidos', n(k.pedidos), 'TikTok Shop + Shopee')}${tile('Vendas (GMV)', brl(k.gmv), 'total das 2 lojas')}${tile('Comissão', brl(k.comissao), 'total das 2 lojas')}</div>
    <div class="card"><b>Redes</b><table><tr><th>Rede</th><th>Seguidores</th><th>Semana</th><th>Views / alcance</th><th>Cliques</th></tr>${(e.redes || []).map(x => `<tr><td>${esc(x.rede)}</td><td>${n(x.seguidores)}</td><td>${sinal(x.semana)}</td><td>${n(x.views)}</td><td>${n(x.cliques)}</td></tr>`).join('')}</table>
    <p class="mut">Views = vídeos da semana (TikTok, Instagram, YouTube) · Pinterest = impressões · Threads = views do perfil · Facebook = alcance</p></div>
    <div class="card"><b>Top 3 vídeos da semana</b>${(e.top || []).map((v, i) => `<p><b>${i + 1}. ${esc(v.nome)} (${esc(v.data)})</b> · ${n(v.total)} views<br><span class="mut">TikTok ${n(v.tiktok)} · Instagram ${n(v.instagram)} · YouTube ${n(v.youtube)}</span></p>`).join('') || '<p class="mut">Sem vídeos na semana.</p>'}</div>
    <div class="card"><b>Leitura do dia (texto da manhã)</b><p><b>Destaque:</b> ${esc(r.destaque || '–')}</p><p><b>Atenção:</b> ${esc(r.atencao || '–')}</p><p><b>Ação:</b> ${esc(r.acao || '–')}</p></div>
    <div class="card"><b>Próximos posts</b>${(e.proximos && e.proximos.length ? e.proximos : ['Sem agenda lida']).map(a => `<p>${esc(a)}</p>`).join('')}</div>`;
  },
  Views() {
    const r = ultimo(), f = { ...(r.followers || {}) };
    if (D.threads && !f.threads) f.threads = D.threads.seguidores;
    if (D.facebook && D.facebook.seguidores && !f.facebook) f.facebook = D.facebook.seguidores;
    const rs = r.resumo || [r.destaque, r.alerta, r.acao];
    const seg = ORDEM_REDES.map(k => { const v = f[k]; return `<div class="card rede" style="border-left-color:${CORES_REDE[k]}"><div class="mut">${NOME_REDE[k]}</div>${v ? `<div class="big">${fmt(v.now)}</div><div>1 dia ${delta(v.d1)} · 7 dias ${v.d7 == null ? '<span class="mut">–</span>' : delta(v.d7)}</div>` : '<div class="mut">sem dado</div>'}</div>`; }).join('');
    // vídeos com as 6 redes (data/videos_hist.json); sem ele, usa os vídeos do último relatório
    const chave = v => { const [dd, mm] = String(v.data).split('/').map(Number); return (mm >= 6 ? mm : mm + 12) * 100 + dd; };
    const hist = [...(D.videosHist || r.videos || [])].sort((x, y) => chave(y) - chave(x));
    const tot = k => hist.reduce((s, v) => s + (v[k] || 0), 0), com = k => hist.filter(v => v[k] != null).length;
    const th = D.threads || {}, pf = th.perfil || {}, pin = r.pinterest, fb = D.facebook || r.facebook || {};
    const det = {
      tiktok: [fmt(tot('tiktok')), `views dos vídeos (${com('tiktok')} com número)`],
      instagram: [fmt(tot('instagram')), `views dos vídeos (${com('instagram')} com número)`],
      youtube: [fmt(tot('youtube')), `views dos vídeos (${com('youtube')} com número)`],
      facebook: com('facebook') ? [fmt(tot('facebook')), 'views dos vídeos'] : (fb.alcance ? [fmt(fb.alcance), 'alcance 7 dias · views por vídeo sem dado'] : ['–', 'views por vídeo sem dado']),
      threads: D.threads ? [fmt(tot('threads')), `views dos vídeos<br>perfil 7 dias: ${fmt(pf.views_7d)} views · ${fmt(pf.curtidas_7d)} curtidas`] : ['–', 'Threads sem dado hoje'],
      pinterest: pin ? [fmt(pin.impressoes), `impressões · ${fmt(pin.cliques)} cliques · ${fmt(pin.saida)} saídas<br>${fmt(pin.saves)} salvamentos · ${fmt(pin.pins)} pins · ${esc(String(pin.periodo || '7 dias').split(' (')[0])}`] : ['–', 'Pinterest sem dado hoje']
    };
    const mini = ORDEM_REDES.map(k => `<div class="card rede" style="border-left-color:${CORES_REDE[k]}"><div class="mut"><b>${NOME_REDE[k]}</b></div><div class="big">${det[k][0]}</div><div class="mut sub2">${det[k][1]}</div></div>`).join('');
    const soma = v => ORDEM_REDES.reduce((s, k) => s + (v[k] || 0), 0), mx = Math.max(...hist.map(soma), 1);
    const barras = hist.map(v => { const t = soma(v);
      return `<div class="vb"><div class="vn">${t === mx ? '<b>' : ''}${esc(String(v.nome).slice(0, 34))} <span class="mut">(${esc(v.data)})</span>${t === mx ? '</b>' : ''}</div>
      <div class="vl"><div class="stk" style="width:${(t / mx) * 100}%">${ORDEM_REDES.map(k => v[k] ? `<i title="${NOME_REDE[k]}: ${fmt(v[k])}" style="width:${(v[k] / (t || 1)) * 100}%;background:${CORES_REDE[k]}"></i>` : '').join('')}</div>
      <b>${fmt(t)}</b></div><div class="mut sub2">${ORDEM_REDES.map(k => `${SIGLA_REDE[k]} ${v[k] == null ? '–' : fmt(v[k])}`).join(' · ')}</div></div>`; }).join('');
    const yt = r.youtube_dia || [], mxy = Math.max(...yt.map(x => x.views), 1);
    const ytBar = yt.length ? `<div class="hrs">${yt.map(x => `<div class="hc"><i title="${esc(x.d)}: ${fmt(x.views)}" style="height:${Math.max((x.views / mxy) * 100, 3)}%;background:${CORES_REDE.youtube}"></i><span>${esc(x.d)}</span></div>`).join('')}</div>` : '<p class="mut">Sem dados.</p>';
    const serie = D.relatorios.map(x => x.followers?.tiktok?.now || 0);
    return `<div class="card"><b>Resumo</b>${rs.filter(Boolean).map(t => `<p>${esc(t)}</p>`).join('')}</div>
    <h3>Seguidores</h3><div class="grid">${seg}</div>
    <div class="card"><b>Views · todos os vídeos desde ${esc(hist.length ? hist[hist.length - 1].data : '–')} (${hist.length} vídeos)</b>${legendaRedes()}
    <div class="grid">${mini}</div>
    <p class="mut" style="margin-top:14px">Vídeo · views somando as 6 redes</p>${barras}
    <p class="mut">TT TikTok · IG Instagram · YT YouTube · FB Facebook · TH Threads · PI Pinterest (impressões) · “–” = rede sem dado ou vídeo não postado nela</p></div>
    <div class="card"><b>YouTube · views do canal por dia</b>${ytBar}</div>
    <div class="card"><b>Seguidores TikTok (dias)</b>${linha(serie, 'relatórios diários', CORES_REDE.tiktok)}</div>
    <p class="mut">${esc(r.youtube_nota)}</p>`;
  },
  'Vídeos'() {
    const v = ultimo().videos || [];
    const th = {}; ((D.threads || {}).posts || []).filter(p => p.tipo !== 'Texto').forEach(p => { th[p.data] = (th[p.data] || 0) + p.views; });
    return `<div class="card"><table><tr><th>Vídeo</th><th>Data</th><th style="color:${CORES_REDE.tiktok}">TikTok</th><th style="color:${CORES_REDE.instagram}">Instagram</th><th style="color:${CORES_REDE.threads}">Threads</th></tr>${v.map(x => `<tr><td>${esc(x.nome)}</td><td>${esc(x.data)}</td><td>${fmt(x.tiktok)}</td><td>${fmt(x.instagram)}</td><td>${th[x.data] === undefined ? '–' : fmt(th[x.data])}</td></tr>`).join('')}</table>
    <p class="mut">Threads: soma das views dos vídeos publicados naquele dia (Windsor). Traço: nenhum vídeo naquele dia.</p></div>
    <div class="card"><b style="color:${CORES_REDE.pinterest}">Pinterest (7 dias)</b><p>${(() => { const p = ultimo().pinterest; return p ? `Impressões ${fmt(p.impressoes)} · Saves ${fmt(p.saves)} · Cliques ${fmt(p.cliques)} · Saídas ${fmt(p.saida)}` : 'Sem dados'; })()}</p></div>`;
  },
  Threads() {
    const T = D.threads; if (!T) return '<p>Sem dados do Threads ainda. Eles são atualizados a cada hora.</p>';
    const s = T.seguidores || {}, p = T.perfil || {}, u = T.ult7 || {}, x = T.texto30 || {}, v = T.video30 || {};
    const lin = L => `<tr><td>${esc(L.tipo)}</td><td>${esc(L.data)} ${esc(L.hora)}</td><td>${esc(L.texto)}</td><td>${fmt(L.views)}</td><td>${fmt(L.curtidas)}</td><td>${fmt(L.respostas)}</td></tr>`;
    const quando = new Date(T.gerado_em).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' });
    return `<div class="grid">
    <div class="card"><div class="mut">Seguidores</div><div class="big">${fmt(s.now)}</div><div>1 dia ${delta(s.d1)} · 7 dias ${delta(s.d7)}</div></div>
    <div class="card"><div class="mut">Views do perfil (7 dias)</div><div class="big">${fmt(p.views_7d)}</div><div class="mut">30 dias: ${fmt(p.views_30d)}</div></div>
    <div class="card"><div class="mut">Curtidas (7 dias)</div><div class="big">${fmt(p.curtidas_7d)}</div><div class="mut">30 dias: ${fmt(p.curtidas_30d)}</div></div>
    <div class="card"><div class="mut">Respostas (7 dias)</div><div class="big">${fmt(p.respostas_7d)}</div><div class="mut">30 dias: ${fmt(p.respostas_30d)}</div></div></div>
    <div class="card"><b>Posts</b><p>Últimos 7 dias: ${fmt(u.posts)} posts · ${fmt(u.views)} views · engajamento ${String(u.engajamento ?? 0).replace('.', ',')}%</p>
    <p>Só texto (30 dias): ${fmt(x.posts)} posts · ${fmt(x.views)} views · ${fmt(x.curtidas)} curtidas · ${fmt(x.respostas)} respostas</p>
    <p>Vídeos (30 dias): ${fmt(v.posts)} posts · ${fmt(v.views)} views · ${fmt(v.curtidas)} curtidas · ${fmt(v.respostas)} respostas</p></div>
    <div class="card"><b>Views do perfil por dia</b>${linha((T.serie || []).map(a => a.views), (T.serie || []).map(a => a.data).join(' '))}</div>
    <div class="card"><b>Melhores posts</b><table><tr><th>Tipo</th><th>Quando</th><th>Texto</th><th>Views</th><th>Curtidas</th><th>Respostas</th></tr>${(T.melhores || []).map(lin).join('')}</table></div>
    <div class="card"><b>Posts recentes</b><table><tr><th>Tipo</th><th>Quando</th><th>Texto</th><th>Views</th><th>Curtidas</th><th>Respostas</th></tr>${(T.recentes || []).map(lin).join('')}</table></div>
    <p class="mut">Fonte: Windsor.ai (Threads). Atualizado em ${esc(quando)} (a cada hora). Texto: 08h, 12h e 18h. Respostas automáticas de hora em hora nos nossos posts.</p>`;
  },
  'Retenção'() {
    const A = D.abandono; if (!A || !((A.instagram || []).length || (A.tiktok || []).length)) return '<p>Sem dados de retenção ainda. Eles são atualizados a cada hora.</p>';
    const cor = v => v < 55 ? '#2e7d32' : v > 70 ? '#c62828' : '#d98e04';
    const ig = [...(A.instagram || [])].sort((a, b) => b.iso.localeCompare(a.iso));
    const tt = [...(A.tiktok || [])].sort((a, b) => b.iso.localeCompare(a.iso));
    const tk = t => new Set((String(t).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => w.length > 3));
    const vids = (D.videosHist && D.videosHist.length ? D.videosHist : ultimo().videos) || [];
    const nomear = lista => { const usados = new Set(), nomes = new Map();
      lista.forEach(x => { const c = tk(x.nome); let best = null, bs = 0;
        vids.filter(v => v.data === x.data && !usados.has(v.nome)).forEach(v => { const sc = [...tk(v.nome)].filter(w => c.has(w)).length; if (sc > bs) { bs = sc; best = v.nome; } });
        if (best) { nomes.set(x, best); usados.add(best); } });
      lista.forEach(x => { if (nomes.has(x)) return; const r = vids.filter(v => v.data === x.data && !usados.has(v.nome));
        if (r.length === 1) { nomes.set(x, r[0].nome); usados.add(r[0].nome); } });
      return x => nomes.get(x) || x.nome; };
    const r = A.resumo || {}, nIg = nomear(ig), nTt = nomear(tt);
    const seg = v => String(v ?? '–').replace('.', ',');
    const linhas = ig.map(x => `<div class="rw ab"><span class="rn">${esc(nIg(x))} <span class="mut">(${esc(x.data)})</span></span><div class="bar1"><i style="width:${x.abandono}%;background:${CORES_REDE.instagram}"></i></div><b style="color:${cor(x.abandono)}">${x.abandono.toFixed(0)}%</b></div><div class="mut sub">${fmt(x.views)} views · assistem em média ${seg(x.tempo)} s</div>`).join('');
    const mt = Math.max(1, ...tt.map(x => x.tempo || 0));
    const linhasTt = tt.map(x => `<div class="rw ab"><span class="rn">${esc(nTt(x))} <span class="mut">(${esc(x.data)})</span></span><div class="bar1"><i style="width:${100 * (x.tempo || 0) / mt}%;background:${CORES_REDE.tiktok}"></i></div><b>${seg(x.tempo)} s</b></div><div class="mut sub">${fmt(x.views)} views</div>`).join('');
    const quando = new Date(A.gerado_em).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' });
    return `<div class="grid"><div class="card"><div class="mut">Instagram: abandono médio, 7 dias</div><div class="big">${seg(r.ig_7d)}%</div></div>
    <div class="card"><div class="mut">Instagram: abandono médio, 30 dias</div><div class="big">${seg(r.ig_30d)}%</div></div>
    <div class="card"><div class="mut">TikTok: tempo médio assistido (30 dias)</div><div class="big">${seg(r.tt_tempo_30d)} s</div></div></div>
    <div class="card rede" style="border-left-color:${CORES_REDE.instagram}"><b>Instagram · saíram nos 3 primeiros segundos (${ig.length} vídeos)</b><p class="mut">Menor é melhor. Número verde até 55%, amarelo de 55 a 70%, vermelho acima de 70%.</p>${linhas || '<p class="mut">Sem dado do Instagram.</p>'}</div>
    <div class="card rede" style="border-left-color:${CORES_REDE.tiktok}"><b>TikTok · tempo médio assistido (${tt.length} vídeos)</b><p class="mut">Maior é melhor. O TikTok não informa quem sai nos 3 primeiros segundos.</p>${linhasTt || '<p class="mut">Sem dado do TikTok.</p>'}</div>
    <p class="mut">Fonte: Windsor.ai (Instagram e TikTok). Atualizado em ${esc(quando)}. YouTube, Facebook, Threads e Pinterest não informam abandono por vídeo.</p>`;
  },
  'Nosso Público'() {
    const A = D.audiencia; if (!A) return '<p>Sem dados de público.</p>';
    const R = [['tiktok', 'TikTok', CORES_REDE.tiktok], ['instagram', 'Instagram', CORES_REDE.instagram], ['youtube', 'YouTube', CORES_REDE.youtube]];
    const gen = R.map(([k, n]) => { const g = A.genero[k]; return `<div class="rw"><span class="rn">${n} <span class="mut">(${esc(g.rotulo)})</span></span><div class="bar"><i style="width:${g.f}%;background:#e5127d">${g.f}%</i><i style="width:${g.m}%;background:#43122a">${g.m}%</i><i style="width:${g.o || 0}%;background:#bbb"></i></div></div>`; }).join('');
    const idade = R.map(([k, n, c]) => { const l = A.idade[k] || [], mx = Math.max(...l.map(x => x[1]), 1); return `<div class="card"><b style="color:${c}">${n}</b>${l.map(([f, v]) => `<div class="rw"><span class="rf">${esc(f)}</span><div class="bar1"><i style="width:${(v / mx) * 100}%;background:${v === mx ? c : '#e6ded9'}"></i></div><span class="mut">${Math.round(v)}%</span></div>`).join('')}</div>`; }).join('');
    const onde = R.map(([k, n, c]) => `<div class="card"><b style="color:${c}">${n}</b><p>${(A.paises[k] || []).slice(0, 3).map(x => `${esc(x[0])} ${Math.round(x[1])}%`).join('<br>')}</p><p class="mut">${A.cidades[k] ? A.cidades[k].map(x => `${esc(x[0])} ${String(x[1]).replace('.', ',')}%`).join('<br>') : 'Cidades: não informado'}</p></div>`).join('');
    const horas = R.map(([k, n, c]) => { const h = A.horas[k] || [], top = h.map((v, i) => [v, i]).sort((x, y) => y[0] - x[0]).slice(0, 3).map(x => x[1]);
      return `<div class="card"><b style="color:${c}">${n}: picos às ${top.sort((x, y) => x - y).map(x => x + 'h').join(', ')}</b><div class="hrs">${h.map((v, i) => `<div class="hc"><i style="height:${Math.max(v, 3)}%;background:${top.includes(i) ? c : '#e6ded9'}"></i><span>${i % 3 === 0 ? i : ''}</span></div>`).join('')}</div></div>`; }).join('');
    const T = D.threads, sg = T ? T.seguidores.now : 0;
    const thBloco = `<h3>Threads</h3><div class="card"><b>Seguidores: ${fmt(sg)}</b><div class="bar1"><i style="width:${Math.min(sg, 100)}%;background:${CORES_REDE.threads}"></i></div><p class="mut">A Meta só libera idade, gênero, cidade e país dos seguidores quando o perfil chega a 100 seguidores (faltam ${Math.max(100 - sg, 0)}). Assim que chegar, esses dados entram aqui sozinhos.</p><p class="mut">Views do perfil: ${fmt(T?.perfil?.views_7d)} em 7 dias e ${fmt(T?.perfil?.views_30d)} em 30 dias.</p></div>`;
    return `<div class="card"><b>Homens e mulheres</b><p class="mut"><span style="color:#e5127d">■</span> mulheres <span style="color:#43122a">■</span> homens</p>${gen}</div>
    <div class="card"><b>O que isso mostra</b><p>${esc(A.leitura)}</p></div>
    <h3>Faixas de idade</h3><div class="grid">${idade}</div><h3>De onde assistem</h3><div class="grid">${onde}</div><h3>Melhores horas</h3>${horas}${thBloco}
    <p class="mut">${esc(A.fonte)}. ${esc(A.nota)} ${esc(A.horas_nota)}</p>`;
  },
  Cliques() {
    const C = D.cliques; if (!C) return '<p>Sem dados de cliques ainda. Eles são atualizados a cada hora.</p>';
    const NOMES = { 'ig-bio': 'Instagram (bio)', 'ig-comentario': 'Instagram (comentários)', 'yt-descricao': 'YouTube (descrição)', 'yt-comentario': 'YouTube (comentários)', pin: 'Pinterest', 'tt-bio': 'TikTok (bio)', 'tt-comentario': 'TikTok (comentários)', threads: 'Threads', vitrine: 'Link antigo / vitrine', shopee: 'Shopee Vídeo' };
    const TESTE = ['teste', 'origem']; // cliques de teste ficam fora das contas
    const limpa = o => Object.entries(o || {}).filter(([k]) => !TESTE.includes(k)).sort((x, y) => y[1] - x[1]);
    const soma = l => l.reduce((s, x) => s + x[1], 0);
    const hojeStr = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
    const ontemStr = new Date(Date.now() - 27 * 3600e3).toISOString().slice(0, 10);
    const o7 = limpa(C.d7.por_origem), o30 = limpa(C.d30.por_origem);
    const barras = (l, tot) => { const mx = Math.max(...l.map(x => x[1]), 1); return l.length ? l.map(([k, v]) => `<div class="rw"><span class="rn">${esc(NOMES[k] || k)}</span><div class="bar1"><i style="width:${(v / mx) * 100}%;background:${corOrigem(k)}"></i></div><b>${fmt(v)}</b> <span class="mut">${tot ? Math.round((v / tot) * 100) : 0}%</span></div>`).join('') : '<p class="mut">Sem cliques.</p>'; };
    const dias = Object.entries(C.d30.por_dia || {}).sort();
    const serie = []; for (let i = 13; i >= 0; i--) { const d = new Date(Date.now() - 3 * 3600e3 - i * 864e5).toISOString().slice(0, 10); serie.push([d, (C.d30.por_dia || {})[d] || 0]); }
    const mxd = Math.max(...serie.map(x => x[1]), 1);
    const destino = Object.entries(C.d7.por_destino || {}).map(([k, v]) => `${k === 'tiktok' ? 'TikTok Shop' : k === 'shopee' ? 'Shopee' : esc(k)}: ${fmt(v)}`).join(' · ');
    const quando = new Date(C.gerado_em).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' });
    return `<div class="grid"><div class="card"><div class="mut">Hoje</div><div class="big">${fmt((C.d7.por_dia || {})[hojeStr] || 0)}</div></div>
    <div class="card"><div class="mut">Ontem</div><div class="big">${fmt((C.d7.por_dia || {})[ontemStr] || 0)}</div></div>
    <div class="card"><div class="mut">Últimos 7 dias</div><div class="big">${fmt(soma(o7))}</div></div>
    <div class="card"><div class="mut">Últimos 30 dias</div><div class="big">${fmt(soma(o30))}</div></div></div>
    <div class="card"><b>Cliques por dia (14 dias)</b><div class="hrs">${serie.map(([d, v]) => `<div class="hc"><i title="${d}: ${v}" style="height:${Math.max((v / mxd) * 100, 3)}%;background:${d === hojeStr ? '#e5127d' : '#f3c4dc'}"></i><span>${d.slice(8)}</span></div>`).join('')}</div></div>
    <div class="card"><b>De onde vêm os cliques (7 dias)</b>${legendaRedes()}${barras(o7, soma(o7))}<p class="mut">Cada barra tem a cor da rede de onde veio o clique; cinza = outros.</p></div>
    <div class="card"><b>De onde vêm os cliques (30 dias)</b>${barras(o30, soma(o30))}</div>
    <div class="card"><b>Destino (7 dias, inclui testes)</b><p>${destino || 'Sem dados'}</p></div>
    <p class="mut">Atualizado em ${esc(quando)} (a cada hora). Cliques de teste ficam de fora. Cliques não são vendas: confira as vendas na aba Vendas.</p>`;
  },
  'Taxa de cliques'() {
    // pedido dela em 26/12/2026: cliques semanais ÷ views semanais e cliques mensais ÷ views mensais de cada rede
    const T = D.ctr; if (!T || !T.d7 || !T.d30) return '<div class="card"><p class="mut">A taxa de cliques ainda não foi calculada. Toque em Atualizar.</p></div>';
    const pct = v => v == null ? '–' : v.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + '%';
    const dm = iso => iso ? iso.slice(8, 10) + '/' + iso.slice(5, 7) : '–';
    const s = Object.fromEntries((T.d7.redes || []).map(r => [r.chave, r])), m = Object.fromEntries((T.d30.redes || []).map(r => [r.chave, r]));
    const cor = v => v == null ? '' : v >= 2 ? 'up' : v >= 1.5 ? '' : 'dn';
    const cel = r => r && r.taxa != null ? `<b class="${cor(r.taxa)}">${pct(r.taxa)}</b><br><span class="mut">${fmt(r.cliques)} / ${fmt(r.views)}</span>` : '<span class="mut">sem dado</span>';
    const linhas = ORDEM_REDES.map(k => `<tr><td><i style="display:inline-block;width:12px;height:12px;border-radius:3px;background:${CORES_REDE[k]};margin-right:6px"></i><b>${NOME_REDE[k]}</b></td><td>${cel(s[k])}</td><td>${cel(m[k])}</td></tr>`).join('');
    const tot = `<tr><td><b>Todas as redes</b></td><td>${cel(T.d7)}</td><td>${cel(T.d30)}</td></tr>`;
    const meta = (T.meta || []).map(x => pct(x.taxa) + (x.ate ? ' até ' + esc(x.ate) : ' depois')).join(' e ');
    const quando = T.gerado_em ? new Date(T.gerado_em).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' }) : '';
    return `<div class="grid"><div class="card"><div class="mut">Semana (${dm(T.d7.inicio)} a ${dm(T.d7.fim)})</div><div class="big">${pct(T.d7.taxa)}</div><div class="mut">1 clique a cada ${fmt(T.d7.um_a_cada)} views</div></div>
    <div class="card"><div class="mut">Mês (${dm(T.d30.inicio)} a ${dm(T.d30.fim)})</div><div class="big">${pct(T.d30.taxa)}</div><div class="mut">1 clique a cada ${fmt(T.d30.um_a_cada)} views</div></div></div>
    <div class="card"><b>Cliques ÷ views de cada rede</b>${legendaRedes()}
    <table><tr><th>Rede</th><th>Semana<br><span class="mut">cliques ÷ views</span></th><th>Mês<br><span class="mut">cliques ÷ views</span></th></tr>${linhas}${tot}</table>
    <p class="mut">Meta: ${meta}. Verde = 2% ou mais; vermelho = abaixo de 1,5%.</p></div>
    <p class="mut">Só dias fechados (até ontem). Views da conta inteira em cada rede: Pinterest = impressões, Threads = views do perfil, Facebook = visualizações da página. Cada rede conta só os dias em que já tem views. Vitrine entra só no total; cliques de teste ficam de fora. O contador de cliques começou em 02/12. Calculado em ${esc(quando)}.</p>`;
  },
  Vendas() {
    const v = D.vendas; if (!v) return '<p>Sem dados de vendas.</p>';
    return `<div class="grid"><div class="card"><div class="mut">Pedidos</div><div class="big">${fmt(v.pedidos)}</div></div>
    <div class="card"><div class="mut">Valor vendido (GMV)</div><div class="big">${brl(v.gmv)}</div></div>
    <div class="card"><div class="mut">Comissão</div><div class="big">${brl(v.comissao)}</div></div>
    <div class="card"><div class="mut">Reembolsos</div><div class="big">${fmt(v.reembolsos)}</div></div></div>
    <div class="card"><table><tr><th>Produto</th><th>Pedidos</th><th>Valor</th><th>Comissão</th></tr>${(v.produtos || []).map(p => `<tr><td>${esc(p.nome)}</td><td>${p.pedidos}</td><td>${brl(p.valor)}</td><td>${brl(p.comissao)}</td></tr>`).join('')}</table>
    <p class="mut">${esc(v.fonte)} · período ${esc(v.periodo)}</p></div>`;
  },
  'Comentários'() {
    const rs = [...D.respondidos].reverse();
    return `<div class="grid"><div class="card"><div class="mut">Comentários lidos</div><div class="big">${fmt(D.vistos.length)}</div></div>
    <div class="card"><div class="mut">Respondidos</div><div class="big">${fmt(D.respondidos.length)}</div></div></div>
    <div class="card"><table><tr><th>Quando</th><th>Rede</th><th>Autor</th><th>Resposta</th></tr>${rs.map(x => `<tr><td>${esc(x.em)}</td><td>${esc(x.rede)}</td><td>${esc(x.autor)}</td><td>${esc(x.resposta || '—')}</td></tr>`).join('')}</table></div>`;
  },
  Nicho() {
    const r = ultimo(); const l = r.influencers || (r.inspiracao?.videos || []).map(x => ({ tema: x.tema, criador: x.criador, views: x.views, gancho: x.porque, aplicar: x.ideia, link: x.link }));
    return l.length ? l.map(x => `<div class="card"><b>${esc(x.tema)}</b> · ${esc(x.criador)} · ${esc(x.views)}<p><b>Gancho (3 primeiros segundos):</b> ${esc(x.gancho)}</p><p><b>Nosso uso:</b> ${esc(x.aplicar)}</p></div>`).join('') : '<p>Sem dados.</p>';
  },
  Links() {
    const t = [['Bio do Instagram', '/ig'], ['Comentários no Instagram', '/igc'], ['YouTube descrição', '/yt'], ['YouTube comentários', '/ytc'], ['Pinterest', '/pin'], ['Bio do TikTok', '/tt'], ['Comentários no TikTok', '/ttc'], ['Threads (posts e respostas)', '/th'], ['Shopee Vídeo (só aqui)', '/shopee']];
    return `<div class="card"><table><tr><th>Onde usar</th><th>Caminho no Worker</th></tr>${t.map(x => `<tr><td>${x[0]}</td><td>${x[1]}</td></tr>`).join('')}</table><p class="mut">Tudo vai para a vitrine do TikTok Shop, exceto /shopee. Cliques por origem chegam no resumo do Telegram.</p></div>`;
  },
  Agenda() {
    const r = ultimo(), AV = D.agendaVideos, TA = D.thAgenda, hoje = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
    const dd = d => d.split('/').reverse().join('');
    const vid = AV ? `<div class="card"><b>Vídeos agendados</b><table><tr><th>Dia</th><th>Hora</th><th>Vídeo</th><th>Redes</th></tr>${AV.posts.map(p => `<tr><td>${esc(p.data)}</td><td>${esc(p.hora)}</td><td>${esc(p.titulo)}</td><td>${esc(p.redes.join(', '))}</td></tr>`).join('')}</table>
      <p class="mut">Instagram às 18h30; Pinterest, YouTube e Threads às 17h; vídeos das 11h em todas. Atualizado ${esc(new Date(AV.atualizado).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' }))}.</p></div>` : '';
    const feitos = new Set(D.thPostados || []);
    const dias = {}; (TA ? TA.posts : []).forEach(p => { (dias[p.rotulo] = dias[p.rotulo] || []).push(p); });
    const txt = TA ? `<div class="card"><b>Textos do Threads (8h, 12h e 18h)</b><table><tr><th>Dia</th><th>Hora</th><th>Situação</th><th>Texto</th></tr>${TA.posts.map(p => `<tr><td>${esc(p.rotulo)}</td><td>${p.hora}h</td><td>${feitos.has(p.dia + '-' + p.hora) ? 'publicado' : 'agendado'}</td><td>${esc(p.texto.split('\n')[0].slice(0, 80))}</td></tr>`).join('')}</table></div>` : '';
    return `${vid}${txt}<div class="card"><b>Próximos posts (resumo do relatório)</b><ul>${(r.agenda || []).map(a => `<li>${esc(a)}</li>`).join('')}</ul></div>
    <div class="card"><b>Inspiração do nicho</b><p class="mut">${esc(r.inspiracao?.fonte)}</p><p>Hashtags sugeridas: ${esc(r.inspiracao?.sugeridas)}</p>
    ${(r.inspiracao?.videos || []).map(v => `<p><b>${esc(v.tema)}</b> (${esc(v.criador)}, ${esc(v.views)})<br>${esc(v.ideia)}</p>`).join('')}</div>`;
  },
  'Integrações'() {
    const ok = '<span class="up">ativo</span>', esp = '<span class="mut">aguardando</span>';
    const th = D.threads ? ok : esp;
    return `<div class="card"><table><tr><th>Integração</th><th>Para quê</th><th>Situação</th></tr>
    <tr><td>Threads (Windsor.ai)</td><td>Seguidores, views, curtidas, respostas e posts; publica os textos de 8h, 12h e 18h; responde comentários de hora em hora</td><td>${th}</td></tr>
    <tr><td>Threads (Metricool)</td><td>Agenda os vídeos do Threads (11h e 17h)</td><td>${ok}</td></tr>
    <tr><td>TikTok, YouTube, Instagram (Windsor.ai)</td><td>Números, retenção, comentários e respostas automáticas</td><td>${ok}</td></tr>
    <tr><td>Instagram, Pinterest, YouTube (Metricool)</td><td>Agenda e publicação dos vídeos</td><td>${ok}</td></tr>
    <tr><td>Cliques (Worker Cloudflare)</td><td>Cliques por origem: ig, igc, yt, ytc, pin, tt, ttc, th</td><td>${ok}</td></tr>
    <tr><td>Telegram (GitHub Actions)</td><td>Relatório diário em imagem e avisos</td><td>${ok}</td></tr>
    <tr><td>Respostas automáticas (GitHub Actions)</td><td>YouTube, TikTok, Instagram e Threads, de hora em hora</td><td>${ok}</td></tr>
    <tr><td>Shopee Open API (afiliados)</td><td>Links de afiliado e relatório de vendas da Shopee</td><td>${esp} (pedido enviado em 06/12)</td></tr></table>
    <p class="mut">Vendas do TikTok Shop: planilha enviada por você. A Shopee Vídeo ainda é postada à mão.</p></div>`;
  }
};
const hora = iso => new Date(iso).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
function menu(abrir) {
  $('#nav').classList.toggle('aberto', abrir); $('#veu').hidden = !abrir; $('#menu').setAttribute('aria-expanded', String(abrir));
}
function desenhar() {
  $('#nav').innerHTML = abas.map(x => `<button class="${x === aba ? 'on' : ''}" data-a="${x}">${x}</button>`).join('');
  $('#nav').querySelectorAll('button').forEach(b => b.onclick = () => { aba = b.dataset.a; menu(false); desenhar(); window.scrollTo(0, 0); });
  $('#main').innerHTML = D ? `<h2 class="aba">${esc(aba)}</h2>` + telas[aba]() : '';
}
$('#menu').onclick = () => menu(!$('#nav').classList.contains('aberto'));
$('#veu').onclick = () => menu(false);
document.addEventListener('keydown', e => { if (e.key === 'Escape') menu(false); });
// aba Executivo: toque na imagem para ampliar ou voltar ao tamanho normal
document.addEventListener('click', e => { if (e.target.matches && e.target.matches('img.exec')) e.target.classList.toggle('zoom'); });
function rotulo() {
  const r = D.relatorios[D.relatorios.length - 1] || {};
  const t = D.atualizadoEm || (D.aoVivo && D.aoVivo.gerado_em);
  const iso = x => String(x || '').split('/').reverse().join('-');
  const diaT = t ? new Date(Date.parse(t) - 3 * 3600e3).toISOString().slice(0, 10) : '';
  if (t && diaT >= iso(r.date)) return 'Relatório de ' + (r.date || '–') + ' · números de ' + hora(t);
  return 'Relatório de ' + (r.date || '–') + ' (manhã)';
}
async function carregar() {
  $('#main').innerHTML = '<p>Carregando…</p>';
  try { D = await window.api.dados(); $('#quando').textContent = rotulo(); desenhar(); }
  catch (e) { semDados(String(e.message)); }
}
function semDados(err) {
  $('#main').innerHTML = `<div class="card"><b>Não consegui ler os relatórios agora</b><p class="mut">${esc(err)}. Confira a internet e tente de novo.</p><p><button id="ok">Tentar de novo</button></p></div>`;
  $('#ok').onclick = () => carregar();
}
let ocupado = false;
const dorme = ms => new Promise(f => setTimeout(f, ms));
// Botão Atualizar: pede ao GitHub uma nova leitura de todas as fontes e mostra os números novos.
// Nunca pede nada à usuária: se não der para pedir agora, só recarrega os números mais recentes já salvos.
async function atualizar() {
  if (ocupado) return; ocupado = true; menu(false);
  const bt = $('#atualizar'); bt.disabled = true; bt.textContent = 'Atualizando…';
  try {
    const r = await window.api.disparar();
    if (!r.ok) {
      await carregar();
      $('#quando').textContent = 'Números mais recentes já salvos. ' + rotulo();
      return;
    }
    const ini = Date.now();
    while (Date.now() - ini < 6 * 60e3) {
      bt.textContent = 'Atualizando… ' + Math.round((Date.now() - ini) / 1000) + 's';
      $('#quando').textContent = 'Lendo TikTok, Instagram, YouTube, Threads, Facebook, Shopee e cliques. Leva de 1 a 3 minutos.';
      await dorme(8000);
      const s = await window.api.statusRun(r.desde, r.via);
      if (s.estado === 'concluido') {
        await carregar();
        $('#quando').textContent = (s.ok ? 'Atualizado agora. ' : '') + rotulo();
        return;
      }
      if (s.estado === 'erro') break;
    }
    await carregar();
  } catch (e) { await carregar().catch(() => {}); }
  finally { ocupado = false; bt.disabled = false; bt.textContent = 'Atualizar'; }
}
$('#atualizar').onclick = atualizar;
carregar();
setInterval(() => { if (!ocupado) carregar(); }, 15 * 60 * 1000);
