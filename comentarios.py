#!/usr/bin/env python3
"""Monitor de comentarios do YouTube (Sertaneja Chic).
Etapa 1: le comentarios novos (chave de API) e avisa no Telegram com resposta sugerida.
Etapa 2: se AUTO_REPLY=true e houver credenciais OAuth, publica a resposta."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

KEY = os.environ.get("YOUTUBE_API_KEY", "")
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
AUTO = os.environ.get("AUTO_REPLY", "false").lower() == "true"
CID = os.environ.get("YT_CLIENT_ID", "")
CSEC = os.environ.get("YT_CLIENT_SECRET", "")
RTOK = os.environ.get("YT_REFRESH_TOKEN", "")
HANDLE = "SertanejaChic"
VITRINE = "https://sertaneja-tiktok.sertanejachic.workers.dev/go/yt/shopee"  # vitrine da Shopee (pedido dela em 22/12/2026), conta o clique do YouTube
STATE = "data/comentarios_vistos.json"


def http(url, data=None, headers=None, method=None, retry=True):
    """Chamada HTTP. Repete ate 4 vezes (espera 2, 5 e 12 s) em erro passageiro
    (400/429/5xx ou rede), SO quando retry=True. Nunca repetir envios (resposta, Telegram)."""
    esperas = [2, 5, 12] if retry else []
    for i in range(len(esperas) + 1):
        req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            try:
                e.body = e.read().decode("utf-8", "replace")[:400]
            except Exception:
                e.body = ""
            passageiro = e.code in (400, 429) or e.code >= 500
            if i < len(esperas) and passageiro:
                print(f"aviso: HTTP {e.code} em {url.split('?')[0]}, tentando de novo em {esperas[i]}s")
                time.sleep(esperas[i])
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i < len(esperas):
                print(f"aviso: {type(e).__name__} em {url.split('?')[0]}, tentando de novo em {esperas[i]}s")
                time.sleep(esperas[i])
                continue
            raise


def descrever(e):
    """Texto curto do erro, sem chaves: tipo, codigo HTTP e motivo da API."""
    txt = type(e).__name__
    code = getattr(e, "code", "")
    if code:
        txt += f" {code}"
    try:
        err = json.loads(getattr(e, "body", "") or "{}").get("error", {})
        motivo = (err.get("errors") or [{}])[0].get("reason") or err.get("message", "")
        if motivo:
            txt += f" ({str(motivo)[:120]})"
    except Exception:
        pass
    return txt


def executar(nome, fn):
    """Roda o monitor. Falha passageira (1 vez seguida) so vai para o log; o Telegram
    avisa a partir da 2a falha seguida e depois a cada 6 falhas, sem repetir toda hora."""
    arq = f"data/falhas_{nome}.json"
    try:
        n = int(json.load(open(arq)).get("seguidas", 0))
    except Exception:
        n = 0
    try:
        fn()
    except Exception as e:
        motivo = descrever(e)
        n += 1
        os.makedirs("data", exist_ok=True)
        json.dump({"seguidas": n, "ultimo": motivo}, open(arq, "w"))
        print(f"::warning::Monitor {nome} falhou ({n} seguida): {motivo}")
        if n == 2 or (n > 2 and n % 6 == 0):
            tg(f"⚠️ Monitor de comentários ({nome}) falhou {n} vezes seguidas: {motivo}")
        sys.exit(1 if n >= 2 else 0)
    else:
        if n:
            json.dump({"seguidas": 0, "ultimo": ""}, open(arq, "w"))
            if n >= 2:
                tg(f"✅ Monitor de comentários ({nome}) voltou a funcionar.")


def api(path, **params):
    params["key"] = KEY
    return http("https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params))


def tg(text):
    if not (TG_TOKEN and TG_CHAT):
        print(text)
        return
    body = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
    try:
        http(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=body, retry=False)
    except Exception as e:
        print("ERRO Telegram:", type(e).__name__)


SPAM = re.compile(r"http|www\.|sub4sub|inscreva|se inscreve|siga meu|ganhe dinheiro|whatsapp|telegram", re.I)
NEG = re.compile(r"golpe|enganacao|enganação|mentira|péssim|pessim|horrivel|horrível|lixo|nunca chegou|não recomendo|nao recomendo|fraude|processo", re.I)
POS = re.compile(r"amei|ador|lind|top\b|ótim|otim|show|maravilh|perfeit|gostei|parabéns|parabens|fofo|linda|❤|😍|👏", re.I)
PEDIDO = re.compile(r"^\W*(eu\s+|e\s+)?(quero\s+|queria\s+|vou\s+querer\s+)?(o\s+|a\s+|n[º°o]?\s*|numero\s+|número\s+)?[1-9](\s*(e|,|ou)\s*(o\s+|a\s+)?[1-9])*\W*(por\s+favor|pf|pfv|obrigad[ao])?\W*$|\bquero\b|\bmanda\b|\bme\s+envia|\bpasse?\s+o\s+link|^\W*(o\s+|um\s+)?kit\W*$", re.I)
MARCA = re.compile(r"@[\w.]{3,}|me marcar|vou me marcar|trabalho com|\bfa[cç]o\b|meu insta|minha loja|meu neg[oó]cio|empreend", re.I)
ASK = re.compile(r"\?|onde|link|comprar|compra|tem em|qual|como |quanto|valor|pre[cç]o|frete", re.I)


def _variacao(tipo, seed):
    try:
        lista = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "respostas.json")))[tipo]
    except Exception:
        return None
    i = sum(ord(c) for c in str(seed)) % len(lista)
    return lista[i].replace("{VITRINE}", VITRINE)


def classify(text, seed=""):
    t = text.strip()
    if SPAM.search(t):
        return "spam", None
    if NEG.search(t):
        return "negativo", None
    if MARCA.search(t) and not re.search(r"\?", t):
        return "marcacao", _variacao("marcacao", seed)
    if PEDIDO.search(t):
        return "pedido", _variacao("pedido", seed)
    if ASK.search(t):
        return "pergunta", _variacao("pergunta", seed)
    if POS.search(t):
        return "elogio", _variacao("elogio", seed)
    return "outro", _variacao("outro", seed)


def access_token():
    body = urllib.parse.urlencode({"client_id": CID, "client_secret": CSEC, "refresh_token": RTOK,
                                   "grant_type": "refresh_token"}).encode()
    return http("https://oauth2.googleapis.com/token", data=body)["access_token"]


def reply(parent, text, token):
    payload = json.dumps({"snippet": {"parentId": parent, "textOriginal": text}}).encode()
    http("https://www.googleapis.com/youtube/v3/comments?part=snippet", data=payload, method="POST", retry=False,
         headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})


def main():
    first_run = not os.path.exists(STATE)
    seen = set(json.load(open(STATE))) if not first_run else set()
    ch = api("channels", part="contentDetails", forHandle=HANDLE)["items"][0]
    chan_id = ch["id"]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids = api("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50)["items"]
    novos = []
    textos_canal = {}  # video -> textos dos comentarios do proprio canal (onde vai o link do produto)
    for v in vids:
        vid = v["contentDetails"]["videoId"]
        try:
            th = api("commentThreads", part="snippet,replies", videoId=vid, maxResults=50, order="time", textFormat="plainText")
        except Exception as e:
            code = getattr(e, "code", "")
            if code in (400, 403, 404):  # video sem comentarios, desativados, privado ou em processamento
                print(f"aviso: video {vid} ignorado nesta rodada: {descrever(e)}")
                continue
            raise
        for it in th.get("items", []):
            top = it["snippet"]["topLevelComment"]
            cid = top["id"]
            sn = top["snippet"]
            author = sn.get("authorChannelId", {}).get("value")
            if author == chan_id:  # comentario nosso (1o comentario com o link do produto)
                textos_canal.setdefault(vid, []).append(sn.get("textOriginal") or sn.get("textDisplay") or "")
                continue
            if cid in seen:
                continue
            replied = any(r["snippet"].get("authorChannelId", {}).get("value") == chan_id
                          for r in it.get("replies", {}).get("comments", []))
            seen.add(cid)
            if replied or first_run:
                continue
            novos.append((vid, cid, sn.get("authorDisplayName", "?"), sn.get("textDisplay", "")))
    os.makedirs("data", exist_ok=True)
    json.dump(sorted(seen), open(STATE, "w"))
    if first_run:
        tg(f"✅ Monitor de comentários do YouTube ativado. {len(seen)} comentários existentes marcados como já vistos. "
           f"Modo: {'RESPONDE SOZINHO' if AUTO else 'só avisa (sem publicar)'}.")
        return
    token = None
    from auto_comentarios import carregar, salvar, escolher, com_convite, _quando, _agora, _parece_pedido, link_produto_do_post
    import datetime
    RESP = "data/youtube_respondidos.json"
    reg = carregar(RESP, [])
    ja = {x["comment_id"] for x in reg}
    # Pedido dela (18/12/2026): quem pede o link recebe o link do PRODUTO do video (banco de links).
    # Pedido dela (21/12/2026): UMA resposta por comentario, mesmo que a pessoa comente varias vezes no dia;
    # nunca duas no mesmo comentario. No YouTube o link no comentario nao e clicavel: o texto pede para copiar.
    novo_modo = _agora() >= datetime.datetime(2026, 12, 18, 3, 0, tzinfo=datetime.timezone.utc)
    from produtos import achar_link
    textos_video = {}

    def texto_do_video(vid):
        if vid not in textos_video:
            try:
                sn = api("videos", part="snippet", id=vid)["items"][0]["snippet"]
                textos_video[vid] = (sn.get("title") or "") + "\n" + (sn.get("description") or "")
                textos_video[vid] += "\n" + "\n".join(textos_canal.get(vid, []))
            except Exception as e:
                print("aviso: nao li o titulo do video", vid, descrever(e)); textos_video[vid] = "\n".join(textos_canal.get(vid, []))
        return textos_video[vid]

    feitas, adiados = 0, []
    for vid, cid, nome, texto in novos:
        if AUTO and feitas >= 10:
            adiados.append(cid)  # passou do limite da rodada: fica para a proxima (nao se perde)
            continue
        tipo, resp = classify(texto, cid)
        if tipo in ("outro", "elogio") and _parece_pedido(texto, texto_do_video(vid)):
            tipo = "pedido"
        evitar = [x.get("resposta", "") for x in reg[-12:]] + [x.get("resposta", "") for x in reg if (x.get("autor") or "").lower() == nome.lower()]
        if resp and cid in ja:
            resp = None  # nunca responde duas vezes o mesmo comentario
        elif resp:
            prod = None
            if novo_modo and tipo in ("pedido", "pergunta"):  # 1o o link que o proprio video divulga, depois o banco
                prod = link_produto_do_post(texto_do_video(vid)) or achar_link("yt", texto_do_video(vid), texto)
            if prod:
                resp = escolher("pedido_produto_copiar", cid, prod, evitar) or resp
            else:
                resp = escolher(tipo, cid, VITRINE, evitar) or resp
            resp = com_convite(resp, cid, None, evitar)
        link = f"https://www.youtube.com/watch?v={vid}&lc={cid}"
        linhas = [f"💬 Novo comentário ({tipo})", f"{nome}: {texto[:500]}", link]
        if resp and AUTO and CID and CSEC and RTOK:
            try:
                token = token or access_token()
                feitas += 1
                reg.append({"comment_id": cid, "autor": nome, "em": _agora().strftime("%Y-%m-%dT%H:%M:%SZ"), "resposta": resp})
                salvar(RESP, reg)  # registra antes de responder
                reply(cid, resp, token)
                linhas.append("✅ Respondi: " + resp)
            except Exception as e:
                det = type(e).__name__
                if hasattr(e, "code"):
                    try:
                        det += f" {e.code}: " + e.read().decode()[:300].replace("\n", " ")
                    except Exception:
                        det += f" {e.code}"
                token = None
                linhas.append(f"⚠️ Não consegui responder ({det}). Sugestão: {resp}")
        elif resp:
            linhas.append("Resposta sugerida: " + resp)
        else:
            linhas.append("Sem resposta automática: veja e responda você.")
        tg("\n".join(linhas))
        time.sleep(1)
    if adiados:
        seen -= set(adiados)
        json.dump(sorted(seen), open(STATE, "w"))
    print("novos:", len(novos), "respondidos:", feitas, "| ficaram para a proxima rodada:", len(adiados))


if __name__ == "__main__":
    executar("youtube", main)
