#!/usr/bin/env python3
"""Leitura 'ao vivo' para o botão Atualizar dos apps.
Lê TikTok e Instagram (seguidores e views por vídeo) pelas fontes grátis do fontes.py (Windsor só de reserva) e grava data/ao_vivo.json.
NÃO mexe em relatorios/*.json (por isso nada vai ao Telegram). O app mistura este arquivo com o último relatório."""
import os, json, glob, re, datetime, unicodedata, urllib.request, urllib.parse
WK = os.environ.get("WINDSOR_API_KEY", "")
fz = datetime.timezone(datetime.timedelta(hours=-3))
agora = datetime.datetime.now(datetime.timezone.utc)
hoje = datetime.datetime.now(fz).date()
out = {"gerado_em": agora.isoformat(), "fontes": [], "erros": []}

import fontes
def windsor(conector, campos, dias=30):
    return fontes.ler(conector, campos, dias)

def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))

arqs = sorted(glob.glob("relatorios/*.json"))
base = json.load(open(arqs[-1], encoding="utf-8")) if arqs else {}
hist = json.load(open("data/seguidores_hist.json")) if os.path.exists("data/seguidores_hist.json") else {}

def varia(rede, now):
    ant = base.get("followers", {}).get(rede, {})
    h = hist.get(rede, {})
    def a(n):
        return h.get((hoje - datetime.timedelta(days=n)).isoformat())
    return {"now": now,
            "d1": now - a(1) if a(1) is not None else ant.get("d1", 0),
            "d7": now - a(7) if a(7) is not None else ant.get("d7", 0)}

if True:
    seg = {}
    # cada rede separada: se o TikTok falhar, o Instagram continua (e o contrário)
    try:
        r = [x for x in windsor("tiktok_organic", ["date", "total_followers_count"], 5) if x.get("total_followers_count")]
        if r:
            seg["tiktok"] = varia("tiktok", int(r[-1]["total_followers_count"])); out["fontes"].append("TikTok")
    except Exception as e:
        out["erros"].append("Seguidores TikTok: " + type(e).__name__)
    try:
        r = [x for x in windsor("instagram", ["date", "followers_count"], 5) if x.get("followers_count")]
        if r:
            seg["instagram"] = varia("instagram", int(r[-1]["followers_count"])); out["fontes"].append("Instagram")
    except Exception as e:
        out["erros"].append("Seguidores Instagram: " + type(e).__name__)
    out["followers"] = seg
    try:
        def itens(linhas, campo, leg):
            return [{"k": str(x["date"])[8:10] + "/" + str(x["date"])[5:7], "v": int(float(x.get(campo) or 0)), "t": norm(x.get(leg))}
                    for x in linhas if x.get("date") and x.get(campo) is not None]
        def casa(v, lista):
            dia = [i for i in lista if i["k"] == v["data"]]
            if not dia: return None
            toks = [w for w in norm(v["nome"]).split() if len(w) > 3]
            pont = sorted(((sum(w in i["t"] for w in toks), i) for i in dia), key=lambda p: -p[0])
            if pont[0][0] > 0 and (len(pont) == 1 or pont[0][0] > pont[1][0]): return pont[0][1]["v"]
            if len(dia) == 1: return dia[0]["v"]
            return None
        try:
            tt = itens(windsor("tiktok_organic", ["date", "video_id", "video_caption", "video_views_count"]), "video_views_count", "video_caption")
        except Exception as e:
            tt = []; out["erros"].append("Vídeos TikTok: " + type(e).__name__)
        ig = itens(windsor("instagram", ["date", "media_id", "media_caption", "media_views"]), "media_views", "media_caption")
        vids = []
        for v in base.get("videos", []):
            e = {"nome": v["nome"], "data": v["data"]}
            a, b = casa(v, tt), casa(v, ig)
            if a is not None: e["tiktok"] = a
            if b is not None: e["instagram"] = b
            if len(e) > 2: vids.append(e)
        out["videos"] = vids; out["fontes"].append("views dos vídeos")
    except Exception as e:
        out["erros"].append("Vídeos: " + type(e).__name__)
# ---- YouTube (13/12/2026): inscritos e views por vídeo pela API do Google (26/12: sem Windsor) ----
YK = os.environ.get("YOUTUBE_API_KEY", "")
if YK:
    try:
        u = "https://www.googleapis.com/youtube/v3/channels?" + urllib.parse.urlencode({"part": "statistics", "forHandle": "SertanejaChic", "key": YK})
        with urllib.request.urlopen(u, timeout=30) as r:
            subs = int(json.load(r)["items"][0]["statistics"]["subscriberCount"])
        yh = json.load(open("data/youtube_historico.json")) if os.path.exists("data/youtube_historico.json") else {}
        def ya(n):
            x = yh.get((hoje - datetime.timedelta(days=n)).isoformat()); return x and x.get("subs")
        ant = base.get("followers", {}).get("youtube", {})
        out.setdefault("followers", {})["youtube"] = {"now": subs,
            "d1": subs - ya(1) if ya(1) is not None else ant.get("d1", 0),
            "d7": subs - ya(7) if ya(7) is not None else ant.get("d7", 0)}
        out["fontes"].append("YouTube inscritos")
    except Exception as e:
        out["erros"].append("YouTube inscritos: " + type(e).__name__)
if True:
    try:
        linhas = windsor("youtube", ["video_title", "published_at", "video_view_count"])
        yv = []
        for x in linhas:
            pa = str(x.get("published_at") or "")
            if not pa or x.get("video_view_count") is None: continue
            try:
                dt = datetime.datetime.fromisoformat(pa.replace("Z", "+00:00"))
                if dt.tzinfo is None: dt = dt.replace(tzinfo=datetime.timezone.utc)
                k = dt.astimezone(fz).strftime("%d/%m")
            except Exception:
                k = pa[8:10] + "/" + pa[5:7]
            yv.append({"k": k, "v": int(float(x["video_view_count"])), "t": norm(x.get("video_title"))})
        # o Windsor pode repetir o mesmo vídeo em várias linhas: fica o maior número de cada título no dia
        mx = {}
        for i in yv:
            c = (i["k"], i["t"])
            if c not in mx or i["v"] > mx[c]["v"]: mx[c] = i
        yv = list(mx.values())
        n = 0
        for v in base.get("videos", []):
            dia = [i for i in yv if i["k"] == v["data"]]
            if not dia: continue
            toks = [w for w in norm(v["nome"]).split() if len(w) > 3]
            pont = sorted(((sum(w in i["t"] for w in toks), i["v"]) for i in dia), reverse=True)
            val = pont[0][1] if pont[0][0] > 0 else (dia[0]["v"] if len(dia) == 1 else None)
            if val is None: continue
            e = next((z for z in out.setdefault("videos", []) if z["nome"] == v["nome"] and z["data"] == v["data"]), None)
            if e is None:
                e = {"nome": v["nome"], "data": v["data"]}; out["videos"].append(e)
            e["youtube"] = val; n += 1
        if n: out["fontes"].append("YouTube por vídeo")
    except Exception as e:
        out["erros"].append("YouTube por vídeo: " + type(e).__name__)

json.dump(out, open("data/ao_vivo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ao_vivo:", out["fontes"], out["erros"])
