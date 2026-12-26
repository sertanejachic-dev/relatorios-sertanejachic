#!/usr/bin/env python3
"""Teste SO DE LEITURA da chave do Threads (nao publica nada). Grava data/teste_threads.json sem a chave."""
import datetime, json, os, sys
sys.path.insert(0, ".")
import fontes
out = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(), "tem_chave": bool(os.environ.get("THREADS_TOKEN"))}
def t(nome, f):
    try:
        out[nome] = f()
    except Exception as e:
        out[nome] = f"ERRO {type(e).__name__}: {str(e)[:200]}"
t("perfil", lambda: {k: v for k, v in fontes._th("me", fields="id,username").items()})
t("posts_30d", lambda: len(fontes.threads(["post_id", "post_text", "post_views"], 30)))
t("exemplo_posts", lambda: [{k: x[k] for k in ("post_timestamp", "post_media_type", "post_views", "post_likes", "post_replies")} for x in fontes.threads(["post_id", "post_views"], 3)[:4]])
t("perfil_dias", lambda: fontes.threads(["date", "profile_views", "profile_followers_count"], 7)[-3:])
def resp():
    linhas, textos, eu = fontes.threads_respostas(10)
    return {"posts_lidos": len(textos), "respostas": len(linhas), "de_outros": sum(1 for l in linhas if l["reply_username"] != eu.get("username")),
            "mais_nova": max([str(l["reply_timestamp"]) for l in linhas] or ["-"])}
t("respostas_10d", resp)
json.dump(out, open("data/teste_threads.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
