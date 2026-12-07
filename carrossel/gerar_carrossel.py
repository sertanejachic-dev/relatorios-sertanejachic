import sys, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1350
VINHO=(67,18,42); ROSA=(229,18,125); CREME=(255,243,247); OURO=(201,152,90); OURO2=(248,226,184)
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
PL='/usr/share/fonts/truetype/google-fonts/Poppins-Light.ttf'
LI='/usr/share/fonts/truetype/google-fonts/Lora-Italic-Variable.ttf'
def F(p,s):
    f=ImageFont.truetype(p,s)
    if p==LI:
        try: f.set_variation_by_name('Bold Italic')
        except Exception: pass
    return f
def grad():
    im=Image.new('RGB',(W,H),VINHO); d=ImageDraw.Draw(im)
    for y in range(H):
        t=y/H; c=tuple(int(VINHO[i]*(1-t*0.45)) for i in range(3)); d.line([(0,y),(W,y)],fill=c)
    return im
def wrap(d,t,f,mx):
    out=[];l=''
    for w in t.split():
        if d.textlength((l+' '+w).strip(),font=f)<=mx: l=(l+' '+w).strip()
        else: out.append(l); l=w
    if l: out.append(l)
    return out
def center(d,t,f,y,fill,mx=900,gap=14):
    for ln in wrap(d,t,f,mx):
        w=d.textlength(ln,font=f); d.text(((W-w)/2,y),ln,font=f,fill=fill); y+=f.size+gap
    return y
def foto(path,box,raio=48):
    x0,y0,x1,y1=box; bw,bh=x1-x0,y1-y0
    im=Image.open(path).convert('RGB')
    from PIL import ImageChops
    g=ImageChops.difference(im,Image.new('RGB',im.size,(255,255,255))).convert('L').point(lambda v:255 if v>14 else 0)
    bb=g.getbbox()
    if bb and (bb[2]-bb[0])*(bb[3]-bb[1])>0.05*im.width*im.height: im=im.crop(bb)
    bg=im.copy().resize((bw,bh)).filter(ImageFilter.GaussianBlur(30))
    r=min(bw/im.width,bh/im.height); fg=im.resize((int(im.width*r),int(im.height*r)),Image.LANCZOS)
    bg.paste(fg,((bw-fg.width)//2,(bh-fg.height)//2))
    m=Image.new('L',(bw,bh),0); ImageDraw.Draw(m).rounded_rectangle((0,0,bw,bh),raio,fill=255)
    return bg,m
def moldura(im,d):
    d.rounded_rectangle((28,28,W-28,H-28),36,outline=OURO,width=3)
def capa(cfg,out):
    im=grad(); d=ImageDraw.Draw(im); moldura(im,d)
    bg,m=foto(cfg['capa_foto'],(90,90,W-90,800)); im.paste(bg,(90,90),m)
    tam=100
    while tam>70 and len(wrap(d,cfg['capa_titulo'],F(LI,tam),880))>2: tam-=6
    y=center(d,cfg['capa_titulo'],F(LI,tam),850,CREME,880,10)
    center(d,cfg['capa_sub'],F(PB,46),y+18,OURO2,880)
    d.rounded_rectangle((W//2-170,H-170,W//2+170,H-104),33,fill=ROSA)
    t='Deslize ›'; f=F(PB,34); d.text(((W-d.textlength(t,font=f))/2,H-153),t,font=f,fill='white')
    d.text((W//2-95,H-84),'@sertanejachic',font=F(PL,28),fill=OURO2)
    im.save(out,quality=95)
def item(n,p,out):
    im=Image.new('RGB',(W,H),CREME); d=ImageDraw.Draw(im)
    d.rounded_rectangle((28,28,W-28,H-28),36,outline=ROSA,width=3)
    bg,m=foto(p['foto'],(90,90,W-90,960)); im.paste(bg,(90,90),m)
    d.ellipse((60,60,170,170),fill=ROSA); f=F(PB,64); s=str(n); d.text((115-d.textlength(s,font=f)/2,70),s,font=f,fill='white')
    y=center(d,p['nome'],F(PB,62),1000,VINHO,900,10)
    center(d,p['linha'],F(PL,46),y+14,(90,60,75),880)
    d.text((W//2-95,H-84),'@sertanejachic',font=F(PL,28),fill=ROSA)
    im.save(out,quality=95)
def final(cfg,out):
    im=grad(); d=ImageDraw.Draw(im); moldura(im,d)
    y=center(d,cfg['final_titulo'],F(LI,110),380,CREME,880,12)
    y=center(d,cfg['final_opcoes'],F(PB,62),y+50,OURO2,880)
    center(d,cfg['final_sub'],F(PL,44),y+60,CREME,860)
    d.text((W//2-95,H-84),'@sertanejachic',font=F(PL,28),fill=OURO2)
    im.save(out,quality=95)
cfg=json.load(open(sys.argv[1])); od=sys.argv[2]; os.makedirs(od,exist_ok=True)
capa(cfg,f'{od}/01.jpg')
for i,p in enumerate(cfg['produtos'],1): item(i,p,f'{od}/{i+1:02d}.jpg')
final(cfg,f"{od}/{len(cfg['produtos'])+2:02d}.jpg")
