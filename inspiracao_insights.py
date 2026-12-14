#!/usr/bin/env python3
"""INSIGHTS DE OUTROS INFLUENCERS embaixo da página "Inspiração do nicho" (pedido dela em 14/12/2026).
Uso: inspiracao_insights.py relatorio.json painel2.png
A página de Inspiração (render2.py) fica EXATAMENTE como é: este script não muda render2.py nem o que ele desenha;
só gruda um cartão novo embaixo da imagem pronta, com o mesmo fundo. Sem dado de influencers, não faz nada."""
import json, sys, textwrap, io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
from paleta import MARCA

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"
def wrap(t,w): return "\n".join(textwrap.wrap(str(t or ""),w)) or "–"

def cartao(d,W):
    infl=d.get("influencers") or [{"tema":x.get("tema"),"criador":x.get("criador"),"views":x.get("views"),"gancho":x.get("porque"),"aplicar":x.get("ideia")}
                                   for x in ((d.get("inspiracao") or {}).get("videos") or [])]
    infl=[x for x in infl if x.get("tema") or x.get("gancho")][:4]
    if not infl: return None
    sug=(d.get("inspiracao") or {}).get("sugeridas")
    blocos=[]
    for x in infl:
        g=wrap("Gancho: "+str(x.get("gancho") or "–"),108)
        a=wrap("Nosso uso: "+str(x.get("aplicar") or "–").replace("Nosso: ","").replace("Nosso 15 s: ",""),108)
        blocos.append((x,g,a,34+26*(g.count("\n")+1)+26*(a.count("\n")+1)+22))
    h=70+sum(b[3] for b in blocos)+(40 if sug else 0)+10
    H=h+40
    fig=plt.figure(figsize=(W/100,H/100),dpi=100,facecolor=BG)
    m=W*0.05; L=W-2*m
    ax=fig.add_axes([m/W,20/H,L/W,h/H]); ax.axis("off"); ax.set_xlim(0,L); ax.set_ylim(h,0)
    ax.add_patch(FancyBboxPatch((0,0),L,h,boxstyle="round,pad=0,rounding_size=14",fc=CARD,ec=LINE))
    ax.add_patch(FancyBboxPatch((0,0),12,h,boxstyle="round,pad=0,rounding_size=6",fc=MARCA,ec="none"))
    ax.text(36,38,"Insights de outros influencers (ganchos dos 3 primeiros segundos)",fontsize=14,fontweight="bold",color=MARCA,va="center")
    y=70
    for x,g,a,bh in blocos:
        ax.text(36,y+12,f"{x.get('tema')} · {x.get('criador')} · {x.get('views')} views",fontsize=11.5,fontweight="bold",color=INK,va="center")
        yy=y+34
        ax.text(36,yy,g,fontsize=10.5,color=INK,va="top",linespacing=1.45); yy+=26*(g.count("\n")+1)+4
        ax.text(36,yy,a,fontsize=10.5,color=MARCA,va="top",linespacing=1.45)
        y+=bh
    if sug: ax.text(36,y+14,f"Hashtags sugeridas: {sug}",fontsize=10,color=MUTED,va="center")
    buf=io.BytesIO(); fig.savefig(buf,format="png",dpi=100,facecolor=BG); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert("RGB")

def main(src,png):
    d=json.load(open(src,encoding="utf-8"))
    base=Image.open(png).convert("RGB")
    c=cartao(d,base.width)
    if c is None: print("sem insights; página de inspiração sem mudança"); return
    out=Image.new("RGB",(base.width,base.height+c.height),BG)
    out.paste(base,(0,0)); out.paste(c,(0,base.height)); out.save(png); print(png,out.size)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
