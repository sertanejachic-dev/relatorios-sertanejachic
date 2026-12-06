#!/usr/bin/env python3
"""Respostas automaticas do Instagram (Sertaneja Chic), via Windsor.ai (leitura REST, resposta MCP)."""
import os, urllib.parse
from comentarios import tg, http, executar
from auto_comentarios import rodar, windsor_acao

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "17841475618083089"
FIELDS = ["date", "comment_id", "comment_text", "comment_username", "comment_parent_id", "comment_timestamp", "media_id"]


def main():
    if not KEY:
        tg("⚠️ Respostas do Instagram: falta o segredo WINDSOR_API_KEY no GitHub.")
        return
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_7d", "fields": ",".join(FIELDS)})
    rows = http("https://connectors.windsor.ai/instagram?" + q).get("data", [])
    linhas = [{"id": r.get("comment_id"), "autor": r.get("comment_username"), "texto": r.get("comment_text"),
               "pai": r.get("comment_parent_id"), "video": r.get("media_id"), "ts": r.get("comment_timestamp") or ""} for r in rows]
    rodar({"nome": "instagram", "rede": "Instagram", "eu": "sertanejachic", "link": "https://tinyurl.com/sertanejachic-igc",
           "linhas": linhas, "seen": "data/instagram_comentarios_vistos.json", "resp": "data/instagram_respondidos.json",
           "url_post": "https://www.instagram.com/sertanejachic/",
           "enviar": lambda l, t: windsor_acao(KEY, "instagram", "reply_to_comment", CONTA,
                                               {"comment_id": l["id"], "message": t})})


if __name__ == "__main__":
    executar("instagram", main)
