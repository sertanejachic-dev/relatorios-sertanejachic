#!/usr/bin/env python3
"""Taxa de cliques por views (pedido dela em 22/12/2026: refazer o relatório de 18/12 e pôr na página executivo).

Uso: ctr_dados.py [relatorio.json]
Grava três arquivos (nunca apaga dia antigo):
- data/views_redes.json  views de cada rede por dia (conta inteira, não só os vídeos da semana)
    TikTok, Instagram, YouTube e Threads: Windsor (WINDSOR_API_KEY), a cada execução.
    Facebook e Pinterest: Metricool, pela chave "views_dia" do relatório da manhã (rotina das 6h40).
- data/cliques_dia.json  cliques do Worker por dia e por origem (diferença entre /cliques?dias=N e dias=N-1)
- data/ctr.json          a taxa pronta: 30 dias fechados (até ontem), últimos 7 dias e cada rede

Regras da conta:
- Só dias fechados (até ontem): o dia de hoje ainda não tem views.
- Cada rede usa só os dias em que ela tem views; os cliques dela contam só nesses mesmos dias.
  Assim o atraso de uma rede (YouTube ~2 dias, Pinterest e Facebook 1 a 3 dias) não infla a taxa.
- O contador de cliques começou em 02/12/2026: antes disso a janela não conta.
- Testes ("teste", "origem") ficam de fora. Vitrine e outros cliques sem rede entram só no total.
"""
import json, os, sys, datetime, urllib.request, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
FZ = datetime.timezone(datetime.timedelta(hours=-3))
HOJE = datetime.datetime.now(FZ).date()
ONTEM = HOJE - datetime.timedelta(days=1)
INICIO_CLIQUES = datetime.date(2026, 12, 2)
REDES = ["tiktok", "instagram", "youtube", "facebook", "threads", "pinterest"]
ORIGEM_REDE = {"tt": "tiktok", "ig": "instagram", "yt": "youtube", "pin": "pinterest", "threads": "threads", "fb": "facebook"}
FORA = {"teste", "origem"}
META = [{"taxa": 1.5, "ate": "03/01"}, {"taxa": 2.0, "ate": None}]
WK = os.environ.get("WINDSOR_API_KEY", "")
WURL = os.environ.get("WORKER_URL", "").rstrip("/")
WKEY = os.environ.get("WORKER_SYNC_KEY", "")
erros = []


def caminho(p):
    return os.path.join(AQUI, p)


def ler(p, padrao):
    try:
        return json.load(open(caminho(p), encoding="utf-8"))
    except Exception:
        return padrao


def gravar(p, d):
    json.dump(d, open(caminho(p), "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)


def rede_da_origem(o):
    return ORIGEM_REDE.get(o.split("-")[0])


# ---------- views por rede e por dia ----------
vr = ler("data/views_redes.json", {})
vr.setdefault("redes", {})
for r in REDES:
    vr["redes"].setdefault(r, {})
vr.setdefault("fontes", {})


def guardar(rede, dia, v, fonte, zero_vale=True):
    """Grava views de um dia fechado. Zero perto de hoje (ou de fonte que costuma zerar) = ainda sem dado."""
    try:
        d = datetime.date.fromisoformat(str(dia)[:10])
    except Exception:
        return
    if d >= HOJE or v is None:
        return
    v = int(round(float(v)))
    if v <= 0 and (not zero_vale or (HOJE - d).days <= 3):
        return
    vr["redes"][rede][d.isoformat()] = v
    vr["fontes"][rede] = fonte


def windsor(conector, campos, dias=35):
    q = urllib.parse.urlencode({"api_key": WK, "date_preset": f"last_{dias}d", "fields": ",".join(campos)})
    with urllib.request.urlopen(f"https://connectors.windsor.ai/{conector}?" + q, timeout=120) as r:
        return json.load(r).get("data", [])


if WK:
    for rede, conector, campo in [("tiktok", "tiktok_organic", "video_views"), ("instagram", "instagram", "views"),
                                  ("youtube", "youtube", "views"), ("threads", "threads", "profile_views")]:
        try:
            linhas = windsor(conector, ["date", campo])
            por_dia = {}
            for x in linhas:  # o Windsor pode mandar mais de uma linha por dia: soma
                if x.get("date") and x.get(campo) is not None:
                    por_dia[str(x["date"])[:10]] = por_dia.get(str(x["date"])[:10], 0) + float(x[campo])
            for dia, v in por_dia.items():
                guardar(rede, dia, v, "Windsor")
        except Exception as e:
            erros.append(f"{rede}: {type(e).__name__}")
else:
    erros.append("sem chave do Windsor")

# Facebook e Pinterest (e reforço das outras redes) vêm do Metricool, pelo relatório da manhã
rel = None
if len(sys.argv) > 1:
    try:
        rel = json.load(open(sys.argv[1], encoding="utf-8"))
    except Exception:
        rel = None
if rel is None:
    import glob
    arqs = sorted(glob.glob(caminho("relatorios/*.json")))
    rel = json.load(open(arqs[-1], encoding="utf-8")) if arqs else {}
for rede, serie in (rel.get("views_dia") or {}).items():
    if rede not in REDES or not isinstance(serie, dict):
        continue
    if rede in ("tiktok", "instagram", "youtube", "threads") and WK:
        continue  # essas já vieram do Windsor agora
    for dia, v in serie.items():
        guardar(rede, dia, v, "Metricool", zero_vale=False)

vr["atualizado"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
gravar("data/views_redes.json", vr)

# ---------- cliques por dia e por origem ----------
cd = ler("data/cliques_dia.json", {})
cd.setdefault("dias", {})


def worker_cliques(dias):
    req = urllib.request.Request(f"{WURL}/cliques?dias={dias}", headers={"Authorization": f"Bearer {WKEY}", "User-Agent": "curl/8.5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r).get("por_origem") or {}


if WURL and WKEY:
    try:
        # dias que faltam (desde 02/12) + sempre ontem e hoje, que ainda podem mudar
        faltam = [INICIO_CLIQUES + datetime.timedelta(days=i) for i in range((ONTEM - INICIO_CLIQUES).days + 1)]
        faltam = [d for d in faltam if d.isoformat() not in cd["dias"]] + [ONTEM]
        k = min(max((HOJE - min(faltam)).days + 1, 2), 60)
        acum = [{}]
        for n in range(1, k + 1):
            acum.append(worker_cliques(n))
        for n in range(1, k + 1):
            dia = (HOJE - datetime.timedelta(days=n - 1)).isoformat()
            if dia < INICIO_CLIQUES.isoformat():
                continue
            a, b = acum[n], acum[n - 1]
            cd["dias"][dia] = {o: a[o] - b.get(o, 0) for o in a if a[o] - b.get(o, 0) > 0}
        cd["atualizado"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        gravar("data/cliques_dia.json", cd)
    except Exception as e:
        erros.append(f"cliques: {type(e).__name__} {getattr(e, 'code', '')}".strip())
else:
    erros.append("sem acesso ao contador de cliques")


# ---------- taxa ----------
def janela(dias):
    ini = max(INICIO_CLIQUES, ONTEM - datetime.timedelta(days=dias - 1))
    return [ini + datetime.timedelta(days=i) for i in range((ONTEM - ini).days + 1)]


def taxa(views, cliques):
    return round(100.0 * cliques / views, 2) if views else None


def calcular(dias):
    js = [d.isoformat() for d in janela(dias)]
    redes, outros = [], 0
    for dia in js:
        for o, n in (cd["dias"].get(dia) or {}).items():
            if o not in FORA and not rede_da_origem(o):
                outros += n
    for r in REDES:
        com_dado = [d for d in js if d in vr["redes"][r]]
        v = sum(vr["redes"][r][d] for d in com_dado)
        c = sum(n for d in com_dado for o, n in (cd["dias"].get(d) or {}).items() if o not in FORA and rede_da_origem(o) == r)
        redes.append({"chave": r, "views": v, "cliques": c, "taxa": taxa(v, c), "dias": len(com_dado),
                      "ultimo_dia": max(com_dado) if com_dado else None})
    tv = sum(x["views"] for x in redes)
    tc = sum(x["cliques"] for x in redes) + outros
    return {"inicio": js[0] if js else None, "fim": js[-1] if js else None, "dias": len(js),
            "views": tv, "cliques": tc, "outros_cliques": outros, "taxa": taxa(tv, tc),
            "um_a_cada": round(tv / tc) if tc else None, "redes": redes}


if cd["dias"]:
    ctr = {"gerado_em": datetime.datetime.now(FZ).isoformat(), "d30": calcular(30), "d7": calcular(7), "meta": META,
           "erros": erros,
           "nota": "Views da conta inteira em cada rede (Pinterest = impressões, Threads = views do perfil). "
                   "Só dias fechados; cada rede só nos dias com views. Vitrine entra no total. Testes fora."}
    gravar("data/ctr.json", ctr)
    print("taxa 30 dias:", ctr["d30"]["taxa"], "% | 7 dias:", ctr["d7"]["taxa"], "% | erros:", erros)
else:
    print("sem cliques por dia; data/ctr.json não foi gravado | erros:", erros)
