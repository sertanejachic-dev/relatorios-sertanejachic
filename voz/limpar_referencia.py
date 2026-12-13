"""Limpa a gravação da dona da Sertaneja Chic e separa os trechos de referência.

Uso:
  python3 limpar_referencia.py --entrada gravacao.(ogg|m4a|mp3|wav|opus) --saida PASTA \
      [--whisper PASTA_DO_MODELO_WHISPER] [--roteiro texto_leitura.txt]

O que faz:
 1. Converte para WAV mono 24 kHz, tira ruído de fundo constante (ventilador, chiado),
    corta graves de pancada no microfone e normaliza o volume.
 2. Se houver modelo Whisper: transcreve e acha, para cada frase do roteiro, a ÚLTIMA vez
    em que ela foi lida inteira (quando ela erra, para e repete, a última leitura é a boa).
    Assim os erros e repetições saem.
 3. Monta referencia_limpa.wav (só as boas leituras, em ordem) e até 3 trechos candidatos
    ref_1.wav, ref_2.wav, ref_3.wav de 8 a 12 s (o tamanho que o Chatterbox usa).
 4. Grava relatorio.json com o que foi usado.

Nada daqui vai para o GitHub: a gravação e os trechos ficam só na pasta privada do projeto.
"""
import argparse
import difflib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def palavras(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t).split()


def limpar(entrada: Path, saida: Path) -> np.ndarray:
    filtro = (
        "highpass=f=75,lowpass=f=11000,"
        "afftdn=nr=12:nf=-35:tn=1,"
        "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.1,"
        "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.2,areverse,"
        "loudnorm=I=-20:TP=-2:LRA=9"
    )
    ff("-i", str(entrada), "-af", filtro, "-ac", "1", "-ar", str(SR), str(saida))
    audio, _ = sf.read(saida, dtype="float32")
    return audio


def pausas(audio: np.ndarray, limiar_db=-38.0, minimo=0.25):
    """Devolve lista de (inicio, fim) em segundos dos trechos de silêncio."""
    win = int(0.02 * SR)
    n = len(audio) // win
    rms = np.sqrt(np.mean(audio[: n * win].reshape(n, win) ** 2, axis=1) + 1e-10)
    db = 20 * np.log10(rms)
    sil = db < limiar_db
    res, ini = [], None
    for i, s in enumerate(sil):
        if s and ini is None:
            ini = i
        if (not s or i == n - 1) and ini is not None:
            if (i - ini) * 0.02 >= minimo:
                res.append((ini * 0.02, i * 0.02))
            ini = None
    return res


def frases_roteiro(roteiro: Path) -> list[str]:
    texto = roteiro.read_text(encoding="utf-8")
    partes = re.split(r"(?<=[.!?])\s+", texto.replace("\n", " "))
    return [p.strip() for p in partes if len(palavras(p)) >= 2]


def boas_leituras(audio_path: Path, whisper_dir: str, frases: list[str]):
    from faster_whisper import WhisperModel

    m = WhisperModel(whisper_dir, device="cpu", compute_type="int8")
    # lê o áudio aqui mesmo (evita a leitura do PyAV, que mudou de versão)
    a16 = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(audio_path), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    segs, _ = m.transcribe(np.frombuffer(a16, dtype=np.float32), language="pt", word_timestamps=True,
                           vad_filter=False, beam_size=5)
    words = [(w.word, w.start, w.end) for s in segs for w in s.words]
    toks = [palavras(w[0]) for w in words]
    flat = []  # (palavra, idx_word)
    for i, t in enumerate(toks):
        flat += [(p, i) for p in t]
    seq = [p for p, _ in flat]

    achados = []
    for frase in frases:
        alvo = palavras(frase)
        L = len(alvo)
        boas = []
        for ini in range(0, max(1, len(seq) - L + 1)):
            r = difflib.SequenceMatcher(None, alvo, seq[ini: ini + L]).ratio()
            if r >= 0.85:
                boas.append((ini, r))
        melhor = None
        if boas:
            # a última leitura completa é a boa (quando ela erra, repete a frase)
            ultima = max(i for i, _ in boas)
            melhor = max((b for b in boas if b[0] >= ultima - L // 2), key=lambda b: b[1])
        if melhor:
            ini, r = melhor
            wi, wf = flat[ini][1], flat[min(ini + L, len(flat)) - 1][1]
            achados.append({"frase": frase, "inicio": round(words[wi][1], 2),
                            "fim": round(words[wf][2], 2), "parecido": round(r, 2)})
    return achados


def cortar(audio: np.ndarray, ini: float, fim: float, folga=0.08) -> np.ndarray:
    a = max(0, int((ini - folga) * SR))
    b = min(len(audio), int((fim + folga) * SR))
    trecho = audio[a:b].copy()
    f = int(0.02 * SR)
    if len(trecho) > 2 * f:
        trecho[:f] *= np.linspace(0, 1, f)
        trecho[-f:] *= np.linspace(1, 0, f)
    return trecho


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--whisper")
    ap.add_argument("--roteiro", default=str(Path(__file__).with_name("texto_leitura.txt")))
    a = ap.parse_args()

    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)
    limpo = out / "gravacao_sem_ruido.wav"
    audio = limpar(Path(a.entrada), limpo)
    rel = {"duracao_gravacao_s": round(len(audio) / SR, 1), "metodo": "pausas"}

    blocos = []  # (inicio, fim) de falas boas, em ordem
    if a.whisper:
        try:
            achados = boas_leituras(limpo, a.whisper, frases_roteiro(Path(a.roteiro)))
            achados.sort(key=lambda x: x["inicio"])
            if len(achados) >= 3:
                rel["metodo"] = "transcricao"
                rel["frases_achadas"] = achados
                blocos = [(x["inicio"], x["fim"]) for x in achados]
        except Exception as e:  # sem Whisper, segue só com as pausas
            rel["erro_whisper"] = str(e)[:300]

    if not blocos:
        p = pausas(audio)
        marcas = [0.0] + [((i + f) / 2) for i, f in p] + [len(audio) / SR]
        blocos = [(marcas[k], marcas[k + 1]) for k in range(len(marcas) - 1) if marcas[k + 1] - marcas[k] > 0.6]

    pausa = np.zeros(int(0.3 * SR), dtype="float32")
    falas = [cortar(audio, i, f) for i, f in blocos]
    juntas = np.concatenate([x for f in falas for x in (f, pausa)]) if falas else audio
    sf.write(out / "referencia_limpa.wav", juntas, SR)
    rel["duracao_limpa_s"] = round(len(juntas) / SR, 1)

    # candidatos de 8 a 12 s, com falas inteiras e seguidas
    cands, k = [], 0
    while k < len(falas) and len(cands) < 6:
        grupo, dur, j = [], 0.0, k
        while j < len(falas) and dur < 8.0:
            grupo.append(falas[j]); dur += len(falas[j]) / SR + 0.3; j += 1
        if 7.0 <= dur <= 13.5:
            cands.append((k, j, np.concatenate([x for f in grupo for x in (f, pausa)])[: int(12 * SR)]))
        k = j if dur >= 7.0 else k + 1
    # espalha: começo, meio e fim da gravação
    if len(cands) > 3:
        cands = [cands[0], cands[len(cands) // 2], cands[-1]]
    rel["candidatos"] = []
    for n, (k, j, wav) in enumerate(cands, 1):
        sf.write(out / f"ref_{n}.wav", wav, SR)
        rel["candidatos"].append({"arquivo": f"ref_{n}.wav", "falas": [k + 1, j], "duracao_s": round(len(wav) / SR, 1)})
    (out / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rel, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
