#!/usr/bin/env python3
"""Taxa de cliques por views (pedidos dela: 22/12/2026, página executivo; 26/12/2026, aba nova nos apps
com cliques semanais ÷ views semanais e cliques mensais ÷ views mensais de cada rede).

Uso: ctr_dados.py
Grava três arquivos (nunca apaga dia antigo):
- data/views_redes.json  views da conta inteira de cada rede, por dia. Fontes, sem o Windsor (26/12/2026):
    Instagram: API da Meta (INSTAGRAM_TOKEN), views da conta por dia; reserva: Metricool IGEV05.
    YouTube:   API do YouTube (YOUTUBE_API_KEY), views do canal a cada leitura; views do dia = diferença entre dias.
    Threads:   API do Threads (THREADS_TOKEN, pelo fontes.py); reserva: Metricool THEV11.
    TikTok, Facebook e Pinterest: Metricool (TKEV12, FBEV49, PIEV01), arquivo data/metricool/views.json
    gravado pela rotina do Claude das 6h40.
- data/cliques_dia.json  cliques do Worker por dia e por origem (diferença entre /cliques?dias=N e dias=N-1)
- data/ctr.json          a taxa pronta: últimos 7 dias e 30 dias fechados (até ontem), total e cada rede

Regras da conta:
- Só dias fechados (até ontem): o dia de hoje ainda não tem views.
- Cada rede usa só os dias em que ela tem views; os cliques dela contam só nesses mesmos dias.
  Assim o atraso de uma rede não infla a taxa.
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
vr.setdefault("fonte_dia", {})
vr.setdefault("acumulado", {}).setdefault("youtube", {})
vr.pop("fontes", None)
PRIORIDADE = {"API": 3, "Metricool": 2, "Windsor": 1, "semente": 0}


def guardar(rede, dia, v, fonte, zero_vale=True):
    """Grava views de um dia fechado. Zero perto de hoje (ou de fonte que costuma zerar) = ainda sem dado.
    Uma fonte de prioridade menor não apaga a de prioridade maior no mesmo dia."""
    try:
        d = datetime.date.fromisoformat(str(dia)[:10])
    except Exception:
        return
    if d >= HOJE or v is None:
        return
    v = int(round(float(v)))
    if v <= 0 and (not zero_vale or (HOJE - d).days <= 3):
        return
    k = d.isoformat()
    ant = vr["fonte_dia"].setdefault(rede, {}).get(k, "semente")
    if k in vr["redes"][rede] and PRIORIDADE.get(fonte, 0) < PRIORIDADE.get(ant, 0):
        return
    vr["redes"][rede][k] = v
    vr["fonte_dia"][rede][k] = fonte


def baixar(url, cab=None, timeout=60):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "curl/8.5.0"}, **(cab or {})))
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


# Metricool (rotina das 6h40): TikTok, Facebook e Pinterest; reserva de Instagram e Threads
MC_REDE = {"TKEV12": "tiktok", "FBEV49": "facebook", "PIEV01": "pinterest", "IGEV05": "instagram", "THEV11": "threads"}
mc = ler("data/metricool/views.json", None)
if mc and mc.get("resposta"):
    try:
        resp = mc["resposta"]
        linhas = resp.get("rows") or []
        col = None
        for h in resp.get("headers") or []:
            if "evdate" in (h.get("columns") or []):
                col = h["columns"]
        if col:
            i_d = col.index("evdate")
            for row in linhas:
                if len(row) != len(col) or not row[i_d]:
                    continue
                ev = str(row[i_d]); dia = f"{ev[:4]}-{ev[4:6]}-{ev[6:8]}"
                for j, m in enumerate(col):
                    if m in MC_REDE and row[j] not in (None, ""):
                        guardar(MC_REDE[m], dia, row[j], "Metricool", zero_vale=False)
    except Exception as e:
        erros.append(f"Metricool: {type(e).__name__}")
else:
    erros.append("sem arquivo do Metricool (rotina das 6h40)")

# Instagram: views da conta por dia, API da Meta (só os dias que faltam e os 4 mais recentes)
IGT = os.environ.get("INSTAGRAM_TOKEN", "")
if IGT:
    try:
        ini = max(INICIO_CLIQUES, HOJE - datetime.timedelta(days=35))
        dias = [ini + datetime.timedelta(days=i) for i in range((ONTEM - ini).days + 1)]
        dias = [d for d in dias if vr["fonte_dia"].get("instagram", {}).get(d.isoformat()) != "API" or (HOJE - d).days <= 4]
        for d in dias:
            t0 = int(datetime.datetime(d.year, d.month, d.day, tzinfo=FZ).timestamp())
            q = urllib.parse.urlencode({"metric": "views", "period": "day", "metric_type": "total_value",
                                        "since": t0, "until": t0 + 86400, "access_token": IGT})
            r = baixar("https://graph.facebook.com/v21.0/17841475618083089/insights?" + q)
            for x in r.get("data", []):
                v = (x.get("total_value") or {}).get("value")
                if v is not None:
                    guardar("instagram", d.isoformat(), v, "API")
    except Exception as e:
        erros.append(f"Instagram: {type(e).__name__} {getattr(e, 'code', '')}".strip())

# YouTube: views do canal (total) a cada leitura; views de um dia = total no fim do dia - total no fim do dia anterior
YK = os.environ.get("YOUTUBE_API_KEY", "")
if YK:
    try:
        u = "https://www.googleapis.com/youtube/v3/channels?" + urllib.parse.urlencode({"part": "statistics", "forHandle": "SertanejaChic", "key": YK})
        total = int(baixar(u)["items"][0]["statistics"]["viewCount"])
        vr["acumulado"]["youtube"][HOJE.isoformat()] = total
        ac = vr["acumulado"]["youtube"]
        for k in sorted(ac):
            d = datetime.date.fromisoformat(k)
            ant = (d - datetime.timedelta(days=1)).isoformat()
            if ant in ac and ac[k] >= ac[ant]:
                guardar("youtube", k, ac[k] - ac[ant], "API")
    except Exception as e:
        erros.append(f"YouTube: {type(e).__name__}")

# Threads: views do perfil por dia, API do Threads (fontes.py; usa o Windsor só de reserva)
if os.environ.get("THREADS_TOKEN") or WK:
    try:
        sys.path.insert(0, AQUI)
        import fontes
        for x in fontes.ler("threads", ["date", "profile_views"], 35):
            if x.get("date") and x.get("profile_views") is not None:
                guardar("threads", x["date"], x["profile_views"], "API" if os.environ.get("THREADS_TOKEN") else "Windsor")
    except Exception as e:
        erros.append(f"Threads: {type(e).__name__}")

vr["atualizado"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
gravar("data/views_redes.json", vr)

# ---------- cliques por dia e por origem ----------
cd = ler("data/cliques_dia.json", {})
cd.setdefault("dias", {})


def worker_cliques(dias):
    return baixar(f"{WURL}/cliques?dias={dias}", {"Authorization": f"Bearer {WKEY}"}).get("por_origem") or {}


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
           "nota": "Views da conta inteira em cada rede (Pinterest = impressões, Threads = views do perfil, Facebook = visualizações da página). "
                   "Só dias fechados; cada rede só nos dias com views. Vitrine entra no total. Testes fora."}
    gravar("data/ctr.json", ctr)
    print("taxa 30 dias:", ctr["d30"]["taxa"], "% | 7 dias:", ctr["d7"]["taxa"], "% | erros:", erros)
else:
    print("sem cliques por dia; data/ctr.json não foi gravado | erros:", erros)
