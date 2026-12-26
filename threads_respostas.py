#!/usr/bin/env python3
"""Respostas automaticas do Threads: responde quem comenta nos NOSSOS posts (o Threads nao permite responder a posts de outras contas).
26/12/2026: leitura e resposta pela API oficial do Threads (segredo THREADS_TOKEN); o Windsor so entra de reserva."""
import os, urllib.parse, datetime
from comentarios import tg, http, executar
from auto_comentarios import rodar, windsor_acao, windsor_ler
import fontes

KEY = os.environ.get("WINDSOR_API_KEY", "")
TOKEN = os.environ.get("THREADS_TOKEN", "")
CONTA = "29448576544796069"
# Pedido dela (18/12/2026): quem pede o link recebe o link do PRODUTO do post (banco de links), uma vez por pessoa.
LINK_PRODUTO_DESDE = datetime.datetime(2026, 12, 18, 3, 0, tzinfo=datetime.timezone.utc)  # 18/12 00h em Sao Paulo
FIELDS = ["reply_id", "reply_username", "reply_text", "reply_to_id", "reply_root_post_id", "reply_timestamp"]


def ler_direto():
    """API oficial do Threads. Devolve (linhas, textos) ou None se falhar."""
    if not TOKEN:
        return None
    try:
        rows, textos, _ = fontes.threads_respostas(30)
        print("leitura direta (Threads):", len(rows), "respostas em", len(textos), "posts")
        return rows, textos
    except Exception as e:
        print("::warning::leitura direta do Threads falhou:", str(e)[:200])
        return None


def responder(l, t):
    """Resposta no proprio comentario. So usa o Windsor se o Threads recusar com erro claro."""
    if TOKEN:
        try:
            return fontes.threads_publicar(t, responder_a=l["id"])
        except PermissionError as e:
            if not KEY:
                raise RuntimeError(str(e))
            print("Threads recusou, tentando pelo Windsor:", str(e)[:150])
    return windsor_acao(KEY, "threads", "create_reply", CONTA, {"reply_to_id": l["id"], "text": t})


def main():
    if not TOKEN and not KEY:
        tg("⚠️ Respostas do Threads: falta o segredo THREADS_TOKEN no GitHub."); return
    direto = ler_direto()
    if direto:
        rows, textos = direto
    else:
        rows, textos = ler_windsor()
    linhas = [{"id": r.get("reply_id"), "autor": r.get("reply_username"), "texto": r.get("reply_text"),
               "pai": None if r.get("reply_to_id") == r.get("reply_root_post_id") else r.get("reply_to_id"),
               "video": str(r.get("reply_root_post_id") or ""), "ts": r.get("reply_timestamp") or ""} for r in rows]
    rodar({"nome": "threads", "rede": "Threads", "eu": "sertanejachic", "link": "https://sertaneja-tiktok.sertanejachic.workers.dev/go/th/shopee",
           "linhas": linhas, "seen": "data/threads_comentarios_vistos.json", "resp": "data/threads_respondidos.json",
           "url_post": "https://www.threads.com/@sertanejachic",
           "link_produto_desde": LINK_PRODUTO_DESDE, "rede_codigo": "th", "texto_do_post": textos,
           "max_idade_h": 36,  # a leitura nova enxerga comentarios antigos: nao responder velharia
           "enviar": responder})


def ler_windsor():
    if not KEY:
        raise RuntimeError("Threads: leitura direta falhou e nao ha chave do Windsor")
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_30d", "fields": ",".join(FIELDS)})
    todas, vistos_id, falhas = [], set(), 0
    try:  # caminho principal: MCP do Windsor (dados mais novos)
        todas += windsor_ler(KEY, "threads", FIELDS, 30, CONTA,
                             ["reply_has_replies", "reply_hide_status", "reply_media_type", "source", "datasource"])
    except Exception as e:
        falhas += 1; print("::warning::MCP do Windsor falhou, usando so a API REST:", str(e)[:200])
    try:  # caminho extra: API REST (antigo)
        todas += http("https://connectors.windsor.ai/threads?" + q).get("data", [])
    except Exception as e:
        falhas += 1; print("::warning::API REST do Windsor falhou:", str(e)[:200])
    rows = []
    for r in todas:
        rid = str(r.get("reply_id") or "")
        if rid and rid not in vistos_id:
            vistos_id.add(rid); rows.append(r)
    if falhas == 2:
        raise RuntimeError("nao consegui ler as respostas do Threads (MCP e REST falharam ou vieram vazios)")
    print("linhas lidas:", len(todas), "| respostas:", len(rows), "| mais nova:",
          max([str(r.get("reply_timestamp") or "") for r in rows] or ["-"]))
    textos = {}
    try:  # texto de cada post, para achar o produto no banco de links (data/produtos_links.json)
        textos = {str(x.get("post_id")): x.get("post_text") or "" for x in windsor_ler(KEY, "threads", ["post_id", "post_text"], 30, CONTA, periodo_fixo=True)}
    except Exception as e:
        print("::warning::nao li os textos dos posts (fica o link da vitrine):", str(e)[:200])
    print("textos de posts:", len(textos))
    return rows, textos


if __name__ == "__main__":
    executar("threads", main)
