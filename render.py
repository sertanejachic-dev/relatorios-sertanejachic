import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import textwrap

BG="#FBF7F4"; INK="#2B2320"; MUTED="#7A6D66"; CARD="#FFFFFF"
C_TK="#1F1F1F"; C_IG="#C13584"; C_YT="#D62828"; GOOD="#2E8B57"; BAD="#C0392B"

def sign(n):
    if n is None: return "–"
    return f"+{n}" if n>0 else (f"{n}" if n<0 else "0")

def main(src, out):
    d=json.load(open(src, encoding="utf-8"))
    fig=plt.figure(figsize=(10.8,13.5), dpi=100, facecolor=BG)
    fig.text(0.05,0.965,"Sertaneja Chic", fontsize=30, fontweight="bold", color=INK, va="top")
    fig.text(0.05,0.93,f"Relatório diário • {d['date']}", fontsize=17, color=MUTED, va="top")

    # KPI cards
    redes=[("TikTok","tiktok",C_TK),("Instagram","instagram",C_IG),("YouTube","youtube",C_YT)]
    for i,(nome,k,cor) in enumerate(redes):
        x=0.05+i*0.3167
        ax=fig.add_axes([x,0.80,0.29,0.105]); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.03",fc=CARD,ec="#E8DED8",transform=ax.transAxes))
        ax.add_patch(FancyBboxPatch((0,0.0),0.035,1,boxstyle="round,pad=0,rounding_size=0.02",fc=cor,ec="none",transform=ax.transAxes))
        f=d["followers"][k]
        ax.text(0.09,0.78,nome,fontsize=14,color=MUTED,transform=ax.transAxes,va="center")
        ax.text(0.09,0.42,f"{f['now']:,}".replace(",","."),fontsize=30,fontweight="bold",color=INK,transform=ax.transAxes,va="center")
        d1=f.get("d1"); d7=f.get("d7")
        col=GOOD if (d7 or 0)>0 else (BAD if (d7 or 0)<0 else MUTED)
        ax.text(0.09,0.12,f"{sign(d1)} ontem   {sign(d7)} em 7 dias",fontsize=11.5,color=col,transform=ax.transAxes,va="center")
    fig.text(0.95,0.935,"seguidores / inscritos",fontsize=12,color=MUTED,ha="right",va="top")

    # Views por vídeo
    ax=fig.add_axes([0.08,0.475,0.88,0.265]); ax.set_facecolor(BG)
    vs=d["videos"]; n=len(vs); w=0.38
    xs=range(n)
    b1=ax.bar([x-w/2 for x in xs],[v["tiktok"] for v in vs],w,color=C_TK,label="TikTok")
    b2=ax.bar([x+w/2 for x in xs],[v["instagram"] for v in vs],w,color=C_IG,label="Instagram")
    for b in list(b1)+list(b2):
        ax.text(b.get_x()+b.get_width()/2,b.get_height()+1.5,f"{int(b.get_height())}",ha="center",va="bottom",fontsize=11,color=INK)
    ax.set_xticks(list(xs)); ax.set_xticklabels([f"{v['nome']}\n{v['data']}" for v in vs],fontsize=10.5,color=INK)
    ax.tick_params(axis="y",labelsize=10,colors=MUTED,length=0); ax.tick_params(axis="x",length=0)
    for s in ["top","right","left"]: ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#D9CFC8"); ax.yaxis.grid(True,color="#EADFD8",lw=0.8); ax.set_axisbelow(True)
    ax.set_ylim(0,max(max(v["tiktok"],v["instagram"]) for v in vs)*1.22)
    ax.legend(frameon=False,fontsize=11,loc="upper right",ncol=2)
    ax.set_title("Visualizações por vídeo",loc="left",fontsize=16,fontweight="bold",color=INK,pad=14)

    # YouTube diário
    yt=d.get("youtube_dia",[])
    ax2=fig.add_axes([0.08,0.305,0.88,0.11]); ax2.set_facecolor(BG)
    if yt:
        ax2.bar([y["d"] for y in yt],[y["views"] for y in yt],color=C_YT,width=0.55)
        for i,y in enumerate(yt): ax2.text(i,y["views"]+max(z["views"] for z in yt)*0.03,f"{y['views']:,}".replace(",","."),ha="center",fontsize=10.5,color=INK)
        ax2.set_ylim(0,max(z["views"] for z in yt)*1.25)
    ax2.tick_params(axis="y",labelsize=9.5,colors=MUTED,length=0); ax2.tick_params(axis="x",labelsize=10.5,colors=INK,length=0)
    for s in ["top","right","left"]: ax2.spines[s].set_visible(False)
    ax2.spines["bottom"].set_color("#D9CFC8"); ax2.yaxis.grid(True,color="#EADFD8",lw=0.8); ax2.set_axisbelow(True)
    ax2.set_title("YouTube: views do canal por dia",loc="left",fontsize=16,fontweight="bold",color=INK,pad=12)
    if d.get("youtube_nota"): fig.text(0.08,0.268,d["youtube_nota"],fontsize=10,color=MUTED)

    # Destaques
    def box(y,h,titulo,txt,cor):
        a=fig.add_axes([0.05,y,0.90,h]); a.axis("off")
        a.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0,rounding_size=0.02",fc=CARD,ec="#E8DED8",transform=a.transAxes))
        a.add_patch(FancyBboxPatch((0,0),0.012,1,boxstyle="round,pad=0,rounding_size=0.01",fc=cor,ec="none",transform=a.transAxes))
        a.text(0.04,0.82,titulo,fontsize=13,fontweight="bold",color=cor,transform=a.transAxes,va="center")
        a.text(0.04,0.38,"\n".join(textwrap.wrap(txt,108)),fontsize=11.5,color=INK,transform=a.transAxes,va="center",linespacing=1.4)
    box(0.185,0.065,"DESTAQUE",d["destaque"],GOOD)
    box(0.110,0.065,"ALERTA",d["alerta"],BAD)
    box(0.035,0.065,"AÇÃO DE HOJE",d["acao"],"#B7791F")
    fig.text(0.05,0.014,"Agenda: "+"  •  ".join(d["agenda"]),fontsize=10.5,color=MUTED)
    fig.savefig(out,facecolor=BG)

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
