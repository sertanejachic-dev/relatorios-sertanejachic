#!/usr/bin/env python3
"""Compara (so leitura) os numeros da fonte gratis com os do Windsor, para os mesmos posts. Grava data/compara_fontes.json."""
import datetime, json, os, sys
sys.path.insert(0, ".")
import fontes

out = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat()}
cps = ["date", "media_id", "media_type", "media_caption", "media_views", "media_reach", "media_saved", "media_shares",
       "media_reel_skip_rate", "media_reel_avg_watch_time"]
try:
    d = {x["media_id"]: x for x in fontes.instagram(cps, 10)}
    w = {x["media_id"]: x for x in fontes.windsor_rest("instagram", cps, 10)}
    out["instagram"] = [{"id": k[-5:], "data": (d[k]["date"], w[k].get("date")), "tipo": (d[k]["media_type"], w[k].get("media_type")),
                         "views": (d[k]["media_views"], w[k].get("media_views")), "salvos": (d[k]["media_saved"], w[k].get("media_saved")),
                         "skip": (d[k]["media_reel_skip_rate"], w[k].get("media_reel_skip_rate")),
                         "tempo": (d[k]["media_reel_avg_watch_time"], w[k].get("media_reel_avg_watch_time"))} for k in d if k in w][:12]
    out["instagram_so_direto"] = len(set(d) - set(w)); out["instagram_so_windsor"] = len(set(w) - set(d))
    out["ig_seguidores"] = (fontes.instagram(["date", "followers_count"], 5), fontes.windsor_rest("instagram", ["date", "followers_count"], 5)[-2:])
except Exception as e:
    out["instagram_erro"] = f"{type(e).__name__}: {str(e)[:200]}"
try:
    cps = ["video_title", "published_at", "video_view_count"]
    d = fontes.youtube(cps, 10)
    w = fontes.windsor_rest("youtube", cps, 10)
    wm = {}
    for x in w:
        t = x.get("video_title"); wm[t] = max(wm.get(t, 0), int(float(x.get("video_view_count") or 0)))
    out["youtube"] = [{"titulo": (x["video_title"] or "")[:30], "data": x["date"], "views": (x["video_view_count"], wm.get(x["video_title"]))} for x in d][:12]
except Exception as e:
    out["youtube_erro"] = f"{type(e).__name__}: {str(e)[:200]}"
json.dump(out, open("data/compara_fontes.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(out, ensure_ascii=False, indent=1, default=str)[:3000])
