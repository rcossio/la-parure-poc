"""Synthesize every segment of docs/data/la-parure.json into docs/audio/.

Needs ffmpeg on the PATH. Usage: python build.py [--takes 5]
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import unicodedata
import urllib.request
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel
from piper import PiperVoice, SynthesisConfig

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"  # served as is by GitHub Pages
TAKES = ROOT / "takes"
VOICES = ROOT / "voices"
# Pinned revision of rhasspy/piper-voices, so the voices do not change under us
HF = "https://huggingface.co/rhasspy/piper-voices/resolve/b35e8d70c72a6e090b48d2886a80bce91d8a9593"
MODELS = {
    "fr": {"path": "fr/fr_FR/upmc/medium/fr_FR-upmc-medium", "speaker": 0},  # jessica
    "es": {"path": "es/es_ES/sharvard/medium/es_ES-sharvard-medium", "speaker": 1},  # F
}
LENGTH_SCALE = 1.12  # above 1 is slower than the voice's default
FILTERS = (
    "silenceremove=start_periods=1:start_threshold=-45dB,"
    "loudnorm=I=-18:TP=-2,apad=pad_dur=0.12"
)


def load_voice(lang):
    VOICES.mkdir(exist_ok=True)
    remote = MODELS[lang]["path"]
    model = VOICES / f"{Path(remote).name}.onnx"
    for suffix in (".onnx", ".onnx.json"):
        target = VOICES / (Path(remote).name + suffix)
        if not target.exists():
            print("downloading", target.name, flush=True)
            partial = target.with_name(target.name + ".part")
            urllib.request.urlretrieve(f"{HF}/{remote}{suffix}", partial)
            partial.rename(target)
    return PiperVoice.load(str(model))


def words(text):
    text = re.sub(r"[’']", " ", text.lower())
    text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z ]", "", text).split()


def transcribe(asr, path, lang):
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True, check=True,
    ).stdout
    segments, _ = asr.transcribe(np.frombuffer(raw, np.float32), language=lang)
    return " ".join(s.text.strip() for s in segments)


def synthesize(voice, asr, lang, text, name, takes):
    """Piper is not deterministic: record several takes, keep the most intelligible."""
    config = SynthesisConfig(speaker_id=MODELS[lang]["speaker"], length_scale=LENGTH_SCALE)
    best_score, best_path, best_heard = -1, None, ""
    for take in range(takes):
        path = TAKES / f"{name}_{take}.wav"
        with wave.open(str(path), "wb") as out:
            voice.synthesize_wav(text, out, syn_config=config)
        heard = transcribe(asr, path, lang)
        score = difflib.SequenceMatcher(None, words(text), words(heard)).ratio()
        if score > best_score:
            best_score, best_path, best_heard = score, path, heard
        if score == 1:
            break
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", best_path, "-af", FILTERS,
         "-ar", "44100", "-ac", "1", "-b:a", "64k", DOCS / "audio" / f"{name}.mp3"],
        check=True,
    )
    print(f"{name} {best_score:.2f} {best_heard}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--takes", type=int, default=5, help="maximum takes per segment")
    takes = max(1, parser.parse_args().takes)

    source = DOCS / "data" / "la-parure.json"
    segments = json.loads(source.read_text(encoding="utf-8"))["segments"]
    (DOCS / "audio").mkdir(exist_ok=True)
    TAKES.mkdir(exist_ok=True)

    voices = {lang: load_voice(lang) for lang in MODELS}
    asr = WhisperModel("small", compute_type="int8")
    for number, segment in enumerate(segments, 1):
        for lang, voice in voices.items():
            synthesize(voice, asr, lang, segment[lang], f"{lang}{number}", takes)

    shutil.rmtree(TAKES)
    print("done:", DOCS / "audio")


if __name__ == "__main__":
    main()
