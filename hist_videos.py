#!/usr/bin/env python3
"""Mantém data/videos_hist.json (todos os vídeos desde o início). Uso: hist_videos.py relatorio.json
Atualiza views dos vídeos que aparecem no relatório (casa por data + nome) e acrescenta os novos. Nunca apaga nada.

Desde 14/12/2026 guarda as 6 redes por vídeo (TikTok, Instagram, YouTube, Facebook, Threads, Pinterest):
- TikTok, Instagram e YouTube: do relatório (e da leitura ao vivo do botão Atualizar, se for do mesmo dia ou mais nova).
- Threads: posts de vídeo de data/threads.json (Windsor), casados pela data e pelas palavras do texto.
- Pinterest: lista de pins do relatório (impressões), casada pela data e pelo nome.
- Facebook: só quando alguma fonte trouxer views por vídeo (relatório "facebook.lista" ou data/facebook.json "videos").
  A API da Meta só libera views por vídeo com a permissão de insights; sem ela o Facebook fica "–" (sem dado).
Rede sem dado fica null ("–" nos painéis), nunca some."""
import json, sys, os, unicodedata, re, datetime
AQUI = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(AQUI, "data", "videos_hist.json")
REDES = ("tiktok", "instagram", "youtube", "facebook", "threads", "pinterest")
FZ = datetime.timezone(datetime.timedelta(hours=-3))


def tk(t):
    t = unicodedata.normalize("NFD", str(t).lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return {w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 3}


def ler(p):
    try: return json.load(open(os.path.join(AQUI, p), encoding="utf-8"))
    except Exception: return None


def casar(videos, posts, campo_txt):
    """posts: [{data, <campo_txt>, views}]. Devolve {indice do vídeo: soma das views dos posts casados}."""
    res = {}; usados = set()
    por_dia = {}
    for i, v in enumerate(videos): por_dia.setdefault(v["data"], []).append(i)
    # 1º pelas palavras em comum, no mesmo dia
    for j, p in enumerate(posts):
        cand = por_dia.get(p.get("data"), [])
        melhor, pts = None, 0
        for i in cand:
            n = len(tk(videos[i]["nome"]) & tk(p.get(campo_txt) or ""))
            if n > pts: melhor, pts = i, n
        if melhor is not None:
            res[melhor] = res.get(melhor, 0) + int(p.get("views") or 0); usados.add(j)
    # 2º no dia com um só vídeo ainda sem número e um só post sobrando
    sobra = {}
    for j, p in enumerate(posts):
        if j not in usados: sobra.setdefault(p.get("data"), []).append(j)
    for dia, js in sobra.items():
        livres = [i for i in por_dia.get(dia, []) if i not in res]
        if len(js) == 1 and len(livres) == 1:
            res[livres[0]] = int(posts[js[0]].get("views") or 0)
    return res


def main(src):
    h = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else []
    d = json.load(open(src, encoding="utf-8"))
    vids = [dict(v) for v in d.get("videos", [])]
    # leitura ao vivo do botão Atualizar (TikTok, Instagram e YouTube), se for do mesmo dia do relatório ou mais nova
    av = ler("data/ao_vivo.json") or {}
    try:
        if av.get("gerado_em") and datetime.datetime.fromisoformat(av["gerado_em"]).astimezone(FZ).date() >= datetime.datetime.strptime(d.get("date"), "%d/%m/%Y").date():
            for x in vids:
                y = next((z for z in av.get("videos", []) if z.get("nome") == x.get("nome") and z.get("data") == x.get("data")), None)
                if y:
                    for r in ("tiktok", "instagram", "youtube"):
                        if y.get(r) is not None: x[r] = y[r]
    except Exception as e:
        print("ao vivo não misturado:", e)

    for v in vids:
        alvo = None
        for x in h:
            if x["data"] == v["data"] and (tk(x["nome"]) & tk(v["nome"])): alvo = x; break
        if alvo is None:
            alvo = {"nome": v["nome"], "data": v["data"]}; h.append(alvo)
        for k in REDES:
            alvo.setdefault(k, None)
            if v.get(k) is not None and (v[k] or alvo.get(k) is None): alvo[k] = max(v[k], alvo.get(k) or 0)
    for x in h:
        for k in REDES: x.setdefault(k, None)

    def gravar(rede, nums):
        for i, n in nums.items():
            x = h[i]
            if x.get(rede) is None or n >= (x.get(rede) or 0): x[rede] = n

    # Threads: só posts de vídeo/imagem (texto puro não é vídeo)
    th = d.get("threads") or ler("data/threads.json") or {}
    vistos = set(); posts_th = []
    for p in (th.get("posts") or []) + (th.get("recentes") or []) + (th.get("melhores") or []):
        if p.get("tipo") == "Texto": continue
        chave = p.get("ts") or p.get("link") or (p.get("data"), p.get("hora"), p.get("views"), p.get("texto"))
        if chave in vistos or not p.get("texto"): continue
        vistos.add(chave); posts_th.append(p)
    gravar("threads", casar(h, posts_th, "texto"))

    # Pinterest: impressões por pin
    pins = [{"data": p.get("data"), "nome": p.get("nome"), "views": p.get("impressoes")} for p in ((d.get("pinterest") or {}).get("lista") or [])]
    gravar("pinterest", casar(h, pins, "nome"))

    # Facebook: só quando houver views por vídeo
    fb = ((d.get("facebook") or {}).get("lista") or []) + ((ler("data/facebook.json") or {}).get("videos") or [])
    fbp = [{"data": p.get("data"), "texto": p.get("texto") or p.get("nome"), "views": p.get("views")} for p in fb if p.get("views") is not None]
    gravar("facebook", casar(h, fbp, "texto"))

    json.dump(h, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    com = {k: sum(1 for x in h if x.get(k) is not None) for k in REDES}
    print("histórico:", len(h), "vídeos | com número:", com)


if __name__ == "__main__":
    main(sys.argv[1])
