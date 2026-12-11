"""Builds src/data.json (30 fps) and public/ for the sherpa-onnx video from script.json.

A line is narration ({caption, spoken, img?, term?}) or a real clip recorded on QNX
({clip: "broken" | "fixed"}). Timing comes from the spoken words (narr/words.json, made
by wordtimes.py):
  - captions appear one sentence at a time, when that sentence is spoken;
  - cards [line, anchor word, big, small, colour] appear on their anchor word;
  - a terminal replay ("term": a real recorded run) is started so that the output
    line matching sync_match appears when sync_word is spoken.
"""
import json, os, re, shutil, wave
os.chdir(os.path.dirname(os.path.abspath(__file__)))   # never touch another folder's public/
FPS, LEAD, GAP, TAIL = 30, 0.3, 0.35, 0.7
IMG = os.path.abspath(os.environ.get("IMG_DIR", "../../images"))
TERM = os.path.abspath(os.environ.get("TERM_DIR", "../recordings"))
EVID = os.path.abspath(os.environ.get("EVID_DIR", "../../../evidence"))
CLIPS = {
    "fixed": (os.path.join(EVID, "kokoro_bm_george_on_qnx.wav"),
              "“Speech synthesis is running on QNX 8, on the target itself.”"),
    "broken": (os.path.join(EVID, "kokoro_without_divide_clip.wav"),
               "The same sentence from the first build: onnxruntime as the community port builds it"),
}
COL = {"ok": "#3fb950", "bad": "#f85149"}
shutil.rmtree("public", ignore_errors=True)
os.makedirs("public/audio"); os.makedirs("public/img")
for f in os.listdir(IMG):
    if f.endswith(".png"):
        shutil.copy(os.path.join(IMG, f), "public/img/" + f)
for k, (p, _) in CLIPS.items():
    shutil.copy(p, f"public/audio/clip_{k}.wav")
words = {k: v["words"] for k, v in json.load(open("narr/words.json")).items()}
terms = {os.path.splitext(f)[0]: json.load(open(os.path.join(TERM, f))) for f in os.listdir(TERM) if f.endswith(".json")}
dur = lambda p: (lambda w: w.getnframes() / w.getframerate())(wave.open(p))
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def sentences(caption, ws, d):
    """[(text, start_s)] for each sentence of the caption, timed by the spoken words."""
    parts = [p for p in re.split(r"(?<=[.?!])\s+", caption.strip()) if p]
    starts = [0.0] + [ws[i + 1]["t"] for i in range(len(ws) - 1) if re.search(r"[.?!]$", ws[i]["w"])]
    if len(starts) != len(parts):   # fall back to splitting by length
        total = sum(len(p) for p in parts); acc, starts = 0, []
        for p in parts:
            starts.append(d * acc / total); acc += len(p)
    return list(zip(parts, starts))


def word_time(ws, anchor):
    a = norm(anchor)
    for w in ws:
        if norm(w["w"]).startswith(a):
            return w["t"]
    raise SystemExit(f"anchor word not found: {anchor!r} in {' '.join(w['w'] for w in ws)}")


scenes = []
for sc in json.load(open("script.json")):
    t, lines, img = LEAD, [], None
    for i, l in enumerate(sc["lines"]):
        if "img" in l or "term" in l:
            img = l.get("img") or ("term:" + l["term"]["rec"])
        if "clip" in l:
            p, text = CLIPS[l["clip"]]
            t += 0.3
            d = dur(p)
            lines.append({"clip": l["clip"], "src": f"audio/clip_{l['clip']}.wav", "text": text,
                          "from": round(t * FPS), "dur": round(d * FPS), "img": img, "subs": [{"text": text, "from": round(t * FPS)}]})
            t += 0.4
        else:
            key = f"{sc['n']:02d}_{i}.wav"
            src = f"narr/{key}"
            shutil.copy(src, "public/audio/" + key)
            d = dur(src)
            ws = words[key]
            line = {"text": l["caption"], "src": "audio/" + key, "from": round(t * FPS), "dur": round(d * FPS), "img": img,
                    "subs": [{"text": s, "from": round((t + st) * FPS)} for s, st in sentences(l["caption"], ws, d)]}
            if "term" in l:
                tm = l["term"]
                rec = terms[tm["rec"]]
                idx = next(k for k, x in enumerate(rec) if tm["sync_match"] in x["text"])
                wt = word_time(ws, tm["sync_word"])
                if tm.get("fit"):   # start with the line; stretch so the sync line lands on the word
                    spd = rec[idx]["t"] / max(0.1, wt)
                    start = t
                else:
                    spd = tm.get("speed", 1.0)
                    start = t + wt - rec[idx]["t"] / spd
                line["term"] = {"lines": rec, "speed": spd, "start": round(start * FPS)}
            line["ws"] = ws
            lines.append(line)
        t += d + GAP
    cards = []
    for li, anchor, big, small, col in sc.get("cards", []):
        L = lines[li]
        cards.append({"at": L["from"] + round(word_time(L["ws"], anchor) * FPS), "big": big, "small": small, "color": COL[col],
                      "top": 110 if ("term" in L and L["img"] != "term:asm") else 800})   # above a terminal's output, else lower right
    for L in lines:
        L.pop("ws", None)
    total = t - GAP + TAIL
    for L in lines:   # let a terminal replay finish on screen
        if "term" in L:
            end = (L["term"]["start"] + L["term"]["lines"][-1]["t"] / L["term"]["speed"] * FPS) / FPS + 1.0
            if sc.get("hold_term"):
                total = max(total, end)
    scenes.append({"n": sc["n"], "duration": round(total * FPS), "lines": lines, "cards": cards})
    print(f"{sc['n']:2d} {total:6.1f}s  cards {len(cards)}  terms {sum('term' in L for L in lines)}")
json.dump({"fps": FPS, "scenes": scenes}, open("src/data.json", "w"), indent=1, ensure_ascii=False)
print("total", round(sum(s["duration"] for s in scenes) / FPS, 1), "s")
