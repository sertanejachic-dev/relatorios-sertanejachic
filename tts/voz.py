# Gera a narração (Edge TTS, voz Thalita pt-BR) e o tempo de cada palavra, para a legenda sincronizada.
# Uso: python voz.py falas.txt saida/   (uma fala por linha)
import asyncio, json, sys, os, edge_tts
VOZ = os.environ.get("VOZ", "pt-BR-ThalitaMultilingualNeural")
RATE = os.environ.get("RATE", "-5%")
async def linha(i, txt, out):
    c = edge_tts.Communicate(txt, VOZ, rate=RATE, boundary="WordBoundary")
    pal = []
    with open(f"{out}/fala{i}.mp3", "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                pal.append({"w": ch["text"], "t0": ch["offset"] / 1e7, "t1": (ch["offset"] + ch["duration"]) / 1e7})
    json.dump(pal, open(f"{out}/fala{i}.json", "w"), ensure_ascii=False, indent=1)
async def main():
    falas = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for i, t in enumerate(falas):
        await linha(i, t, out)
asyncio.run(main())
