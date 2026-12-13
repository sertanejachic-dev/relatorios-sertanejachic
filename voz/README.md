# Voz da Sertaneja (clone da voz da dona da Sertaneja Chic)

Gera a narração dos vídeos curtos com a voz dela, num programa só nosso.

- **Programa:** Chatterbox, da Resemble AI, licença MIT (permite uso comercial). Usamos o pacote
  dedicado ao português do Brasil (`ResembleAI/Chatterbox-Multilingual-pt-br`) e, para comparar,
  o modelo geral v3. Toda fala gerada leva a marca d'água inaudível Perth da Resemble.
- **Só a voz dela.** Não clonar nenhuma outra pessoa.
- **Privacidade:** este repositório é público, então a gravação dela, os trechos de referência e
  as amostras **nunca** vêm para cá. Ficam na pasta privada do projeto no Claude
  (`/mnt/project-files/voz-sertaneja/`). Aqui ficam só os programas e, na release
  `voz-modelo`, os pesos públicos do modelo.
- **Onde roda:** na máquina do Claude na nuvem (não precisa do PC dela ligado). O robô
  `voz_modelo.yml` (só manual) baixa os pesos do Hugging Face, testa tudo com uma voz
  sintética e publica a release. Alternativa com GPU: o notebook dela no Kaggle
  (`bash voz/preparar_maquina.sh` funciona lá também).

## Passo a passo

```bash
bash voz/preparar_maquina.sh ~/voz-modelo                        # ~5 min, uma vez por máquina
bash voz/fazer_amostras.sh GRAVACAO.ogg /mnt/project-files/voz-sertaneja ~/voz-modelo
```

`fazer_amostras.sh` limpa a gravação (ruído, volume, erros e repetições, com o Whisper achando a
última leitura boa de cada frase do `texto_leitura.txt`), separa até 3 trechos de 8 a 12 s e gera
uma amostra com cada um, para ela escolher e aprovar **antes** de qualquer vídeo.

Depois de aprovado, cada narração:

```bash
python3 voz/gerar_voz.py --modelo ~/voz-modelo --variante ptbr \
  --ref /mnt/project-files/voz-sertaneja/referencia/ref_ESCOLHIDO.wav \
  --texto-arquivo fala.txt --saida narracao --whisper ~/voz-modelo/whisper-small
```

Saída: `narracao.wav` e `narracao.mp3`, 48 kHz mono, -16 LUFS, sem som de fundo, prontos para
os vídeos 1080x1920. Uma linha do arquivo = um trecho, com pausa curta entre eles. A conferência
com o Whisper avisa se alguma palavra saiu errada (aí é só gerar de novo com outra `--semente`).

Ajustes finos: `--exaggeration` (0.5 normal; mais alto = mais animado e mais rápido) e `--cfg`
(0.5 normal; 0.3 deixa o ritmo mais calmo).

Tempo medido (13/12/2026, CPU de 4 núcleos): cerca de 40 a 70 s para 6 a 7 s de fala.

## Voz aprovada (13/12/2026)

Ela escolheu os ajustes: modelo **geral** (o pacote pt-br deixava a voz com cara de mais velha),
trecho de referência de ~10 s **sem filtro de ruído**, média da voz com `--media` (todas as falas da leitura),
exaggeration 0.35, cfg 0.5, temperatura 0.6, semente 7. Esses já são os padrões do `gerar_voz.py`.
Os arquivos da voz e o atalho `narrar.sh` ficam só na pasta privada do projeto, nunca aqui.
