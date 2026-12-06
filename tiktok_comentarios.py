#!/usr/bin/env python3
"""Respostas automaticas do TikTok (Sertaneja Chic), via Windsor.ai (leitura REST, resposta MCP)."""
import os, urllib.parse
from comentarios import tg, http, executar
from auto_comentarios import rodar, windsor_acao

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "_0003zzTyEWol5VXgJeyMfeLSdGSGOXR_KGM"
FIELDS = ["date", "comment_id", "comment_video_id", "comment_username", "comment_text", "comment_parent_id"]


def main():
    if not KEY:
        tg("⚠️ Respostas do TikTok: falta o segredo WINDSOR_API_KEY no GitHub.")
        return
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_30d", "fields": ",".join(FIELDS)})
    rows = http("https://connectors.windsor.ai/tiktok_organic?" + q).get("data", [])
    linhas = [{"id": r.get("comment_id"), "autor": r.get("comment_username"), "texto": r.get("comment_text"),
               "pai": r.get("comment_parent_id"), "video": r.get("comment_video_id"), "ts": r.get("date") or ""} for r in rows]
    rodar({"nome": "tiktok", "rede": "TikTok", "eu": "sertanejachic", "link": "https://tinyurl.com/sertanejachic-ttc",
           "linhas": linhas, "seen": "data/tiktok_comentarios_vistos.json", "resp": "data/tiktok_respondidos.json",
           "url_post": "https://www.tiktok.com/@sertanejachic/video/{video}",
           "enviar": lambda l, t: windsor_acao(KEY, "tiktok_organic", "reply_to_comment", CONTA,
                                               {"video_id": l["video"], "comment_id": l["id"], "message": t})})


if __name__ == "__main__":
    executar("tiktok", main)
