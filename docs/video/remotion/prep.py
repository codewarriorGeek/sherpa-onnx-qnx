"""Copies images, narration and the two QNX audio clips into public/ and writes src/data.json (30 fps).

script.json: scenes of lines. A line is narration ({caption, spoken, img?}) or a real
clip recorded on QNX ({clip: "broken" | "fixed"}). "img" changes the picture from that
line on ("title" shows the end card).
"""
import json, os, shutil, wave
os.chdir(os.path.dirname(os.path.abspath(__file__)))   # never touch another folder's public/
FPS, LEAD, GAP, TAIL = 30, 0.3, 0.35, 0.7
IMG = os.path.abspath("../../images")
CLIPS = {
    "fixed": (os.path.abspath("../../../evidence/kokoro_bm_george_on_qnx.wav"),
              "“Speech synthesis is running on QNX 8, on the target itself.”"),
    "broken": (os.path.abspath("../../../evidence/kokoro_without_divide_clip.wav"),
               "The same sentence from the first build: onnxruntime as the community port builds it"),
}
shutil.rmtree("public", ignore_errors=True)
os.makedirs("public/audio"); os.makedirs("public/img")
for f in os.listdir(IMG):
    if f.endswith(".png"):
        shutil.copy(os.path.join(IMG, f), "public/img/" + f)
for k, (p, _) in CLIPS.items():
    shutil.copy(p, f"public/audio/clip_{k}.wav")
dur = lambda p: (lambda w: w.getnframes() / w.getframerate())(wave.open(p))
scenes = []
for sc in json.load(open("script.json")):
    t, lines, img = LEAD, [], None
    for i, l in enumerate(sc["lines"]):
        img = l.get("img", img)
        if "clip" in l:
            p, text = CLIPS[l["clip"]]
            t += 0.3
            d = dur(p)
            lines.append({"clip": l["clip"], "src": f"audio/clip_{l['clip']}.wav", "text": text,
                          "from": round(t * FPS), "dur": round(d * FPS), "img": img})
            t += 0.4
        else:
            src = f"narr/{sc['n']:02d}_{i}.wav"
            shutil.copy(src, "public/audio/" + os.path.basename(src))
            d = dur(src)
            lines.append({"text": l["caption"], "src": "audio/" + os.path.basename(src),
                          "from": round(t * FPS), "dur": round(d * FPS), "img": img})
        t += d + GAP
    total = t - GAP + TAIL
    scenes.append({"n": sc["n"], "duration": round(total * FPS), "lines": lines})
    print(f"{sc['n']:2d} {total:6.1f}s")
json.dump({"fps": FPS, "scenes": scenes}, open("src/data.json", "w"), indent=1, ensure_ascii=False)
print("total", round(sum(s["duration"] for s in scenes) / FPS, 1), "s")
