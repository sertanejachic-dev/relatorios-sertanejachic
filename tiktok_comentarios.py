#!/usr/bin/env python3
"""Monitor de comentarios do TikTok (Sertaneja Chic), via API do Windsor.ai.
So avisa no Telegram (nao publica respostas)."""
import json, os, sys, time, urllib.parse
from comentarios import classify, tg, http

KEY = os.environ.get("WINDSOR_API_KEY", "")
STATE = "data/tiktok_comentarios_vistos.json"
EU = "sertanejachic"
FIELDS = ["date", "comment_id", "comment_video_id", "comment_username", "comment_text",
          "comment_parent_id", "comment_visibility"]


def buscar():
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_30d", "fields": ",".join(FIELDS)})
    d = http("https://connectors.windsor.ai/tiktok_organic?" + q)
    return d.get("data", [])


def main():
    if not KEY:
        tg("⚠️ Monitor do TikTok: falta o segredo WINDSOR_API_KEY no GitHub.")
        return
    first = not os.path.exists(STATE)
    seen = set(json.load(open(STATE))) if not first else set()
    novos = []
    for r in buscar():
        cid = r.get("comment_id")
        if not cid or r.get("comment_parent_id"):
            continue
        if cid in seen:
            continue
        seen.add(cid)
        if first or (r.get("comment_username") or "").lower() == EU:
            continue
        novos.append(r)
    os.makedirs("data", exist_ok=True)
    json.dump(sorted(seen), open(STATE, "w"))
    if first:
        tg(f"✅ Monitor de comentários do TikTok ativado. {len(seen)} comentários existentes marcados como já vistos. "
           "Modo: só avisa (sem publicar).")
        return
    for r in novos:
        texto = r.get("comment_text") or ""
        tipo, resp = classify(texto, r.get("comment_id"))
        link = f"https://www.tiktok.com/@{EU}/video/{r.get('comment_video_id')}"
        linhas = [f"💬 Novo comentário no TikTok ({tipo})", f"{r.get('comment_username')}: {texto[:500]}", link]
        linhas.append("Resposta sugerida: " + resp if resp else "Sem resposta automática: veja e responda você.")
        tg("\n".join(linhas))
        time.sleep(1)
    print("novos:", len(novos))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        msg = f"⚠️ Monitor do TikTok falhou: {type(e).__name__} {getattr(e, 'code', '')}"
        tg(msg)
        print(msg)
        sys.exit(1)
