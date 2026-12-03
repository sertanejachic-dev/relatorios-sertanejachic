import json, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; EDGE="#E8DED8"
GOOD="#2E8B57"; ACC="#B7791F"; TK="#1F1F1F"; IG="#C13584"

def wrap(t, n): return "\n".join(textwrap.wrap(str(t), n))
def brl(x): return "R$ "+f"{x:,.2f}".replace(",","X").replace(".",",").replace("X",".")

def card(fig, x, y, w, h, bar=None):
    a=fig.add_axes([x,y,w,h]); a.axis("off")
    a.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.03",fc=CARD,ec=EDGE,transform=a.transAxes))
    if bar: a.add_patch(FancyBboxPatch((0,0),0.02,1,boxstyle="round,pad=0,rounding_size=0.01",fc=bar,ec="none",transform=a.transAxes))
    return a

def main(src, out):
    d=json.load(open(src, encoding="utf-8")); v=d["vendas"]
    fig=plt.figure(figsize=(10.8,12.0), dpi=100, facecolor=BG)
    fig.text(0.05,0.965,"Vendas e campeões", fontsize=30, fontweight="bold", color=INK, va="top")
    fig.text(0.05,0.925,f"Relatório diário • {d['date']}  •  pedidos de {v['periodo']}", fontsize=15, color=MUTED, va="top")

    # KPIs grandes
    kp=[("PEDIDOS VENDIDOS",str(v["pedidos"]),GOOD),("COMISSÃO RECEBIDA",brl(v["comissao"]),ACC),("VALOR VENDIDO",brl(v["gmv"]),TK)]
    for i,(t,n,c) in enumerate(kp):
        a=card(fig,0.05+i*0.3167,0.775,0.29,0.125,c)
        a.text(0.10,0.80,t,fontsize=11.5,color=MUTED,va="center",transform=a.transAxes,fontweight="bold")
        a.text(0.10,0.38,n,fontsize=30 if i==0 else 25,fontweight="bold",color=INK,va="center",transform=a.transAxes)
    fig.text(0.05,0.762,f"{v['itens']} itens, {v['reembolsos']} reembolsos. {len(v['produtos'])} produtos já venderam.",fontsize=12.5,color=GOOD,va="top",fontweight="bold")

    # ranking de vendas (unidades = fração da figura)
    prods=sorted(v["produtos"],key=lambda p:-p["pedidos"])[:5]
    n=len(prods); H1=0.045+0.07*n; top1=0.735
    ax=fig.add_axes([0.05,top1-H1,0.90,H1]); ax.axis("off"); ax.set_xlim(0,1); ax.set_ylim(0,H1)
    ax.text(0,H1,"Produtos que mais vendem",fontsize=17,fontweight="bold",color=INK,va="top")
    mx=max(p["pedidos"] for p in prods)
    for i,p in enumerate(prods):
        y=H1-0.06-i*0.07
        ax.text(0.0,y,f"{i+1}º  {p['nome']}",fontsize=14,fontweight="bold",color=INK,va="center")
        bw=0.62*p["pedidos"]/mx
        ax.add_patch(FancyBboxPatch((0.0,y-0.034),bw,0.016,boxstyle="round,pad=0,rounding_size=0.006",fc=GOOD if i==0 else ACC,ec="none"))
        ax.text(bw+0.015,y-0.026,f"{p['pedidos']} pedidos",fontsize=13,fontweight="bold",color=INK,va="center")
        ax.text(1.0,y-0.026,f"comissão {brl(p['comissao'])}",fontsize=12.5,color=MUTED,va="center",ha="right")

    # ranking de views
    vs=sorted(d.get("videos",[]),key=lambda x:-(x["tiktok"]+x["instagram"]))[:5]
    top2=top1-H1-0.03; H2=0.045+0.06*len(vs)
    ax=fig.add_axes([0.05,top2-H2,0.90,H2]); ax.axis("off"); ax.set_xlim(0,1); ax.set_ylim(0,H2)
    ax.text(0,H2,"Vídeos mais vistos (TikTok + Instagram)",fontsize=17,fontweight="bold",color=INK,va="top")
    ax.text(0.9,H2,"TikTok",fontsize=11,color=TK,ha="right",va="top",fontweight="bold")
    ax.text(1.0,H2,"Instagram",fontsize=11,color=IG,ha="right",va="top",fontweight="bold")
    if vs:
        mv=max(x["tiktok"]+x["instagram"] for x in vs) or 1
        for i,x in enumerate(vs):
            y=H2-0.065-i*0.06
            tot=x["tiktok"]+x["instagram"]
            ax.text(0.0,y,f"{i+1}º {x['nome']} ({x['data']})",fontsize=12.5,color=INK,va="center",fontweight="bold" if i==0 else "normal")
            w=0.5*tot/mv; wt=w*x["tiktok"]/tot if tot else 0
            ax.add_patch(FancyBboxPatch((0.33,y-0.01),wt,0.02,boxstyle="square,pad=0",fc=TK,ec="none"))
            ax.add_patch(FancyBboxPatch((0.33+wt,y-0.01),w-wt,0.02,boxstyle="square,pad=0",fc=IG,ec="none"))
            ax.text(0.33+w+0.012,y,f"{tot} views",fontsize=12,color=INK,va="center")
    bottom_views=top2-H2

    # leitura
    top=prods[0]
    share=round(100*top["pedidos"]/v["pedidos"])
    msg=d.get("vendas_destaque") or f"{top['nome']} lidera: {top['pedidos']} de {v['pedidos']} pedidos ({share}%) e {brl(top['comissao'])} de comissão."
    a=card(fig,0.05,0.045,0.90,0.075,GOOD)
    a.text(0.05,0.70,"O QUE ISSO MOSTRA",fontsize=11.5,fontweight="bold",color=GOOD,va="center",transform=a.transAxes)
    a.text(0.05,0.30,wrap(msg,115),fontsize=11.5,color=INK,va="center",transform=a.transAxes)
    fig.text(0.05,0.028,wrap(v.get("nota","")+" Fonte: "+v.get("fonte",""),135),fontsize=9.5,color=MUTED,va="top")
    fig.savefig(out,facecolor=BG)

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
