#!/usr/bin/env bash
# Do áudio dela até as amostras para aprovação, num comando só.
# Uso: bash voz/fazer_amostras.sh GRAVACAO PASTA_PRIVADA [PASTA_DO_MODELO]
#  GRAVACAO       o áudio que ela mandou no chat (ogg, opus, m4a, mp3, wav...)
#  PASTA_PRIVADA  onde tudo fica guardado (nunca no GitHub), ex.: /mnt/project-files/voz-sertaneja
# Gera: referencia/ (gravação limpa e trechos ref_1..3) e amostras/ (uma amostra por trecho,
# com a frase de teste abaixo, mais a do pacote geral com o melhor trecho para comparar).
set -euo pipefail
GRAV="$1"; PRIV="$2"; MOD="${3:-$HOME/voz-modelo}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
FRASE="Seu armário vive bagunçado? Com esse organizador, cada coisa fica no seu lugar. Gostou?"
mkdir -p "$PRIV/original" "$PRIV/referencia" "$PRIV/amostras"
cp -n "$GRAV" "$PRIV/original/" || true
python3 "$AQUI/limpar_referencia.py" --entrada "$GRAV" --saida "$PRIV/referencia" --whisper "$MOD/whisper-small"
for r in "$PRIV"/referencia/ref_*.wav; do
  n="$(basename "$r" .wav)"
  python3 "$AQUI/gerar_voz.py" --modelo "$MOD" --variante ptbr --ref "$r" --texto "$FRASE" --whisper "$MOD/whisper-small" \
    --saida "$PRIV/amostras/amostra-${n}-pacote-ptbr"
done
python3 "$AQUI/gerar_voz.py" --modelo "$MOD" --variante geral --ref "$PRIV/referencia/ref_1.wav" --texto "$FRASE" \
  --saida "$PRIV/amostras/amostra-ref_1-pacote-geral"
ls -la "$PRIV/amostras"
