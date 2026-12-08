#!/usr/bin/env python3
"""Dados da pagina do Facebook (SertanejaChic) pela API oficial da Meta, para o relatorio diario.
Grava data/facebook.json: seguidores (agora e variacao), posts, reacoes e comentarios dos ultimos 7 dias.
Alcance exige a permissao read_insights (nao liberada): fica 0 com nota. Nunca mostra o token."""
import os, json, datetime
from fb_comentarios import chamar, PAGINA, TOKEN
ARQ = "data/facebook.json"


def main():
    if not TOKEN:
        print("Falta INSTAGRAM_TOKEN"); return
    fz = datetime.timezone(datetime.timedelta(hours=-3))
    hoje = datetime.datetime.now(fz)
    tk = chamar(PAGINA, fields="access_token").get("access_token") or TOKEN
    pg = chamar(PAGINA, tk=tk, fields="followers_count,fan_count")
    seg = pg.get("followers_count", pg.get("fan_count", 0))
    posts = chamar(PAGINA + "/posts", tk=tk, limit=50,
                   fields="created_time,reactions.summary(true).limit(0),comments.summary(true).limit(0)").get("data", [])
    corte = hoje - datetime.timedelta(days=7)
    n = rea = com = 0
    for p in posts:
        t = datetime.datetime.strptime(p["created_time"], "%Y-%m-%dT%H:%M:%S%z")
        if t >= corte:
            n += 1
            rea += (p.get("reactions") or {}).get("summary", {}).get("total_count", 0)
            com += (p.get("comments") or {}).get("summary", {}).get("total_count", 0)
    ant = json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {}
    ref = ant.get("seguidores", {}).get("now", seg) if ant.get("dia") != hoje.strftime("%Y-%m-%d") else ant.get("seguidores", {}).get("base", seg)
    out = {"dia": hoje.strftime("%Y-%m-%d"), "periodo": "7 dias",
           "seguidores": {"now": seg, "d1": seg - ref, "base": ref},
           "posts": n, "alcance": 0, "reacoes": rea, "comentarios": com,
           "nota": f"API da Meta {hoje.strftime('%d/%m %H:%M')}; alcance indisponível (precisa da permissão de insights)."}
    json.dump(out, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("seguidores", seg, "| posts 7d", n, "| reacoes", rea, "| comentarios", com)


if __name__ == "__main__":
    main()
