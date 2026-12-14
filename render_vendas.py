#!/usr/bin/env python3
"""PÁGINA DE VENDAS (página própria no Telegram, no mesmo formato da aba Vendas dos apps).
Uso: render_vendas.py relatorio.json saida.png
Lê: vendas do relatório (ou data/vendas.json), data/vendas_shopee.json e data/awin.json.
Ordem fixa: total das lojas > TikTok Shop (4 números + tabela de produtos) > Shopee (idem) > Awin > fonte.
Cores da paleta única (paleta.py). Largura 1080 px; paginar.py corta em 9:16 se passar de 1920 px."""
import json, sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from paleta import COR, MARCA, OURO

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"; GOOD="#2E8B57"
SHOPEE="#EE4D2D"  # cor da loja Shopee (não é rede social, por isso fora da paleta de redes)
W=1080

def brl(v): return ("R$ "+f"{float(v or 0):,.2f}".replace(",","X").replace(".",",").replace("X",".")).replace("$",r"\$")
def num(v): return f"{int(v or 0):,}".replace(",",".")
def esc(t): return str(t or "").replace("$",r"\$")
def corta(t,n):
    t=str(t or ""); return t if len(t)<=n else t[:n-1].rstrip()+"…"

def ler(p):
    try: return json.load(open(p,encoding="utf-8"))
    except Exception: return None

def main(src,out):
    d=json.load(open(src,encoding="utf-8"))
    here=os.path.dirname(os.path.abspath(__file__))
    tt=d.get("vendas") or ler(os.path.join(here,"data","vendas.json")) or {}
    sh=ler(os.path.join(here,"data","vendas_shopee.json")) or {}
    aw=ler(os.path.join(here,"data","awin.json")) or {}

    RH=40
    def h_loja(x):
        np_=len((x.get("produtos") or [])[:8])
        return 70+150+30+ (np_+1)*RH + 48 + (34 if x.get("concluidos") is not None and x is sh else 0)
    secs=[("total",170)]
    if tt: secs.append(("tt",h_loja(tt)))
    if sh: secs.append(("sh",h_loja(sh)))
    secs.append(("aw",230))
    GAP=22; y=150; pos={}
    for k,h in secs: pos[k]=(y,h); y+=h+GAP
    H=y+60
    fig=plt.figure(figsize=(W/100,H/100),dpi=100,facecolor=BG)
    Y=lambda px:1-px/H

    fig.text(0.05,Y(45),"Vendas",fontsize=30,fontweight="bold",color=INK,va="top")
    fig.text(0.05,Y(100),f"Sertaneja Chic • {d.get('date','')} • TikTok Shop, Shopee e Awin",fontsize=15,color=MUTED,va="top")

    def caixa(k,barra=None):
        t,h=pos[k]
        ax=fig.add_axes([0.05,Y(t+h),0.90,h/H]); ax.axis("off")
        ax.set_xlim(0,972); ax.set_ylim(h,0)
        ax.add_patch(FancyBboxPatch((0,0),972,h,boxstyle="round,pad=0,rounding_size=14",fc=CARD,ec=LINE))
        if barra: ax.add_patch(FancyBboxPatch((0,0),12,h,boxstyle="round,pad=0,rounding_size=6",fc=barra,ec="none"))
        return ax,h

    # 1 total das duas lojas
    ax,h=caixa("total",MARCA)
    n=(tt.get("pedidos") or 0)+(sh.get("pedidos") or 0)
    g=(tt.get("gmv") or 0)+(sh.get("gmv") or 0)
    c=(tt.get("comissao") or 0)+(sh.get("comissao") or 0)
    ax.text(36,40,"Total das 2 lojas (TikTok Shop + Shopee)",fontsize=14,fontweight="bold",color=MARCA,va="center")
    for i,(rot,val) in enumerate([("Pedidos",num(n)),("Valor vendido (GMV)",brl(g)),("Comissão",brl(c))]):
        x=36+i*310
        ax.text(x,100,val,fontsize=26,fontweight="bold",color=INK,va="center")
        ax.text(x,140,rot,fontsize=11,color=MUTED,va="center")

    # 2 e 3 lojas, no formato da aba Vendas do app
    def loja(k,x,titulo,cor):
        ax,h=caixa(k,cor)
        ax.text(36,38,titulo,fontsize=16,fontweight="bold",color=INK,va="center")
        ax.text(936,38,esc("período "+str(x.get("periodo") or "–")),fontsize=10.5,color=MUTED,va="center",ha="right")
        tiles=[("Pedidos",num(x.get("pedidos"))),("Valor vendido (GMV)",brl(x.get("gmv"))),
               ("Comissão",brl(x.get("comissao"))),("Reembolsos",num(x.get("reembolsos")))]
        tw=216; ty=70
        for i,(rot,val) in enumerate(tiles):
            tx=36+i*(tw+12)
            ax.add_patch(FancyBboxPatch((tx,ty),tw,130,boxstyle="round,pad=0,rounding_size=10",fc="#FBF7F4",ec=LINE))
            ax.text(tx+18,ty+36,rot,fontsize=10.5,color=MUTED,va="center")
            ax.text(tx+18,ty+88,val,fontsize=22 if len(val)<12 else 18,fontweight="bold",color=INK,va="center")
        y=ty+130+30
        if k=="sh" and x.get("concluidos") is not None:
            ax.text(36,y,esc(f"{num(x.get('concluidos'))} concluídos (comissão {brl(x.get('comissao_concluida')).replace(chr(92),'')}) · "
                             f"{num(x.get('pendentes'))} pendentes (comissão {brl(x.get('comissao_pendente')).replace(chr(92),'')})"),
                    fontsize=10.5,color=INK,va="center")
            y+=34
        cols=[(36,"Produto","left"),(640,"Pedidos","right"),(790,"Valor","right"),(936,"Comissão","right")]
        for cx,rot,al in cols: ax.text(cx,y,rot,fontsize=10.5,fontweight="bold",color=MUTED,va="center",ha=al)
        ax.plot([36,936],[y+18,y+18],color=LINE,lw=1)
        for i,p in enumerate((x.get("produtos") or [])[:8]):
            yy=y+RH*(i+1)
            ax.text(36,yy,esc(corta(p.get("nome"),52)),fontsize=11,color=INK,va="center")
            ax.text(640,yy,num(p.get("pedidos")),fontsize=11,color=INK,va="center",ha="right")
            ax.text(790,yy,brl(p.get("valor")),fontsize=11,color=INK,va="center",ha="right")
            ax.text(936,yy,brl(p.get("comissao")),fontsize=11,fontweight="bold",color=GOOD,va="center",ha="right")
        ax.text(36,h-30,esc(corta(f"{x.get('fonte') or ''} · período {x.get('periodo') or '–'}",150)),fontsize=9.5,color=MUTED,va="center")
    if tt: loja("tt",tt,"TikTok Shop",COR["tiktok"])
    if sh: loja("sh",sh,"Shopee",SHOPEE)

    # 4 Awin (mesmo conteúdo que ficava no painel geral)
    ax,h=caixa("aw",OURO)
    ax.text(36,38,"Awin · lojas parceiras (Arno, Kabum, Stanley...)",fontsize=16,fontweight="bold",color=INK,va="center")
    if aw.get("status")=="ok":
        so=lambda per,c:sum((x.get(c) or 0) for x in (aw.get(per) or []))
        cards=[("Cliques hoje",num(so("hoje","cliques")),""),("Cliques 7 dias",num(so("ultimos_7_dias","cliques")),""),
               ("Cliques 30 dias",num(so("ultimos_30_dias","cliques")),""),
               ("Vendas 30 dias",num(so("ultimos_30_dias","vendas")),brl(so("ultimos_30_dias","valor_vendido"))),
               ("Comissão 30 dias",brl(so("ultimos_30_dias","comissao")),"pendente "+brl(so("ultimos_30_dias","comissao_pendente"))),
               ("Confirmada",brl(so("ultimos_30_dias","comissao_confirmada")),"30 dias")]
        for i,(r,val,sub) in enumerate(cards):
            xx=36+i*152
            ax.text(xx,92,val,fontsize=18 if len(val)<9 else 14,fontweight="bold",color=INK,va="center")
            ax.text(xx,124,r,fontsize=9.5,color=MUTED,va="center")
            if sub: ax.text(xx,146,sub,fontsize=8.8,color=MUTED,va="center")
        lojas=sorted(aw.get("ultimos_30_dias") or [],key=lambda x:-(x.get("cliques") or 0))
        txt="Por loja (30 dias): "+(" · ".join(f"{x['anunciante'].replace(' BR','')} {num(x.get('cliques'))} clique{'' if (x.get('cliques') or 0)==1 else 's'}, {num(x.get('vendas'))} venda{'' if (x.get('vendas') or 0)==1 else 's'}" for x in lojas[:5]) or "sem cliques")
        pa=(aw.get("vendas_30_dias_por_origem") or {}).get("pagina-arno") or {}
        at=str(aw.get("atualizado") or "")
        ax.text(36,182,esc(corta(txt,140)),fontsize=10,color=INK,va="center")
        ax.text(36,208,f"Página Arno: {num(pa.get('vendas'))} vendas em 30 dias · dados da Awin de {at[8:10]}/{at[5:7]} às {at[11:16]}",fontsize=9.5,color=MUTED,va="center")
    else:
        ax.text(36,110,"Awin sem dado hoje.",fontsize=12,color=MUTED,va="center")

    fig.text(0.05,Y(H-30),"Comissão é o que você recebe. GMV é o valor total das compras feitas pelos seus links.",fontsize=9.5,color=MUTED,va="center")
    fig.savefig(out,dpi=100,facecolor=BG); print(out)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
