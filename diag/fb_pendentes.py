#!/usr/bin/env python3
"""Diagnostico SO LEITURA: comentarios do Facebook desde 20/12 e se ja tem resposta.
O log do GitHub e publico: imprime so IDs, datas e contagens (nada de nomes ou textos de pessoas)."""
import os, json, urllib.request, urllib.parse, urllib.error
TOKEN = os.environ["INSTAGRAM_TOKEN"]; PAG = "117982394610140"; G = "https://graph.facebook.com/v21.0/"
DESDE = "2026-12-20"
def get(path, tk=None, **p):
    p["access_token"] = tk or TOKEN
    try:
        with urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        try: m = json.load(e).get("error", {})
        except Exception: m = {}
        return {"ERRO": f"{e.code} {m.get('message','')[:160]}"}
tk = get(PAG, fields="access_token").get("access_token")
resp = {x["comment_id"] for x in json.load(open("data/facebook_respondidos.json"))}
vistos = set(json.load(open("data/facebook_comentarios_vistos.json")))
anuncios = [a["id"] for a in json.load(open("data/facebook_anuncios.json"))["anuncios"]]
alvos = {}
for nome, path in (("posts", PAG + "/posts"), ("video_reels", PAG + "/video_reels"), ("videos", PAG + "/videos")):
    r = get(path, tk, limit=100, fields="id,created_time,updated_time")
    if "ERRO" not in r and r.get("paging", {}).get("next"):
        try:
            with urllib.request.urlopen(r["paging"]["next"], timeout=30) as rr: r["data"] += json.load(rr).get("data", [])
        except Exception as e: print("pagina 2 falhou", str(e)[:80])
    if "ERRO" in r: print(nome, r["ERRO"]); continue
    d = r.get("data", [])
    novos = d  # todos os itens (comentario novo pode estar em post antigo)
    print(f"{nome}: {len(d)} itens, {len(novos)} desde {DESDE}; posicao do 30o item: {d[29]['created_time'] if len(d) > 29 else '-'}")
    for x in novos:
        alvos.setdefault(x["id"], (nome, x["created_time"]))
for a in anuncios:
    alvos.setdefault(a, ("anuncio", "-"))
for oid, (nome, quando) in sorted(alvos.items(), key=lambda k: k[1][1]):
    c = get(oid + "/comments", tk, filter="toplevel", limit=100, fields="id,created_time,from,comments.limit(25){from}")
    if "ERRO" in c:
        print(f"  {nome} {oid[-8:]} {quando[:16]}: erro {c['ERRO'][:90]}"); continue
    cs = [x for x in c.get("data", []) if (x.get("created_time") or "") >= DESDE]
    if not cs: continue
    print(f"  {nome} {oid} {quando[:16]}: {len(cs)} comentario(s)")
    for x in cs:
        da_pag = (x.get("from") or {}).get("id") == PAG
        respondeu = any((r.get("from") or {}).get("id") == PAG for r in (x.get("comments") or {}).get("data", []))
        print(f"     {x['id']} {x.get('created_time','')[:16]} pagina={da_pag} resposta_da_pagina={respondeu} "
              f"no_registro={x['id'] in resp} visto={x['id'] in vistos}")
