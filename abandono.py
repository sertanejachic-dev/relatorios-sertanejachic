#!/usr/bin/env python3
"""Taxas de abandono/retencao por video (fontes gratis: Meta e Metricool; Windsor so de reserva, ver fontes.py). Grava data/abandono.json.
Instagram: media_reel_skip_rate = % das views que sairam nos 3 primeiros segundos.
TikTok: so tempo medio assistido (a taxa de 'assistiu ate o fim' vem arredondada em 0,1 e nao serve; nao ha abandono nos 3 s)."""
import datetime, json, os, re, urllib.parse
from comentarios import http
import fontes

KEY = os.environ.get("WINDSOR_API_KEY", "")
SAIDA = "data/abandono.json"


def pull(conn, fields, dias=35):
    return fontes.ler(conn, fields, dias)


def curto(t, n=44):
    t = re.sub(r"https?://\S+|#\S+|[\U00010000-\U0010ffff☀-➿]", "", t or "").strip()
    t = re.sub(r"\s+", " ", t)
    return (t[:n].rsplit(" ", 1)[0] if len(t) > n else t) or "(sem legenda)"


def ddmm(s):
    return datetime.date.fromisoformat(str(s)[:10]).strftime("%d/%m")


def media(linhas, chave):
    v = [(x["views"], x[chave]) for x in linhas if x.get(chave) is not None and x["views"]]
    tot = sum(a for a, _ in v)
    return round(sum(a * b for a, b in v) / tot, 1) if tot else None


def main():
    ig = []
    for r in pull("instagram", ["date", "media_id", "media_caption", "media_views", "media_reel_skip_rate", "media_reel_avg_watch_time"]):
        if r.get("media_reel_skip_rate") is None:
            continue
        ig.append({"data": ddmm(r["date"]), "iso": str(r["date"])[:10], "nome": curto(r.get("media_caption")),
                   "views": int(r.get("media_views") or 0), "abandono": round(float(r["media_reel_skip_rate"]) * 100, 1),
                   "tempo": round(float(r.get("media_reel_avg_watch_time") or 0) / 1000, 1)})
    tt = []
    try:
        for r in pull("tiktok_organic", ["date", "video_id", "video_caption", "video_views_count", "video_average_time_watched", "video_full_watched_rate"]):
            if r.get("video_full_watched_rate") is None:
                continue
            tt.append({"data": ddmm(r["date"]), "iso": str(r["date"])[:10], "nome": curto(r.get("video_caption")),
                       "views": int(r.get("video_views_count") or 0), "tempo": round(float(r.get("video_average_time_watched") or 0), 1),
                       "completo": round(float(r["video_full_watched_rate"]), 1)})
    except Exception as e:
        print("aviso TikTok:", type(e).__name__)
    if not tt and os.path.exists(SAIDA):  # sem dado novo do TikTok: fica o ultimo lido, em vez de sumir do painel
        try:
            tt = json.load(open(SAIDA, encoding="utf-8")).get("tiktok") or []
        except Exception:
            pass
    ig.sort(key=lambda x: x["iso"]); tt.sort(key=lambda x: x["iso"])
    hoje = datetime.date.today()
    corte7 = (hoje - datetime.timedelta(days=7)).isoformat()
    out = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(), "instagram": ig, "tiktok": tt,
           "resumo": {"ig_7d": media([x for x in ig if x["iso"] >= corte7], "abandono"), "ig_30d": media(ig, "abandono"),
                      "tt_tempo_30d": media(tt, "tempo")}}
    os.makedirs("data", exist_ok=True)
    json.dump(out, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("IG:", len(ig), "TikTok:", len(tt), out["resumo"])


if __name__ == "__main__":
    main()
