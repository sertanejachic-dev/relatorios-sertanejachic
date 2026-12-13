import asyncio, edge_tts, os
linhas = [l.strip() for l in open('tts/fala.txt') if l.strip()]
v = 'pt-BR-ThalitaMultilingualNeural'
os.makedirs('saida', exist_ok=True)
async def main():
    await edge_tts.Communicate(' '.join(linhas), v, rate='-5%').save('saida/voz-thalita-completa.mp3')
    for i, l in enumerate(linhas):
        await edge_tts.Communicate(l, v, rate='-5%').save(f'saida/voz-thalita-linha{i}.mp3')
    print('ok', v)
asyncio.run(main())
