import asyncio, edge_tts, os
linhas = [l.strip() for l in open('tts/fala.txt', encoding='utf-8') if l.strip()]
v = 'pt-BR-ThalitaMultilingualNeural'
os.makedirs('saida', exist_ok=True)
async def main():
    for i, l in enumerate(linhas):
        await edge_tts.Communicate(l, v, rate='-5%').save(f'saida/thalita-linha{i}.mp3')
    print('ok', v)
asyncio.run(main())
