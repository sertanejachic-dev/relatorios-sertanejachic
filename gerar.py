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

d["youtube_nota"] = " ".join(notas) + " TikTok e Instagram: último dado do Metricool (" + base["date"][:5] + ")."
d["alerta"] = "TikTok e Instagram ainda não atualizam sozinhos; números do último relatório."
# agenda: só datas de hoje em diante
def ok(s):
    try: return datetime.date(hoje.year, int(s[3:5]), int(s[:2])) >= hoje
    except Exception: return True
d["agenda"] = [a for a in d.get("agenda", []) if ok(a)] or ["Sem agenda lida (Metricool)"]
json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Gerado", out); print(d["youtube_nota"])
