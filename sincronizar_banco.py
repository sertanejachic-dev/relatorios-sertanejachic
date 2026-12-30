#!/usr/bin/env python3
"""Atualiza data/produtos_links.json a partir do banco PRIVADO de links (repositorio links-sertanejachic).

Uso: python3 sincronizar_banco.py CAMINHO_DO_BANCO
Le produtos.csv e links_curtos.csv do banco e grava aqui so o que pode ser publico: codigo, nome,
palavras de busca e os links CURTOS de cada rede (TinyURL ou o contador sertaneja-tiktok).
O link de afiliada nunca sai do banco privado. Produto novo entra sozinho; produto com ativo=nao sai.
Sem mudanca, o arquivo fica como esta (nada para salvar)."""
import csv, json, os, re, sys, unicodedata, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "data", "produtos_links.json")
# Lista para a vigia dos links (checar_links.py): todos os links curtos de cada produto e rede, sem link de afiliado.
SAIDA_CHECAGEM = os.path.join(AQUI, "data", "links_checagem.json")
WORKER = "https://sertaneja-tiktok.sertanejachic.workers.dev/p/{c}/{r}"
REDES = ("ig", "fb", "th", "yt", "tt")
REDES_SHOPEE = ("ig", "fb", "th", "yt")  # redes cujo robo responde com o link da Shopee
HOSTS_OK = ("tinyurl.com", "sertaneja-tiktok.sertanejachic.workers.dev")
# Palavras de busca escolhidas a mao (evitam confundir com outro produto). Produto novo usa as do nome.
TERMOS_FIXOS = {
    "fatiador": ["fatiador"], "lencol": ["jogo de lencol", "lencol"], "copo": ["copo termico", "romantic crown"],
    "liquidificador": ["liquidificador"], "percarbonato": ["percarbonato"],
    "pastilha": ["pastilha efervescente", "pastilha para maquina", "pastilha limpa maquina", "limpa maquina de lavar"],
    "escumadeira": ["escumadeira"],
    "filtro": ["filtro de torneira", "filtro para torneira", "filtro purificador", "filtro giratorio"],
    "colchao": ["protetor de colchao"],
    "cortina": ["cortina blackout", "cortina de tecido", "cortina"],
    "capa-sofa": ["capa de sofa", "capa para sofa", "capa sofa", "capa"],
    "painel-ripado": ["painel ripado", "placa ripada", "placas ripadas", "ripado"],
    "planta-grande": ["costela de adao", "costela-de-adao", "planta artificial", "monstera"],
    "peseira": ["peseira", "manta de trico", "manta tricot", "kit peseira"],
    "kit-ano-novo-2027": ["ano novo 2027", "kit ano novo", "kit decoracao ano novo", "decoracao ano novo",
                          "decoracao de ano novo", "reveillon", "baloes 2027"],
    "torneira-gourmet-preta": ["torneira gourmet", "torneira monocomando", "torneira preta", "chuveirinho extensor",
                               "spray extensor"],
    "manta-sofa": ["manta para sofa", "manta de sofa", "manta sofa", "manta gigante", "capa protetora para sofa"],
    "escova": ["limpa ventilador", "limpar ventilador", "escova de ventilador", "escova para ventilador"],
    "tapete-peludo": ["tapete", "tapete peludo", "tapete felpudo", "tapete de quarto"],
    "abajur-retratil": ["abajur", "abajur recarregavel", "abajur retratil", "luminaria de cabeceira"],
    "kit-facas-churrasco": ["faca de churrasco", "facas de churrasco", "faca churrasco", "facas churrasco", "kit de facas", "kit churrasco", "faqueiro"],
}
EXTRAS = [{"codigo": "arno", "nome": "Achadinhos Arno e Tefal (pagina da Awin)", "termos": ["arno", "tefal"],
           "links": {r: "https://tinyurl.com/AchadinhosArno" for r in REDES}}]
# Palavras que sozinhas sao vagas demais (ha muitos produtos com elas)
VAGAS = {"kit", "jogo", "copo", "escova", "filtro", "pote", "potes", "capa", "tapete", "cortina", "luminaria", "organizador",
         "suporte", "conjunto", "panela", "tampa", "porta", "cesto", "caixa", "lixeira", "pano", "toalha", "almofada",
         "espelho", "planta", "placa", "placas", "cabeceira", "mini", "super", "novo", "nova", "garrafa", "pendente"}
LIGA = {"de", "da", "do", "das", "dos", "com", "para", "e", "em", "a", "o"}


def norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


def termos_do_nome(nome):
    """Ex.: 'Cortina blackout 2,80 m' -> ['cortina blackout']; 'Liquidificador Mondial' -> ['liquidificador mondial', 'liquidificador']."""
    pal = [p for p in norm(nome).split() if not p.isdigit()]
    conteudo = [p for p in pal if p not in LIGA]
    if not conteudo:
        return []
    termos = []
    # 1a palavra + a seguinte (com a ligacao, como esta no nome): "jogo de lencol", "cortina blackout"
    i = pal.index(conteudo[0])
    j = i + 1
    while j < len(pal) and pal[j] in LIGA:
        j += 1
    if j < len(pal):
        termos.append(" ".join(pal[i:j + 1]))
    if conteudo[0] not in VAGAS and len(conteudo[0]) >= 5:
        termos.append(conteudo[0])
    return termos


def link_ok(u):
    h = urllib.parse.urlparse(u).hostname or ""
    return u.startswith("https://") and h in HOSTS_OK


def montar(banco):
    curtos = {}
    with open(os.path.join(banco, "links_curtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            u = (r.get("link_curto") or "").strip()
            if link_ok(u):
                curtos.setdefault((r.get("codigo") or "").strip().lower(), {})[(r.get("rede") or "").strip().lower()] = u
    out = []
    # Pedido dela (21/12/2026): no Facebook so link da Shopee. Codigos "-shopee" ativos no banco:
    shopee = set()
    with open(os.path.join(banco, "produtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = (r.get("codigo") or "").strip().lower()
            if c.endswith("-shopee") and (r.get("ativo") or "sim").strip().lower() not in ("nao", "não", "n", "0"):
                shopee.add(c)
    with open(os.path.join(banco, "produtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = (r.get("codigo") or "").strip().lower()
            if not c or c.endswith("-shopee") or c.startswith("vitrine") or not re.fullmatch(r"[a-z0-9-]+", c):  # vitrine = link da bio, não é produto
                continue
            if (r.get("ativo") or "sim").strip().lower() in ("nao", "não", "n", "0"):
                continue
            nome = (r.get("nome") or c).strip()
            extra = [norm(x) for x in (r.get("termos") or "").split(";") if norm(x)]  # coluna opcional no banco
            termos = extra or TERMOS_FIXOS.get(c) or termos_do_nome(nome) or [c]
            links = {rd: curtos.get(c, {}).get(rd) or WORKER.format(c=c, r=rd) for rd in REDES}
            # Pedido dela (21/12 Facebook; 22/12 todas as redes menos o TikTok): link da Shopee do produto
            # (/p/CODIGO-shopee/REDE). Sem link da Shopee, a rede fica sem link de produto e o robo usa a vitrine
            # da Shopee daquela rede (/go/REDE/shopee). O TikTok continua com o link do TikTok.
            cs = c + "-shopee"
            for rd in REDES_SHOPEE:
                if cs in shopee:
                    links[rd] = curtos.get(cs, {}).get(rd) or WORKER.format(c=cs, r=rd)
                else:
                    links.pop(rd, None)
            out.append({"codigo": c, "nome": nome, "termos": termos, "links": links})
    # Produto que so existe na Shopee (codigo "-shopee" sem versao do TikTok, ex.: kit-ano-novo-2027-shopee):
    # entra com o nome sem "-shopee" e so com os links das redes da Shopee (o TikTok cai na vitrine do TikTok).
    feitos = {p["codigo"] for p in out}
    with open(os.path.join(banco, "produtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cs = (r.get("codigo") or "").strip().lower()
            if cs not in shopee or cs.startswith("vitrine") or not re.fullmatch(r"[a-z0-9-]+", cs):
                continue
            c = cs[: -len("-shopee")]
            if c in feitos:
                continue
            feitos.add(c)
            nome = (r.get("nome") or c).strip()
            extra = [norm(x) for x in (r.get("termos") or "").split(";") if norm(x)]
            termos = extra or TERMOS_FIXOS.get(c) or termos_do_nome(nome) or [c]
            links = {rd: curtos.get(cs, {}).get(rd) or WORKER.format(c=cs, r=rd) for rd in REDES_SHOPEE}
            out.append({"codigo": c, "nome": nome, "termos": termos, "links": links, "so_shopee": True})
    if not out:
        raise SystemExit("Banco vazio ou ilegivel: nada foi mudado.")
    out += EXTRAS
    for p in out:  # garantia: so links curtos vao para o repositorio publico
        assert all(link_ok(u) for u in p["links"].values()), p["codigo"]
    return out


def montar_checagem(banco, robos):
    """Todos os links curtos que circulam (links_curtos.csv + os que os robôs usam), com o destino esperado.
    Nunca grava o link de afiliado: só o link curto, o endereço do contador e se deve abrir produto do TikTok ou da Shopee."""
    prods = {}
    with open(os.path.join(banco, "produtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = (r.get("codigo") or "").strip().lower()
            if c and re.fullmatch(r"[a-z0-9-]+", c) and (r.get("ativo") or "sim").strip().lower() not in ("nao", "não", "n", "0"):
                prods[c] = {"nome": (r.get("nome") or c).strip(), "loja": (r.get("loja") or "tiktok").strip().lower()}
    itens, vistos = [], set()

    def por(c, rede, link):
        if c not in prods or not link_ok(link) or link in vistos or c.startswith("vitrine"):
            return
        vistos.add(link)
        itens.append({"codigo": c, "nome": prods[c]["nome"], "rede": rede, "link": link,
                      "contador": WORKER.format(c=c, r=rede),
                      "espera": "produto_shopee" if prods[c]["loja"] == "shopee" else "produto_tiktok"})
    with open(os.path.join(banco, "links_curtos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            por((r.get("codigo") or "").strip().lower(), (r.get("rede") or "").strip().lower(), (r.get("link_curto") or "").strip())
    for p in robos:
        for rd, u in p.get("links", {}).items():
            # link da Shopee aponta para o codigo "-shopee" (abre produto da Shopee)
            por(p["codigo"] + "-shopee" if "-shopee/" in u else p["codigo"], rd, u)
    return itens


def gravar_checagem(itens):
    import datetime
    try:
        velho = json.load(open(SAIDA_CHECAGEM, encoding="utf-8"))
    except Exception:
        velho = {}
    if velho.get("produtos") == itens:
        print("Vigia dos links: sem mudanca,", len(itens), "links."); return
    json.dump({"atualizado_em": datetime.date.today().isoformat(),
               "fonte": "banco privado links-sertanejachic (so links curtos, sem links de afiliado)", "produtos": itens},
              open(SAIDA_CHECAGEM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(SAIDA_CHECAGEM, "a", encoding="utf-8").write("\n")
    print("Vigia dos links: lista atualizada,", len(itens), "links.")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    novos = montar(sys.argv[1])
    gravar_checagem(montar_checagem(sys.argv[1], novos))
    try:
        velho = json.load(open(SAIDA, encoding="utf-8"))
    except Exception:
        velho = {}
    if velho.get("produtos") == novos:
        print("Sem mudanca:", len(novos), "produtos."); return
    antes = {p["codigo"] for p in velho.get("produtos", [])}
    agora = {p["codigo"] for p in novos}
    import datetime
    json.dump({"atualizado_em": datetime.date.today().isoformat(),
               "fonte": "banco privado links-sertanejachic (so links curtos, sem links de afiliado)", "produtos": novos},
              open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(SAIDA, "a", encoding="utf-8").write("\n")
    print("Atualizado:", len(novos), "produtos | entraram:", sorted(agora - antes) or "-", "| sairam:", sorted(antes - agora) or "-")


if __name__ == "__main__":
    main()
