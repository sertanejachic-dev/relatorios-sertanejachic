#!/usr/bin/env python3
"""Mantém data/videos_hist.json (todos os vídeos desde o início). Uso: hist_videos.py relatorio.json
Atualiza views dos vídeos que aparecem no relatório (casa por data + nome) e acrescenta os novos. Nunca apaga nada."""
import json, sys, os, unicodedata, re
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "videos_hist.json")
def tk(t):
    t = unicodedata.normalize("NFD", str(t).lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return {w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 3}
h = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else []
d = json.load(open(sys.argv[1], encoding="utf-8"))
for v in d.get("videos", []):
    alvo = None
    for x in h:
        if x["data"] == v["data"] and (tk(x["nome"]) & tk(v["nome"])): alvo = x; break
    if alvo is None:
        alvo = {"nome": v["nome"], "data": v["data"], "tiktok": None, "instagram": None, "youtube": None}; h.append(alvo)
    for k in ("tiktok", "instagram", "youtube"):
        if v.get(k) is not None and (v[k] or alvo.get(k) is None): alvo[k] = max(v[k], alvo.get(k) or 0)
json.dump(h, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("histórico:", len(h), "vídeos")
