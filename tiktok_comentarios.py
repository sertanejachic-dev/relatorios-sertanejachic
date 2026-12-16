#!/usr/bin/env python3
"""Respostas automaticas do TikTok (Sertaneja Chic), via Windsor.ai (leitura MCP + REST, resposta MCP)."""
import os, urllib.parse
from comentarios import tg, http, executar
from auto_comentarios import rodar, windsor_acao, windsor_ler

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "_0003zzTyEWol5VXgJeyMfeLSdGSGOXR_KGM"
FIELDS = ["date", "comment_id", "comment_video_id", "comment_username", "comment_text", "comment_parent_id"]


def main():
    if not KEY:
        tg("⚠️ Respostas do TikTok: falta o segredo WINDSOR_API_KEY no GitHub.")
        return
    q = urllib.parse.urlencode({"api_key": KEY, "date_preset": "last_30d", "fields": ",".join(FIELDS)})
    todas, falhas = [], 0
    try:  # caminho principal: MCP do Windsor (a REST ja devolveu copia parada no Threads)
        todas += windsor_ler(KEY, "tiktok_organic", FIELDS, 30, CONTA,
                             ["comment_likes", "comment_visibility", "source", "datasource", "today"], periodo_fixo=True)
    except Exception as e:
        falhas += 1; print("::warning::MCP do Windsor falhou, usando so a API REST:", str(e)[:200])
    try:  # caminho extra: API REST (antigo)
        todas += http("https://connectors.windsor.ai/tiktok_organic?" + q).get("data", [])
    except Exception as e:
        falhas += 1; print("::warning::API REST do Windsor falhou:", str(e)[:200])
    if falhas == 2:
        raise RuntimeError("nao consegui ler os comentarios do TikTok (MCP e REST falharam)")
    rows, ids = [], set()
    for r in todas:
        cid = str(r.get("comment_id") or "")
        if cid and cid not in ids:
            ids.add(cid); rows.append(r)
    print("linhas lidas:", len(todas), "| comentarios:", len(rows))
    linhas = [{"id": r.get("comment_id"), "autor": r.get("comment_username"), "texto": r.get("comment_text"),
               "pai": r.get("comment_parent_id"), "video": r.get("comment_video_id"), "ts": r.get("date") or ""} for r in rows]
    rodar({"nome": "tiktok", "rede": "TikTok", "eu": "sertanejachic", "link": "https://tinyurl.com/sertanejachic-ttc",
           "linhas": linhas, "seen": "data/tiktok_comentarios_vistos.json", "resp": "data/tiktok_respondidos.json",
           "url_post": "https://www.tiktok.com/@sertanejachic/video/{video}",
           "enviar": lambda l, t: windsor_acao(KEY, "tiktok_organic", "reply_to_comment", CONTA,
                                               {"video_id": l["video"], "comment_id": l["id"], "message": t})})


if __name__ == "__main__":
    executar("tiktok", main)
