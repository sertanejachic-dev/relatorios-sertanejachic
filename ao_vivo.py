#!/usr/bin/env python3
"""Leitura 'ao vivo' para o botão Atualizar dos apps.
Lê TikTok e Instagram no Windsor (seguidores e views por vídeo) e grava data/ao_vivo.json.
NÃO mexe em relatorios/*.json (por isso nada vai ao Telegram). O app mistura este arquivo com o último relatório."""
import os, json, glob, re, datetime, unicodedata, urllib.request, urllib.parse
WK = os.environ.get("WINDSOR_API_KEY", "")
fz = datetime.timezone(datetime.timedelta(hours=-3))
agora = datetime.datetime.now(datetime.timezone.utc)
hoje = datetime.datetime.now(fz).date()
out = {"gerado_em": agora.isoformat(), "fontes": [], "erros": []}

def windsor(conector, campos, dias=30):
    q = urllib.parse.urlencode({"api_key": WK, "date_preset": f"last_{dias}d", "fields": ",".join(campos)})
    with urllib.request.urlopen(f"https://connectors.windsor.ai/{conector}?" + q, timeout=90) as r:
        return json.load(r).get("data", [])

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

if not WK:
    out["erros"].append("Sem chave do Windsor")
else:
    seg = {}
    try:
        r = [x for x in windsor("tiktok_organic", ["date", "total_followers_count"], 5) if x.get("total_followers_count")]
        if r:
            seg["tiktok"] = varia("tiktok", int(r[-1]["total_followers_count"])); out["fontes"].append("TikTok")
        r = [x for x in windsor("instagram", ["date", "followers_count"], 5) if x.get("followers_count")]
        if r:
            seg["instagram"] = varia("instagram", int(r[-1]["followers_count"])); out["fontes"].append("Instagram")
    except Exception as e:
        out["erros"].append("Seguidores: " + type(e).__name__)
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
        tt = itens(windsor("tiktok_organic", ["date", "video_id", "video_caption", "video_views_count"]), "video_views_count", "video_caption")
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
json.dump(out, open("data/ao_vivo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ao_vivo:", out["fontes"], out["erros"])
