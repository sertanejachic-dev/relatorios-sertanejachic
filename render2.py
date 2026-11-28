import json, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; EDGE="#E8DED8"
GOOD="#2E8B57"; BAD="#C0392B"; ACC="#B7791F"; TK="#1F1F1F"

def wrap(t, n): return "\n".join(textwrap.wrap(str(t), n))

def card(fig, x, y, w, h, bar=None):
    a=fig.add_axes([x,y,w,h]); a.axis("off")
    a.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.02",fc=CARD,ec=EDGE,transform=a.transAxes))
    if bar: a.add_patch(FancyBboxPatch((0,0),0.012,1,boxstyle="round,pad=0,rounding_size=0.01",fc=bar,ec="none",transform=a.transAxes))
    return a

def main(src, out):
    d=json.load(open(src, encoding="utf-8")); ins=d["inspiracao"]
    fig=plt.figure(figsize=(10.8,13.5), dpi=100, facecolor=BG)
    fig.text(0.05,0.965,"Inspiração do nicho", fontsize=30, fontweight="bold", color=INK, va="top")
    fig.text(0.05,0.93,f"Casa, cozinha e organização • {d['date']}", fontsize=17, color=MUTED, va="top")

    # hashtags
    hs=ins.get("hashtags",[])[:6]
    ax=fig.add_axes([0.05,0.69,0.90,0.215]); ax.axis("off")
    ax.text(0,1.0,"Hashtags em alta no TikTok Brasil", fontsize=16, fontweight="bold", color=INK, va="top", transform=ax.transAxes)
    for i,h in enumerate(hs):
        y=0.80-i*0.135
        ax.text(0.00,y,h["tag"],fontsize=14,color=INK,fontweight="bold",va="center",transform=ax.transAxes)
        ax.text(0.45,y,f"{h['views']} views",fontsize=13,color=MUTED,va="center",transform=ax.transAxes)
        c=str(h.get("cresc",""))
        col=GOOD if c.startswith("+") else (BAD if c.startswith("-") else MUTED)
        ax.text(0.75,y,c,fontsize=13,color=col,fontweight="bold",va="center",transform=ax.transAxes)

    # videos
    for i,v in enumerate(ins.get("videos",[])[:2]):
        y=0.355-i*0.0 + (0.0 if i==0 else -0.0)
        top=0.655 if i==0 else 0.405
        a=card(fig,0.05,top-0.235,0.90,0.235,TK if i==0 else ACC)
        a.text(0.035,0.90,f"Vídeo de referência {i+1}  •  {v['views']} views",fontsize=13.5,fontweight="bold",color=INK,va="center",transform=a.transAxes)
        a.text(0.035,0.80,f"{v['criador']}  •  {v['tema']}",fontsize=12,color=MUTED,va="center",transform=a.transAxes)
        a.text(0.035,0.60,"Por que funciona: "+wrap(v["porque"],100),fontsize=11.5,color=INK,va="center",transform=a.transAxes,linespacing=1.4)
        a.text(0.035,0.30,"Nossa versão: "+wrap(v["ideia"],100),fontsize=11.5,color=GOOD,va="center",transform=a.transAxes,linespacing=1.4)
        a.text(0.035,0.07,v.get("link","")[:100],fontsize=9,color=MUTED,va="center",transform=a.transAxes)

    # sugeridas
    a=card(fig,0.05,0.07,0.90,0.075,"#B7791F")
    a.text(0.04,0.75,"5 HASHTAGS SUGERIDAS PARA O PRÓXIMO VÍDEO",fontsize=12.5,fontweight="bold",color=ACC,va="center",transform=a.transAxes)
    a.text(0.04,0.30,ins.get("sugeridas",""),fontsize=13,color=INK,va="center",transform=a.transAxes)
    fig.text(0.05,0.035,wrap("Fonte: "+ins.get("fonte","")+". Números de amostras públicas, não do total; use como direção.",120),fontsize=10,color=MUTED,va="top")
    fig.savefig(out,facecolor=BG)

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
