#!/usr/bin/env python3
"""PAINEL GERAL (padrão fixo, igual todos os dias): todas as redes + todos os vídeos desde o início.
Uso: render_geral.py relatorio.json saida.png   (lê data/videos_hist.json ao lado deste arquivo)
Ordem fixa: resumo > seguidores (5 redes) > todos os vídeos > YouTube por dia > Pinterest e Threads >
cliques e vendas > abandono (se houver) > influencers > próximos posts > nota de leitura."""
import json, sys, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"; LINE="#E8DED8"
PINK="#E5127D"; WINE="#43122A"; GOOD="#2E8B57"; BAD="#C0392B"
COR={"tiktok":"#1F1F1F","instagram":"#C13584","youtube":"#D62828","pinterest":"#E60023","threads":"#6B6B6B"}
NOME={"tiktok":"TikTok","instagram":"Instagram","youtube":"YouTube","pinterest":"Pinterest","threads":"Threads"}
REDES=["tiktok","instagram","youtube","pinterest","threads"]
ORIGEM={"ig-bio":"Instagram bio","ig-comentario":"Instagram comentários","yt-descricao":"YouTube descrição","yt-comentario":"YouTube comentários",
        "pin":"Pinterest","tt-bio":"TikTok bio","tt-comentario":"TikTok comentários","threads":"Threads","fb-post":"Facebook posts","fb-comentario":"Facebook comentários","whatsapp":"WhatsApp","shopee-video":"Shopee Vídeo","vitrine":"Link antigo","teste":"Teste"}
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
    hv=145+NV*RH+55
    secs=[("resumo",175),("seg",120),("vid",hv),("yt",250),("pt",215),("fb",170),("cv",290),("aw",200)]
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

    # 2 seguidores: sempre as 5 redes
    t,h=pos["seg"]; cw=0.90/5-0.012
    for i,k in enumerate(REDES):
        f=(d.get("followers") or {}).get(k)
        ax=card(fig,0.05+i*(cw+0.015),Y(t+h),cw,h/(H*100))
        ax.add_patch(FancyBboxPatch((0,0),0.04,1,boxstyle="round,pad=0,rounding_size=0.02",fc=COR[k],ec="none",transform=ax.transAxes))
        ax.text(0.12,0.80,NOME[k],fontsize=12,color=MUTED,va="center",transform=ax.transAxes)
        if f:
            ax.text(0.12,0.47,num(f["now"]),fontsize=24,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
            c=GOOD if (f.get("d7") or 0)>0 else (BAD if (f.get("d7") or 0)<0 else MUTED)
            ax.text(0.12,0.14,f"{sg(f.get('d1'))} dia  {sg(f.get('d7'))} semana",fontsize=10,color=c,va="center",transform=ax.transAxes)
        else: ax.text(0.12,0.40,"sem dado",fontsize=13,color=MUTED,va="center",transform=ax.transAxes)

    # 3 todos os vídeos desde o início
    ax=C("vid",f"Todos os vídeos desde {hist[-1]['data'] if hist else '–'} · views por rede ({NV} vídeos)")
    tot={k:sum((v.get(k) or 0) for v in hist) for k in ("tiktok","instagram","youtube")}
    ax.text(0.03,0.95-(34/pos["vid"][1]),"   ".join(f"{NOME[k]} {num(tot[k])}" for k in tot)+f"   Total {num(sum(tot.values()))}",fontsize=10,color=MUTED,va="top",transform=ax.transAxes)
    mx=max([sum((v.get(k) or 0) for k in tot) for v in hist]+[1])
    top=pos["vid"][1]
    for i,v in enumerate(hist):
        yy=1-(128+i*RH)/top
        vals=[v.get(k) for k in tot]
        total=sum(x or 0 for x in vals)
        ax.text(0.03,yy,f"{v['nome'][:26]}  ({v['data']})",fontsize=9.6,color=INK,va="center",transform=ax.transAxes,fontweight="bold" if total==mx else "normal")
        x0=0.30
        for k,val in zip(tot,vals):
            w=0.40*(val or 0)/mx
            if w>0: ax.barh(yy,w,left=x0,height=0.012*1.0+0.0,color=COR[k],transform=ax.transAxes); x0+=w
        txt=f"{num(total)}  (TT {val_s(vals[0])} · IG {val_s(vals[1])} · YT {val_s(vals[2])})" if False else f"{num(total)}  (TT {'–' if vals[0] is None else vals[0]} · IG {'–' if vals[1] is None else vals[1]} · YT {'–' if vals[2] is None else vals[2]})"
        ax.text(x0+0.01,yy,txt,fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)
    ly=1-(top-22)/top
    for j,k in enumerate(tot):
        ax.add_patch(FancyBboxPatch((0.03+j*0.14,ly-0.004),0.015,0.008,boxstyle="square,pad=0",fc=COR[k],ec="none",transform=ax.transAxes))
        ax.text(0.05+j*0.14,ly,NOME[k],fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
    ax.text(0.97,ly,"“–” = rede ainda sem dado ou vídeo não postado nela",fontsize=8.4,color=MUTED,va="center",ha="right",transform=ax.transAxes)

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

    # 5 Pinterest e Threads
    t,h=pos["pt"]
    ax=card(fig,0.05,Y(t+h),0.44,h/(H*100),"Pinterest · "+(pin.get("periodo") or "7 dias"))
    for i,(r,val) in enumerate([("Pins",pin.get("pins",0)),("Impressões",pin.get("impressoes",0)),("Saves",pin.get("saves",0)),("Cliques",pin.get("cliques",0)),("Saídas",pin.get("saida",0))]):
        xx=0.04+i*0.19
        ax.text(xx,0.62,num(val),fontsize=19,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(xx,0.47,r,fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
    ax.text(0.04,0.22,wrap(pin.get("nota") or "Sem dado de Pinterest.",66),fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)
    ax=card(fig,0.51,Y(t+h),0.44,h/(H*100),"Threads · engajamento")
    p=th.get("perfil") or {}; s=th.get("seguidores") or {}
    for i,(r,val,sub_) in enumerate([("Seguidores",s.get("now",0),f"{sg(s.get('d1'))} dia"),("Views 7d",p.get("views_7d",0),f"30d: {p.get('views_30d',0)}"),("Curtidas 7d",p.get("curtidas_7d",0),f"30d: {p.get('curtidas_30d',0)}"),("Respostas 7d",p.get("respostas_7d",0),f"30d: {p.get('respostas_30d',0)}")]):
        xx=0.04+i*0.24
        ax.text(xx,0.62,num(val),fontsize=19,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(xx,0.47,r,fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
        ax.text(xx,0.36,sub_,fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)
    if not th: ax.text(0.04,0.20,"Threads sem dado hoje.",fontsize=9,color=MUTED,transform=ax.transAxes)

    # 5b Facebook
    ax=C("fb","Facebook · "+((d.get("facebook") or {}).get("periodo") or "7 dias"))
    fb=d.get("facebook") or {}; fbs=fb.get("seguidores") or {}
    cli_o=((d.get("cliques") or {}).get("por_origem")) or {}
    cli_fb=cli_o.get("fb-post",0)+cli_o.get("fb-comentario",0)
    for i,(r,val,sub_) in enumerate([("Seguidores",fbs.get("now",0),f"{sg(fbs.get('d1'))} dia"),("Posts",fb.get("posts",0),""),("Alcance",fb.get("alcance",0),""),("Reações",fb.get("reacoes",0),""),("Comentários",fb.get("comentarios",0),""),("Cliques no link",cli_fb,"7 dias")]):
        xx=0.04+i*0.158
        ax.text(xx,0.62,num(val),fontsize=19,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(xx,0.47,r,fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
        if sub_: ax.text(xx,0.36,sub_,fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)
    ax.text(0.04,0.18,wrap(fb.get("nota") or ("Facebook sem dado hoje." if not fb else ""),130).splitlines()[0] if (fb.get("nota") or not fb) else "",fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)

    # 6 cliques e vendas
    t,h=pos["cv"]
    ax=card(fig,0.05,Y(t+h),0.44,h/(H*100),"Cliques por origem (7 dias)")
    cl=d.get("cliques")
    if cl and cl.get("por_origem"):
        it=sorted(cl["por_origem"].items(),key=lambda x:-x[1])[:6]
        ax.text(0.04,0.80,num(cl.get("total_cliques",0)),fontsize=24,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(0.22,0.80,"cliques no total",fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)
        m=max(v for _,v in it) or 1
        for i,(k,v) in enumerate(it):
            yy=0.62-i*0.085
            ax.text(0.04,yy,ORIGEM.get(k,k),fontsize=10,color=INK,va="center",transform=ax.transAxes)
            ax.barh(yy,0.28*v/m,left=0.50,height=0.045,color=PINK,transform=ax.transAxes)
            ax.text(0.50+0.28*v/m+0.02,yy,str(v),fontsize=10,color=INK,va="center",transform=ax.transAxes)
    else: ax.text(0.04,0.65,"Sem dado de cliques hoje.",fontsize=11,color=MUTED,transform=ax.transAxes)
    v=d.get("vendas")
    ax=card(fig,0.51,Y(t+h),0.44,h/(H*100),"Vendas · TikTok Shop + Shopee")
    sp=os.path.join(here,"data","vendas_shopee.json")
    sh=json.load(open(sp,encoding="utf-8")) if os.path.exists(sp) else None
    if v or sh:
        v=v or {}; sh=sh or {}
        g=v.get("gmv",0)+sh.get("gmv",0); c=v.get("comissao",0)+sh.get("comissao",0); n=v.get("pedidos",0)+sh.get("pedidos",0)
        ax.text(0.04,0.80,brl(g).replace("$",r"\$"),fontsize=22,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
        ax.text(0.04,0.71,f"GMV total · {n} pedidos · comissão {brl(c)}".replace("$",r"\$"),fontsize=9.5,color=MUTED,va="center",transform=ax.transAxes)
        ax.plot([0.04,0.96],[0.64,0.64],color=LINE,lw=1,transform=ax.transAxes)
        if v:
            ax.text(0.04,0.57,f"TikTok Shop ({v.get('periodo')})".replace("$",r"\$"),fontsize=9.8,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
            ax.text(0.04,0.49,f"GMV {brl(v.get('gmv',0))} · {v.get('pedidos',0)} pedidos · comissão {brl(v.get('comissao',0))}".replace("$",r"\$"),fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
        if sh:
            ax.text(0.04,0.39,f"Shopee ({sh.get('periodo')})".replace("$",r"\$"),fontsize=9.8,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
            ax.text(0.04,0.31,f"GMV {brl(sh.get('gmv',0))} · {sh.get('pedidos',0)} pedidos · comissão {brl(sh.get('comissao',0))}".replace("$",r"\$"),fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
            ax.text(0.04,0.24,f"{sh.get('concluidos',0)} concluídos {brl(sh.get('comissao_concluida',0))} · {sh.get('pendentes',0)} pendentes {brl(sh.get('comissao_pendente',0))}".replace("$",r"\$"),fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)
        ax.plot([0.04,0.96],[0.18,0.18],color=LINE,lw=1,transform=ax.transAxes)
        pr=(v.get("produtos") or [])[:2]
        ax.text(0.04,0.11,wrap("TikTok: "+" · ".join(f"{p['nome']} {p['pedidos']}" for p in pr),62),fontsize=8.6,color=INK,va="center",transform=ax.transAxes)
    else: ax.text(0.04,0.60,"Sem dado de vendas.".replace("$",r"\$"),fontsize=11,color=MUTED,transform=ax.transAxes)

    # 6b Awin (lojas parceiras), de data/awin.json (awin_dados.py, a cada 2 horas)
    ap=os.path.join(here,"data","awin.json")
    aw=json.load(open(ap,encoding="utf-8")) if os.path.exists(ap) else {}
    ax=C("aw","Awin · lojas parceiras (Arno, Kabum, Stanley...)")
    if aw.get("status")=="ok":
        so=lambda per,c:sum((x.get(c) or 0) for x in (aw.get(per) or []))
        cards_aw=[("Cliques hoje",num(so("hoje","cliques")),""),("Cliques 7 dias",num(so("ultimos_7_dias","cliques")),""),
                  ("Cliques 30 dias",num(so("ultimos_30_dias","cliques")),""),("Vendas 30 dias",num(so("ultimos_30_dias","vendas")),brl(so("ultimos_30_dias","valor_vendido"))),
                  ("Comissão 30 dias",brl(so("ultimos_30_dias","comissao")),f"pendente {brl(so('ultimos_30_dias','comissao_pendente'))}"),
                  ("Confirmada",brl(so("ultimos_30_dias","comissao_confirmada")),"30 dias")]
        for i,(r,val,sub_) in enumerate(cards_aw):
            xx=0.04+i*0.158
            ax.text(xx,0.66,val.replace("$",r"\$"),fontsize=17 if len(val)<9 else 13,fontweight="bold",color=INK,va="center",transform=ax.transAxes)
            ax.text(xx,0.50,r,fontsize=9,color=MUTED,va="center",transform=ax.transAxes)
            if sub_: ax.text(xx,0.39,sub_.replace("$",r"\$"),fontsize=8.4,color=MUTED,va="center",transform=ax.transAxes)
        lojas=sorted(aw.get("ultimos_30_dias") or [],key=lambda x:-(x.get("cliques") or 0))
        txt="Por loja (30 dias): "+(" · ".join(f"{x['anunciante'].replace(' BR','')} {num(x.get('cliques') or 0)} clique{'' if (x.get('cliques') or 0)==1 else 's'}, {num(x.get('vendas') or 0)} venda{'' if (x.get('vendas') or 0)==1 else 's'}" for x in lojas[:5]) or "sem cliques")
        orig=aw.get("vendas_30_dias_por_origem") or {}
        pa=orig.get("pagina-arno") or {}
        txt2=f"Página Arno: {num(pa.get('vendas') or 0)} vendas em 30 dias · dados da Awin de {str(aw.get('atualizado') or '')[8:10]}/{str(aw.get('atualizado') or '')[5:7]} às {str(aw.get('atualizado') or '')[11:16]}"
        ax.text(0.04,0.22,wrap(txt,140).splitlines()[0],fontsize=9,color=INK,va="center",transform=ax.transAxes)
        ax.text(0.04,0.09,txt2,fontsize=8.6,color=MUTED,va="center",transform=ax.transAxes)
    else:
        ax.text(0.04,0.55,"Awin sem dado hoje.",fontsize=11,color=MUTED,transform=ax.transAxes)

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
            ax.barh(yy,0.34*x["abandono"]/100,left=0.30,height=0.05,color=cor,transform=ax.transAxes)
            ax.text(0.30+0.34*x["abandono"]/100+0.01,yy,f"{x['abandono']:.0f}%",fontsize=9.5,color=INK,va="center",transform=ax.transAxes,fontweight="bold")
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
