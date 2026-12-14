#!/usr/bin/env python3
"""Paleta única de cores por rede (pedido dela em 14/12/2026), usada em TODOS os relatórios e nos apps.
TikTok preto · Instagram rosa · YouTube vermelho · Facebook azul · Threads amarelo · Pinterest verde.
Os apps (app/src/app.js e docs/app.js) repetem as mesmas cores em CORES_REDE: mude os dois juntos."""

COR = {
    "tiktok": "#111111",     # preto
    "instagram": "#E1306C",  # rosa
    "youtube": "#E52D27",    # vermelho
    "facebook": "#1877F2",   # azul
    "threads": "#F2B400",    # amarelo
    "pinterest": "#2E9E44",  # verde
}
NOME = {"tiktok": "TikTok", "instagram": "Instagram", "youtube": "YouTube",
        "facebook": "Facebook", "threads": "Threads", "pinterest": "Pinterest"}
# ordem fixa das redes nas barras, tabelas e legendas
ORDEM = ["tiktok", "instagram", "youtube", "facebook", "threads", "pinterest"]
# cor de destaque da marca (títulos, rótulos): não é cor de rede, para não confundir com o Instagram
MARCA = "#43122A"   # vinho
OURO = "#B7791F"    # dourado (detalhes que não são rede)

# origem dos cliques (Worker) -> rede
ORIGEM_REDE = {"tt": "tiktok", "ig": "instagram", "yt": "youtube", "pin": "pinterest", "threads": "threads",
               "th": "threads", "fb": "facebook"}


def rede_da_origem(o):
    return ORIGEM_REDE.get(str(o).split("-")[0])


def legenda(ax, x, y, redes=None, passo=0.155, fs=9.5, transform=None, cor_texto="#7A6D66", gap=None):
    """Legenda de cores (quadradinho colorido + nome da rede) numa linha. x, y em coordenadas do eixo (0 a 1),
    ou nas do `transform` dado (ex.: ax.transData)."""
    tr = transform if transform is not None else ax.transAxes
    for j, k in enumerate(redes or ORDEM):
        xx = x + j * passo
        ax.text(xx, y, "\u25A0", fontsize=fs * 1.45, color=COR[k], va="center", transform=tr)
        ax.text(xx + (gap if gap is not None else passo * 0.21), y, NOME[k], fontsize=fs, color=cor_texto, va="center", transform=tr)
