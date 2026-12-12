#!/usr/bin/env python3
"""Respostas automaticas do Instagram (Sertaneja Chic), via Windsor.ai (leitura REST, resposta MCP)."""
import os, urllib.parse
from comentarios import tg, http, executar
from auto_comentarios import rodar, windsor_acao

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "17841475618083089"
FIELDS = ["date", "comment_id", "comment_text", "comment_username", "comment_parent_id", "comment_timestamp", "media_id"]


TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
G = "https://graph.facebook.com/v21.0/"


def ler_direto():
    """Le os comentarios direto na API da Meta (sem atraso do Windsor). Devolve [] se falhar."""
    if not TOKEN:
        return []
    def get(path, **p):
        p["access_token"] = TOKEN
        return http(G + path + "?" + urllib.parse.urlencode(p))
    linhas = []
    try:
        posts = get(CONTA + "/media", fields="id,timestamp", limit=25).get("data", [])
        for po in posts:
            cs = get(po["id"] + "/comments", limit=50,
                     fields="id,text,username,timestamp,replies{id,username}").get("data", [])
            for c in cs:
                linhas.append({"id": c["id"], "autor": c.get("username"), "texto": c.get("text", ""), "pai": None,
                               "video": po["id"], "ts": c.get("timestamp", "")})
                for r in (c.get("replies") or {}).get("data", []):
                    linhas.append({"id": r["id"], "autor": r.get("username"), "texto": "", "pai": c["id"],
                                   "video": po["id"], "ts": ""})
    except Exception as e:
        print("Leitura direta falhou, usando o Windsor:", str(e)[:200])
        return []
    print("leitura direta (Meta): posts", len(posts), "linhas", len(linhas))
    return linhas


def ler_windsor():
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_7d", "fields": ",".join(FIELDS)})
    rows = http("https://connectors.windsor.ai/instagram?" + q).get("data", [])
    return [{"id": r.get("comment_id"), "autor": r.get("comment_username"), "texto": r.get("comment_text"),
             "pai": r.get("comment_parent_id"), "video": r.get("media_id"), "ts": r.get("comment_timestamp") or ""} for r in rows]


def main():
    if not KEY:
        tg("⚠️ Respostas do Instagram: falta o segredo WINDSOR_API_KEY no GitHub.")
        return
    linhas = ler_direto() or ler_windsor()
    # Comentário com mais de 36 h não recebe resposta automática (evita responder velharia na 1ª leitura direta).
    import datetime, json
    lim = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=36)
    vistos = set(json.load(open("data/instagram_comentarios_vistos.json"))) if os.path.exists("data/instagram_comentarios_vistos.json") else None
    velhos = []
    for l in linhas:
        try:
            t = datetime.datetime.fromisoformat(str(l["ts"]).replace("Z", "+00:00").replace("+0000", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        if not l["pai"] and t < lim:
            velhos.append(l)
    if vistos is not None and velhos:
        vistos |= {l["id"] for l in velhos if l["id"]}
        json.dump(sorted(vistos), open("data/instagram_comentarios_vistos.json", "w"), ensure_ascii=False, indent=1)
        ids = {l["id"] for l in velhos}
        linhas = [l for l in linhas if l["id"] not in ids]
    rodar({"nome": "instagram", "rede": "Instagram", "eu": "sertanejachic", "link": "https://tinyurl.com/sertanejachic-igc",
           "linhas": linhas, "seen": "data/instagram_comentarios_vistos.json", "resp": "data/instagram_respondidos.json",
           "url_post": "https://www.instagram.com/sertanejachic/",
           "enviar": lambda l, t: windsor_acao(KEY, "instagram", "reply_to_comment", CONTA,
                                               {"comment_id": l["id"], "message": t})})


if __name__ == "__main__":
    executar("instagram", main)
