#!/usr/bin/env python3
"""Publica os textos do Threads (08h, 12h e 18h de Fortaleza) pela API oficial do Threads (THREADS_TOKEN; Windsor so de reserva). So publica se data/threads_agenda.json tiver "aprovado": true.
Cada texto sai uma unica vez (registro em data/threads_postados.json)."""
import datetime, os
from comentarios import tg, executar
from auto_comentarios import carregar, salvar, windsor_acao
import fontes

KEY = os.environ.get("WINDSOR_API_KEY", "")
CONTA = "29448576544796069"
REG = "data/threads_postados.json"


def main():
    ag = carregar("data/threads_agenda.json", {})
    if not ag.get("aprovado"):
        print("Agenda ainda nao aprovada."); return
    fz = datetime.timezone(datetime.timedelta(hours=-3))
    agora = datetime.datetime.now(fz)
    dia = (agora.date() - datetime.date.fromisoformat(ag["inicio"])).days + 1
    slot = max((h for h in (8, 12, 18) if h <= agora.hour), default=None)
    if dia < 1 or slot is None or agora.hour - slot > 3:
        print("Fora da janela de publicacao."); return
    reg = carregar(REG, [])
    chave = f"{dia}-{slot}"
    if chave in reg:
        print("Ja publicado:", chave); return
    p = next((x for x in ag["posts"] if x["dia"] == dia and x["hora"] == slot), None)
    if not p:
        tg("ℹ️ Threads: acabaram os textos aprovados. Peça os próximos 7 dias.") if dia == max(x["dia"] for x in ag["posts"]) + 1 and slot == 8 else None
        return
    reg.append(chave); salvar(REG, reg)  # registra ANTES: nunca publica duas vezes
    try:
        if os.environ.get("THREADS_TOKEN"):
            try:
                fontes.threads_publicar(p["texto"])
            except PermissionError as e:  # recusa clara: tenta o Windsor (nunca repete apos queda de rede)
                if not KEY:
                    raise
                print("Threads recusou, tentando pelo Windsor:", str(e)[:150])
                windsor_acao(KEY, "threads", "create_text_post", CONTA, {"text": p["texto"]})
        else:
            windsor_acao(KEY, "threads", "create_text_post", CONTA, {"text": p["texto"]})
        tg(f"🧵 Threads publicado ({slot}h):\n{p['texto']}")
    except Exception as e:
        tg(f"⚠️ Threads: não consegui publicar o texto das {slot}h ({str(e)[:200]}).")


if __name__ == "__main__":
    executar("threads_postar", main)
