#!/usr/bin/env bash
# Prepara uma máquina Linux na nuvem (a do Claude, ou o Kaggle) para gerar a voz da Sertaneja.
# Baixa tudo da release "voz-modelo" do GitHub (não precisa do Hugging Face).
# Uso: bash voz/preparar_maquina.sh /caminho/para/voz-modelo
set -euo pipefail
DEST="${1:-$HOME/voz-modelo}"
REPO="sertanejachic-dev/relatorios-sertanejachic"
COMMIT="ab55923c27757c90cfcc407baa57dc25a7d25217"
mkdir -p "$DEST/baixados"
cd "$DEST/baixados"

if [ ! -f "$DEST/geral/ve.pt" ] || [ ! -f "$DEST/ptbr/t3_pt_br.safetensors" ]; then
  # a release é pública: baixa pela API REST (funciona aqui, no Kaggle e em qualquer Linux)
  curl -sSL "https://api.github.com/repos/$REPO/releases/tags/voz-modelo" \
    | python3 -c "import json,sys;[print(a['name'],a['browser_download_url']) for a in json.load(sys.stdin)['assets'] if not a['name'].endswith(('.mp3','.json'))]" \
    | while read -r n u; do [ -f "$n" ] || curl -sSL --retry 3 -o "$n" "$u"; done
  sha256sum -c SHA256SUMS.txt
  cat chatterbox.tar.part-* | tar -xf - -C "$DEST"
  tar -xzf whisper-small.tgz -C "$DEST"
  rm -f chatterbox.tar.part-* whisper-small.tgz
fi

PY="$(python3 -c 'import sys;print(f"cp{sys.version_info.major}{sys.version_info.minor}")')"
if ls ./*"$PY"*.whl >/dev/null 2>&1; then
  pip install -q ./torch-*"$PY"*.whl ./torchaudio-*"$PY"*.whl
else
  # outra versão do Python (ex.: Kaggle já vem com torch): usa o torch que estiver instalado
  python3 -c "import torch" || pip install -q torch==2.6.0 torchaudio==2.6.0
fi
pip install -q "chatterbox-tts @ git+https://github.com/resemble-ai/chatterbox@${COMMIT}" faster-whisper soundfile
python3 -c "import chatterbox, faster_whisper; print('pronto em $DEST')"
