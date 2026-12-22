#!/usr/bin/env python3
"""Relatório executivo da Sertaneja Chic (uma imagem). Uso: render_exec.py relatorio.json saida.png
Campos opcionais: resumo[3], influencers[{tema,criador,views,gancho,aplicar}], cliques (preenchido pelo workflow)."""
import json, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"
PINK="#E5127D"; WINE="#43122A"; GOOD="#2E8B57"; BAD="#C0392B"
COR={"tiktok":"#1F1F1F","instagram":"#C13584","youtube":"#D62828","pinterest":"#E60023","threads":"#000000"}
NOME={"tiktok":"TikTok","instagram":"Instagram","youtube":"YouTube","pinterest":"Pinterest","threads":"Threads"}
ORIGEM={"ig":"Instagram vitrine","yt":"YouTube vitrine","fb":"Facebook vitrine","th":"Threads vitrine","tt":"TikTok vitrine","ig-bio":"Instagram bio","ig-comentario":"Instagram comentários","yt-descricao":"YouTube descrição",
        "yt-comentario":"YouTube comentários","pin":"Pinterest","tt-bio":"TikTok bio","tt-comentario":"TikTok comentários",
        "threads":"Threads","whatsapp":"WhatsApp","shopee-video":"Shopee Vídeo","vitrine":"Link antigo"}

def sg(n):
    n = n or 0
    return f"+{n}" if n > 0 else str(n)
def wrap(t, w): return "\n".join(textwrap.wrap(str(t or ""), w)) or "–"
def brl(v): return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
def card(fig, x, y, w, h, title=None):
    ax = fig.add_axes([x, y, w, h]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", fc=CARD, ec=LINE, transform=ax.transAxes))
    if title: ax.text(0.03, 0.93, title, fontsize=13.5, fontweight="bold", color=WINE, va="top", transform=ax.transAxes)
    return ax

def main(src, out):
    d = json.load(open(src, encoding="utf-8"))
    ab = d.get("abandono") or {}
    ig_ab = sorted(ab.get("instagram") or [], key=lambda x: x["iso"])[-7:]
    S = 215 if ig_ab else 0                      # px extras para o bloco de abandono
    th = d.get("threads") or {}
    T = 270 if th else 0                          # px extras para o bloco do Threads
    S2 = S + T
    H = 15.9 + S2 / 100
    fig = plt.figure(figsize=(10.8, H), dpi=100, facecolor=BG)
    Y = lambda px: 1 - px / (H * 100)          # px do topo -> fração
    fig.text(0.05, Y(40), "Sertaneja Chic", fontsize=28, fontweight="bold", color=INK, va="top")
    fig.text(0.95, Y(52), f"Resumo executivo • {d['date']}", fontsize=14, color=MUTED, va="top", ha="right")

    # 1) Resumo (3 linhas)
    resumo = d.get("resumo") or [d.get("destaque"), d.get("alerta"), d.get("acao")]
    resumo = [r for r in resumo if r][:3]
    rot = ["Destaque", "Atenção", "Ação de hoje"]
    ax = card(fig, 0.05, Y(262), 0.90, 165/(H*100))
    for i, r in enumerate(resumo):
        yy = 0.88 - i * 0.31
        ax.text(0.03, yy, rot[i], fontsize=11, fontweight="bold", color=PINK, va="top", transform=ax.transAxes)
        ax.text(0.20, yy, wrap(r, 78), fontsize=11.5, color=INK, va="top", transform=ax.transAxes)

    # 2) Seguidores
    redes = [k for k in ["tiktok", "instagram", "youtube", "pinterest", "threads"] if k in d.get("followers", {})]
    cw = 0.90 / len(redes) - 0.012
    for i, k in enumerate(redes):
        f = d["followers"][k]
        ax = card(fig, 0.05 + i * (cw + 0.016), Y(392), cw, 110/(H*100))
        ax.add_patch(FancyBboxPatch((0, 0), 0.04, 1, boxstyle="round,pad=0,rounding_size=0.02", fc=COR[k], ec="none", transform=ax.transAxes))
        ax.text(0.12, 0.80, NOME[k], fontsize=12, color=MUTED, va="center", transform=ax.transAxes)
        ax.text(0.12, 0.47, f"{f['now']:,}".replace(",", "."), fontsize=24, fontweight="bold", color=INK, va="center", transform=ax.transAxes)
        c = GOOD if (f.get("d7") or 0) > 0 else (BAD if (f.get("d7") or 0) < 0 else MUTED)
        ax.text(0.12, 0.14, f"{sg(f.get('d1'))} dia  {sg(f.get('d7'))} semana", fontsize=10, color=c, va="center", transform=ax.transAxes)

    # 3) Vídeos
    vs = sorted(d.get("videos", []), key=lambda v: -(v.get("tiktok", 0) + v.get("instagram", 0)))
    ax = card(fig, 0.05, Y(790), 0.90, 370/(H*100), "Desempenho dos vídeos (views, últimos 7)")
    mx = max([v["tiktok"] + v["instagram"] for v in vs] + [1])
    for i, v in enumerate(vs[:7]):
        yy = 0.82 - i * 0.115
        tot = v["tiktok"] + v["instagram"]
        ax.text(0.03, yy, f"{v['nome']}  ({v['data']})", fontsize=11, color=INK, va="center", transform=ax.transAxes, fontweight="bold" if i == 0 else "normal")
        x0 = 0.30
        wt = 0.52 * v["tiktok"] / mx; wi = 0.52 * v["instagram"] / mx
        ax.barh(yy, wt, left=x0, height=0.06, color=COR["tiktok"], transform=ax.transAxes)
        ax.barh(yy, wi, left=x0 + wt, height=0.06, color=COR["instagram"], transform=ax.transAxes)
        ax.text(x0 + wt + wi + 0.01, yy, f"{tot}  (TT {v['tiktok']} · IG {v['instagram']})", fontsize=9.5, color=MUTED, va="center", transform=ax.transAxes)
    yt = d.get("youtube_dia") or []
    if yt:
        ax.text(0.03, 0.04, f"YouTube: {sum(x['views'] for x in yt):,} views em {len(yt)} dias com dado.".replace(",", "."), fontsize=10, color=MUTED, transform=ax.transAxes)

    # 3b) Abandono nos 3 primeiros segundos (Instagram) e quem assistiu até o fim (TikTok)
    if ig_ab:
        ax = card(fig, 0.05, Y(790 + 12 + S), 0.90, (S - 12) / (H * 100), "Abandono nos 3 primeiros segundos (Instagram) · menor é melhor")
        import unicodedata, re as _re
        def _tk(t):
            t = unicodedata.normalize("NFD", t.lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
            return {w for w in _re.findall(r"[a-z0-9]+", t) if len(w) > 3}
        usados = set(); nomes = {}
        for x in ig_ab:                      # 1) casa pelo nome do produto na legenda
            cand = [v for v in d.get("videos", []) if v["data"] == x["data"] and v["nome"] not in usados]
            pts = sorted(((len(_tk(v["nome"]) & _tk(x["nome"])), v["nome"]) for v in cand), reverse=True)
            if pts and pts[0][0] > 0:
                nomes[id(x)] = pts[0][1]; usados.add(pts[0][1])
        for x in ig_ab:                      # 2) sobra: o vídeo restante do dia
            if id(x) in nomes: continue
            cand = [v for v in d.get("videos", []) if v["data"] == x["data"] and v["nome"] not in usados]
            if len(cand) == 1: nomes[id(x)] = cand[0]["nome"]; usados.add(cand[0]["nome"])
        r = ab.get("resumo") or {}
        ax.text(0.97, 0.93, f"média 7 dias {r.get('ig_7d', '–')}% · 30 dias {r.get('ig_30d', '–')}%", fontsize=9.5, color=MUTED, va="top", ha="right", transform=ax.transAxes)
        for i, x in enumerate(ig_ab):
            yy = 0.76 - i * 0.105
            nm = nomes.get(id(x)) or x["nome"][:26]
            ax.text(0.03, yy, f"{nm}  ({x['data']})", fontsize=10, color=INK, va="center", transform=ax.transAxes)
            cor = GOOD if x["abandono"] < 55 else (BAD if x["abandono"] > 70 else "#D98E04")
            ax.barh(yy, 0.34 * x["abandono"] / 100, left=0.30, height=0.05, color=cor, transform=ax.transAxes)
            ax.text(0.30 + 0.34 * x["abandono"] / 100 + 0.01, yy, f"{x['abandono']:.0f}%", fontsize=9.5, color=INK, va="center", transform=ax.transAxes, fontweight="bold")
            extra = f"{x['views']} views · assistem {x['tempo']:.0f} s".replace(".0", "")
            ax.text(0.73, yy, extra, fontsize=8.8, color=MUTED, va="center", transform=ax.transAxes)

    # 3c) Threads (rede separada)
    if th:
        ax = card(fig, 0.05, Y(790 + 12 + S + 12 + T - 12), 0.90, (T - 12) / (H * 100), "Threads · engajamento e posts")
        p = th.get("perfil") or {}; u7 = th.get("ult7") or {}; tx = th.get("texto30") or {}; vd = th.get("video30") or {}
        sg_ = th.get("seguidores") or {}
        itens = [("Seguidores", f"{sg_.get('now', 0)}", f"{sg(sg_.get('d1'))} dia · {sg(sg_.get('d7'))} semana"),
                 ("Views do perfil", f"{p.get('views_7d', 0)}", f"7 dias · 30 dias: {p.get('views_30d', 0)}"),
                 ("Curtidas", f"{p.get('curtidas_7d', 0)}", f"7 dias · 30 dias: {p.get('curtidas_30d', 0)}"),
                 ("Respostas", f"{p.get('respostas_7d', 0)}", f"7 dias · 30 dias: {p.get('respostas_30d', 0)}")]
        for i, (a, b, c) in enumerate(itens):
            xx = 0.03 + i * 0.245
            ax.text(xx, 0.80, a, fontsize=10, color=MUTED, va="center", transform=ax.transAxes)
            ax.text(xx, 0.67, b, fontsize=21, fontweight="bold", color=INK, va="center", transform=ax.transAxes)
            ax.text(xx, 0.56, c, fontsize=8.6, color=MUTED, va="center", transform=ax.transAxes)
        ax.text(0.03, 0.45, f"Posts 7 dias: {u7.get('posts', 0)} · views {u7.get('views', 0)} · engajamento {u7.get('engajamento', 0)}%   |   Texto (30 d): {tx.get('posts', 0)} posts, {tx.get('views', 0)} views   |   Vídeo (30 d): {vd.get('posts', 0)} posts, {vd.get('views', 0)} views",
                fontsize=8.6, color=INK, va="center", transform=ax.transAxes)
        for i, x in enumerate((th.get("melhores") or [])[:4]):
            yy = 0.32 - i * 0.08
            ax.text(0.03, yy, f"{x['tipo']} {x['data']} · {x['texto'][:58]}", fontsize=9, color=INK, va="center", transform=ax.transAxes)
            ax.text(0.97, yy, f"{x['views']} views · {x['curtidas']} curtidas · {x['respostas']} respostas", fontsize=8.8, color=MUTED, va="center", ha="right", transform=ax.transAxes)

    # 4) Cliques e vendas
    ax = card(fig, 0.05, Y(1090 + S2), 0.44, 280/(H*100), "Cliques por origem (7 dias)")
    cl = d.get("cliques")
    if cl and cl.get("por_origem"):
        itens = sorted(cl["por_origem"].items(), key=lambda x: -x[1])[:6]
        ax.text(0.04, 0.78, f"{cl.get('total_cliques', 0)}", fontsize=26, fontweight="bold", color=INK, transform=ax.transAxes, va="center")
        ax.text(0.04, 0.70, "cliques no total (todos vão para o TikTok Shop, exceto Shopee Vídeo)", fontsize=8.5, color=MUTED, transform=ax.transAxes)
        m = max(v for _, v in itens) or 1
        for i, (k, v) in enumerate(itens):
            yy = 0.52 - i * 0.075
            ax.text(0.04, yy, ORIGEM.get(k, k), fontsize=10, color=INK, va="center", transform=ax.transAxes)
            ax.barh(yy, 0.30 * v / m, left=0.50, height=0.045, color=PINK, transform=ax.transAxes)
            ax.text(0.50 + 0.30 * v / m + 0.02, yy, str(v), fontsize=10, color=INK, va="center", transform=ax.transAxes)
    else:
        ax.text(0.04, 0.70, wrap("Sem dados ainda. Os links novos (/ig, /yt, /tt, /pin...) começam a contar assim que entrarem nas bios e nos comentários.", 42), fontsize=11, color=MUTED, va="top", transform=ax.transAxes)

    v = d.get("vendas")
    ax = card(fig, 0.51, Y(1090 + S2), 0.44, 280/(H*100), "Vendas (TikTok Shop)")
    if v:
        ax.text(0.04, 0.76, brl(v.get("gmv", 0)), fontsize=22, fontweight="bold", color=INK, transform=ax.transAxes, va="center")
        ax.text(0.04, 0.64, f"{v.get('pedidos', 0)} pedidos · comissão {brl(v.get('comissao', 0))} · {v.get('reembolsos', 0)} reembolsos", fontsize=9.5, color=MUTED, transform=ax.transAxes)
        for i, p in enumerate((v.get("produtos") or [])[:3]):
            ax.text(0.04, 0.52 - i * 0.10, f"{p['nome']}: {p['pedidos']} pedidos", fontsize=10.5, color=INK, va="center", transform=ax.transAxes)
        ax.text(0.04, 0.24, wrap(f"Período {v.get('periodo')}. {d.get('vendas_destaque', '')}", 52), fontsize=9, color=MUTED, va="top", transform=ax.transAxes)
    else:
        ax.text(0.04, 0.60, "Sem dados de vendas.", fontsize=11, color=MUTED, transform=ax.transAxes)

    # 5) Influencers
    infl = d.get("influencers")
    if not infl:
        infl = [{"tema": x.get("tema"), "criador": x.get("criador"), "views": x.get("views"), "gancho": x.get("porque"), "aplicar": x.get("ideia")} for x in (d.get("inspiracao", {}).get("videos") or [])]
    ax = card(fig, 0.05, Y(1395 + S2), 0.90, 270/(H*100), "Insights de outros influencers (ganchos dos 3 primeiros segundos)")
    for i, x in enumerate(infl[:2]):
        xx = 0.03 + i * 0.49
        ax.text(xx, 0.82, f"{x.get('tema')} · {x.get('criador')} · {x.get('views')}", fontsize=10.5, fontweight="bold", color=INK, va="top", transform=ax.transAxes)
        ax.text(xx, 0.68, "Gancho: " + wrap(x.get("gancho"), 52), fontsize=9.5, color=INK, va="top", transform=ax.transAxes)
        ax.text(xx, 0.40, "Nosso uso: " + wrap(str(x.get("aplicar") or "").replace("Nosso: ", ""), 50), fontsize=9.5, color=PINK, va="top", transform=ax.transAxes)
    ins = d.get("inspiracao") or {}
    if ins.get("sugeridas"):
        ax.text(0.03, 0.07, f"Hashtags sugeridas: {ins['sugeridas']}", fontsize=8.8, color=MUTED, transform=ax.transAxes)

    # 6) Agenda
    ax = card(fig, 0.05, Y(1510 + S2), 0.90, 95/(H*100), "Próximos posts")
    ag = (d.get("agenda") or [])[:4]
    ax.text(0.03, 0.30, "   ·   ".join(ag), fontsize=9.5, color=INK, va="center", transform=ax.transAxes, wrap=True)
    fig.text(0.05, Y(1535 + S2), wrap(d.get("youtube_nota", ""), 130).splitlines()[0], fontsize=8, color=MUTED, va="top")
    fig.savefig(out, facecolor=BG)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
