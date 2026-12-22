#!/usr/bin/env python3
"""PÁGINA DE CLIQUES POR PLATAFORMA (página própria no Telegram, pedido de 14/12/2026).
Uso: render_cliques.py relatorio.json saida.png
Lê: data/cliques.json (7 e 30 dias, do Worker) e, se não houver, os cliques do relatório.
Ordem fixa: números (hoje, ontem, 7 e 30 dias) > por plataforma 7 dias > por plataforma 30 dias >
de onde veio cada clique (7 dias) > cliques por dia (14 dias) > destino. Cores da paleta única (paleta.py).
Cliques de teste ficam de fora."""
import json, sys, os, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from paleta import COR, NOME, ORDEM, MARCA, rede_da_origem, legenda

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"; NEUTRO="#B9ADA6"
TESTE={"teste","origem"}
ORIGEM={"ig":"Instagram vitrine","yt":"YouTube vitrine","fb":"Facebook vitrine","th":"Threads vitrine","tt":"TikTok vitrine","ig-bio":"Instagram bio","ig-comentario":"Instagram comentários","yt-descricao":"YouTube descrição","yt-comentario":"YouTube comentários",
        "pin":"Pinterest","pin-shopee":"Pinterest (Shopee)","tt-bio":"TikTok bio","tt-comentario":"TikTok comentários","threads":"Threads",
        "fb-post":"Facebook posts","fb-comentario":"Facebook comentários","whatsapp":"WhatsApp","shopee-video":"Shopee Vídeo","shopee":"Shopee Vídeo","vitrine":"Link antigo / vitrine"}
def num(v): return f"{int(v or 0):,}".replace(",",".")

def main(src,out):
    d=json.load(open(src,encoding="utf-8"))
    here=os.path.dirname(os.path.abspath(__file__))
    try: C=json.load(open(os.path.join(here,"data","cliques.json"),encoding="utf-8"))
    except Exception: C={}
    d7=C.get("d7") or d.get("cliques") or {}; d30=C.get("d30") or {}
    limpa=lambda o:{k:v for k,v in (o or {}).items() if k not in TESTE}
    o7=limpa(d7.get("por_origem")); o30=limpa(d30.get("por_origem"))
    def por_rede(o):
        r={k:0 for k in ORDEM}; r["outros"]=0
        for k,v in o.items(): r[rede_da_origem(k) or "outros"]+=v
        return r
    r7=por_rede(o7); r30=por_rede(o30)
    hoje=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date()
    pdia=dict(d30.get("por_dia") or {}); pdia.update(d7.get("por_dia") or {})
    serie=[((hoje-datetime.timedelta(days=i)).isoformat(),0) for i in range(13,-1,-1)]
    serie=[(dd,pdia.get(dd,0)) for dd,_ in serie]
    itens=sorted(o7.items(),key=lambda x:-x[1])

    W=972
    secs=[("num",150),("r7",330),("r30",330),("orig",90+max(len(itens),1)*34),("dia",300),("dest",90)]
    GAP=20; y=150; pos={}
    for k,h in secs: pos[k]=(y,h); y+=h+GAP
    H=y+40
    fig=plt.figure(figsize=(10.8,H/100),dpi=100,facecolor=BG)
    Y=lambda px:1-px/H
    fig.text(0.05,Y(45),"Cliques por plataforma",fontsize=30,fontweight="bold",color=INK,va="top")
    fig.text(0.05,Y(100),f"Sertaneja Chic • {d.get('date','')} • cliques nos seus links (testes ficam de fora)",fontsize=15,color=MUTED,va="top")
    def caixa(k,titulo=None):
        t,h=pos[k]
        ax=fig.add_axes([0.05,Y(t+h),0.90,h/H]); ax.axis("off"); ax.set_xlim(0,W); ax.set_ylim(h,0)
        ax.add_patch(FancyBboxPatch((0,0),W,h,boxstyle="round,pad=0,rounding_size=14",fc=CARD,ec=LINE))
        if titulo: ax.text(28,34,titulo,fontsize=14,fontweight="bold",color=MARCA,va="center")
        return ax,h

    ax,h=caixa("num")
    ontem=(hoje-datetime.timedelta(days=1)).isoformat()
    for i,(rot,val) in enumerate([("Hoje",pdia.get(hoje.isoformat(),0)),("Ontem",pdia.get(ontem,0)),("Últimos 7 dias",sum(o7.values())),("Últimos 30 dias",sum(o30.values()))]):
        x=28+i*236
        ax.text(x,70,num(val),fontsize=28,fontweight="bold",color=INK,va="center")
        ax.text(x,112,rot,fontsize=11,color=MUTED,va="center")

    def bloco(k,titulo,r):
        ax,h=caixa(k,titulo)
        legenda(ax,28,66,redes=ORDEM,passo=152,fs=10,transform=ax.transData,gap=22)
        tot=sum(r.values()) or 1; mx=max(r.values()) or 1
        linhas=ORDEM+["outros"]
        for i,kk in enumerate(linhas):
            yy=104+i*31
            ax.text(28,yy,NOME.get(kk,"Outros (vitrine, WhatsApp, Shopee)"),fontsize=11,color=INK,va="center")
            w=420*r[kk]/mx
            if w>0: ax.barh(yy,w,left=300,height=18,color=COR.get(kk,NEUTRO))
            ax.text(300+w+10,yy,f"{num(r[kk])}  ({round(100*r[kk]/tot)}%)",fontsize=10.5,color=INK if r[kk] else MUTED,va="center",fontweight="bold" if r[kk]==mx and r[kk] else "normal")
    bloco("r7","Por plataforma · últimos 7 dias",r7)
    bloco("r30","Por plataforma · últimos 30 dias",r30)

    ax,h=caixa("orig","De onde veio cada clique · 7 dias")
    mx=max([v for _,v in itens]+[1])
    for i,(k,v) in enumerate(itens):
        yy=78+i*34
        ax.text(28,yy,ORIGEM.get(k,k),fontsize=11,color=INK,va="center")
        rr=rede_da_origem(k); w=420*v/mx
        ax.barh(yy,w,left=300,height=18,color=COR[rr] if rr else NEUTRO)
        ax.text(300+w+10,yy,num(v),fontsize=10.5,color=INK,va="center")
    if not itens: ax.text(28,80,"Sem cliques nos últimos 7 dias.",fontsize=11,color=MUTED,va="center")

    ax,h=caixa("dia","Cliques por dia · 14 dias")
    t,hh=pos["dia"]
    sub=fig.add_axes([0.09,Y(t+hh-40),0.84,(hh-110)/H]); sub.set_facecolor(CARD)
    mv=max([v for _,v in serie]+[1])
    sub.bar(range(14),[v for _,v in serie],color=[MARCA if dd==hoje.isoformat() else "#D9CFC9" for dd,_ in serie],width=0.6)
    for i,(dd,v) in enumerate(serie): sub.text(i,v+mv*0.03,num(v),ha="center",fontsize=9,color=INK)
    sub.set_xticks(range(14)); sub.set_xticklabels([dd[8:10]+"/"+dd[5:7] for dd,_ in serie],fontsize=8.5,color=MUTED)
    sub.set_ylim(0,mv*1.25); sub.set_yticks([]); sub.tick_params(length=0)
    for sp in sub.spines.values(): sp.set_visible(False)

    ax,h=caixa("dest","Para onde foram (7 dias)")
    de=d7.get("por_destino") or {}
    txt=" · ".join(f"{'TikTok Shop' if k=='tiktok' else 'Shopee' if k=='shopee' else k}: {num(v)}" for k,v in de.items()) or "sem dado"
    ax.text(28,66,txt,fontsize=11.5,color=INK,va="center")
    ger=str(C.get("gerado_em") or "")
    fig.text(0.05,Y(H-22),f"Fonte: contador de cliques do Worker{(' · lido em '+ger[8:10]+'/'+ger[5:7]) if ger else ''}. Cliques não são vendas: as vendas estão na página de Vendas.",fontsize=9.5,color=MUTED,va="center")
    fig.savefig(out,dpi=100,facecolor=BG); print(out)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
