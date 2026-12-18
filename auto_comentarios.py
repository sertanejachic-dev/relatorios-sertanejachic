#!/usr/bin/env python3
"""Motor comum das respostas automaticas (TikTok e Instagram) via Windsor.ai.
Leitura: API REST do Windsor. Resposta: servidor MCP do Windsor (execute_action), com a mesma chave.
Regras: 1 resposta por comentario na vida; 1 por autor por rodada e nunca 2 em 24 h; maximo 3 por rodada;
registra ANTES de responder (nunca repete, mesmo se der erro)."""
import datetime, json, os, random, re, time, urllib.error, urllib.request
from comentarios import classify, tg, http
from produtos import achar_link

MAX_POR_RODADA = 3
MCP = "https://mcp.windsor.ai/"


def carregar(path, padrao):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return padrao


def salvar(path, obj):
    os.makedirs("data", exist_ok=True)
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _agora():
    return datetime.datetime.now(datetime.timezone.utc)


def _quando(s):
    try:
        d = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None


def _sse_ou_json(txt):
    txt = txt.strip()
    if txt.startswith("{"):
        return json.loads(txt)
    for ln in txt.splitlines():
        if ln.startswith("data:") and ln[5:].strip().startswith("{"):
            return json.loads(ln[5:].strip())
    return {}


def _post(corpo, key, sessao=None):
    h = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
         "Accept": "application/json, text/event-stream"}
    if sessao:
        h["Mcp-Session-Id"] = sessao
    req = urllib.request.Request(MCP, data=json.dumps(corpo).encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.headers.get("Mcp-Session-Id"), _sse_ou_json(r.read().decode("utf-8", "replace"))


def windsor_acao(key, connector, action, account, params):
    """Executa uma acao de escrita no Windsor (MCP). Levanta RuntimeError se falhar."""
    sid, r = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "sertaneja-comentarios", "version": "1"}}}, key)
    try:
        _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, key, sid)
    except Exception:
        pass
    _, r = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "execute_action", "arguments": {
        "connector": connector, "action": action, "account": account, "params": params}}}, key, sid)
    if r.get("error"):
        raise RuntimeError("MCP: " + str(r["error"])[:300])
    res = r.get("result", {})
    txt = " ".join(c.get("text", "") for c in res.get("content", []) if isinstance(c, dict))
    if res.get("isError") or '"error"' in txt[:60].lower() or txt.lower().startswith("error"):
        raise RuntimeError("Windsor: " + txt[:300])
    return txt


def windsor_ler(key, connector, fields, dias=30, account=None, extras_rodizio=None, periodo_fixo=False):
    """Le dados pelo MCP do Windsor (get_data), que traz dados mais novos que a API REST
    (a REST chegou a devolver copia de dias atras). Repete enquanto o Windsor disser 'pending'."""
    sid, _ = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "sertaneja-comentarios", "version": "1"}}}, key)
    try:
        _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, key, sid)
    except Exception:
        pass
    hoje = _agora().date()
    # O Windsor guarda copia por periodo pedido: um periodo um pouco diferente a cada meia hora
    # (de 3 a 30 dias, repete so depois de 14 h) obriga a buscar dados novos em vez de copia velha.
    # O plano do Windsor so le os ultimos 30 dias, por isso o maximo e 30.
    meia_hora = int(time.time() // 1800)
    volta = 3 + meia_hora % 28
    if periodo_fixo:  # TikTok: o periodo escolhe os VIDEOS pela data de postagem, entao sempre 30 dias
        volta = dias
    # A copia do Windsor e guardada pela lista de campos: trocar alguns campos extras a cada meia hora
    # (32 combinacoes, repete so depois de 16 h) faz o Windsor buscar os dados de novo.
    extras = [c for i, c in enumerate(extras_rodizio or []) if (meia_hora >> i) & 1]
    args = {"connector": connector, "fields": list(fields) + [c for c in extras if c not in fields],
            "date_from": (hoje - datetime.timedelta(days=min(volta, dias))).isoformat(), "date_to": hoje.isoformat()}
    if account:
        args["accounts"] = [account]
    for _ in range(8):
        _, r = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_data", "arguments": args}}, key, sid)
        if r.get("error"):
            raise RuntimeError("MCP get_data: " + str(r["error"])[:300])
        res = r.get("result", {})
        dados = res.get("structuredContent")
        if not isinstance(dados, dict):
            txt = " ".join(c.get("text", "") for c in res.get("content", []) if isinstance(c, dict))
            if res.get("isError"):
                raise RuntimeError("MCP get_data: " + txt[:300])
            try:
                dados = json.loads(txt)
            except Exception:
                raise RuntimeError("MCP get_data sem JSON: " + txt[:300])
        if isinstance(dados.get("result"), dict):
            dados = dados["result"]
        if dados.get("error"):
            raise RuntimeError("MCP get_data: " + str(dados["error"])[:300])
        if dados.get("status") == "pending":
            time.sleep(min(int(dados.get("poll_after_seconds") or 20), 30))
            continue
        print("Windsor (MCP): periodo", args["date_from"], "a", args["date_to"], "| copia de", dados.get("cache_age") or "agora")
        return dados.get("data") or []
    raise RuntimeError("MCP get_data: dados ainda sendo gerados (pending)")


def com_convite(texto, seed, limite=None, recentes=()):
    """Pedido dela (18/12/2026): toda resposta tambem convida a seguir o perfil. Frase variada;
    se a rede limita o tamanho (TikTok: 150), usa a versao curta ou nenhuma."""
    if not texto or re.search(r"\bsegu\w*\s+(a gente|o (nosso )?perfil|a sertaneja)|\bseguir\b", texto, re.I):
        return texto
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "respostas.json")))
    except Exception:
        return texto
    rnd = random.Random("seguir:" + str(seed))
    for chave in ("seguir", "seguir_curto"):
        lista = d.get(chave) or []
        cabem = [c for c in lista if not limite or len(texto) + 1 + len(c) <= limite]
        livres = [c for c in cabem if not any(c in r for r in recentes)] or cabem
        if livres:
            return texto + " " + rnd.choice(livres)
    return texto


def escolher(tipo, seed, link, recentes, limite=None):
    """Escolhe uma variacao que nao repita as ultimas respostas (e junta o convite para seguir)."""
    try:
        lista = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "respostas.json")))[tipo]
    except Exception:
        return None
    rec = list(recentes)
    cand = [t.replace("{VITRINE}", link).replace("{LINK}", link) for t in lista]
    livres = [t for t in cand if not any(r.startswith(t) for r in rec)] or cand
    return com_convite(random.Random(str(seed)).choice(livres), seed, limite, rec[-12:])


URL = re.compile(r"https?://[^\s<>\"')]+", re.I)


def link_do_texto(texto):
    """Primeiro link do texto do post (o link do produto). None se o post nao tiver link."""
    m = URL.search(texto or "")
    return m.group(0).rstrip(".,;!") if m else None


def modo_link_produto(cfg):
    """Plano de cliques (pedido dela em 18/12/2026, valendo a partir de 18/12): quem pede o link
    recebe o link do PRODUTO do post (no Instagram por mensagem direta), uma vez por pessoa na vida."""
    desde = cfg.get("link_produto_desde")
    return bool(desde) and _agora() >= desde


def rodar(cfg):
    """cfg: nome, rede, eu, link, linhas (lista de dicts id/autor/texto/pai/video/ts), seen, resp, enviar(linha, texto)."""
    seen = set(carregar(cfg["seen"], []))
    primeira = not os.path.exists(cfg["seen"])
    resp = carregar(cfg["resp"], [])
    ja = {x["comment_id"] for x in resp}
    respondidos_por_pai = {l["pai"] for l in cfg["linhas"] if l["pai"] and (l["autor"] or "").lower() == cfg["eu"]}
    novos = []
    for l in cfg["linhas"]:
        cid = l["id"]
        if not cid or l["pai"] or cid in seen:
            continue
        seen.add(cid)
        if primeira or (l["autor"] or "").lower() == cfg["eu"] or cid in ja or cid in respondidos_por_pai:
            continue
        novos.append(l)
    salvar(cfg["seen"], sorted(seen))
    if primeira:
        tg(f"✅ Respostas automáticas do {cfg['rede']} ativadas. {len(seen)} comentários existentes marcados como já vistos.")
        return
    limite = _agora() - datetime.timedelta(hours=24)
    recentes_autores = {(x.get("autor") or "").lower() for x in resp if (_quando(x.get("em")) or limite) > limite}
    recentes_txt = [x.get("resposta", "") for x in resp[-12:]]
    novos.sort(key=lambda l: l["ts"] or "", reverse=True)
    autores_rodada, feitas = set(), 0
    novo_modo = modo_link_produto(cfg)
    ja_na_vida = {(x.get("autor") or "").lower() for x in resp}
    for l in novos:
        tipo, _ = classify(l["texto"] or "", l["id"])
        a = (l["autor"] or "").lower()
        link = f"{cfg['url_post']}".format(video=l.get("video", ""))
        linhas = [f"💬 Novo comentário no {cfg['rede']} ({tipo})", f"{l['autor']}: {(l['texto'] or '')[:500]}", link]
        texto, canal = None, "comentario"
        if tipo in ("spam", "negativo"):
            linhas.append("Sem resposta automática (spam ou reclamação): veja você.")
        elif a in autores_rodada or a in recentes_autores:
            linhas.append("Não respondi: esta pessoa já recebeu resposta nas últimas 24 h ou nesta rodada.")
        elif feitas >= MAX_POR_RODADA:
            linhas.append("Não respondi nesta rodada (limite de 3). Veja você.")
        elif novo_modo and a in ja_na_vida:
            linhas.append("Não respondi: esta pessoa já recebeu resposta antes (regra: uma vez por pessoa).")
        else:
            prod = None
            if novo_modo:  # banco de links (data/produtos_links.json): produto do post na rede certa
                if cfg.get("rede_codigo"):
                    tp = (cfg.get("texto_do_post") or {}).get(l.get("video")) or ""
                    prod = achar_link(cfg["rede_codigo"], tp, l["texto"] or "")
                prod = prod or (cfg.get("link_do_post") or {}).get(l.get("video"))
            if novo_modo and tipo in ("pedido", "pergunta") and (prod or cfg.get("enviar_direto")):
                canal = "direct" if cfg.get("enviar_direto") else "comentario"
                chave = ("direto" if prod else "direto_vitrine") if canal == "direct" else cfg.get("chave_produto", "pedido_produto")
                texto = escolher(chave, l["id"], prod or cfg.get("link_direto") or cfg["link"], recentes_txt, cfg.get("limite"))
            else:
                texto = escolher(tipo, l["id"], cfg["link"], recentes_txt, cfg.get("limite"))
            if not texto:
                linhas.append("Sem resposta segura: veja você.")
        if texto:
            autores_rodada.add(a); feitas += 1; ja_na_vida.add(a)
            resp.append({"comment_id": l["id"], "autor": l["autor"], "em": _agora().strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "resposta": texto, "canal": canal})
            salvar(cfg["resp"], resp)  # registra ANTES: nunca responde duas vezes
            recentes_txt.append(texto)
            try:
                if canal == "direct":
                    cfg["enviar_direto"](l, texto)
                    linhas.append("✅ Mandei o link por mensagem direta: " + texto)
                else:
                    cfg["enviar"](l, texto)
                    linhas.append("✅ Respondi: " + texto)
            except Exception as e:
                linhas.append(f"⚠️ Não consegui responder ({str(e)[:200]}). Sugestão: {texto}")
        tg("\n".join(linhas))
        time.sleep(1)
    print("novos:", len(novos), "respondidos:", feitas)


if __name__ == "__main__":  # teste de conexao: lista as acoes de comentario do Windsor (nao envia nada)
    key = os.environ.get("WINDSOR_API_KEY", "")
    sid, _ = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "teste", "version": "1"}}}, key)
    try:
        _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, key, sid)
    except Exception:
        pass
    for con in ("instagram", "tiktok_organic"):
        _, r = _post({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_actions", "arguments": {"connector": con}}}, key, sid)
        txt = " ".join(c.get("text", "") for c in r.get("result", {}).get("content", []) if isinstance(c, dict))
        i = txt.find("reply_to_comment")
        print(con, "->", "reply_to_comment ENCONTRADA" if i >= 0 else "reply_to_comment NAO encontrada", "|", txt[max(i, 0):max(i, 0) + 400].replace("\n", " "))
