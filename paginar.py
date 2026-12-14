#!/usr/bin/env python3
"""Formato fixo 9:16 (1080x1920, nunca maior). Uso: paginar.py painel.png  -> painel_p1.png, painel_p2.png...
Painel mais baixo que 1920 px: completa com o fundo. Mais alto: corta nos espaços entre os cartões; um cartão maior que a página é cortado numa faixa clara entre linhas, nunca no meio de um texto."""
import sys, os
from PIL import Image
W,HP=1080,1920
def main(src):
    im=Image.open(src).convert("RGB")
    if im.width!=W: im=im.resize((W,round(im.height*W/im.width)))
    bg=im.getpixel((2,2)); H=im.height
    def vazio(y): return all(im.getpixel((x,y))==bg for x in range(0,W,6))
    def claro(y):
        if y>=H: return True
        return all(sum(im.getpixel((x,y)))>=3*215 for x in range(72,W-72,3))
    cortes=[0]
    while H-cortes[-1]>HP:
        ini=cortes[-1]; y=ini+HP
        while y>ini+HP//2 and not vazio(y): y-=1
        if y<=ini+HP//2:
            # cartão mais alto que a página: corta numa faixa clara entre duas linhas (nunca no meio de um texto ou barra)
            y=ini+HP
            while y>ini+HP//2 and not all(claro(yy) for yy in range(y-4,y+5)): y-=1
            if y<=ini+HP//2: y=ini+HP
        cortes.append(y)
    cortes.append(H)
    base=os.path.splitext(src)[0]; saidas=[]
    for i in range(len(cortes)-1):
        pg=Image.new("RGB",(W,HP),bg); pg.paste(im.crop((0,cortes[i],W,cortes[i+1])),(0,0))
        s=f"{base}_p{i+1}.png"; pg.save(s); saidas.append(s)
    print("\n".join(saidas)); return saidas
if __name__=="__main__": main(sys.argv[1])
