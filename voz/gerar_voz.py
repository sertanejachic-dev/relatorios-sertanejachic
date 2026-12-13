"""Gera narração com a voz clonada da Sertaneja Chic (Chatterbox, licença MIT).

Uso:
  python3 gerar_voz.py --modelo DIR --variante ptbr|geral --ref referencia.wav \
      --texto "Frase do vídeo" --saida narracao   (gera narracao.wav e narracao.mp3)

  --texto-arquivo arquivo.txt  lê o texto de um arquivo (uma frase por linha;
                               cada linha vira um trecho, com pausa curta entre eles)

A saída final já sai pronta para os vídeos 1080x1920: 48 kHz, mono,
volume normalizado em -16 LUFS (padrão de Reels/TikTok/Shorts), sem som de fundo.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import torch
import torchaudio as ta

from safetensors.torch import load_file as load_safetensors

from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from chatterbox.models.s3gen import S3Gen
from chatterbox.models.t3 import T3
from chatterbox.models.t3.modules.t3_config import T3Config
from chatterbox.models.tokenizers import MTLTokenizer
from chatterbox.models.voice_encoder import VoiceEncoder

VARIANTES = {
    # pacote dedicado ao português do Brasil (ResembleAI/Chatterbox-Multilingual-pt-br)
    "ptbr": "t3_pt_br.safetensors",
    # modelo geral de 23 línguas, versão 3 (ResembleAI/chatterbox)
    "geral": "t3_mtl23ls_v3.safetensors",
}


def carregar(modelo_dir: str, variante: str) -> ChatterboxMultilingualTTS:
    """Igual ao from_local do Chatterbox, mas aceita o decodificador v3 do pacote pt-BR,
    que não traz dois buffers fixos do tokenizador (eles são recalculados na criação)."""
    pasta = Path(modelo_dir) / variante
    torch.set_num_threads(os.cpu_count() or 4)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    mapa = None if dev == "cuda" else torch.device("cpu")

    ve = VoiceEncoder()
    ve.load_state_dict(torch.load(pasta / "ve.pt", map_location=mapa, weights_only=True))
    ve.to(dev).eval()

    t3 = T3(T3Config.multilingual())
    estado = load_safetensors(pasta / VARIANTES[variante])
    if "model" in estado.keys():
        estado = estado["model"][0]
    t3.load_state_dict(estado)
    t3.to(dev).eval()

    s3gen = S3Gen()
    res = s3gen.load_state_dict(torch.load(pasta / "s3gen.pt", map_location=mapa, weights_only=True), strict=False)
    aceitos = {"tokenizer._mel_filters", "tokenizer.window"}
    if res.unexpected_keys or set(res.missing_keys) - aceitos:
        raise RuntimeError(f"s3gen incompatível: faltam {res.missing_keys[:5]}, sobram {res.unexpected_keys[:5]}")
    s3gen.to(dev).eval()

    tok = MTLTokenizer(str(pasta / "grapheme_mtl_merged_expanded_v1.json"))
    return ChatterboxMultilingualTTS(t3, s3gen, ve, tok, dev, conds=None)


def finalizar(wav_bruto: Path, saida: Path) -> None:
    """Deixa o áudio pronto para o vídeo: 48 kHz mono, -16 LUFS, sem cortes no começo/fim."""
    filtro = (
        "highpass=f=60,"
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,"
        "apad=pad_dur=0.25"
    )
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_bruto), "-af", filtro,
                    "-ar", "48000", "-ac", "1", str(saida.with_suffix(".wav"))], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(saida.with_suffix(".wav")),
                    "-c:a", "libmp3lame", "-b:a", "192k", str(saida.with_suffix(".mp3"))], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--variante", default="ptbr", choices=list(VARIANTES))
    ap.add_argument("--ref", required=True, help="trecho limpo de 8 a 12 s da voz dela")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--texto")
    g.add_argument("--texto-arquivo")
    ap.add_argument("--saida", required=True, help="caminho sem extensão")
    ap.add_argument("--exaggeration", type=float, default=0.5)
    ap.add_argument("--cfg", type=float, default=0.5)
    ap.add_argument("--temperatura", type=float, default=0.8)
    ap.add_argument("--semente", type=int, default=7)
    a = ap.parse_args()

    if a.texto_arquivo:
        linhas = [l.strip() for l in Path(a.texto_arquivo).read_text(encoding="utf-8").splitlines() if l.strip()]
    else:
        linhas = [a.texto.strip()]

    t0 = time.time()
    modelo = carregar(a.modelo, a.variante)
    print(f"modelo {a.variante} carregado em {time.time() - t0:.0f} s", flush=True)

    torch.manual_seed(a.semente)
    pedacos = []
    pausa = torch.zeros(1, int(modelo.sr * 0.18))
    t1 = time.time()
    for i, linha in enumerate(linhas):
        wav = modelo.generate(linha, language_id="pt", audio_prompt_path=a.ref if i == 0 else None,
                              exaggeration=a.exaggeration, cfg_weight=a.cfg, temperature=a.temperatura)
        pedacos += [wav, pausa]
    audio = torch.cat(pedacos[:-1], dim=1)
    dur = audio.shape[1] / modelo.sr
    print(f"gerados {dur:.1f} s de voz em {time.time() - t1:.0f} s", flush=True)

    saida = Path(a.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / "bruto.wav"
        ta.save(str(bruto), audio, modelo.sr)
        finalizar(bruto, saida)
    print(f"ok: {saida.with_suffix('.wav')} e {saida.with_suffix('.mp3')}")


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg não encontrado")
    main()
