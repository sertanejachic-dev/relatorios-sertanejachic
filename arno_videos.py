"""Descobre vídeos oficiais dos produtos Arno (coleção 249) e baixa os do YouTube.
Só leitura de páginas públicas da loja; os vídeos ficam no artefato da execução (não vão para o repositório)."""
import json, re, os, subprocess, urllib.request
from arno_pagina import produtos_da_colecao, UA
os.makedirs("videos-arno", exist_ok=True)
saida = []
for p in produtos_da_colecao("249"):
    it = (p.get("items") or [{}])[0]
    estoque = any((s.get("commertialOffer") or {}).get("AvailableQuantity", 0) > 0 for s in it.get("sellers", []))
    vids = list(p.get("Videos") or []) + list(it.get("Videos") or [])
    url = p.get("link")
    html = ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    except Exception as e:
        print("pagina falhou", url, e)
    achados = set(re.findall(r'(?:youtube\.com/(?:embed/|watch\?v=)|youtu\.be/)([A-Za-z0-9_-]{11})', html))
    for v in vids:
        m = re.search(r'([A-Za-z0-9_-]{11})(?:\?|$)', v.split("/")[-1].split("v=")[-1])
        if m: achados.add(m.group(1))
    mp4 = sorted(set(re.findall(r'https?://[^"\'\s]+?\.mp4', html)))
    saida.append({"id": p.get("productId"), "nome": p.get("productName"), "link": url, "estoque": estoque,
                  "categoria": (p.get("categories") or [""])[0], "videos_api": vids, "youtube": sorted(achados), "mp4": mp4[:5],
                  "imagens": [i.get("imageUrl") for i in it.get("images", [])][:8],
                  "descricao": re.sub(r"<[^>]+>", " ", p.get("description") or "")[:600]})
    print(p.get("productName"), "| yt:", sorted(achados), "| mp4:", len(mp4), "| est:", estoque)
json.dump(saida, open("videos-arno/catalogo.json", "w"), ensure_ascii=False, indent=1)
if os.environ.get("BAIXAR") == "sim":
    ids = sorted({y for s in saida if s["estoque"] for y in s["youtube"]})
    for y in ids:
        r = subprocess.run(["yt-dlp", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]", "--merge-output-format", "mp4",
                            "-o", f"videos-arno/{y}.%(ext)s", "--write-info-json", "--no-playlist", f"https://www.youtube.com/watch?v={y}"],
                           capture_output=True, text=True)
        print(y, r.returncode, r.stderr[-300:])
    for s in saida:
        if s["estoque"]:
            for i, u in enumerate(s["mp4"][:2]):
                try:
                    open(f"videos-arno/{s['id']}-{i}.mp4", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120).read())
                except Exception as e:
                    print("mp4 falhou", u, e)
