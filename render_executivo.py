#!/usr/bin/env python3
"""Relatório executivo (1ª página fixa do relatório diário, decisão de 12/12/2026).

Uso: render_executivo.py [relatorio.json] [saida.png] [--json data/executivo.json]
- Sem relatorio.json: usa o mais recente de relatorios/.
- Sem saida.png: só grava o JSON (usado pelo botão Atualizar dos apps).

Formato fixo, sempre os mesmos blocos e na mesma ordem, uma única página 1080x1920:
  1. Cabeçalho (data e hora dos dados)
  2. Números da semana: seguidores, views dos vídeos, cliques, pedidos, vendas (GMV), comissão
  3. Redes: seguidores, variação na semana, views/alcance e cliques de cada rede
  4. Taxa de cliques por views, 30 dias (pedido de 22/12/2026; data/ctr.json, ctr_dados.py)
  5. Top 3 vídeos da semana
  6. Destaque, atenção e ação
  7. Próximos posts
Bloco sem dado mostra "–", nunca some."""
import json, sys, os, glob, datetime, textwrap
from paleta import COR, NOME as NOME_REDE, ORDEM, MARCA, OURO, legenda

FZ = datetime.timezone(datetime.timedelta(hours=-3))
AQUI = os.path.dirname(os.path.abspath(__file__))
# ordem da paleta única (14/12/2026): TikTok, Instagram, YouTube, Facebook, Threads, Pinterest
REDES = [(k, NOME_REDE[k]) for k in ORDEM]
ORIGEM_REDE = {"tt": "tiktok", "ig": "instagram", "yt": "youtube", "pin": "pinterest", "threads": "threads", "fb": "facebook"}


def ler(p):
    try:
        return json.load(open(os.path.join(AQUI, p), encoding="utf-8"))
    except Exception:
        return None


def num(v):
    return "–" if v is None else f"{int(round(v)):,}".replace(",", ".")


def sg(v):
    if v is None: return "–"
    v = int(v)
    return f"+{num(v)}" if v > 0 else (num(v) if v < 0 else "0")


def brl(v):
    return "–" if v is None else f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar(d):
    """Junta o relatório do dia com os arquivos mais novos de data/ e calcula os números do executivo."""
    agora = datetime.datetime.now(FZ)
    d = json.loads(json.dumps(d))
    # leitura ao vivo do botão Atualizar (TikTok e Instagram), se for do mesmo dia do relatório
    av = ler("data/ao_vivo.json") or {}
    if av.get("gerado_em"):
        dia_av = datetime.datetime.fromisoformat(av["gerado_em"]).astimezone(FZ).date()
        try: dia_rel = datetime.datetime.strptime(d.get("date") or "", "%d/%m/%Y").date()
        except Exception: dia_rel = dia_av
        if dia_av >= dia_rel:  # leitura ao vivo igual ou mais nova que o relatório
            for k, v in (av.get("followers") or {}).items():
                d.setdefault("followers", {})[k] = v
            for x in d.get("videos", []):
                y = next((z for z in av.get("videos", []) if z.get("nome") == x.get("nome") and z.get("data") == x.get("data")), None)
                if y:
                    for r in ("tiktok", "instagram", "youtube"):
                        if y.get(r) is not None: x[r] = y[r]
    th = d.get("threads") or ler("data/threads.json") or {}
    fb = ler("data/facebook.json") or d.get("facebook") or {}
    if (d.get("facebook") or {}).get("alcance") and not fb.get("alcance"):
        fb = dict(fb, alcance=d["facebook"]["alcance"])
    pin = d.get("pinterest") or {}
    cl = d.get("cliques") if (d.get("cliques") or {}).get("por_origem") else ((ler("data/cliques.json") or {}).get("d7") or {})
    seg = dict(d.get("followers") or {})
    if th.get("seguidores"): seg["threads"] = th["seguidores"]
    if fb.get("seguidores"): seg["facebook"] = {"now": fb["seguidores"].get("now"), "d1": fb["seguidores"].get("d1"), "d7": fb["seguidores"].get("d7")}

    vids = d.get("videos") or []
    soma = lambda r: sum((v.get(r) or 0) for v in vids)
    cli_rede = {k: 0 for k, _ in REDES}; cli_outros = 0
    for o, n in (cl.get("por_origem") or {}).items():
        r = ORIGEM_REDE.get(o.split("-")[0])
        if r: cli_rede[r] += n
        else: cli_outros += n
    alcance = {"tiktok": soma("tiktok"), "instagram": soma("instagram"), "youtube": soma("youtube"),
               "pinterest": pin.get("impressoes"), "threads": (th.get("perfil") or {}).get("views_7d"),
               "facebook": fb.get("alcance") or None}
    redes = [{"rede": n, "chave": k, "seguidores": (seg.get(k) or {}).get("now"), "semana": (seg.get(k) or {}).get("d7"),
              "views": alcance[k], "cliques": cli_rede[k]} for k, n in REDES]

    tk = d.get("vendas") or ler("data/vendas.json") or {}
    sh = ler("data/vendas_shopee.json") or {}
    vendas = {"pedidos": (tk.get("pedidos") or 0) + (sh.get("pedidos") or 0),
              "gmv": (tk.get("gmv") or 0) + (sh.get("gmv") or 0),
              "comissao": (tk.get("comissao") or 0) + (sh.get("comissao") or 0),
              "tiktok": {"pedidos": tk.get("pedidos"), "gmv": tk.get("gmv"), "comissao": tk.get("comissao"), "periodo": tk.get("periodo")},
              "shopee": {"pedidos": sh.get("pedidos"), "gmv": sh.get("gmv"), "comissao": sh.get("comissao"), "periodo": sh.get("periodo")}}

    # Awin (lojas parceiras: Arno, Kabum, Stanley...), de data/awin.json (awin_dados.py, a cada 2 horas)
    aw = ler("data/awin.json") or {}
    def aw_soma(per, campo):
        return sum((x.get(campo) or 0) for x in (aw.get(per) or []))
    awin = None
    if aw.get("status") == "ok":
        awin = {"cliques_hoje": aw_soma("hoje", "cliques"), "cliques_7d": aw_soma("ultimos_7_dias", "cliques"),
                "cliques_30d": aw_soma("ultimos_30_dias", "cliques"), "vendas_30d": aw_soma("ultimos_30_dias", "vendas"),
                "valor_30d": aw_soma("ultimos_30_dias", "valor_vendido"), "comissao_30d": aw_soma("ultimos_30_dias", "comissao"),
                "atualizado": aw.get("atualizado")}
    vendas["awin"] = awin
    # linha "Loja Arno": cliques nos links de afiliado da Arno (Awin, 7 dias); aparece também nos apps sem atualizá-los
    if aw.get("status") == "ok":
        arno = lambda per, c: sum((x.get(c) or 0) for x in (aw.get(per) or []) if x.get("id") == 108626 or "arno" in str(x.get("anunciante", "")).lower())
        awin["arno"] = {"cliques_hoje": arno("hoje", "cliques"), "cliques_7d": arno("ultimos_7_dias", "cliques"),
                        "cliques_30d": arno("ultimos_30_dias", "cliques"), "vendas_30d": arno("ultimos_30_dias", "vendas"),
                        "comissao_30d": arno("ultimos_30_dias", "comissao")}
        redes.append({"rede": "Loja Arno (Awin)", "seguidores": None, "semana": None, "views": None,
                      "cliques": awin["arno"]["cliques_7d"]})

    # top 3: soma das 6 redes; Facebook, Threads e Pinterest por vídeo vêm de data/videos_hist.json (hist_videos.py)
    hist = ler("data/videos_hist.json") or []
    def completo(v):
        x = {"nome": v.get("nome"), "data": v.get("data")}
        h = next((z for z in hist if z.get("data") == v.get("data") and z.get("nome") == v.get("nome")), None) or {}
        for r in ORDEM:
            x[r] = v.get(r) if v.get(r) is not None else h.get(r)
        x["total"] = sum((x[r] or 0) for r in ORDEM)
        return x
    top = sorted((completo(v) for v in vids), key=lambda v: -v["total"])[:3]

    rs = d.get("resumo") or []
    resumo = {"destaque": d.get("destaque") or (rs[0] if len(rs) > 0 else None),
              "atencao": d.get("alerta") or (rs[1] if len(rs) > 1 else None),
              "acao": d.get("acao") or (rs[2] if len(rs) > 2 else None)}

    def futuro(a):
        try:
            dd, hh = a[:5], a[6:11]
            t = datetime.datetime(agora.year, int(dd[3:5]), int(dd[:2]), int(hh[:2]), int(hh[3:5]), tzinfo=FZ)
            return t >= agora - datetime.timedelta(minutes=30)
        except Exception:
            return True
    prox = [a for a in (d.get("agenda") or []) if futuro(a)][:5]

    tot_seg = sum((r["seguidores"] or 0) for r in redes)
    tot_sem = sum((r["semana"] or 0) for r in redes)
    dias_cl = len(cl.get("por_dia") or {}) or 7
    return {
        "gerado_em": agora.isoformat(), "data": d.get("date"), "hora": agora.strftime("%H:%M"),
        "kpis": {"seguidores": tot_seg, "seguidores_semana": tot_sem,
                 "views_semana": soma("tiktok") + soma("instagram") + soma("youtube"), "videos_semana": len(vids),
                 "cliques_7d": cl.get("total_cliques"), "cliques_dia": round((cl.get("total_cliques") or 0) / dias_cl, 1),
                 "pedidos": vendas["pedidos"], "gmv": vendas["gmv"], "comissao": vendas["comissao"]},
        "redes": redes, "cliques_outros": cli_outros, "vendas": vendas, "top": top, "resumo": resumo, "proximos": prox,
        "ctr": ler("data/ctr.json"),
    }


def desenhar(e, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    BG = "#FBF7F4"; INK = "#2B2320"; MUTED = "#7A6D66"; CARD = "#FFFFFF"; LINE = "#E8DED8"
    PINK = MARCA; WINE = MARCA; GOOD = "#2E8B57"; BAD = "#C0392B"
    W, H = 1080, 1920
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=BG)
    Y = lambda px: 1 - px / H
    X = lambda px: px / W
    esc = lambda s: str(s).replace("$", r"\$")
    wrap = lambda t, w: "\n".join(textwrap.wrap(str(t or "–"), w)) or "–"

    def card(x, top, w, h, titulo=None):
        ax = fig.add_axes([X(x), Y(top + h), X(w), h / H]); ax.axis("off"); ax.set_xlim(0, w); ax.set_ylim(h, 0)
        ax.add_patch(FancyBboxPatch((0, 0), w, h, boxstyle="round,pad=0,rounding_size=14", fc=CARD, ec=LINE))
        if titulo: ax.text(28, 40, titulo, fontsize=15, fontweight="bold", color=WINE, va="center")
        return ax

    k = e["kpis"]
    aw = (e.get("vendas") or {}).get("awin")
    fig.text(X(56), Y(52), "Sertaneja Chic", fontsize=30, fontweight="bold", color=INK, va="center")
    fig.text(X(56), Y(100), "Relatório executivo", fontsize=16, color=MARCA, fontweight="bold", va="center")
    fig.text(X(1024), Y(100), f"{e['data']} · dados de {e['hora']}", fontsize=13, color=MUTED, va="center", ha="right")

    # 1 números da semana
    tiles = [("Seguidores", num(k["seguidores"]), f"{sg(k['seguidores_semana'])} na semana", k["seguidores_semana"]),
             ("Views dos vídeos", num(k["views_semana"]), f"{k['videos_semana']} vídeos da semana", None),
             ("Cliques 7 dias", num(k["cliques_7d"]), f"média {str(k['cliques_dia']).replace('.', ',')} por dia" + (f" · Awin {num(aw['cliques_7d'])}" if aw else ""), None),
             ("Pedidos", num(k["pedidos"]), "TikTok Shop + Shopee" + (f" · Awin {num(aw['vendas_30d'])}" if aw else ""), None),
             ("Vendas (GMV)", brl(k["gmv"]), "total das 2 lojas" + (f" · Awin {brl(aw['valor_30d'])}" if aw else ""), None),
             ("Comissão", brl(k["comissao"]), "total das 2 lojas" + (f" · Awin {brl(aw['comissao_30d'])}" if aw else ""), None)]
    tw, th, gap = 310, 130, 21
    for i, (t, v, s, sinal) in enumerate(tiles):
        x = 56 + (i % 3) * (tw + gap); top = 140 + (i // 3) * (th + 18)
        ax = card(x, top, tw, th)
        ax.add_patch(FancyBboxPatch((0, 0), 8, th, boxstyle="square,pad=0", fc=MARCA if i < 3 else OURO, ec="none"))
        ax.text(30, 30, t, fontsize=12.5, color=MUTED, va="center")
        ax.text(30, 70, esc(v), fontsize=25 if len(v) < 11 else 21, fontweight="bold", color=INK, va="center")
        cor = MUTED if sinal is None else (GOOD if sinal > 0 else BAD if sinal < 0 else MUTED)
        ax.text(30, 108, esc(s), fontsize=11, color=cor, va="center")

    # 2 redes
    top = 430; h = 396
    ax = card(56, top, 968, h, "Redes")
    cols = [(28, "Rede", "left"), (380, "Seguidores", "right"), (540, "Semana", "right"), (770, "Views / alcance", "right"), (940, "Cliques", "right")]
    for x, t, ha in cols: ax.text(x, 86, t, fontsize=11, color=MUTED, ha=ha, va="center")
    ax.plot([28, 940], [104, 104], color=LINE, lw=1)
    for i, r in enumerate(e["redes"]):
        y = (136 + i * 44) if len(e["redes"]) <= 6 else (130 + i * 35)
        cor_r = COR.get(r.get("chave") or "", None)
        if cor_r:
            ax.add_patch(FancyBboxPatch((28, y - 9), 18, 18, boxstyle="round,pad=0,rounding_size=3", fc=cor_r, ec="none"))
        ax.text(56, y, r["rede"], fontsize=13.5, color=INK, va="center", fontweight="bold")
        ax.text(380, y, num(r["seguidores"]), fontsize=13.5, color=INK, va="center", ha="right")
        s = r["semana"]; cor = GOOD if (s or 0) > 0 else BAD if (s or 0) < 0 else MUTED
        ax.text(540, y, sg(s), fontsize=13.5, color=cor, va="center", ha="right")
        ax.text(770, y, num(r["views"]), fontsize=13.5, color=INK, va="center", ha="right")
        ax.text(940, y, num(r["cliques"]), fontsize=13.5, color=INK, va="center", ha="right")
    tem_arno = any(r["rede"].startswith("Loja Arno") for r in e["redes"])
    ax.text(28, 374, ("Views = vídeos da semana · Pinterest = impressões · Threads = views do perfil · Facebook = alcance · Loja Arno = cliques nos links da Awin"
            if tem_arno else "Views = vídeos da semana (TikTok, Instagram, YouTube) · Pinterest = impressões · Threads = views do perfil · Facebook = alcance")
            + (f" · outros cliques: {e['cliques_outros']}" if e["cliques_outros"] else ""), fontsize=9, color=MUTED, va="center")

    # 3 taxa de cliques por views, 30 dias (22/12/2026)
    top = 840; h = 290
    ax = card(56, top, 968, h, "Taxa de cliques por views · 30 dias")
    c = e.get("ctr") or {}
    m30, m7 = c.get("d30") or {}, c.get("d7") or {}
    pct = lambda v: "–" if v is None else (f"{v:.2f}".replace(".", ",") + "%")
    dm = lambda iso: f"{iso[8:10]}/{iso[5:7]}" if iso else "–"
    if m30.get("taxa") is not None:
        ax.text(940, 40, f"{dm(m30.get('inicio'))} a {dm(m30.get('fim'))} · dias fechados", fontsize=10, color=MUTED, ha="right", va="center")
        ax.text(28, 100, pct(m30["taxa"]), fontsize=34, fontweight="bold", color=WINE, va="center")
        ax.text(28, 142, f"1 clique a cada {num(m30.get('um_a_cada'))} views", fontsize=11.5, color=INK, va="center")
        ax.text(28, 166, f"{num(m30.get('cliques'))} cliques · {num(m30.get('views'))} views", fontsize=10, color=MUTED, va="center")
        if m7.get("taxa") is not None:
            d = m7["taxa"] - m30["taxa"]
            cor7 = GOOD if d > 0.005 else BAD if d < -0.005 else MUTED
            ax.text(28, 196, f"Últimos 7 dias: {pct(m7['taxa'])}", fontsize=11, color=cor7, va="center", fontweight="bold")
        # régua da meta: 0 a 2%, marcas em 1,5% (03/01) e 2%
        x0, wl, yb = 28, 290, 258
        ax.add_patch(FancyBboxPatch((x0, yb - 6), wl, 12, boxstyle="round,pad=0,rounding_size=6", fc=LINE, ec="none"))
        ax.add_patch(FancyBboxPatch((x0, yb - 6), max(4, wl * min(m30["taxa"], 2.0) / 2.0), 12, boxstyle="round,pad=0,rounding_size=6", fc=WINE, ec="none"))
        for mt, rot in [(1.5, "meta 1,5% em 03/01"), (2.0, "2%")]:
            xm = x0 + wl * mt / 2.0
            ax.plot([xm, xm], [yb - 11, yb + 11], color=INK, lw=1.4)
            ax.text(xm - (4 if mt < 2 else 0), yb - 16, rot, fontsize=8.5, color=MUTED, ha="right" if mt < 2 else "center", va="bottom")
        # uma linha por rede, na cor da paleta
        redes_c = [r for r in (m30.get("redes") or [])]
        esc_max = max([2.0] + [r["taxa"] or 0 for r in redes_c])
        for i, r in enumerate(redes_c):
            y = 84 + i * 31
            ax.add_patch(FancyBboxPatch((370, y - 8), 16, 16, boxstyle="round,pad=0,rounding_size=3", fc=COR[r["chave"]], ec="none"))
            ax.text(394, y, NOME_REDE[r["chave"]], fontsize=11.5, color=INK, va="center", fontweight="bold")
            if r.get("taxa") is not None:
                ax.add_patch(FancyBboxPatch((520, y - 6), max(3, 250 * r["taxa"] / esc_max), 12, boxstyle="round,pad=0,rounding_size=5", fc=COR[r["chave"]], ec="none"))
                ax.text(860, y, pct(r["taxa"]), fontsize=11.5, color=INK, va="center", ha="right", fontweight="bold")
                ax.text(940, y, f"{num(r['cliques'])}/{num(r['views'])}" if r["views"] < 100000 else num(r["cliques"]), fontsize=8.5, color=MUTED, va="center", ha="right")
            else:
                ax.text(860, y, "sem dado", fontsize=10.5, color=MUTED, va="center", ha="right")
        ax.text(370, 268, "cliques / views da conta inteira · Pinterest = impressões · Threads = views do perfil · vitrine só no total", fontsize=7.8, color=MUTED, va="center")
    else:
        ax.text(28, 110, "Taxa de cliques ainda sem dado (aparece na próxima atualização).", fontsize=12, color=MUTED, va="center")

    # 4 top vídeos
    top = 1146; h = 216
    ax = card(56, top, 968, h, "Top 3 vídeos da semana")
    if e["top"]:
        m = max(v["total"] for v in e["top"]) or 1
        for i, v in enumerate(e["top"]):
            y = 86 + i * 48
            ax.text(28, y, f"{i + 1}. {v['nome']} ({v['data']})", fontsize=13, color=INK, va="center", fontweight="bold")
            x0 = 470
            for r in ORDEM:
                w = 260 * (v.get(r) or 0) / m
                if w > 0: ax.barh(y, w, left=x0, height=22, color=COR[r]); x0 += w
            ax.text(x0 + 12, y, num(v["total"]), fontsize=13, color=INK, va="center", fontweight="bold")
            ax.text(28, y + 22, " · ".join(f"{NOME_REDE[r]} {num(v.get(r))}" for r in ORDEM), fontsize=9.3, color=MUTED, va="center")
    else:
        ax.text(28, 110, "Sem vídeos na semana.", fontsize=12, color=MUTED, va="center")
    legenda(ax, 330, 40, passo=105, fs=9.5, transform=ax.transData)

    # 5 destaque / atenção / ação
    top = 1378; h = 310
    ax = card(56, top, 968, h, "Leitura do dia (texto da manhã)")
    for i, (rot, chave) in enumerate([("Destaque", "destaque"), ("Atenção", "atencao"), ("Ação", "acao")]):
        y = 70 + i * 79
        ax.text(28, y, rot, fontsize=13, color=MARCA, fontweight="bold", va="top")
        ax.text(170, y, esc(wrap(e["resumo"].get(chave), 92)), fontsize=11.5, color=INK, va="top", linespacing=1.3)

    # 6 próximos posts
    top = 1704; h = 184
    ax = card(56, top, 968, h, "Próximos posts")
    for i, a in enumerate(e["proximos"] or ["Sem agenda lida"]):
        ax.text(28, 72 + i * 24, esc(textwrap.shorten(a, 95, placeholder="…")), fontsize=11.5, color=INK, va="center")

    fig.text(X(56), Y(1902), "Página 1: resumo executivo. Nas próximas páginas: painel completo de cada rede, fontes e atrasos dos dados.",
             fontsize=9.5, color=MUTED, va="center")
    fig.savefig(out, facecolor=BG, dpi=100)


def main(args):
    js = None
    if "--json" in args:
        i = args.index("--json"); js = args[i + 1]; args = args[:i] + args[i + 2:]
    src = args[0] if args else sorted(glob.glob(os.path.join(AQUI, "relatorios", "*.json")))[-1]
    d = json.load(open(src, encoding="utf-8"))
    e = montar(d)
    if js:
        json.dump(e, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("JSON", js)
    if len(args) > 1:
        desenhar(e, args[1]); print("PNG", args[1])


if __name__ == "__main__":
    main(sys.argv[1:])
