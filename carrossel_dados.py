#!/usr/bin/env python3
"""Desempenho dos carrosséis do Instagram (Windsor.ai, REST). Grava data/carrossel.json."""
import datetime, json, os, re, urllib.parse
from comentarios import http
from auto_comentarios import salvar

KEY = os.environ.get("WINDSOR_API_KEY", "")
FZ = datetime.timezone(datetime.timedelta(hours=-3))
CAMPOS = ["date", "media_id", "media_type", "media_product_type", "media_caption", "media_views", "media_reach",
          "media_like_count", "media_comments_count", "media_saved", "media_shares", "media_permalink"]


def n(x):
    try: return int(float(x or 0))
    except Exception: return 0


def curto(t, k=48):
    t = re.sub(r"https?://\S+", "", t or ""); t = re.sub(r"#\S+", "", t); t = re.sub(r"\s+", " ", t).strip()
    return (t[:k].rsplit(" ", 1)[0] + "…") if len(t) > k else (t or "(sem legenda)")


def main():
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_30d", "fields": ",".join(CAMPOS)})
    rows = http("https://connectors.windsor.ai/instagram?" + q).get("data", [])
    car, reels = [], []
    for r in rows:
        tipo = str(r.get("media_type") or "").upper()
        item = {"data": str(r["date"])[8:10] + "/" + str(r["date"])[5:7], "iso": str(r["date"])[:10], "titulo": curto(r.get("media_caption")),
                "views": n(r.get("media_views")), "alcance": n(r.get("media_reach")), "curtidas": n(r.get("media_like_count")),
                "comentarios": n(r.get("media_comments_count")), "salvos": n(r.get("media_saved")), "envios": n(r.get("media_shares")),
                "link": r.get("media_permalink")}
        if "CAROUSEL" in tipo: car.append(item)
        elif "REEL" in tipo: reels.append(item)
    car.sort(key=lambda p: p["iso"]); reels.sort(key=lambda p: p["iso"])
    soma = lambda L, c: sum(p[c] for p in L)
    media = lambda L, c: round(soma(L, c) / len(L), 1) if L else 0
    eng = lambda L: round(100 * (soma(L, "curtidas") + soma(L, "comentarios") + soma(L, "salvos") + soma(L, "envios")) / soma(L, "views"), 1) if soma(L, "views") else 0
    saida = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "carrosseis": {"posts": len(car), "views": soma(car, "views"), "alcance": soma(car, "alcance"), "curtidas": soma(car, "curtidas"),
                            "comentarios": soma(car, "comentarios"), "salvos": soma(car, "salvos"), "envios": soma(car, "envios"),
                            "views_media": media(car, "views"), "engajamento": eng(car)},
             "reels": {"posts": len(reels), "views_media": media(reels, "views"), "alcance_media": media(reels, "alcance"),
                       "salvos_media": media(reels, "salvos"), "engajamento": eng(reels)},
             "melhor": max(car, key=lambda p: p["views"]) if car else None,
             "posts": car}
    salvar("data/carrossel.json", saida)
    print("Carrosséis:", len(car), "| Reels:", len(reels))


if __name__ == "__main__":
    main()
