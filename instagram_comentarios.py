#!/usr/bin/env python3
"""Respostas automaticas do Instagram (Sertaneja Chic). Leitura e resposta pela API da Meta (26/12/2026);
o Windsor so entra de reserva enquanto a chave existir."""
import os, urllib.parse
from comentarios import tg, http, executar
import datetime, json
from auto_comentarios import rodar, windsor_acao, link_do_texto
import fontes

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "17841475618083089"
FIELDS = ["date", "comment_id", "comment_text", "comment_username", "comment_parent_id", "comment_timestamp", "media_id"]


TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
G = "https://graph.facebook.com/v21.0/"
PAGINA = "117982394610140"  # Pagina do Facebook ligada ao Instagram (manda as mensagens diretas)
# Pedido dela (18/12/2026): a partir de 18/12 muda onde o link aparece e as respostas com link.
LINK_PRODUTO_DESDE = datetime.datetime(2026, 12, 18, 3, 0, tzinfo=datetime.timezone.utc)  # 18/12 00h em Sao Paulo
LINK_DO_POST = {}  # id do post -> link do produto (primeiro link do texto do post)
TEXTO_DO_POST = {}  # id do post -> legenda (para achar o produto no banco de links)


def ler_direto():
    """Le os comentarios direto na API da Meta (sem atraso do Windsor). Devolve [] se falhar."""
    if not TOKEN:
        return []
    def get(path, **p):
        p["access_token"] = TOKEN
        return http(G + path + "?" + urllib.parse.urlencode(p))
    linhas = []
    try:
        posts = get(CONTA + "/media", fields="id,timestamp,caption", limit=25).get("data", [])
        for po in posts:
            TEXTO_DO_POST[po["id"]] = po.get("caption") or ""
            lk = link_do_texto(po.get("caption"))
            if lk:
                LINK_DO_POST[po["id"]] = lk
            cs = get(po["id"] + "/comments", limit=50,
                     fields="id,text,username,timestamp,replies{id,username}").get("data", [])
            for c in cs:
                linhas.append({"id": c["id"], "autor": c.get("username"), "texto": c.get("text", ""), "pai": None,
                               "video": po["id"], "ts": c.get("timestamp", "")})
                for r in (c.get("replies") or {}).get("data", []):
                    linhas.append({"id": r["id"], "autor": r.get("username"), "texto": "", "pai": c["id"],
                                   "video": po["id"], "ts": ""})
    except Exception as e:
        print("Leitura direta falhou, usando o Windsor:", str(e)[:200])
        return []
    print("leitura direta (Meta): posts", len(posts), "linhas", len(linhas))
    return linhas


def mandar_direto(l, texto):
    """Mensagem direta em resposta ao comentario (resposta privada da Meta: 1 por comentario, ate 7 dias)."""
    import urllib.request, urllib.error
    def get(path, **p):
        p["access_token"] = TOKEN
        return http(G + path + "?" + urllib.parse.urlencode(p))
    tk = get(PAGINA, fields="access_token").get("access_token")
    if not tk:
        raise RuntimeError("sem token da Pagina")
    corpo = json.dumps({"recipient": {"comment_id": l["id"]}, "message": {"text": texto}}).encode()
    req = urllib.request.Request(G + PAGINA + "/messages?access_token=" + urllib.parse.quote(tk), data=corpo,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("error", {}).get("message", "")
        except Exception:
            m = ""
        raise RuntimeError(f"Meta {e.code}: {m[:200]}")


def ler_windsor():
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_7d", "fields": ",".join(FIELDS)})
    rows = http("https://connectors.windsor.ai/instagram?" + q).get("data", [])
    return [{"id": r.get("comment_id"), "autor": r.get("comment_username"), "texto": r.get("comment_text"),
             "pai": r.get("comment_parent_id"), "video": r.get("media_id"), "ts": r.get("comment_timestamp") or ""} for r in rows]


def main():
    if not TOKEN and not KEY:
        tg("⚠️ Respostas do Instagram: falta o segredo INSTAGRAM_TOKEN no GitHub.")
        return
    linhas = ler_direto() or (ler_windsor() if KEY else [])
    # Comentário com mais de 36 h não recebe resposta automática (evita responder velharia na 1ª leitura direta).
    lim = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=36)
    vistos = set(json.load(open("data/instagram_comentarios_vistos.json"))) if os.path.exists("data/instagram_comentarios_vistos.json") else None
    velhos = []
    for l in linhas:
        try:
            t = datetime.datetime.fromisoformat(str(l["ts"]).replace("Z", "+00:00").replace("+0000", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        if not l["pai"] and t < lim:
            velhos.append(l)
    if vistos is not None and velhos:
        vistos |= {l["id"] for l in velhos if l["id"]}
        json.dump(sorted(vistos), open("data/instagram_comentarios_vistos.json", "w"), ensure_ascii=False, indent=1)
        ids = {l["id"] for l in velhos}
        linhas = [l for l in linhas if l["id"] not in ids]
    rodar({"nome": "instagram", "rede": "Instagram", "eu": "sertanejachic", "link": "https://sertaneja-tiktok.sertanejachic.workers.dev/go/ig/shopee",
           "linhas": linhas, "seen": "data/instagram_comentarios_vistos.json", "resp": "data/instagram_respondidos.json",
           "url_post": "https://www.instagram.com/sertanejachic/",
           "link_produto_desde": LINK_PRODUTO_DESDE, "link_do_post": LINK_DO_POST,
           "rede_codigo": "ig", "texto_do_post": TEXTO_DO_POST,
           # Pedido dela (21/12/2026): resposta no proprio comentario, nunca por mensagem privada.
           # No Instagram o link escrito em comentario nao fica clicavel: o texto pede para copiar ou usar a bio.
           "chave_produto": "pedido_produto_ig",
           "enviar": lambda l, t: responder(l, t)})


def responder(l, t):
    """Resposta no proprio comentario pela Meta. So usa o Windsor se a Meta recusar com erro claro
    (nunca depois de queda de rede, para nao responder duas vezes)."""
    try:
        return fontes.ig_responder(l["id"], t)
    except PermissionError as e:
        if not KEY:
            raise RuntimeError(str(e))
        print("Meta recusou a resposta, tentando pelo Windsor:", str(e)[:150])
        return windsor_acao(KEY, "instagram", "reply_to_comment", CONTA, {"comment_id": l["id"], "message": t})


if __name__ == "__main__":
    executar("instagram", main)
