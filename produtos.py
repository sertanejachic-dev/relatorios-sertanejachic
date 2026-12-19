#!/usr/bin/env python3
"""Banco de links dos produtos (pedido dela em 18/12/2026: "Enviei todos estes links para voce poder ter em seu
banco de dados e efetuar as respostas automaticas em todas as plataformas e redes sociais que houver comentarios").

data/produtos_links.json tem so links curtos (TinyURL ou o contador sertaneja-tiktok), nunca o link de afiliada,
que fica no repositorio privado links-sertanejachic. achar_link() descobre de qual produto o post fala e devolve
o link daquele produto para a rede certa (ig, fb, th, yt, tt)."""
import json, os, re, unicodedata

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "produtos_links.json")


def _norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return " " + re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))) + " "


def carregar():
    try:
        return json.load(open(ARQ, encoding="utf-8")).get("produtos", [])
    except Exception:
        return []


def _bate(prod, txt):
    return any(" " + _norm(k).strip() + " " in txt for k in prod.get("termos", []))


def _achar(produtos, texto):
    n = _norm(texto)
    return [p for p in produtos if _bate(p, n)]


_COMUNS = set("quero queria link links onde comprar compra manda mandar favor esse essa este esta tambem obrigada obrigado gostei amei preco valor numero achadinho achadinhos produto".split())


def achar_produto(texto_post, comentario="", produtos=None):
    """Produto do post. Post com varios produtos (video de dicas): usa o numero ou o nome citado no comentario."""
    produtos = carregar() if produtos is None else produtos
    if not produtos:
        return None
    no_post = _achar(produtos, texto_post)
    if len(no_post) == 1:
        return no_post[0]
    # comentario com numero ("2", "quero o 3") e post com linha "3. Nome" ou "3 - Nome"
    num = re.search(r"\b([1-9])\b", comentario or "")
    if num and texto_post:
        for linha in texto_post.splitlines():
            if re.match(r"\s*\W*" + num.group(1) + r"\s*[\.\)\-:ºo]", linha):
                achou = _achar(produtos, linha)
                if len(achou) == 1:
                    return achou[0]
    no_coment = _achar(no_post or produtos, comentario)
    if len(no_coment) == 1:
        return no_coment[0]
    # comentario com parte do nome ("quero o filtro", "o copo") num post de lista numerada
    palavras = [w for w in _norm(comentario).split() if len(w) >= 4 and w not in _COMUNS]
    if palavras and texto_post:
        linhas = [x for x in texto_post.splitlines() if re.match(r"\s*\W*[1-9]\s*[\.\)\-:ºo]", x)]
        batem = [x for x in linhas if any(" " + w + " " in _norm(x) for w in palavras)]
        if len(batem) == 1:
            achou = _achar(produtos, batem[0])
            if len(achou) == 1:
                return achou[0]
    # varios produtos citados: vale o que esta na 1a linha (o nome do produto vem primeiro)
    primeira = next((x for x in (texto_post or "").splitlines() if x.strip()), "")
    na_1a = _achar(no_post, primeira)
    if len(na_1a) == 1:
        return na_1a[0]
    return None


def achar_link(rede, texto_post, comentario="", produtos=None):
    p = achar_produto(texto_post, comentario, produtos)
    return (p or {}).get("links", {}).get(rede) if p else None


if __name__ == "__main__":  # teste rapido
    for rede, post, c in [("ig", "Copo térmico 1200ml que mantém gelado", "eu quero"),
                          ("tt", "Dicas da semana:\n1. Fatiador de legumes\n2. Escumadeira inox\n3. Filtro de pia", "quero o 2"),
                          ("yt", "Dicas da cozinha", "onde compro o liquidificador?"),
                          ("th", "Bom dia! Qual seu cantinho preferido?", "link")]:
        print(rede, "|", c, "->", achar_link(rede, post, c))
