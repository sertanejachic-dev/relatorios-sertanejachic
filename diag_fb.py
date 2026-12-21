#!/usr/bin/env python3
"""Diagnostico SO LEITURA dos comentarios do Facebook. Imprime so contagens (o log e publico)."""
import os, json, urllib.request, urllib.parse, urllib.error
TOKEN = os.environ["INSTAGRAM_TOKEN"]; PAG = "117982394610140"; G = "https://graph.facebook.com/v21.0/"
def get(path, tk=None, **p):
    p["access_token"] = tk or TOKEN
    try:
        with urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        try: m = json.load(e).get("error", {})
        except Exception: m = {}
        return {"ERRO": f"{e.code} {m.get('code')} {m.get('message','')[:160]}"}
pm = get("me/permissions")
print("granted:", sorted(x["permission"] for x in pm.get("data", []) if x.get("status") == "granted"))
print("outros:", sorted((x["permission"], x.get("status")) for x in pm.get("data", []) if x.get("status") != "granted"))
tk = get(PAG, fields="access_token").get("access_token")
print("token da pagina:", bool(tk))
print("tasks:", get("me/accounts", fields="id,tasks").get("data") if True else "")
for nome, path, extra in [("posts", PAG + "/posts", {}), ("feed", PAG + "/feed", {}), ("published_posts", PAG + "/published_posts", {}),
                          ("video_reels", PAG + "/video_reels", {}), ("ads_posts", PAG + "/ads_posts", {"include_inline_create": "true"}), ("tagged", PAG + "/tagged", {}), ("videos", PAG + "/videos", {})]:
    r = get(path, tk, limit=100, fields="id,created_time,comments.filter(stream).summary(true).limit(0),reactions.summary(true).limit(0)", **extra)
    if "ERRO" in r: print(nome, r["ERRO"]); continue
    d = r.get("data", [])
    tot = sum((x.get("comments") or {}).get("summary", {}).get("total_count", 0) for x in d)
    rea = sum((x.get("reactions") or {}).get("summary", {}).get("total_count", 0) for x in d)
    print(f"{nome}: {len(d)} itens, comentarios (summary) = {tot}, reacoes = {rea}, mais novo {d[0].get('created_time') if d else '-'}, mais velho {d[-1].get('created_time') if d else '-'}")
    for x in d[:100]:
        n = (x.get("comments") or {}).get("summary", {}).get("total_count", 0)
        if n:
            for filt in ("toplevel", "stream"):
                c = get(x["id"] + "/comments", tk, filter=filt, limit=100, fields="id,created_time,from,parent")
                if "ERRO" in c: print("  ", x["id"][-6:], filt, c["ERRO"]); continue
                cs = c.get("data", [])
                print(f"   {x['id'][-6:]} summary={n} {filt}: lidos={len(cs)} com_from={sum(1 for y in cs if y.get('from'))} da_pagina={sum(1 for y in cs if (y.get('from') or {}).get('id')==PAG)}")
            if nome == "video_reels" or nome == "videos":
                pass

a = get("app", fields="id,name")
print("app:", "ok" if a.get("id") else a)
d = get("debug_token", input_token=TOKEN)
dd = d.get("data", {})
print("token tipo:", dd.get("type"), "valido:", dd.get("is_valid"), "expira:", dd.get("expires_at"), "dados ate:", dd.get("data_access_expires_at"))
print("--- posts de anuncio ---")
for pid in ("1133232666418436", "1132237423184627"):
    for oid in (PAG + "_" + pid, pid):
        c = get(oid + "/comments", tk, filter="toplevel", limit=100, fields="id,created_time,from,comment_count")
        print(oid[-22:], "comments:", c.get("ERRO") or f"{len(c.get('data', []))} lidos, com_from={sum(1 for y in c.get('data', []) if y.get('from'))}")
        o = get(oid, tk, fields="id,is_published,created_time,message")
        print("   objeto:", o.get("ERRO") or f"is_published={o.get('is_published')} tem_texto={bool(o.get('message'))}")
for nome, path, extra in [("promotable_posts", PAG + "/promotable_posts", {"is_published": "false"}), ("ads_posts", PAG + "/ads_posts", {}),
                          ("promotable_all", PAG + "/promotable_posts", {})]:
    r = get(path, tk, limit=50, fields="id,created_time,is_published,comments.summary(true).limit(0)", **extra)
    if "ERRO" in r: print(nome, r["ERRO"]); continue
    d = r.get("data", [])
    print(nome, len(d), "itens; nao publicados:", sum(1 for x in d if x.get("is_published") is False),
          "; com comentario:", sum(1 for x in d if (x.get("comments") or {}).get("summary", {}).get("total_count")),
          "; ids alvo presentes:", [x["id"][-16:] for x in d if x["id"].endswith(("1133232666418436", "1132237423184627"))])
