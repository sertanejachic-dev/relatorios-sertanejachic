"""Gera a página de achadinhos da loja Arno (site-arno/index.html).

Busca os produtos na API pública da loja arno.com.br (coleção informada em
COLECOES), tira os esgotados e monta cada cartão com imagem, nome e
características, levando ao link de afiliado da Awin.

Regras seguidas (lidas em 14/12/2026):
- Termos Awin Brasil 10.1 e 9.2.11: imagens e textos do anunciante sem
  modificações -> as imagens vêm da própria loja e os nomes são os da loja.
- Código de Conduta Awin, regra 8: informações precisas e atualizadas ->
  sem preço na página (o preço é visto na loja) e esgotados saem sozinhos.
- Código de Conduta Awin, regras 1 e 10: transparência e rastreamento só no
  clique da pessoa -> aviso de link de afiliado e link comum (sem
  redirecionamento automático, sem iframe).
- Não parecer o site oficial: aviso claro de que é página independente.
"""
import html
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

LOJA = "https://www.arno.com.br"
AWIN_MID = "108626"
AWIN_AFF = "1297829"
COLECOES = [c for c in os.environ.get("ARNO_COLECOES", "249").split(",") if c.strip()]
SAIDA = os.environ.get("ARNO_SAIDA", "site-arno")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

# características mais úteis, na ordem em que aparecem no cartão
SPECS_PREFERIDAS = [
    "Voltagem", "Tensão", "Potência", "Potência (W)", "Capacidade", "Capacidade (L)",
    "Volume", "Velocidades", "Número de velocidades", "Funções", "Material",
    "Tipo de Material", "Revestimento Interno", "Cor", "Garantia",
]
IGNORAR = ("INMETRO", "embalagem", "ESPECIFICA", "DIMENS", "EAN", "Código")


def pegar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # rede instável: tenta de novo
            if tentativa == 3:
                raise
            print("erro, tentando de novo:", e)
            time.sleep(5 * (tentativa + 1))


def limpar(t):
    import re
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


def produtos_da_colecao(colecao):
    todos, inicio = [], 0
    while inicio < 500:
        url = (f"{LOJA}/api/catalog_system/pub/products/search?fq=productClusterIds:{colecao}"
               f"&_from={inicio}&_to={inicio + 49}")
        lote = pegar(url)
        todos += lote
        if len(lote) < 50:
            break
        inicio += 50
    return todos


def link_afiliado(url_produto, origem="pagina-arno"):
    # clickref marca de onde veio o clique; aparece nos relatórios da Awin
    return ("https://www.awin1.com/cread.php?awinmid=" + AWIN_MID + "&awinaffid=" + AWIN_AFF
            + "&clickref=" + origem + "&ued=" + urllib.parse.quote(url_produto, safe=""))


def categoria(p):
    caminhos = sorted(p.get("categories") or ["/"], key=len, reverse=True)
    partes = caminhos[0].strip("/").split("/")
    if len(partes) < 2:
        return "Cozinha"
    nome = partes[1]
    if partes[0].lower() != "arno":
        return "Cozinha"  # Tefal, Rochedo e Krups vendidos na loja Arno são de cozinha
    if nome.startswith("Para "):
        nome = nome[5:]
        return {"Você": "Bem-estar"}.get(nome, nome[:1].upper() + nome[1:])
    return nome


def resumir(p):
    item = (p.get("items") or [{}])[0]


    disponivel = False  # vale se qualquer versão (ex.: 127V ou 220V) estiver à venda
    for it in p.get("items") or []:
        for s in it.get("sellers") or []:
            o = s.get("commertialOffer") or {}
            if o.get("IsAvailable") and (o.get("AvailableQuantity") or 0) > 0:
                disponivel = True
    imagens = [i.get("imageUrl", "").split("?")[0] for i in item.get("images") or [] if i.get("imageUrl")]
    curta = limpar(" ".join(p.get("Descrição Curta") or []))
    bullets = []
    for campo in ("Bullet Points", "Claim"):
        for b in p.get(campo) or []:
            for parte in limpar(b).replace("•", "|").split("|"):
                parte = parte.strip(" -;")
                if 8 <= len(parte) <= 140 and parte not in bullets:
                    bullets.append(parte)
    specs = []
    nomes = p.get("allSpecifications") or []
    ordem = [n for n in SPECS_PREFERIDAS if n in nomes] + [n for n in nomes if n not in SPECS_PREFERIDAS]
    for n in ordem:
        if any(x.lower() in n.lower() for x in IGNORAR) or n in ("Descritivos", "Bullet Points", "Descrição Curta", "Claim"):
            continue
        v = limpar(", ".join(p.get(n) or []))
        if v and len(v) <= 80:
            specs.append([n, v])
        if len(specs) >= 6:
            break
    url = (p.get("link") or "").split("?")[0]
    if url.startswith("http://"):
        url = "https://" + url[7:]
    return {
        "id": p.get("productId"),
        "nome": p.get("productName"),
        "marca": p.get("brand"),
        "categoria": categoria(p),
        "url": url,
        "link": link_afiliado(url),
        "imagens": imagens[:4],
        "resumo": curta[:260],
        "destaques": bullets[:4],
        "caracteristicas": specs,
        "disponivel": disponivel,
    }


# Cupons divulgados pela Awin/Arno. Cada um aparece só até a data "ate" (inclusive, horário de Brasília)
# e some sozinho depois: a página é refeita a cada 6 horas e o navegador também esconde o cupom vencido.
CUPONS = [
    {"codigo": "LANCAMENTO15", "desconto": "15% de desconto", "vale": "só para produtos de lançamento da loja Arno",
     "ate": "2026-12-31", "fonte": "Awin, 10/03/2026"},
]

CSS = """
:root{--rosa:#E5127D;--tinta:#2b2230;--suave:#6f6375;--fundo:#fbf7f4;--card:#fff;--linha:#eee3e8}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--tinta);background:var(--fundo)}
header{padding:22px 18px 10px;text-align:center}
header .logo{width:96px;height:96px;border-radius:50%;display:block;margin:0 auto 10px;box-shadow:0 2px 10px rgba(67,18,42,.18)}
header h1{margin:0;font-size:1.6rem}header h1 span{color:var(--rosa)}
header p{margin:8px auto 0;max-width:640px;color:var(--suave);line-height:1.45}
.aviso{max-width:760px;margin:14px auto;padding:12px 16px;border:1px solid var(--linha);border-radius:12px;background:#fff;font-size:.86rem;color:var(--suave);line-height:1.45}
.cupom{max-width:760px;margin:0 auto 14px;padding:12px 16px;border:2px dashed var(--rosa);border-radius:12px;background:#fff0f7;font-size:.92rem;line-height:1.45;text-align:center}
.cupom b.codigo{font-size:1.08rem;letter-spacing:.04em;color:var(--rosa)}
.cupom button{margin-left:8px;border:0;background:var(--rosa);color:#fff;border-radius:999px;padding:5px 12px;font-size:.82rem;cursor:pointer}
.filtros{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;padding:6px 12px 16px}
.filtros button{border:1px solid var(--linha);background:#fff;border-radius:999px;padding:7px 14px;font-size:.88rem;cursor:pointer;color:var(--tinta)}
.filtros button.ativo{background:var(--rosa);border-color:var(--rosa);color:#fff}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px;max-width:1180px;margin:0 auto;padding:0 14px 30px}
.card{background:var(--card);border:1px solid var(--linha);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}
.card[hidden]{display:none}
.foto{aspect-ratio:1/1;background:#fff;display:flex;align-items:center;justify-content:center}
.foto img{width:100%;height:100%;object-fit:contain}
.mini{display:flex;gap:6px;padding:6px 12px 0}
.mini img{width:44px;height:44px;object-fit:contain;border:1px solid var(--linha);border-radius:8px;cursor:pointer;background:#fff}
.info{padding:12px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}
.marca{font-size:.74rem;letter-spacing:.06em;text-transform:uppercase;color:var(--suave)}
.info h2{font-size:1rem;margin:0;line-height:1.3}
.info p{margin:0;font-size:.88rem;color:var(--suave);line-height:1.4}
ul{margin:0;padding-left:18px;font-size:.86rem;line-height:1.4}
dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:2px 8px;font-size:.8rem}
dt{color:var(--suave)}dd{margin:0}
.botao{margin-top:auto;display:block;text-align:center;background:var(--rosa);color:#fff;text-decoration:none;font-weight:600;padding:11px;border-radius:12px}
footer{text-align:center;font-size:.8rem;color:var(--suave);padding:20px 16px 40px;line-height:1.5}
"""

JS = """
document.querySelectorAll('.mini img').forEach(m=>m.addEventListener('click',()=>{m.closest('.card').querySelector('.foto img').src=m.dataset.src}));
const bs=document.querySelectorAll('.filtros button');
bs.forEach(b=>b.addEventListener('click',()=>{bs.forEach(x=>x.classList.remove('ativo'));b.classList.add('ativo');
const c=b.dataset.cat;document.querySelectorAll('.card').forEach(k=>{k.hidden=!(c==='todos'||k.dataset.cat===c)})}));
const hoje=new Date(Date.now()-3*3600e3).toISOString().slice(0,10);
document.querySelectorAll('.cupom').forEach(c=>{if(hoje>c.dataset.ate)c.remove()});
document.querySelectorAll('.cupom button').forEach(b=>b.addEventListener('click',()=>{navigator.clipboard&&navigator.clipboard.writeText(b.dataset.codigo);b.textContent='Copiado!'}));
"""


def cartao(p):
    e = html.escape
    mini = "".join(f'<img src="{e(i)}" data-src="{e(i)}" alt="" loading="lazy">' for i in p["imagens"][:4]) if len(p["imagens"]) > 1 else ""
    dest = "".join(f"<li>{e(d)}</li>" for d in p["destaques"])
    car = "".join(f"<dt>{e(n)}</dt><dd>{e(v)}</dd>" for n, v in p["caracteristicas"])
    capa = p["imagens"][0] if p["imagens"] else ""
    return (f'<article class="card" data-cat="{e(p["categoria"])}">'
            f'<div class="foto"><img src="{e(capa)}" alt="{e(p["nome"])}" loading="lazy"></div>'
            + (f'<div class="mini">{mini}</div>' if mini else "")
            + f'<div class="info"><h2>{e(p["nome"])}</h2>'
            + (f'<p>{e(p["resumo"])}</p>' if p["resumo"] else "")
            + (f"<ul>{dest}</ul>" if dest else "")
            + (f"<dl>{car}</dl>" if car else "")
            + f'<a class="botao" href="{e(p["link"])}" target="_blank" rel="sponsored noopener">Ver na loja Arno</a>'
            + "</div></article>")


def bloco_cupons(hoje):
    e = html.escape
    out = []
    for c in CUPONS:
        if hoje > c["ate"]:
            continue
        d = c["ate"].split("-")
        out.append(f'<div class="cupom" data-ate="{e(c["ate"])}">Cupom <b class="codigo">{e(c["codigo"])}</b>'
                   f'<button data-codigo="{e(c["codigo"])}">Copiar</button><br>{e(c["desconto"])}, {e(c["vale"])}, '
                   f'válido até {d[2]}/{d[1]}/{d[0]}. Use o cupom no carrinho da loja Arno; as regras do desconto são da loja.</div>')
    return "".join(out)


def montar_html(produtos, quando, hoje="0000-00-00"):
    cats = []
    for p in produtos:
        if p["categoria"] and p["categoria"] not in cats:
            cats.append(p["categoria"])
    filtros = '<button class="ativo" data-cat="todos">Todos</button>' + "".join(
        f'<button data-cat="{html.escape(c)}">{html.escape(c)}</button>' for c in cats)
    cards = "".join(cartao(p) for p in produtos)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/png" href="favicon.png">
<title>Achadinhos da loja Arno | Sertaneja Chic</title>
<meta name="description" content="Dicas de eletroportáteis e utilidades da loja Arno selecionadas pela Sertaneja Chic: fotos, nomes e características, com link para comprar na loja oficial.">
<style>{CSS}</style></head><body>
<header><img class="logo" src="logo.png" alt="Logo da Sertaneja Chic" width="96" height="96"><h1>Achadinhos da loja <span>Arno</span></h1>
<p>Dicas de produtos para casa e cozinha selecionadas pela Sertaneja Chic. Toque em "Ver na loja Arno" para ver preço e comprar na loja oficial.</p></header>
<div class="aviso"><strong>Aviso:</strong> esta página é da Sertaneja Chic, criadora de conteúdo independente, e não é o site oficial da Arno. Os botões levam à loja oficial arno.com.br por meio de links de afiliado: podemos receber uma comissão pelas compras, sem custo extra para você. Preço, estoque, entrega e garantia são informados e de responsabilidade da loja. Imagens e nomes dos produtos são da loja Arno.</div>
{bloco_cupons(hoje)}
<nav class="filtros">{filtros}</nav>
<main>{cards}</main>
<footer>© {quando[6:10]} Sertaneja Chic. Todos os direitos reservados.<br>A marca Arno e os nomes e fotos dos produtos pertencem aos seus donos e aparecem aqui só para divulgação, como afiliada.<br>Página de dicas com links de afiliado (publicidade) · lista conferida com a loja em {quando}</footer>
<script>{JS}</script></body></html>"""


def main():
    vistos, produtos = set(), []
    for c in COLECOES:
        for p in produtos_da_colecao(c.strip()):
            if p.get("productId") in vistos:
                continue
            vistos.add(p.get("productId"))
            produtos.append(resumir(p))
    if not produtos:
        print("A loja não devolveu produtos; página antiga mantida.")
        sys.exit(1)
    no_ar = [p for p in produtos if p["disponivel"] and p["imagens"] and p["url"].startswith(LOJA)]
    # cozinha primeiro, marca Arno antes das outras marcas da loja, acessórios no fim
    ordem = ["Cozinha", "Casa", "Lavanderia", "Ventilação", "Bem-estar"]
    no_ar.sort(key=lambda p: (p["categoria"] == "Acessórios",
                              ordem.index(p["categoria"]) if p["categoria"] in ordem else len(ordem),
                              0 if (p["marca"] or "").lower() == "arno" else 1, p["nome"]))
    agora = datetime.now(timezone(timedelta(hours=-3)))
    quando = agora.strftime("%d/%m/%Y às %Hh%M")
    os.makedirs(SAIDA, exist_ok=True)
    with open(os.path.join(SAIDA, "index.html"), "w", encoding="utf-8") as f:
        f.write(montar_html(no_ar, quando, agora.strftime("%Y-%m-%d")))
    with open(os.path.join(SAIDA, "produtos.json"), "w", encoding="utf-8") as f:
        json.dump({"atualizado": agora.isoformat(timespec="minutes"), "colecoes": COLECOES,
                   "no_ar": len(no_ar), "fora_por_esgotado": len(produtos) - len(no_ar),
                   "produtos": no_ar}, f, ensure_ascii=False, indent=1)
    open(os.path.join(SAIDA, ".nojekyll"), "w").close()
    print(f"{len(no_ar)} produtos na página, {len(produtos) - len(no_ar)} fora (esgotados ou sem foto).")


if __name__ == "__main__":
    main()
