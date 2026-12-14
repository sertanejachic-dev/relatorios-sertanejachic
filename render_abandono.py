#!/usr/bin/env python3
"""PÁGINA DE ABANDONO (página própria no Telegram, pedido de 14/12/2026: o máximo de vídeos possível).
Uso: render_abandono.py relatorio.json saida.png
Lê: data/abandono.json (Windsor) ou o bloco "abandono" do relatório; nomes dos vídeos de data/videos_hist.json.
Ordem fixa: médias > Instagram: abandono nos 3 primeiros segundos, todos os vídeos com dado (menor é melhor) >
TikTok: tempo médio assistido, todos os vídeos com dado (maior é melhor; o TikTok não informa abandono nos 3 s).
A taxa 'até o fim' do TikTok vem arredondada demais (0,0 ou 0,1) e não aparece.
Cores da paleta única (paleta.py)."""
import json, sys, os, unicodedata, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from paleta import COR, MARCA

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"; GOOD="#2E8B57"; BAD="#C0392B"; MEIO="#D98E04"
RH=30
def num(v): return f"{int(v or 0):,}".replace(",",".")
def dec(v): return f"{float(v or 0):.1f}".replace(".",",")
def tk(t):
    t=unicodedata.normalize("NFD",str(t).lower()); t="".join(c for c in t if unicodedata.category(c)!="Mn")
    return {w for w in re.findall(r"[a-z0-9]+",t) if len(w)>3}

def nomear(lista,vids):
    """Troca a legenda cortada pelo nome curto do vídeo (mesma data e palavras em comum; ou único vídeo do dia)."""
    usados=set(); nomes={}
    for x in lista:
        cand=[v for v in vids if v.get("data")==x["data"] and v["nome"] not in usados]
        pts=sorted(((len(tk(v["nome"])&tk(x["nome"])),v["nome"]) for v in cand),reverse=True)
        if pts and pts[0][0]>0: nomes[id(x)]=pts[0][1]; usados.add(pts[0][1])
    for x in lista:
        if id(x) in nomes: continue
        cand=[v for v in vids if v.get("data")==x["data"] and v["nome"] not in usados]
        if len(cand)==1: nomes[id(x)]=cand[0]["nome"]; usados.add(cand[0]["nome"])
    return lambda x:(nomes.get(id(x)) or x["nome"].strip(" ️").strip())[:34]

def main(src,out):
    d=json.load(open(src,encoding="utf-8"))
    here=os.path.dirname(os.path.abspath(__file__))
    try: A=json.load(open(os.path.join(here,"data","abandono.json"),encoding="utf-8"))
    except Exception: A=d.get("abandono") or {}
    try: vids=json.load(open(os.path.join(here,"data","videos_hist.json"),encoding="utf-8"))
    except Exception: vids=d.get("videos") or []
    ig=sorted(A.get("instagram") or [],key=lambda x:x["iso"],reverse=True)
    tt=sorted(A.get("tiktok") or [],key=lambda x:x["iso"],reverse=True)
    r=A.get("resumo") or {}
    W=972
    secs=[("med",150),("ig",130+max(len(ig),1)*RH),("tt",130+max(len(tt),1)*RH)]
    GAP=22; y=150; pos={}
    for k,h in secs: pos[k]=(y,h); y+=h+GAP
    H=y+40
    fig=plt.figure(figsize=(10.8,H/100),dpi=100,facecolor=BG)
    Y=lambda px:1-px/H
    fig.text(0.05,Y(45),"Abandono e retenção",fontsize=30,fontweight="bold",color=INK,va="top")
    fig.text(0.05,Y(100),f"Sertaneja Chic • {d.get('date','')} • todos os vídeos com dado",fontsize=15,color=MUTED,va="top")
    def caixa(k,titulo=None,barra=None):
        t,h=pos[k]
        ax=fig.add_axes([0.05,Y(t+h),0.90,h/H]); ax.axis("off"); ax.set_xlim(0,W); ax.set_ylim(h,0)
        ax.add_patch(FancyBboxPatch((0,0),W,h,boxstyle="round,pad=0,rounding_size=14",fc=CARD,ec=LINE))
        if barra: ax.add_patch(FancyBboxPatch((0,0),12,h,boxstyle="round,pad=0,rounding_size=6",fc=barra,ec="none"))
        if titulo: ax.text(36,36,titulo,fontsize=14,fontweight="bold",color=MARCA,va="center")
        return ax,h

    ax,h=caixa("med",barra=MARCA)
    for i,(rot,val) in enumerate([("Instagram: abandono médio 7 dias",f"{dec(r.get('ig_7d'))}%" if r.get("ig_7d") is not None else "–"),
                                  ("Instagram: abandono médio 30 dias",f"{dec(r.get('ig_30d'))}%" if r.get("ig_30d") is not None else "–"),
                                  ("TikTok: tempo médio assistido 30 dias",f"{dec(r.get('tt_tempo_30d'))} s" if r.get("tt_tempo_30d") is not None else "–")]):
        x=36+i*315
        ax.text(x,66,val,fontsize=28,fontweight="bold",color=INK,va="center")
        ax.text(x,110,rot,fontsize=10.5,color=MUTED,va="center")

    nm=nomear(ig,vids)
    ax,h=caixa("ig",f"Instagram · saíram nos 3 primeiros segundos ({len(ig)} vídeos) · menor é melhor",COR["instagram"])
    ax.text(36,72,"Número verde: até 55% · amarelo: 55 a 70% · vermelho: acima de 70%",fontsize=9.8,color=MUTED,va="center")
    for i,x in enumerate(ig):
        yy=110+i*RH
        ax.text(36,yy,f"{nm(x)}  ({x['data']})",fontsize=10,color=INK,va="center")
        w=330*x["abandono"]/100
        ax.barh(yy,w,left=380,height=16,color=COR["instagram"])
        cor=GOOD if x["abandono"]<55 else (BAD if x["abandono"]>70 else MEIO)
        ax.text(380+w+8,yy,f"{x['abandono']:.0f}%",fontsize=10,color=cor,va="center",fontweight="bold")
        ax.text(936,yy,f"{num(x.get('views'))} views · assistem {dec(x.get('tempo'))} s",fontsize=9,color=MUTED,va="center",ha="right")
    if not ig: ax.text(36,110,"Sem dado do Instagram hoje.",fontsize=11,color=MUTED,va="center")

    nm=nomear(tt,vids)
    ax,h=caixa("tt",f"TikTok · tempo médio assistido ({len(tt)} vídeos) · maior é melhor",COR["tiktok"])
    ax.text(36,72,"O TikTok não informa quem sai nos 3 primeiros segundos; mostra quanto tempo, em média, as pessoas assistem.",fontsize=9.8,color=MUTED,va="center")
    mt=max([x.get("tempo") or 0 for x in tt]+[1])
    for i,x in enumerate(tt):
        yy=110+i*RH
        ax.text(36,yy,f"{nm(x)}  ({x['data']})",fontsize=10,color=INK,va="center")
        w=330*(x.get("tempo") or 0)/mt
        ax.barh(yy,w,left=380,height=16,color=COR["tiktok"])
        ax.text(380+w+8,yy,f"{dec(x.get('tempo'))} s",fontsize=10,color=INK,va="center",fontweight="bold")
        ax.text(936,yy,f"{num(x.get('views'))} views",fontsize=9,color=MUTED,va="center",ha="right")
    if not tt: ax.text(36,110,"Sem dado do TikTok hoje.",fontsize=11,color=MUTED,va="center")
    ger=str(A.get("gerado_em") or "")
    fig.text(0.05,Y(H-22),f"Fonte: Windsor.ai (Instagram e TikTok){(' · lido em '+ger[8:10]+'/'+ger[5:7]) if ger else ''}. YouTube, Facebook, Threads e Pinterest não informam abandono por vídeo.",fontsize=9.5,color=MUTED,va="center")
    fig.savefig(out,dpi=100,facecolor=BG); print(out)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
