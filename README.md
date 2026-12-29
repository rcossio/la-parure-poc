# La Parure, phrase by phrase

Proof of concept of a bilingual reader: the first paragraph of Guy de Maupassant's *La Parure* (1884) in French and Spanish, interleaved, with audio for each segment.

| Path | What it is |
|---|---|
| `docs/data/la-parure.json` | Input: aligned French and Spanish segments |
| `build.py` | Script: turns the input into audio |
| `docs/audio/` | Output: one MP3 per segment and language |
| `docs/index.html` | The page; reads the input and plays the output |

GitHub Pages serves `docs/` from `main` (Settings > Pages > Deploy from a branch).

## Rebuild the audio

Requires Python 3.13 and `ffmpeg`. The first run downloads the voices and a speech-recognition model.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python build.py
python -m http.server -d docs   # http://localhost:8000
```

Each segment is synthesized up to five times and the take that a speech recognizer understands best is kept, so the audio differs slightly between builds.

## Credits

- French text: public domain. Spanish translation: AI-generated for this proof of concept.
- French voice: Piper `fr_FR-upmc-medium` (jessica), from [upmc-jessica-data](https://github.com/marytts/upmc-jessica-data), CC BY-SA 4.0.
- Spanish voice: Piper `es_ES-sharvard-medium` (F), from the [Sharvard corpus](https://datashare.ed.ac.uk/handle/10283/574), CC BY 3.0.
