"""Copies images, narration and the Kokoro clip into public/ and writes src/data.json (30 fps)."""
import json, os, shutil, wave
os.chdir(os.path.dirname(os.path.abspath(__file__)))   # never touch another folder's public/
FPS, LEAD, GAP, TAIL = 30, 0.3, 0.3, 0.6
IMG = os.path.abspath("../../images")
KOK = os.path.abspath("../../../evidence/kokoro_bm_george_on_qnx.wav")
shutil.rmtree("public", ignore_errors=True)
os.makedirs("public/audio"); os.makedirs("public/img")
for f in os.listdir(IMG):
    if f.endswith(".png"): shutil.copy(os.path.join(IMG, f), "public/img/" + f)
shutil.copy(KOK, "public/audio/kokoro.wav")
dur = lambda p: (lambda w: w.getnframes() / w.getframerate())(wave.open(p))
scenes = []
for sc in json.load(open("script.json")):
    t, lines = LEAD, []
    for i, l in enumerate(sc["lines"]):
        if "clip" in l:
            t += 0.3
            d = dur(KOK)
            lines.append({"clip": True, "src": "audio/kokoro.wav", "text": "Kokoro, generated on QNX 8.0: “Speech synthesis is running on QNX 8, on the target itself.”",
                          "from": round(t * FPS), "dur": round(d * FPS)})
        else:
            src = f"narr/{sc['n']:02d}_{i}.wav"
            shutil.copy(src, "public/audio/" + os.path.basename(src))
            d = dur(src)
            lines.append({"text": l["caption"], "src": "audio/" + os.path.basename(src), "from": round(t * FPS), "dur": round(d * FPS)})
        t += d + GAP
    total = t - GAP + TAIL
    scenes.append({"n": sc["n"], "images": sc["images"], "duration": round(total * FPS), "lines": lines})
    print(f"{sc['n']:2d} {total:6.1f}s")
json.dump({"fps": FPS, "scenes": scenes}, open("src/data.json", "w"), indent=1)
print("total", round(sum(s["duration"] for s in scenes) / FPS, 1), "s")
