#!/usr/bin/env python3
"""Painel de desempenho dos carrosséis. Uso: render_carrossel.py data/carrossel.json saida.png"""
import json, sys, datetime, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"; PINK="#E5127D"; WINE="#43122A"; IG="#C13584"

def card(fig,x,y,w,h,title=None):
    ax=fig.add_axes([x,y,w,h]); ax.axis("off"); ax.set_xlim(0,1); ax.set_ylim(0,1)
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.02",fc=CARD,ec=LINE,transform=ax.transAxes))
    if title: ax.text(0.03,0.93,title,fontsize=13.5,fontweight="bold",color=WINE,va="top",transform=ax.transAxes)
    return ax

def main(src,out):
    d=json.load(open(src,encoding="utf-8")); c=d["carrosseis"]; r=d["reels"]; P=d["posts"]
    nl=max(min(len(P),12),2); CH=62+46*nl+40; H=(600+CH+90)/100
    fig=plt.figure(figsize=(10.8,H),dpi=100,facecolor=BG); Y=lambda px:1-px/(H*100)
    hoje=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).strftime("%d/%m/%Y")
    fig.text(0.05,Y(40),"Carrosséis do Instagram",fontsize=28,fontweight="bold",color=INK,va="top")
    fig.text(0.05,Y(88),f"Sertaneja Chic • {hoje} • últimos 30 dias",fontsize=15,color=MUTED,va="top")
    # KPIs
    itens=[("Carrosséis",c["posts"]),("Visualizações",c["views"]),("Alcance",c["alcance"]),("Salvos",c["salvos"]),("Envios",c["envios"]),("Comentários",c["comentarios"])]
    for i,(rot,val) in enumerate(itens):
        ax=card(fig,0.05+i*0.1520,Y(250),0.1400,130/(H*100))
        ax.text(0.5,0.62,f"{val:,}".replace(",","."),fontsize=22,fontweight="bold",color=PINK,ha="center",va="center",transform=ax.transAxes)
        ax.text(0.5,0.22,rot,fontsize=10.5,color=MUTED,ha="center",va="center",transform=ax.transAxes)
    # comparação com Reels
    ax=card(fig,0.05,Y(560),0.90,280/(H*100),"Carrossel x vídeo (média por post)")
    linhas=[("Visualizações",c["views_media"],r["views_media"]),("Alcance",round(c["alcance"]/c["posts"],1) if c["posts"] else 0,r["alcance_media"]),
            ("Salvos",round(c["salvos"]/c["posts"],1) if c["posts"] else 0,r["salvos_media"])]
    ax.text(0.45,0.74,"Carrossel",fontsize=12,color=IG,fontweight="bold",ha="center",transform=ax.transAxes)
    ax.text(0.75,0.74,f"Vídeo (Reels)",fontsize=12,color=MUTED,fontweight="bold",ha="center",transform=ax.transAxes)
    for i,(rot,a,b) in enumerate(linhas):
        yy=0.58-i*0.16
        ax.text(0.05,yy,rot,fontsize=13,color=INK,va="center",transform=ax.transAxes)
        ax.text(0.45,yy,f"{a}".replace(".",","),fontsize=18,fontweight="bold",color=IG,ha="center",va="center",transform=ax.transAxes)
        ax.text(0.75,yy,f"{b}".replace(".",","),fontsize=18,fontweight="bold",color=INK,ha="center",va="center",transform=ax.transAxes)
    ax.text(0.05,0.07,f"Engajamento (curtidas, comentários, salvos e envios por visualização): carrossel {str(c['engajamento']).replace('.',',')}%  •  vídeo {str(r['engajamento']).replace('.',',')}%",fontsize=10.5,color=MUTED,va="center",transform=ax.transAxes)
    # lista
    top=Y(600); hh=CH/(H*100)
    ax=card(fig,0.05,top-hh,0.90,hh,"Desempenho por carrossel")
    if not P:
        ax.text(0.5,0.5,"Aguardando o primeiro carrossel.\nPrevisto para 07/12 às 14:00.",fontsize=15,color=MUTED,ha="center",va="center",transform=ax.transAxes,linespacing=1.6)
    else:
        cab=[("Dia",0.03,"left"),("Carrossel",0.12,"left"),("Views",0.64,"right"),("Alcance",0.73,"right"),("Curt.",0.80,"right"),("Coment.",0.88,"right"),("Salv.",0.94,"right"),("Env.",0.985,"right")]
        for t,x,h in cab: ax.text(x,1-62/CH,t,fontsize=10.5,fontweight="bold",color=MUTED,transform=ax.transAxes,va="center",ha=h)
        Q=P[-12:][::-1]
        for i,p in enumerate(Q):
            yy=1-(62+46*(i+1))/CH
            ax.text(0.03,yy,p["data"],fontsize=11,color=INK,va="center",transform=ax.transAxes)
            ax.text(0.12,yy,p["titulo"][:40],fontsize=10.5,color=INK,va="center",transform=ax.transAxes)
            for key,x in (("views",0.64),("alcance",0.73),("curtidas",0.80),("comentarios",0.88),("salvos",0.94),("envios",0.985)):
                ax.text(x,yy,str(p[key]),fontsize=11,color=PINK if key=="views" else INK,fontweight="bold" if key=="views" else "normal",va="center",ha="right",transform=ax.transAxes)
    fig.text(0.05,Y(600+CH+30),"Fonte: Instagram via Windsor.ai. Os números do Instagram podem demorar até 24 h para fechar.",fontsize=10.5,color=MUTED,va="top")
    fig.savefig(out,facecolor=BG)

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
