#!/usr/bin/env python3
"""Diagnostico (so leitura) das fontes gratis que podem substituir o Windsor. Grava data/diag_fontes.json
sem tokens nem dados pessoais: so o que funciona ou nao."""
import datetime, json, os, urllib.parse, urllib.request, urllib.error

TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
YK = os.environ.get("YOUTUBE_API_KEY", "")
CONTA = "17841475618083089"
out = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(), "instagram": {}, "youtube": {}, "segredos": {}}


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return {"erro": json.load(e).get("error", {}).get("message", str(e.code))[:160]}
        except Exception:
            return {"erro": str(e.code)}
    except Exception as e:
        return {"erro": type(e).__name__}


def g(path, v="v21.0", **p):
    p["access_token"] = TOKEN
    return get(f"https://graph.facebook.com/{v}/{path}?" + urllib.parse.urlencode(p))


for nome in ["THREADS_TOKEN", "THREADS_ACCESS_TOKEN", "TIKTOK_TOKEN", "TIKTOK_ACCESS_TOKEN", "METRICOOL_TOKEN", "METRICOOL_API_KEY"]:
    out["segredos"][nome] = bool(os.environ.get(nome))

ig = out["instagram"]
if TOKEN:
    pm = g("me/permissions")
    ig["permissoes"] = sorted(x["permission"] for x in pm.get("data", []) if x.get("status") == "granted") if "data" in pm else pm
    perfil = g(CONTA, fields="followers_count,media_count")
    ig["perfil_ok"] = "followers_count" in perfil
    ig["perfil_erro"] = perfil.get("erro")
    media = g(CONTA + "/media", fields="id,media_type,media_product_type,timestamp", limit=30).get("data", [])
    ig["posts_lidos"] = len(media)
    reel = next((m for m in media if m.get("media_product_type") == "REELS"), None)
    car = next((m for m in media if m.get("media_type") == "CAROUSEL_ALBUM"), None)
    for rotulo, m, metricas in [("reel", reel, ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions",
                                              "ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "reels_skip_rate"]),
                               ("carrossel", car, ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions"])]:
        if not m:
            ig[rotulo] = "nenhum post desse tipo"; continue
        res = {}
        for v in ["v21.0", "v23.0"]:
            for k in metricas:
                r = g(m["id"] + "/insights", v=v, metric=k)
                res[f"{v}:{k}"] = "ok" if r.get("data") else (r.get("erro") or "vazio")
        ig[rotulo] = res
    seg = g(CONTA + "/insights", metric="follower_count", period="day")
    ig["seguidores_por_dia"] = "ok" if seg.get("data") else seg.get("erro")
else:
    ig["erro"] = "sem INSTAGRAM_TOKEN"

yt = out["youtube"]
if YK:
    c = get("https://www.googleapis.com/youtube/v3/channels?" + urllib.parse.urlencode({"part": "contentDetails,statistics", "forHandle": "SertanejaChic", "key": YK}))
    it = (c.get("items") or [{}])[0]
    up = it.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    yt["canal_ok"] = bool(up)
    if up:
        pl = get("https://www.googleapis.com/youtube/v3/playlistItems?" + urllib.parse.urlencode({"part": "contentDetails", "playlistId": up, "maxResults": 20, "key": YK}))
        ids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
        v = get("https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode({"part": "statistics,snippet", "id": ",".join(ids), "key": YK}))
        yt["videos_com_views"] = sum(1 for x in v.get("items", []) if "viewCount" in x.get("statistics", {}))
    else:
        yt["erro"] = c.get("erro")
else:
    yt["erro"] = "sem YOUTUBE_API_KEY"

os.makedirs("data", exist_ok=True)
json.dump(out, open("data/diag_fontes.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
