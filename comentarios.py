#!/usr/bin/env python3
"""Monitor de comentarios do YouTube (Sertaneja Chic).
Etapa 1: le comentarios novos (chave de API) e avisa no Telegram com resposta sugerida.
Etapa 2: se AUTO_REPLY=true e houver credenciais OAuth, publica a resposta."""
import json, os, re, sys, time, urllib.parse, urllib.request

KEY = os.environ.get("YOUTUBE_API_KEY", "")
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
AUTO = os.environ.get("AUTO_REPLY", "false").lower() == "true"
CID = os.environ.get("YT_CLIENT_ID", "")
CSEC = os.environ.get("YT_CLIENT_SECRET", "")
RTOK = os.environ.get("YT_REFRESH_TOKEN", "")
HANDLE = "SertanejaChic"
VITRINE = "https://tinyurl.com/VitrineSertaneja"
STATE = "data/comentarios_vistos.json"


def http(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode() or "{}")


def api(path, **params):
    params["key"] = KEY
    return http("https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params))


def tg(text):
    if not (TG_TOKEN and TG_CHAT):
        print(text)
        return
    body = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
    try:
        http(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=body)
    except Exception as e:
        print("ERRO Telegram:", type(e).__name__)


SPAM = re.compile(r"http|www\.|sub4sub|inscreva|se inscreve|siga meu|ganhe dinheiro|whatsapp|telegram", re.I)
NEG = re.compile(r"golpe|enganacao|enganação|mentira|péssim|pessim|horrivel|horrível|lixo|nunca chegou|não recomendo|nao recomendo|fraude|processo", re.I)
POS = re.compile(r"amei|ador|lind|top\b|ótim|otim|show|maravilh|perfeit|gostei|parabéns|parabens|fofo|linda|❤|😍|👏", re.I)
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
    http("https://www.googleapis.com/youtube/v3/comments?part=snippet", data=payload, method="POST",
         headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})


def main():
    first_run = not os.path.exists(STATE)
    seen = set(json.load(open(STATE))) if not first_run else set()
    ch = api("channels", part="contentDetails", forHandle=HANDLE)["items"][0]
    chan_id = ch["id"]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids = api("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50)["items"]
    novos = []
    for v in vids:
        vid = v["contentDetails"]["videoId"]
        try:
            th = api("commentThreads", part="snippet,replies", videoId=vid, maxResults=50, order="time", textFormat="plainText")
        except Exception as e:
            code = getattr(e, "code", "")
            if code == 403:  # comentarios desativados no video
                continue
            raise
        for it in th.get("items", []):
            top = it["snippet"]["topLevelComment"]
            cid = top["id"]
            sn = top["snippet"]
            author = sn.get("authorChannelId", {}).get("value")
            if author == chan_id or cid in seen:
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
    for vid, cid, nome, texto in novos:
        tipo, resp = classify(texto, cid)
        link = f"https://www.youtube.com/watch?v={vid}&lc={cid}"
        linhas = [f"💬 Novo comentário ({tipo})", f"{nome}: {texto[:500]}", link]
        if resp and AUTO and CID and CSEC and RTOK:
            try:
                token = token or access_token()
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
    print("novos:", len(novos))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        msg = f"⚠️ Monitor de comentários falhou: {type(e).__name__} {getattr(e, 'code', '')}"
        tg(msg)
        print(msg)
        sys.exit(1)
