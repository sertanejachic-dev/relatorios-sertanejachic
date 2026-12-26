import json, os, glob, datetime, urllib.request, urllib.parse

KEY = os.environ.get("YOUTUBE_API_KEY", "")
HANDLE = "SertanejaChic"
hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
dstr = hoje.strftime("%d/%m/%Y")
out = f"relatorios/{hoje.isoformat()}.json"

def get(path, **p):
    p["key"] = KEY
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(p)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)

arqs = sorted(glob.glob("relatorios/*.json"))
base = json.load(open(arqs[-1], encoding="utf-8"))  # parte do mais recente (inclusive o de hoje, para não perder o conteúdo já feito)
d = json.loads(json.dumps(base))
d["date"] = dstr
d["gerado_em"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
notas = []

# histórico do YouTube (para calcular variações)
os.makedirs("data", exist_ok=True)
hp = "data/youtube_historico.json"
hist = json.load(open(hp)) if os.path.exists(hp) else {}

try:
    ch = get("channels", part="statistics,contentDetails", forHandle=HANDLE)["items"][0]
    subs = int(ch["statistics"]["subscriberCount"]); views = int(ch["statistics"]["viewCount"])
    hist[hoje.isoformat()] = {"subs": subs, "views": views}
    json.dump(hist, open(hp, "w"), indent=1)
    def ant(dias):
        k = (hoje - datetime.timedelta(days=dias)).isoformat()
        return hist.get(k)
    a1, a7 = ant(1), ant(7)
    d["followers"]["youtube"] = {"now": subs,
        "d1": subs - a1["subs"] if a1 else 0, "d7": subs - a7["subs"] if a7 else 0}
    # views por dia = diferença do total do canal entre dias consecutivos
    dias = sorted(hist)
    yd = []
    for i in range(1, len(dias)):
        yd.append({"d": datetime.date.fromisoformat(dias[i]).strftime("%d/%m"),
                   "views": hist[dias[i]]["views"] - hist[dias[i-1]]["views"]})
    d["youtube_dia"] = yd[-7:]
    # vídeo mais visto entre os últimos publicados
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in get("playlistItems", part="contentDetails", playlistId=up, maxResults=10)["items"]]
    vs = get("videos", part="snippet,statistics", id=",".join(ids))["items"]
    vs.sort(key=lambda v: int(v["statistics"].get("viewCount", 0)), reverse=True)
    if vs:
        t = vs[0]["snippet"]["title"][:40]
        d["destaque"] = f"YouTube: {subs} inscritos; mais visto: {t} ({vs[0]['statistics'].get('viewCount',0)} views)."
    notas.append("YouTube lido pela API do Google." + ("" if a1 else " Variações a partir de amanhã."))
except Exception as e:
    det = ""
    try: det = e.read().decode()[:300]
    except Exception: det = str(e)[:200]
    print("ERRO YouTube:", type(e).__name__, det.replace(KEY, "***") if KEY else det)
    notas.append(f"YouTube não atualizado ({type(e).__name__}).")

# ---- TikTok e Instagram (seguidores e views por vídeo): fontes grátis pelo fontes.py, Windsor só de reserva ----
WK = os.environ.get("WINDSOR_API_KEY", "")
import fontes
def windsor(conector, campos, dias=30):
    return fontes.ler(conector, campos, dias)

sp = "data/seguidores_hist.json"
sh = json.load(open(sp)) if os.path.exists(sp) else {}
def varia(rede, now):
    h = sh.setdefault(rede, {}); h[hoje.isoformat()] = now
    def a(n): return h.get((hoje - datetime.timedelta(days=n)).isoformat())
    return {"now": now, "d1": now - a(1) if a(1) is not None else d["followers"].get(rede, {}).get("d1", 0),
            "d7": now - a(7) if a(7) is not None else d["followers"].get(rede, {}).get("d7", 0)}
atualizou = []
if True:
    try:
        try:
            r = [x for x in windsor("tiktok_organic", ["date", "total_followers_count"], 5) if x.get("total_followers_count")]
        except Exception as e:
            r = []; notas.append(f"Seguidores do TikTok não atualizados ({type(e).__name__}).")
        if r:
            d["followers"]["tiktok"] = varia("tiktok", int(r[-1]["total_followers_count"])); atualizou.append("TikTok")
        r = [x for x in windsor("instagram", ["date", "followers_count"], 5) if x.get("followers_count")]
        if r:
            d["followers"]["instagram"] = varia("instagram", int(r[-1]["followers_count"])); atualizou.append("Instagram")
        json.dump(sh, open(sp, "w"), indent=1)
        # views por vídeo: casa pela data dd/mm e pelo nome do produto na legenda (pode haver 2 vídeos no mesmo dia)
        import re, unicodedata
        def norm(t):
            t = unicodedata.normalize("NFD", str(t or "").lower())
            return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))
        def itens(linhas, campo, leg):
            return [{"k": str(x["date"])[8:10] + "/" + str(x["date"])[5:7], "v": int(float(x.get(campo) or 0)), "t": norm(x.get(leg))} for x in linhas]
        def casa(v, lista):
            dia = [i for i in lista if i["k"] == v["data"]]
            if not dia: return None
            toks = [w for w in norm(v["nome"]).split() if len(w) > 3]
            pont = [(sum(w in i["t"] for w in toks), i) for i in dia]
            pont.sort(key=lambda p: -p[0])
            if pont[0][0] > 0 and (len(pont) == 1 or pont[0][0] > pont[1][0]): return pont[0][1]["v"]
            if len(dia) == 1: return dia[0]["v"]
            return None
        try:
            tt = itens(windsor("tiktok_organic", ["date", "video_id", "video_caption", "video_views_count"]), "video_views_count", "video_caption")
        except Exception as e:
            tt = []; notas.append(f"TikTok não atualizado ({type(e).__name__}).")
        ig = itens(windsor("instagram", ["date", "media_id", "media_caption", "media_views"]), "media_views", "media_caption")
        for v in d.get("videos", []):
            r1, r2 = casa(v, tt), casa(v, ig)
            if r1 is not None: v["tiktok"] = r1
            if r2 is not None: v["instagram"] = r2
        atualizou.append("views dos vídeos")
    except Exception as e:
        print("ERRO TikTok/Instagram:", type(e).__name__, str(e)[:200].replace(WK, "***") if WK else str(e)[:200])
        notas.append(f"TikTok/Instagram não atualizados ({type(e).__name__}).")
else:
    notas.append("Sem chave do Windsor: TikTok/Instagram não atualizados.")

# Threads (arquivo gerado pelo threads_dados.py)
try:
    t = json.load(open("data/threads.json", encoding="utf-8"))
    d["threads"] = t; d["followers"]["threads"] = t["seguidores"]; atualizou.append("Threads")
except Exception:
    pass

d["youtube_nota"] = " ".join(notas) + (" Atualizado agora: " + ", ".join(atualizou) + "." if atualizou else "") + " Pinterest: último dado do Metricool (" + base["date"][:5] + ")."
d["alerta"] = "Pinterest ainda não atualiza sozinho; número do último relatório." if atualizou else "TikTok e Instagram não atualizaram desta vez; números do último relatório."
# agenda: só datas de hoje em diante
def ok(s):
    try: return datetime.date(hoje.year, int(s[3:5]), int(s[:2])) >= hoje
    except Exception: return True
d["agenda"] = [a for a in d.get("agenda", []) if ok(a)] or ["Sem agenda lida (Metricool)"]
json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Gerado", out); print(d["youtube_nota"])
