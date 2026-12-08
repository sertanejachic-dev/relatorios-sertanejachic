#!/usr/bin/env python3
"""Teste de leitura da API oficial da Meta (sem enviar nada, sem mostrar o token)."""
import os, json, urllib.request, urllib.parse, urllib.error

TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
CONTA = "17841475618083089"
G = "https://graph.facebook.com/v21.0/"


def get(path, **p):
    p["access_token"] = TOKEN
    try:
        with urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(p), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = json.load(e).get("error", {})
        return {"erro": msg.get("message", str(e.code))}


if not TOKEN:
    raise SystemExit("Falta o segredo INSTAGRAM_TOKEN")
print("Perfil:", get(CONTA, fields="username,followers_count,media_count"))
m = get(CONTA + "/media", fields="id,comments_count,timestamp", limit=5)
print("Últimos posts:", [(x["id"][-4:], x.get("comments_count")) for x in m.get("data", [])] or m)
if m.get("data"):
    c = get(m["data"][0]["id"] + "/comments", fields="id,username,text", limit=3)
    print("Comentários lidos no último post:", len(c.get("data", [])) if "data" in c else c)
