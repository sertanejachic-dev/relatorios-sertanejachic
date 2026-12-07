#!/usr/bin/env python3
"""Painel 'Nosso público'. Uso: render_publico.py data/audiencia.json saida.png"""
import json, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"
PINK="#E5127D"; WINE="#43122A"; SOFT="#F3C4DC"
COR={"tiktok":"#1F1F1F","instagram":"#C13584","youtube":"#D62828"}
NOME={"tiktok":"TikTok","instagram":"Instagram","youtube":"YouTube"}
REDES=["tiktok","instagram","youtube"]

def card(fig,x,y,w,h,title=None):
    ax=fig.add_axes([x,y,w,h]); ax.axis("off"); ax.set_xlim(0,1); ax.set_ylim(0,1)
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.02",fc=CARD,ec=LINE,transform=ax.transAxes))
    if title: ax.text(0.03,0.94,title,fontsize=13.5,fontweight="bold",color=WINE,va="top",transform=ax.transAxes)
    return ax

def main(src,out):
    d=json.load(open(src,encoding="utf-8")); H=24.6
    fig=plt.figure(figsize=(10.8,H),dpi=100,facecolor=BG)
    Y=lambda px:1-px/(H*100)
    fig.text(0.05,Y(40),"Nosso público",fontsize=28,fontweight="bold",color=INK,va="top")
    fig.text(0.95,Y(52),"quem assiste os vídeos",fontsize=14,color=MUTED,va="top",ha="right")

    # gênero
    ax=card(fig,0.05,Y(330),0.90,240/(H*100),"Homens e mulheres")
    for i,k in enumerate(REDES):
        g=d["genero"][k]; yy=0.68-i*0.25
        ax.text(0.03,yy,f"{NOME[k]} ({g.get('rotulo','')})",fontsize=11,color=INK,va="center",transform=ax.transAxes)
        x0=0.30; W=0.55; f=g["f"]/100*W; m=g["m"]/100*W; o=g.get("o",0)/100*W
        ax.barh(yy,f,left=x0,height=0.11,color=PINK,transform=ax.transAxes)
        ax.barh(yy,m,left=x0+f,height=0.11,color=WINE,transform=ax.transAxes)
        ax.barh(yy,o,left=x0+f+m,height=0.11,color="#BBBBBB",transform=ax.transAxes)
        ax.text(x0+f/2,yy,f"{g['f']}%",ha="center",va="center",fontsize=10,color="white",fontweight="bold",transform=ax.transAxes)
        ax.text(x0+f+m/2,yy,f"{g['m']}%",ha="center",va="center",fontsize=10,color="white",fontweight="bold",transform=ax.transAxes)
    ax.text(0.30,0.06,"■ mulheres",color=PINK,fontsize=10,transform=ax.transAxes)
    ax.text(0.45,0.06,"■ homens",color=WINE,fontsize=10,transform=ax.transAxes)

    # idade
    ax=card(fig,0.05,Y(840),0.90,490/(H*100),"Faixas de idade (%)")
    cw=0.31
    for i,k in enumerate(REDES):
        x=0.03+i*0.325
        ax.text(x,0.86,NOME[k],fontsize=12,fontweight="bold",color=COR[k],transform=ax.transAxes)
        itens=d["idade"][k]; mx=max(v for _,v in itens)
        for j,(fx,v) in enumerate(itens):
            yy=0.76-j*0.098
            ax.text(x,yy,fx,fontsize=10,color=INK,va="center",transform=ax.transAxes)
            ax.barh(yy,0.17*v/mx,left=x+0.065,height=0.05,color=COR[k] if v==mx else SOFT,transform=ax.transAxes)
            ax.text(x+0.065+0.17*v/mx+0.008,yy,f"{v:.0f}%",fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)

    # onde
    ax=card(fig,0.05,Y(1250),0.90,380/(H*100),"De onde assistem")
    for i,k in enumerate(REDES):
        x=0.03+i*0.325
        ax.text(x,0.84,NOME[k],fontsize=12,fontweight="bold",color=COR[k],transform=ax.transAxes)
        linhas=[f"{n} {v:.0f}%" for n,v in d["paises"].get(k,[])[:3]]
        c=d["cidades"].get(k)
        linhas.append("")
        linhas+= [f"{n} {v:.1f}%".replace(".",",") for n,v in (c or [])[:5]] if c else ["cidades: não informado"]
        for j,t in enumerate(linhas):
            ax.text(x,0.72-j*0.085,t,fontsize=10.5,color=INK,va="center",transform=ax.transAxes)

    # horas
    ax=card(fig,0.05,Y(1860),0.90,590/(H*100),"Melhores horas (índice 0 a 100)")
    for i,k in enumerate(REDES):
        h=d["horas"][k]; top=sorted(range(24),key=lambda a:-h[a])[:3]
        sub=fig.add_axes([0.10,Y(1350+i*165+135),0.82,0.05]); sub.set_facecolor("white")
        sub.bar(range(24),h,color=[COR[k] if a in top else SOFT for a in range(24)],width=0.8)
        sub.set_xticks(range(0,24,3)); sub.set_xticklabels([f"{a}h" for a in range(0,24,3)],fontsize=8,color=MUTED)
        sub.set_yticks([]); [s.set_visible(False) for s in sub.spines.values()]
        fig.text(0.10,Y(1350+i*165),f"{NOME[k]}: picos às "+", ".join(f"{a}h" for a in sorted(top)),fontsize=11,color=COR[k],fontweight="bold",va="top")

    # Pinterest e Threads (sem gênero/idade: Pinterest não informa; Threads exige 100 seguidores)
    import glob, os
    pi={}; th={}
    try:
        pi=json.load(open(sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(src)),"..","relatorios","*.json")))[-1],encoding="utf-8")).get("pinterest") or {}
    except Exception: pass
    try: th=json.load(open(os.path.join(os.path.dirname(os.path.abspath(src)),"threads.json"),encoding="utf-8"))
    except Exception: pass
    ax=card(fig,0.05,Y(2190),0.90,290/(H*100),"Pinterest e Threads")
    ax.text(0.03,0.80,"Pinterest ("+pi.get("periodo","")+")",fontsize=12,fontweight="bold",color="#E60023",va="center",transform=ax.transAxes)
    for i,(n,k) in enumerate([("impressões","impressoes"),("cliques","cliques"),("saídas","saida"),("salvamentos","saves"),("pins","pins")]):
        x=0.03+i*0.19
        ax.text(x,0.62,str(pi.get(k,"–")),fontsize=20,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(x,0.48,n,fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)
    ax.text(0.03,0.36,"Seguidores: 3. Gênero, idade, país e cidade: o Pinterest não informa para esta conta.",fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)
    p=th.get("perfil",{}); sg=th.get("seguidores",{})
    ax.text(0.03,0.22,"Threads",fontsize=12,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
    ax.text(0.03,0.09,f"{sg.get('now','–')} seguidores · {p.get('views_7d','–')} views do perfil em 7 dias · {p.get('curtidas_7d','–')} curtidas. Gênero e idade só aparecem com 100 seguidores ou mais.",fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)

    # leitura
    ax=card(fig,0.05,Y(2330),0.90,100/(H*100),"O que isso mostra")
    ax.text(0.03,0.52,"\n".join(textwrap.wrap(d.get("leitura",""),105)),fontsize=11,color=INK,va="top",transform=ax.transAxes)
    fig.text(0.05,Y(2335),"\n".join(textwrap.wrap("Fonte: "+d.get("fonte","")+". "+d.get("nota","")+" "+d.get("horas_nota",""),140)),fontsize=8,color=MUTED,va="top")
    fig.savefig(out,dpi=100,facecolor=BG)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
