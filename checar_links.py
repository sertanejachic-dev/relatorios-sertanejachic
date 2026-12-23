#!/usr/bin/env python3
"""VIGIA DOS LINKS (pedido de 19/12/2026: "não pode deixar isso acontecer novamente").

Confere, várias vezes ao dia, se cada link da bio e de produto ainda leva ao lugar certo:
  link curto (TinyURL) -> contador (Worker sertaneja-tiktok) -> destino final (vitrine ou produto).
Se algum quebrar, avisa no Telegram com uma mensagem curta. Quando volta a funcionar, avisa também.

NÃO SOMA CLIQUES: o contador só conta GET de navegador; aqui todo pedido ao contador é HEAD e com
"bot" no User-Agent (o Worker ignora os dois). O TinyURL e o link do TikTok/Shopee só são lidos até o
redirecionamento (sem abrir a página final), e os destinos repetidos são lidos uma vez só.

Quebrado = cai na página inicial do TikTok, no perfil em vez da vitrine/produto, na vitrine em vez do
produto, numa página de erro, ou o TinyURL não leva mais ao contador.
Limite: o TikTok mostra uma verificação de segurança a robôs na página do produto, então "produto
esgotado/indisponível" dentro da página não dá para ler daqui; o link expirado ou trocado dá.

Este repositório é público: os registros mostram só nomes e situação, nunca o link de afiliado.

Uso: python3 checar_links.py   (TELEGRAM_TOKEN e TELEGRAM_CHAT_ID no ambiente para avisar)
"""
import datetime, json, os, re, time, urllib.error, urllib.parse, urllib.request
from urllib.parse import urljoin, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
LISTA = os.path.join(AQUI, "data", "links_checagem.json")
ESTADO = os.path.join(AQUI, "data", "checagem_links_estado.json")
WORKER = "https://sertaneja-tiktok.sertanejachic.workers.dev"
UA = "Mozilla/5.0 (compatible; sertaneja-checagem-bot/1.0; +vigia-dos-links)"
LEMBRETE_HORAS = 12      # se continuar quebrado, lembra de novo a cada 12 h
FORTALEZA = datetime.timezone(datetime.timedelta(hours=-3))

# Links da bio e de uso geral (não estão no banco de produtos). espera = o que precisa abrir.
BIO = [
    ("ig", "Bio do Instagram", "https://tinyurl.com/sertanejachic-ig", WORKER + "/ig"),
    ("tt", "Bio do TikTok", "https://tinyurl.com/sertanejachic-tt", WORKER + "/tt"),
    ("yt", "YouTube (descrição)", "https://tinyurl.com/sertanejachic-yt", WORKER + "/yt"),
    ("pin", "Pinterest", "https://tinyurl.com/sertanejachic-pin", WORKER + "/pin"),
    ("th", "Threads", "https://tinyurl.com/sertanejachic-th", WORKER + "/?o=threads"),
    ("fb", "Facebook", "https://tinyurl.com/sertanejachic-fb", WORKER + "/?o=fb-post"),
    ("igc", "Comentários do Instagram (vitrine)", "https://tinyurl.com/sertanejachic-igc", WORKER + "/igc"),
    ("ytc", "Comentários do YouTube (vitrine)", "https://tinyurl.com/sertanejachic-ytc", WORKER + "/ytc"),
    ("ttc", "Comentários do TikTok (vitrine)", "https://tinyurl.com/sertanejachic-ttc", WORKER + "/ttc"),
    ("fbc", "Comentários do Facebook (vitrine)", "https://tinyurl.com/sertanejachic-fbc", WORKER + "/fbc"),
    ("zap", "WhatsApp", WORKER + "/zap", WORKER + "/zap"),
    ("raiz", "Endereço principal do contador", WORKER + "/", WORKER + "/"),
]
# contador None = o link curto pode apontar para qualquer endereço do contador; confere o destino final.
BIO_SHOPEE = [("shopee", "Shopee Vídeo (vitrine da Shopee)", WORKER + "/shopee", WORKER + "/shopee"),
              ("pin-shopee", "Pinterest (vitrine da Shopee)", "https://tinyurl.com/sertanejachic-pin-shopee", None)]
# Vitrine da Shopee usada pelos robos de comentarios (desde 22/12/2026) quando o produto nao tem link da Shopee
BIO_SHOPEE += [("go-" + r + "-shopee", "Robô de comentários " + n + " (vitrine da Shopee)", WORKER + "/go/" + r + "/shopee",
                WORKER + "/go/" + r + "/shopee") for r, n in (("ig", "Instagram"), ("yt", "YouTube"), ("fb", "Facebook"), ("th", "Threads"))]
REDES = {"yt": "YouTube", "ig": "Instagram", "fb": "Facebook", "th": "Threads", "pin": "Pinterest",
         "tt": "TikTok", "zap": "WhatsApp", "sv": "Shopee Vídeo", "fba": "anúncio do Facebook", "iga": "anúncio do Instagram"}
ENCURTADORES = ("vt.tiktok.com", "vm.tiktok.com", "s.shopee.com.br", "shope.ee", "collshp.com")


class SemSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_op = urllib.request.build_opener(SemSeguir)


def head(url):
    """Um pedido HEAD sem seguir o redirecionamento. Devolve (código, destino) ou ("rede", erro)."""
    for t in range(3):
        try:
            r = _op.open(urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA}), timeout=25)
            return r.status, r.headers.get("location")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and t < 2:
                time.sleep(5 * (t + 1)); continue
            return e.code, e.headers.get("location")
        except Exception as e:
            if t < 2:
                time.sleep(5 * (t + 1)); continue
            return "rede", type(e).__name__
    return "rede", "?"


def norm(u):
    return (u or "").replace("http://", "https://", 1).rstrip("/")


_cache = {}


def resolver(url):
    """Segue só os encurtadores do TikTok/Shopee e para antes de abrir a página final.
    Devolve (destino_final, código, erro_de_rede)."""
    if url in _cache:
        return _cache[url]
    u, code = url, None
    for _ in range(6):
        code, loc = head(u)
        if code == "rede":
            _cache[url] = (u, code, loc); return _cache[url]
        if code in (301, 302, 303, 307, 308) and loc:
            u = urljoin(u, loc)
            if (urlparse(u).hostname or "") in ENCURTADORES:
                continue
        break
    _cache[url] = (u, code, None)
    return _cache[url]


def tipo(url, code):
    """O que a página final é: vitrine_tiktok, produto_tiktok, perfil, inicio, produto_shopee, vitrine_shopee, erro, outro."""
    p = urlparse(url)
    host, path, low = (p.hostname or "").lower(), p.path or "/", url.lower()
    if p.scheme.startswith("snssdk") or p.scheme == "tiktok":       # o TikTok manda o link direto ao app
        if "showcase" in low or "store" in low:
            return "vitrine_tiktok"
        if "product" in low or "pdp" in low:
            return "produto_tiktok"
        return "outro"
    if isinstance(code, int) and code >= 400:
        return "erro"
    if host.endswith("tiktok.com"):
        if "/view/product/" in path or "/shop/pdp" in path or re.search(r"/product/\d+", path):
            return "produto_tiktok"
        if "showcase" in low or "/shop/store" in path or "storefront" in low:
            return "vitrine_tiktok"
        if path.rstrip("/").startswith("/@"):
            return "perfil"
        if path.rstrip("/") in ("", "/foryou", "/explore", "/login") or "/404" in path:
            return "inicio"
        return "outro"
    if host.endswith("shope.ee") or "error" in path.lower():
        return "erro"
    if host.endswith("collshp.com"):
        return "vitrine_shopee"
    if host.endswith("shopee.com.br"):
        if re.search(r"/\d+/\d+", path) or re.search(r"-i\.\d+\.\d+", path) or "/product/" in path:
            return "produto_shopee"
        if "/shop/" in path:
            return "vitrine_shopee"
        if path.rstrip("/") == "":
            return "inicio_shopee"
        return "outro"
    return "outro"


MOTIVO = {
    "inicio": "abre só a página inicial do TikTok (link expirado ou errado)",
    "inicio_shopee": "abre só a página inicial da Shopee (link expirado ou errado)",
    "perfil": "abre o perfil @sertanejachic do TikTok",
    "vitrine_tiktok": "abre a vitrine do TikTok",
    "vitrine_shopee": "abre a vitrine da Shopee",
    "produto_tiktok": "abre um produto do TikTok",
    "produto_shopee": "abre um produto da Shopee",
    "erro": "abre uma página de erro",
    "outro": "abre uma página diferente da esperada",
}
ESPERA_TXT = {"vitrine_tiktok": "a vitrine do TikTok", "vitrine_shopee": "a vitrine da Shopee",
              "produto_tiktok": "o produto", "produto_shopee": "o produto"}


def checar(link, contador, espera):
    """Devolve ("ok", "") | ("quebrado", motivo) | ("rede", motivo)."""
    if norm(link) != norm(contador):              # link curto (TinyURL): só ler para onde aponta
        code, loc = head(link)
        if code == "rede":
            return "rede", "o link curto não respondeu"
        if code not in (301, 302, 307, 308) or not loc:
            return "quebrado", f"o link curto não abre (resposta {code})"
        alvo = norm(urljoin(link, loc))
        if contador is None and alvo.startswith(WORKER):
            contador = alvo
        elif alvo != norm(contador):
            return "quebrado", "o link curto não leva mais ao contador de cliques"
    code, loc = head(contador)                    # contador (Worker): HEAD não conta clique
    if code == "rede":
        return "rede", "o contador de cliques não respondeu"
    if code not in (301, 302, 307, 308) or not loc:
        return "quebrado", f"o contador de cliques não redireciona (resposta {code})"
    final, fcode, erro = resolver(urljoin(contador, loc))
    if fcode == "rede":
        return "rede", "o TikTok/Shopee não respondeu"
    t = tipo(final, fcode)
    if t != espera:
        return "quebrado", MOTIVO.get(t, MOTIVO["outro"]) + f", e devia abrir {ESPERA_TXT.get(espera, espera)}"
    return "ok", ""


def montar_lista():
    itens = [{"id": "bio:" + i, "nome": n, "link": l, "contador": c, "espera": "vitrine_tiktok"} for i, n, l, c in BIO]
    itens += [{"id": "bio:" + i, "nome": n, "link": l, "contador": c, "espera": "vitrine_shopee"} for i, n, l, c in BIO_SHOPEE]
    try:
        prods = json.load(open(LISTA, encoding="utf-8")).get("produtos", [])
    except Exception:
        prods = []
        print("::warning::Lista de links de produto (data/links_checagem.json) ausente; só a bio foi conferida.")
    for p in prods:
        itens.append({"id": f"p:{p['codigo']}:{p['rede']}", "nome": f"{p['nome']} · link do {REDES.get(p['rede'], p['rede'])}",
                      "link": p["link"], "contador": p["contador"], "espera": p["espera"]})
    return itens


def curto(u):
    return re.sub(r"^https?://", "", u)


def telegram(texto):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print("::warning::Sem TELEGRAM_TOKEN/TELEGRAM_CHAT_ID: aviso não enviado."); return False
    dados = urllib.parse.urlencode({"chat_id": chat, "text": texto, "disable_web_page_preview": "true"}).encode()
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=dados), timeout=30) as r:
                return r.status == 200
        except Exception as e:
            print("Telegram falhou (tentativa", t + 1, "):", type(e).__name__); time.sleep(5 * (t + 1))
    return False


def main():
    agora = datetime.datetime.now(datetime.timezone.utc)
    try:
        est = json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        est = {}
    links = est.get("links", {})
    novos_quebrados, lembrar, voltaram = [], [], []
    vistos = set()
    for it in montar_lista():
        vistos.add(it["id"])
        sit, motivo = checar(it["link"], it["contador"], it["espera"])
        ant = links.get(it["id"], {})
        print(f"{it['id']:<34} {sit:<9} {motivo}")
        if sit == "rede":                            # instabilidade: só vira alerta se repetir na próxima rodada
            falhas = ant.get("falhas_rede", 0) + 1
            if falhas >= 2:
                sit, motivo = "quebrado", motivo + " em duas conferências seguidas"
            else:
                links[it["id"]] = {**ant, "falhas_rede": falhas}
                continue
        if sit == "quebrado":
            reg = {"situacao": "quebrado", "motivo": motivo, "desde": ant.get("desde") if ant.get("situacao") == "quebrado" else agora.isoformat(),
                   "avisado": ant.get("avisado") if ant.get("situacao") == "quebrado" else None}
            item = (it, motivo)
            if not reg["avisado"]:
                novos_quebrados.append(item)
            elif agora - datetime.datetime.fromisoformat(reg["avisado"]) >= datetime.timedelta(hours=LEMBRETE_HORAS) or ant.get("motivo") != motivo:
                lembrar.append(item)
            links[it["id"]] = reg
        else:
            if ant.get("situacao") == "quebrado" and ant.get("avisado"):
                voltaram.append((it, ant))
            links[it["id"]] = {"situacao": "ok"}
    for k in list(links):                             # produto que saiu do banco sai da vigia
        if k not in vistos:
            links.pop(k)

    hora = agora.astimezone(FORTALEZA).strftime("%d/%m às %Hh%M")
    partes = []
    if novos_quebrados or lembrar:
        lst = novos_quebrados + lembrar
        partes.append(("⚠️ Link quebrado" if len(lst) == 1 else f"⚠️ {len(lst)} links quebrados") + f" (conferido em {hora})")
        for it, motivo in lst[:25]:
            partes.append(f"• {it['nome']} ({curto(it['link'])}): {motivo}.")
        if len(lst) > 25:
            partes.append(f"• e mais {len(lst) - 25}.")
    if voltaram:
        partes.append(("✅ Voltou a funcionar: " if len(voltaram) == 1 else "✅ Voltaram a funcionar: ") +
                      "; ".join(f"{it['nome']} ({curto(it['link'])})" for it, _ in voltaram[:25]) + ".")
    primeira = not est                              # primeira rodada: confirma no Telegram que a vigia está ligada
    if primeira and not partes:
        partes.append(f"🔎 Vigia dos links ligada ({hora}): conferi {len(vistos)} links da bio e dos produtos e todos "
                      "levam ao lugar certo. Daqui em diante confiro a cada 2 horas e só aviso aqui se algum quebrar.")
    if partes:
        if telegram("\n".join(partes)):
            for it, _ in novos_quebrados + lembrar:
                links[it["id"]]["avisado"] = agora.isoformat()
        else:
            print("::error::Não consegui avisar no Telegram; tento de novo na próxima rodada.")
            for it, ant in voltaram:                # sem aviso de volta: mantém o estado antigo para avisar na próxima
                links[it["id"]] = ant

    total = len(vistos)
    q = sum(1 for k in vistos if links.get(k, {}).get("situacao") == "quebrado")
    novo = {"conferido_em": agora.isoformat(timespec="seconds"), "total": total, "quebrados": q, "links": dict(sorted(links.items()))}
    antes = {k: v for k, v in est.items() if k != "conferido_em"}
    depois = {k: v for k, v in novo.items() if k != "conferido_em"}
    if antes != depois:                               # só grava (e faz commit) quando algo muda
        json.dump(novo, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(ESTADO, "a", encoding="utf-8").write("\n")
    print(f"Conferidos {total} links: {q} quebrado(s).")


if __name__ == "__main__":
    main()
