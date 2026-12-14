#!/usr/bin/env python3
"""PAINEL GERAL (padrão fixo, igual todos os dias): todas as redes + todos os vídeos desde o início.
Uso: render_geral.py relatorio.json saida.png   (lê data/videos_hist.json ao lado deste arquivo)
Ordem fixa (14/12/2026): resumo > seguidores (6 redes) > Views: números de cada rede (inclui Pinterest e Threads)
e todos os vídeos com barras somando as 6 redes > YouTube por dia > Facebook > cliques por origem >
abandono (se houver) > influencers > próximos posts > nota de leitura.
Vendas e Awin saíram daqui para a página própria de vendas (render_vendas.py), pedido dela em 14/12/2026.
Cores: paleta única (paleta.py), com legenda."""
import json, sys, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from paleta import COR, NOME, ORDEM, MARCA, legenda, rede_da_origem

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"
PINK=MARCA; WINE=MARCA; GOOD="#2E8B57"; BAD="#C0392B"; NEUTRO="#B9ADA6"
REDES=ORDEM
SIGLA={"tiktok":"TT","instagram":"IG","youtube":"YT","facebook":"FB","threads":"TH","pinterest":"PI"}
ORIGEM={"ig-bio":"Instagram bio","ig-comentario":"Instagram comentários","yt-descricao":"YouTube descrição","yt-comentario":"YouTube comentários",
        "pin":"Pinterest","pin-shopee":"Pinterest (Shopee)","tt-bio":"TikTok bio","tt-comentario":"TikTok comentários","threads":"Threads","fb-post":"Facebook posts","fb-comentario":"Facebook comentários","whatsapp":"WhatsApp","shopee-video":"Shopee Vídeo","vitrine":"Link antigo","teste":"Teste"}
def sg(n):
    n=n or 0; return f"+{n}" if n>0 else str(n)
def wrap(t,w): return "\n".join(textwrap.wrap(str(t or ""),w)) or "–"
def brl(v): return f"R$ {v:,.2f}".replace(",","X").replace(".",",").replace("X",".")
def num(v): return f"{int(v):,}".replace(",",".")
def card(fig,x,y,w,h,title=None):
    ax=fig.add_axes([x,y,w,h]); ax.axis("off"); ax.set_xlim(0,1); ax.set_ylim(0,1)
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.02",fc=CARD,ec=LINE,transform=ax.transAxes))
    if title: ax.text(0.03,0.95,title,fontsize=13.5,fontweight="bold",color=WINE,va="top",transform=ax.transAxes)
    return ax
def chave(v):
    dd,mm=v["data"].split("/"); m=int(mm); return ((m if m>=6 else m+12),int(dd))

def main(src,out):
    d=json.load(open(src,encoding="utf-8"))
    here=os.path.dirname(os.path.abspath(__file__))
    hp=os.path.join(here,"data","videos_hist.json")
    hist=json.load(open(hp,encoding="utf-8")) if os.path.exists(hp) else d.get("videos",[])
    hist=sorted(hist,key=chave,reverse=True)
    ab=d.get("abandono") or {}; ig_ab=sorted(ab.get("instagram") or [],key=lambda x:x["iso"])[-7:]
    th=d.get("threads") or {}; pin=d.get("pinterest") or {}
    RH=29; NV=len(hist)
    HV_TOPO=352  # título, legenda e os 6 cartões de rede antes das barras
    hv=HV_TOPO+NV*RH+60
    secs=[("resumo",175),("seg",120),("vid",hv),("yt",250),("fb",170),("cl",250)]
    if ig_ab: secs.append(("ab",215))
    secs+= [("inf",270),("ag",100),("nota",45)]
    GAP=14; y0=105
    pos={}; y=y0
    for k,h in secs: pos[k]=(y,h); y+=h+GAP
    H=(y+10)/100
    fig=plt.figure(figsize=(10.8,H),dpi=100,facecolor=BG)
    Y=lambda px:1-px/(H*100)
    def C(k,title=None,x=0.05,w=0.90):
        t,h=pos[k]; return card(fig,x,Y(t+h),w,h/(H*100),title)
    fig.text(0.05,Y(40),"Sertaneja Chic",fontsize=28,fontweight="bold",color=INK,va="top")
    fig.text(0.95,Y(52),f"Painel geral • {d['date']}",fontsize=14,color=MUTED,va="top",ha="right")

    # 1 resumo
    resumo=[r for r in (d.get("resumo") or [d.get("destaque"),d.get("alerta"),d.get("acao")]) if r][:3]
    ax=C("resumo")
    for i,r in enumerate(resumo):
        yy=0.90-i*0.31
        ax.text(0.03,yy,["Destaque","Atenção","Ação de hoje"][i],fontsize=11,fontweight="bold",color=PINK,va="top",transform=ax.transAxes)
        ax.text(0.20,yy,wrap(r,78).replace("$",r"\$"),fontsize=11.5,color=INK,va="top",transform=ax.transAxes)

    # 2 seguidores: sempre as 6 redes, cada uma na sua cor
    th=d.get("threads") or {}; pin=d.get("pinterest") or {}; fb=d.get("facebook") or {}
    seg=dict(d.get("followers") or {})
    if th.get("seguidores") and not seg.get("threads"): seg["threads"]=th["seguidores"]
    if (fb.get("seguidores") or {}).get("now") is not None and not seg.get("facebook"): seg["facebook"]=fb["seguidores"]
    t,h=pos["seg"]; cw=0.90/6-0.010
    for i,k in enumerate(REDES):
        f=seg.get(k)
        ax=card(fig,0.05+i*(cw+0.012),Y(t+h),cw,h/(H*100))
        ax.add_patch(FancyBboxPatch((0,0),0.05,1,boxstyle="round,pad=0,rounding_size=0.02",fc=COR[k],ec="none",transform=ax.transAxes))
        ax.text(0.14,0.80,NOME[k],fontsize=11.5,color=MUTED,va="center",transform=ax.transAxes)
        if f and f.get("now") is not None:
            ax.text(0.14,0.47,num(f["now"]),fontsize=21,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
            c=GOOD if (f.get("d7") or 0)>0 else (BAD if (f.get("d7") or 0)<0 else MUTED)
            sem=f"{sg(f.get('d7'))} sem." if f.get("d7") is not None else "semana –"
            ax.text(0.14,0.14,f"{sg(f.get('d1'))} dia  {sem}",fontsize=9,color=c,va="center",transform=ax.transAxes)
        else: ax.text(0.14,0.40,"sem dado",fontsize=13,color=MUTED,va="center",transform=ax.transAxes)

    # 3 VIEWS: números de cada rede (Pinterest e Threads entram aqui, pedido de 14/12/2026) + todos os vídeos
    t,hh=pos["vid"]
    ax=fig.add_axes([0.05,Y(t+hh),0.90,hh/(H*100)]); ax.axis("off"); W=972; ax.set_xlim(0,W); ax.set_ylim(hh,0)
    ax.add_patch(FancyBboxPatch((0,0),W,hh,boxstyle="round,pad=0,rounding_size=14",fc=CARD,ec=LINE))
    ax.text(28,30,f"Views · todos os vídeos desde {hist[-1]['data'] if hist else '–'} ({NV} vídeos)",fontsize=13.5,fontweight="bold",color=WINE,va="center")
    legenda(ax,28,64,passo=152,fs=10,transform=ax.transData,gap=22)
    tot={k:sum((v.get(k) or 0) for v in hist) for k in REDES}
    tem={k:any(v.get(k) is not None for v in hist) for k in REDES}
    pf=th.get("perfil") or {}; ths=th.get("seguidores") or {}
    detalhes={
        "tiktok":(num(tot["tiktok"]),f"views dos vídeos ({sum(1 for v in hist if v.get('tiktok') is not None)} com número)"),
        "instagram":(num(tot["instagram"]),f"views dos vídeos ({sum(1 for v in hist if v.get('instagram') is not None)} com número)"),
        "youtube":(num(tot["youtube"]),f"views dos vídeos ({sum(1 for v in hist if v.get('youtube') is not None)} com número)"),
        "facebook":(num(tot["facebook"]) if tem["facebook"] else (num(fb.get("alcance")) if fb.get("alcance") else "–"),
                    "views dos vídeos" if tem["facebook"] else ("alcance 7 dias · views por vídeo sem dado" if fb.get("alcance") else "views por vídeo sem dado")),
        "threads":(num(tot["threads"]),f"views dos vídeos\nperfil 7 dias: {num(pf.get('views_7d') or 0)} views · {num(pf.get('curtidas_7d') or 0)} curtidas" if th else "Threads sem dado hoje"),
        "pinterest":(num(pin.get("impressoes") or 0) if pin else "–",(f"impressões · {num(pin.get('cliques') or 0)} cliques · {num(pin.get('saida') or 0)} saídas\n{num(pin.get('saves') or 0)} salvamentos · {num(pin.get('pins') or 0)} pins · {str(pin.get('periodo') or '7 dias').split(' (')[0]}") if pin else "Pinterest sem dado hoje"),
    }
    mw=(W-56-2*14)/3; mh=106
    for i,k in enumerate(REDES):
        x=28+(i%3)*(mw+14); yt=86+(i//3)*(mh+12)
        ax.add_patch(FancyBboxPatch((x,yt),mw,mh,boxstyle="round,pad=0,rounding_size=10",fc="#FCFAF8",ec=LINE))
        ax.add_patch(FancyBboxPatch((x,yt),7,mh,boxstyle="square,pad=0",fc=COR[k],ec="none"))
        ax.text(x+22,yt+22,NOME[k],fontsize=11,color=MUTED,va="center",fontweight="bold")
        big,sub=detalhes[k]
        ax.text(x+22,yt+54,big,fontsize=20,fontweight="bold",color=INK,va="center")
        ax.text(x+22,yt+88,sub,fontsize=7.9,color=MUTED,va="center",linespacing=1.3)
    # barras: uma por vídeo, somando as 6 redes
    yb=HV_TOPO-12
    ax.text(28,yb,"Vídeo",fontsize=9.5,color=MUTED,va="center"); ax.text(300,yb,"Views somando as 6 redes",fontsize=9.5,color=MUTED,va="center")
    ax.plot([28,W-28],[yb+12,yb+12],color=LINE,lw=1)
    mx=max([sum((v.get(k) or 0) for k in REDES) for v in hist]+[1])
    BW=300
    for i,v in enumerate(hist):
        yy=HV_TOPO+14+i*RH
        total=sum((v.get(k) or 0) for k in REDES)
        ax.text(28,yy,f"{v['nome'][:26]}  ({v['data']})",fontsize=9.6,color=INK,va="center",fontweight="bold" if total==mx else "normal")
        x0=300
        for k in REDES:
            w=BW*(v.get(k) or 0)/mx
            if w>0: ax.barh(yy,w,left=x0,height=15,color=COR[k]); x0+=w
        partes=" · ".join(f"{SIGLA[k]} {'–' if v.get(k) is None else num(v[k])}" for k in REDES)
        ax.text(x0+8,yy,f"{num(total)}",fontsize=9.4,color=INK,va="center",fontweight="bold")
        ax.text(x0+8+len(num(total))*7.5+8,yy,f"({partes})",fontsize=7.8,color=MUTED,va="center")
    ax.text(28,hh-26,"TT TikTok · IG Instagram · YT YouTube · FB Facebook · TH Threads · PI Pinterest (impressões) · “–” = rede sem dado ou vídeo não postado nela",fontsize=8.2,color=MUTED,va="center")

    # 4 YouTube por dia
    ax=C("yt","YouTube · views do canal por dia")
    yt=d.get("youtube_dia") or []
    if yt:
        sub=fig.add_axes([0.09,Y(pos["yt"][0]+pos["yt"][1]-48),0.84,(pos["yt"][1]-110)/(H*100)]); sub.set_facecolor(CARD)
        m=max(z["views"] for z in yt)
        sub.bar([z["d"] for z in yt],[z["views"] for z in yt],color=COR["youtube"],width=0.55)
        for i,z in enumerate(yt): sub.text(i,z["views"]+m*0.03,num(z["views"]),ha="center",fontsize=9.5,color=INK)
        sub.set_ylim(0,m*1.25); sub.set_yticks([]); sub.tick_params(axis="x",labelsize=9.5,colors=INK,length=0)
        for s in ["top","right","left"]: sub.spines[s].set_visible(False)
        sub.spines["bottom"].set_color("#D9CFC8")
    ax.text(0.03,0.07,wrap(d.get("youtube_nota",""),130).splitlines()[0] if d.get("youtube_nota") else "",fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)

    # 5 Facebook
    ax=C("fb","Facebook · "+((d.get("facebook") or {}).get("periodo") or "7 dias"))
    ax.add_patch(FancyBboxPatch((0,0),0.008,1,boxstyle="square,pad=0",fc=COR["facebook"],ec="none",transform=ax.transAxes))
    fbs=fb.get("seguidores") or {}
    cli_o=((d.get("cliques") or {}).get("por_origem")) or {}
    cli_fb=cli_o.get("fb-post",0)+cli_o.get("fb-comentario",0)
    for i,(r,val,sub_) in enumerate([("Seguidores",fbs.get("now",0),f"{sg(fbs.get('d1'))} dia"),("Posts",fb.get("posts",0),""),("Alcance",fb.get("alcance",0),""),("Reações",fb.get("reacoes",0),""),("Comentários",fb.get("comentarios",0),""),("Cliques no link",cli_fb,"7 dias")]):
        xx=0.04+i*0.158
        ax.text(xx,0.62,num(val),fontsize=19,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(xx,0.47,r,fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
        if sub_: ax.text(xx,0.36,sub_,fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)
    ax.text(0.04,0.18,wrap(fb.get("nota") or ("Facebook sem dado hoje." if not fb else ""),130).splitlines()[0] if (fb.get("nota") or not fb) else "",fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)

    # 6 cliques por origem (largura toda; cada barra na cor da rede de onde veio o clique)
    ax=C("cl","Cliques por origem (7 dias)")
    cl=d.get("cliques")
    if cl and cl.get("por_origem"):
        it=sorted(cl["por_origem"].items(),key=lambda x:-x[1])[:7]
        ax.text(0.97,0.92,f"{num(cl.get('total_cliques',0))} cliques no total",fontsize=11,color=INK,fontweight="bold",va="top",ha="right",transform=ax.transAxes)
        m=max(v for _,v in it) or 1
        for i,(k,v) in enumerate(it):
            yy=0.74-i*0.095
            ax.text(0.03,yy,ORIGEM.get(k,k),fontsize=10,color=INK,va="center",transform=ax.transAxes)
            rr=rede_da_origem(k)
            ax.barh(yy,0.50*v/m,left=0.30,height=0.055,color=COR[rr] if rr else NEUTRO,transform=ax.transAxes)
            ax.text(0.30+0.50*v/m+0.01,yy,str(v),fontsize=10,color=INK,va="center",transform=ax.transAxes)
        ax.text(0.03,0.06,"Cor da barra = rede de onde veio o clique (cinza = WhatsApp, vitrine, Shopee e outros). Vendas: página própria de vendas.",fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)
    else: ax.text(0.04,0.55,"Sem dado de cliques hoje.",fontsize=11,color=MUTED,transform=ax.transAxes)

    # 7 abandono
    if ig_ab:
        ax=C("ab","Abandono nos 3 primeiros segundos (Instagram) · menor é melhor")
        r=ab.get("resumo") or {}
        ax.text(0.97,0.93,f"média 7 dias {r.get('ig_7d','–')}% · 30 dias {r.get('ig_30d','–')}%",fontsize=9.5,color=MUTED,va="top",ha="right",transform=ax.transAxes)
        import unicodedata, re as _re
        def _tk(t):
            t=unicodedata.normalize("NFD",str(t).lower()); t="".join(c for c in t if unicodedata.category(c)!="Mn")
            return {w for w in _re.findall(r"[a-z0-9]+",t) if len(w)>3}
        usados=set(); nomes={}
        for x in ig_ab:
            cand=[v for v in d.get("videos",[]) if v["data"]==x["data"] and v["nome"] not in usados]
            pts=sorted(((len(_tk(v["nome"])&_tk(x["nome"])),v["nome"]) for v in cand),reverse=True)
            if pts and pts[0][0]>0: nomes[id(x)]=pts[0][1]; usados.add(pts[0][1])
        for x in ig_ab:
            if id(x) in nomes: continue
            cand=[v for v in d.get("videos",[]) if v["data"]==x["data"] and v["nome"] not in usados]
            if len(cand)==1: nomes[id(x)]=cand[0]["nome"]; usados.add(cand[0]["nome"])
        for i,x in enumerate(ig_ab):
            yy=0.76-i*0.105
            ax.text(0.03,yy,f"{nomes.get(id(x)) or x['nome'][:26]}  ({x['data']})",fontsize=10,color=INK,va="center",transform=ax.transAxes)
            cor=GOOD if x["abandono"]<55 else (BAD if x["abandono"]>70 else "#D98E04")
            # barra na cor do Instagram (paleta única); o número fica verde, amarelo ou vermelho
            ax.barh(yy,0.34*x["abandono"]/100,left=0.30,height=0.05,color=COR["instagram"],transform=ax.transAxes)
            ax.text(0.30+0.34*x["abandono"]/100+0.01,yy,f"{x['abandono']:.0f}%",fontsize=9.5,color=cor,va="center",transform=ax.transAxes,fontweight="bold")
            ax.text(0.73,yy,f"{x['views']} views · assistem {x['tempo']:.0f} s",fontsize=8.8,color=MUTED,va="center",transform=ax.transAxes)

    # 8 influencers
    infl=d.get("influencers") or [{"tema":x.get("tema"),"criador":x.get("criador"),"views":x.get("views"),"gancho":x.get("porque"),"aplicar":x.get("ideia")} for x in (d.get("inspiracao",{}).get("videos") or [])]
    ax=C("inf","Insights de outros influencers (ganchos dos 3 primeiros segundos)")
    for i,x in enumerate(infl[:2]):
        xx=0.03+i*0.49
        ax.text(xx,0.82,f"{x.get('tema')} · {x.get('criador')} · {x.get('views')}",fontsize=10.5,fontweight="bold",color=INK,va="top",transform=ax.transAxes)
        ax.text(xx,0.68,"Gancho: "+wrap(x.get("gancho"),52),fontsize=9.5,color=INK,va="top",transform=ax.transAxes)
        ax.text(xx,0.40,"Nosso uso: "+wrap(str(x.get("aplicar") or "").replace("Nosso: ","").replace("Nosso 15 s: ",""),50),fontsize=9.5,color=PINK,va="top",transform=ax.transAxes)
    sug=(d.get("inspiracao") or {}).get("sugeridas")
    if sug: ax.text(0.03,0.07,f"Hashtags sugeridas: {sug}",fontsize=8.8,color=MUTED,transform=ax.transAxes)

    # 9 agenda e nota
    ax=C("ag","Próximos posts")
    ag=(d.get("agenda") or [])[:9]
    ax.text(0.03,0.36,wrap("   ·   ".join(ag),150),fontsize=9,color=INK,va="center",transform=ax.transAxes)
    t,h=pos["nota"]
    fig.text(0.05,Y(t+4),wrap(d.get("youtube_nota",""),150),fontsize=8,color=MUTED,va="top")
    fig.savefig(out,facecolor=BG)

if __name__=="__main__": main(sys.argv[1],sys.argv[2])
