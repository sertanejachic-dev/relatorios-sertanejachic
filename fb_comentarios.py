#!/usr/bin/env python3
"""Respostas automaticas do Facebook (pagina SertanejaChic) pela API oficial da Meta.
Regras (pedido dela em 21/12/2026): uma resposta por comentario (a mesma pessoa pode receber varias, uma por
comentario novo), nunca duas no mesmo comentario, sempre no proprio comentario, textos variados (respostas.json).
Le os posts da Pagina E os anuncios: comentario feito em anuncio nao aparece na lista de posts da Pagina
(era por isso que ficavam sem resposta). Os anuncios vem de data/facebook_anuncios.json e, se o token tiver
a permissao ads_read, da conta de anuncios, sozinhos.
Link: no Facebook so link da Shopee (pedido dela em 21/12/2026).
Nunca mostra o token. Com SOMENTE_LER=1 so le e conta (nao responde nem registra)."""
import os, json, urllib.request, urllib.parse, urllib.error
from comentarios import executar
import datetime
from auto_comentarios import rodar, carregar

TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
PAGINA = "117982394610140"
CONTA_ANUNCIOS = "act_1957845844984283"
G = "https://graph.facebook.com/v21.0/"
# Vitrine da Shopee do Facebook (no Facebook nunca o TikTok Shop): produto sem link da Shopee e respostas gerais
LINK = "https://sertaneja-tiktok.sertanejachic.workers.dev/go/fb/shopee"  # conta o clique (Facebook > Shopee)
ANUNCIOS = "data/facebook_anuncios.json"
# Pedido dela (18/12/2026): a partir de 18/12, quem pede o link recebe o link do PRODUTO do post.
LINK_PRODUTO_DESDE = datetime.datetime(2026, 12, 18, 3, 0, tzinfo=datetime.timezone.utc)  # 18/12 00h em Sao Paulo


def chamar(path, dados=None, **p):
    p["access_token"] = p.pop("tk", TOKEN)
    url = G + path + "?" + urllib.parse.urlencode(p) if dados is None else G + path
    corpo = None if dados is None else urllib.parse.urlencode({**dados, "access_token": p["access_token"]}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=corpo), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("error", {})
        except Exception:
            m = {}
        raise RuntimeError(f"Meta {e.code}: {m.get('message', '')[:200]}")


def anuncios(tk):
    """Videos/posts de anuncio: lista guardada + (com ads_read) os anuncios da conta. {id: texto do anuncio}."""
    lista = {str(a["id"]): a.get("texto", "") for a in carregar(ANUNCIOS, {"anuncios": []}).get("anuncios", []) if a.get("id")}
    try:
        ads = chamar(CONTA_ANUNCIOS + "/ads", limit=100,
                     fields="name,effective_status,creative{video_id,title,body,object_story_spec}").get("data", [])
        for ad in ads:
            cr = ad.get("creative") or {}
            spec = cr.get("object_story_spec") or {}
            vd = spec.get("video_data") or {}
            vid = cr.get("video_id") or vd.get("video_id")
            if vid and str(vid) not in lista:
                lista[str(vid)] = " ".join(x for x in (ad.get("name"), cr.get("title"), cr.get("body"), vd.get("title"), vd.get("message")) if x)
        print("anuncios da conta lidos:", len(ads))
    except RuntimeError as e:
        print("anuncios da conta: sem acesso (falta a permissao ads_read no token); uso a lista guardada.", str(e)[:80])
    return lista


EXTRA = "data/facebook_resposta_extra.json"


def extra(enviar):
    """Segunda resposta pedida por ELA para um comentario especifico (ex.: 28/12/2026, resposta que saiu com a
    vitrine em vez do link do produto). Cada item sai uma vez so: fica marcado como feito ANTES de enviar."""
    d = carregar(EXTRA, {"itens": []})
    pend = [i for i in d.get("itens", []) if not i.get("feito_em")]
    for i in pend:
        i["feito_em"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        json.dump(d, open(EXTRA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        try:
            enviar({"id": i["comment_id"]}, i["texto"])
            i["resultado"] = "enviada"
            print("resposta extra enviada")
        except Exception as e:
            i["resultado"] = "erro: " + str(e)[:150]
            print("resposta extra falhou:", str(e)[:150])
        json.dump(d, open(EXTRA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    if not TOKEN:
        print("Falta o segredo INSTAGRAM_TOKEN"); return
    try:
        tk = chamar(PAGINA, fields="access_token").get("access_token") or TOKEN
        # Ate 100 posts (antes 30: comentario novo em video com mais de ~2 semanas ficava de fora). A contagem de
        # comentarios vem junto, e so os posts com comentario sao abertos (economiza chamadas a API).
        posts = chamar(PAGINA + "/posts", tk=tk, limit=100,
                       fields="id,created_time,permalink_url,message,comments.summary(true).limit(0)").get("data", [])
        recente = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=3)).strftime("%Y-%m-%dT%H")
        alvos = [(po["id"], po.get("message") or "") for po in posts
                 if (po.get("comments") or {}).get("summary", {}).get("total_count", 1) or (po.get("created_time") or "") >= recente]
        ads = anuncios(tk)
        for vid, txt in ads.items():
            try:
                info = chamar(vid, tk=tk, fields="title,description")
                txt = " ".join(x for x in (txt, info.get("title"), info.get("description")) if x)
            except RuntimeError:
                pass
            alvos.append((vid, txt))
        linhas = []
        for oid, _ in alvos:
            try:
                cs = chamar(oid + "/comments", tk=tk, filter="toplevel", limit=100,
                            fields="id,message,created_time,from,comments.limit(25){id,from}").get("data", [])
            except RuntimeError as e:
                print("nao li os comentarios de", oid[-6:], str(e)[:120]); continue
            for c in cs:
                de = c.get("from") or {}
                autor = "sertanejachic" if de.get("id") == PAGINA else (de.get("name") or "pessoa-" + c["id"][-6:])
                linhas.append({"id": c["id"], "autor": autor, "texto": c.get("message", ""), "pai": None,
                               "video": oid, "ts": c.get("created_time", "")})
                for r in (c.get("comments") or {}).get("data", []):  # resposta da Pagina = ja respondido
                    if (r.get("from") or {}).get("id") == PAGINA:
                        linhas.append({"id": r["id"], "autor": "sertanejachic", "texto": "", "pai": c["id"],
                                       "video": oid, "ts": ""})
    except RuntimeError as e:
        print("Leitura falhou:", e); return
    print("posts lidos:", len(posts), "| anuncios:", len(ads), "| comentarios:", sum(1 for l in linhas if not l["pai"]))
    if os.environ.get("SOMENTE_LER") == "1":
        print("Modo so leitura: nada registrado nem respondido."); return

    def enviar(l, t):
        chamar(l["id"] + "/comments", dados={"message": t}, tk=tk)

    extra(enviar)
    rodar({"nome": "facebook", "rede": "Facebook", "eu": "sertanejachic", "link": LINK, "linhas": linhas,
           "seen": "data/facebook_comentarios_vistos.json", "resp": "data/facebook_respondidos.json",
           "url_post": "https://www.facebook.com/SertanejaChic", "enviar": enviar,
           "link_produto_desde": LINK_PRODUTO_DESDE, "max_idade_h": 7 * 24,
           "rede_codigo": "fb", "texto_do_post": dict(alvos)})


if __name__ == "__main__":
    executar("facebook", main)
