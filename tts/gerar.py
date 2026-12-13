import asyncio, edge_tts, os
linhas = [l.strip() for l in open('tts/fala.txt') if l.strip()]
vozes = ['pt-BR-FranciscaNeural', 'pt-BR-ThalitaMultilingualNeural']
os.makedirs('saida', exist_ok=True)
async def main():
    for v in vozes:
        nome = v.split('-')[2].replace('Neural','').replace('Multilingual','').lower()
        await edge_tts.Communicate(' '.join(linhas), v, rate='-5%').save(f'saida/voz-{nome}-completa.mp3')
        for i, l in enumerate(linhas):
            await edge_tts.Communicate(l, v, rate='-5%').save(f'saida/voz-{nome}-linha{i}.mp3')
        print('ok', v)
asyncio.run(main())
