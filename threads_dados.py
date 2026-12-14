#!/usr/bin/env python3
"""Dados do Threads (Windsor.ai, REST) para o relatorio diario e os apps. Grava data/threads.json e data/threads_hist.json (seguidores por dia)."""
import datetime, json, os, re, urllib.parse
from comentarios import http
from auto_comentarios import carregar, salvar

KEY = os.environ.get("WINDSOR_API_KEY", "")
FZ = datetime.timezone(datetime.timedelta(hours=-3))


def pull(fields, dias=30):
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": f"last_{dias}d", "fields": ",".join(fields)})
    return http("https://connectors.windsor.ai/threads?" + q).get("data", [])


def curto(t, n=60):
    t = re.sub(r"https?://\S+", "", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return (t[:n].rsplit(" ", 1)[0] + "…") if len(t) > n else (t or "(sem texto)")


def main():
    perfil = pull(["date", "profile_views", "profile_likes", "profile_replies", "profile_reposts", "profile_quotes", "profile_followers_count"])
    perfil.sort(key=lambda r: str(r["date"]))
    seg = next((int(r["profile_followers_count"]) for r in reversed(perfil) if r.get("profile_followers_count")), 0)
    hoje = datetime.datetime.now(FZ).date()
    hist = carregar("data/threads_hist.json", {})
    hist[hoje.isoformat()] = seg
    salvar("data/threads_hist.json", hist)

    def dif(dias):
        ant = hist.get((hoje - datetime.timedelta(days=dias)).isoformat())
        return seg - ant if ant is not None else 0

    def soma(c, dias):
        lim = (hoje - datetime.timedelta(days=dias)).isoformat()
        return int(sum(float(r.get(c) or 0) for r in perfil if str(r["date"])[:10] > lim))

    posts = []
    for r in pull(["post_id", "post_timestamp", "post_media_type", "post_text", "post_views", "post_likes", "post_replies", "post_reposts", "post_shares", "post_permalink"]):
        ts = datetime.datetime.fromisoformat(str(r["post_timestamp"]).replace("+0000", "+00:00")).astimezone(FZ)
        posts.append({"ts": ts.isoformat(), "data": ts.strftime("%d/%m"), "hora": ts.strftime("%H:%M"),
                      "tipo": "Texto" if r.get("post_media_type") == "TEXT_POST" else "Vídeo" if r.get("post_media_type") == "VIDEO" else "Imagem",
                      "texto": curto(r.get("post_text")), "views": int(r.get("post_views") or 0), "curtidas": int(r.get("post_likes") or 0),
                      "respostas": int(r.get("post_replies") or 0), "reposts": int(r.get("post_reposts") or 0),
                      "compart": int(r.get("post_shares") or 0), "link": r.get("post_permalink")})
    posts.sort(key=lambda p: p["ts"], reverse=True)
    lim7 = (hoje - datetime.timedelta(days=7)).strftime("%d/%m")
    p7 = [p for p in posts if p["ts"][:10] > (hoje - datetime.timedelta(days=7)).isoformat()]
    tx = [p for p in posts if p["tipo"] == "Texto"]
    vd = [p for p in posts if p["tipo"] != "Texto"]
    tot = lambda L, c: sum(p[c] for p in L)

    def bloco(L):
        v = tot(L, "views"); e = tot(L, "curtidas") + tot(L, "respostas") + tot(L, "reposts") + tot(L, "compart")
        return {"posts": len(L), "views": v, "curtidas": tot(L, "curtidas"), "respostas": tot(L, "respostas"),
                "reposts": tot(L, "reposts"), "engajamento": round(100 * e / v, 1) if v else 0}

    saida = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "seguidores": {"now": seg, "d1": dif(1), "d7": dif(7)},
             "perfil": {"views_7d": soma("profile_views", 7), "views_30d": soma("profile_views", 30),
                        "curtidas_7d": soma("profile_likes", 7), "curtidas_30d": soma("profile_likes", 30),
                        "respostas_7d": soma("profile_replies", 7), "respostas_30d": soma("profile_replies", 30)},
             "serie": [{"data": str(r["date"])[8:10] + "/" + str(r["date"])[5:7], "views": int(float(r.get("profile_views") or 0))} for r in perfil[-14:]],
             "ult7": bloco(p7), "ult30": bloco(posts), "texto30": bloco(tx), "video30": bloco(vd),
             "posts": [{"ts": p["ts"], "data": p["data"], "hora": p["hora"], "tipo": p["tipo"], "texto": p["texto"], "views": p["views"], "curtidas": p["curtidas"], "respostas": p["respostas"]} for p in posts],
             "melhores": sorted(posts, key=lambda p: (-p["views"], -p["curtidas"]))[:5], "recentes": posts[:12]}
    salvar("data/threads.json", saida)
    print("seguidores", seg, "posts", len(posts), "texto", len(tx))


if __name__ == "__main__":
    main()
