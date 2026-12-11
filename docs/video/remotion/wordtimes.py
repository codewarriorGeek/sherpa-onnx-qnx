"""Word start times for every narration clip (faster-whisper, word_timestamps), cached in
narr/words.json: {"04_0.wav": [{"w": "When", "t": 0.12, "e": 0.30}, ...]}. Used to time the
captions sentence by sentence and each number card to the word that says it."""
import glob, json, os, wave, numpy as np
from faster_whisper import WhisperModel
os.chdir(os.path.dirname(os.path.abspath(__file__)))
cache = json.load(open("narr/words.json")) if os.path.exists("narr/words.json") else {}
m = None
for p in sorted(glob.glob("narr/*.wav")):
    k = os.path.basename(p)
    if k in cache and cache[k].get("mtime") == os.path.getmtime(p):
        continue
    w = wave.open(p); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if sr != 16000:
        a = np.interp(np.arange(0, len(a), sr / 16000), np.arange(len(a)), a).astype(np.float32)
    m = m or WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6)
    segs, _ = m.transcribe(a, beam_size=5, word_timestamps=True, vad_filter=False)
    words = [{"w": x.word.strip(), "t": round(x.start, 2), "e": round(x.end, 2)} for s in segs for x in s.words]
    cache[k] = {"mtime": os.path.getmtime(p), "words": words}
    print(k, len(words), " ".join(x["w"] for x in words)[:90])
json.dump(cache, open("narr/words.json", "w"), indent=1)
