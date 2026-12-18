#!/usr/bin/env python3
"""Respostas automaticas do Facebook (pagina SertanejaChic) pela API oficial da Meta.
Mesmas regras das outras redes: 1 resposta por comentario na vida, 1 por pessoa a cada 24 h,
max. 3 por rodada, textos variados (respostas.json), registra ANTES de responder.
Nunca mostra o token. Com SOMENTE_LER=1 so le e conta (nao responde nem registra)."""
import os, json, urllib.request, urllib.parse, urllib.error
from comentarios import executar, tg
import datetime
from auto_comentarios import rodar, link_do_texto

TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
PAGINA = "117982394610140"
G = "https://graph.facebook.com/v21.0/"
LINK = "https://tinyurl.com/sertanejachic-fbc"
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


def main():
    if not TOKEN:
        print("Falta o segredo INSTAGRAM_TOKEN"); return
    try:
        tk = chamar(PAGINA, fields="access_token").get("access_token") or TOKEN
        posts = chamar(PAGINA + "/posts", tk=tk, fields="id,created_time,permalink_url,message", limit=15).get("data", [])
        linhas = []
        link_do_post = {po["id"]: link_do_texto(po.get("message")) for po in posts if link_do_texto(po.get("message"))}
        for po in posts:
            for c in chamar(po["id"] + "/comments", tk=tk, filter="toplevel", limit=50,
                            fields="id,message,created_time,from").get("data", []):
                de = c.get("from") or {}
                autor = "sertanejachic" if de.get("id") == PAGINA else (de.get("name") or "pessoa-" + c["id"][-6:])
                linhas.append({"id": c["id"], "autor": autor, "texto": c.get("message", ""), "pai": None,
                               "video": po["id"], "ts": c.get("created_time", ""), "url": po.get("permalink_url", "")})
    except RuntimeError as e:
        print("Leitura falhou:", e); return
    print("posts lidos:", len(posts), "| comentarios principais:", len(linhas))
    if os.environ.get("SOMENTE_LER") == "1":
        print("Modo so leitura: nada registrado nem respondido."); return

    def enviar(l, t):
        chamar(l["id"] + "/comments", dados={"message": t}, tk=tk)

    rodar({"nome": "facebook", "rede": "Facebook", "eu": "sertanejachic", "link": LINK, "linhas": linhas,
           "seen": "data/facebook_comentarios_vistos.json", "resp": "data/facebook_respondidos.json",
           "url_post": "https://www.facebook.com/SertanejaChic", "enviar": enviar,
           "link_produto_desde": LINK_PRODUTO_DESDE, "link_do_post": link_do_post,
           "rede_codigo": "fb", "texto_do_post": {po["id"]: po.get("message") or "" for po in posts}})


if __name__ == "__main__":
    executar("facebook", main)
