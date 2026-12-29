#!/usr/bin/env python3
"""Diagnostico SO LEITURA de um comentario do Facebook (imprime so o texto do NOSSO post e o tamanho do comentario)."""
import os, json, sys, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, ".")
TOKEN = os.environ["INSTAGRAM_TOKEN"]; PAG = "117982394610140"; G = "https://graph.facebook.com/v21.0/"
def get(path, tk=None, **p):
    p["access_token"] = tk or TOKEN
    try:
        with urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        try: m = json.load(e).get("error", {})
        except Exception: m = {}
        return {"ERRO": f"{e.code} {m.get('message','')[:160]}"}
tk = get(PAG, fields="access_token").get("access_token")
post = "1133899619693936"
for oid in (PAG + "_" + post, post):
    o = get(oid, tk, fields="id,message,created_time,permalink_url")
    print(oid, "->", o.get("ERRO") or json.dumps({k: o.get(k) for k in ("message", "created_time")}, ensure_ascii=False))
c = get(PAG + "_" + post + "/comments", tk, filter="toplevel", fields="id,message,created_time")
for x in c.get("data", []):
    print("comentario", x["id"][-8:], x.get("created_time"), "texto:", repr((x.get("message") or "")[:30]))
from produtos import achar_link
o = get(PAG + "_" + post, tk, fields="message")
print("achar_link fb:", achar_link("fb", o.get("message") or "", "Eu quero"))
