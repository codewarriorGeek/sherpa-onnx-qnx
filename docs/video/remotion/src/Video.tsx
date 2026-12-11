import React from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { loadFont } from "@remotion/google-fonts/Geist";
import { loadFont as loadMono } from "@remotion/google-fonts/GeistMono";
import data from "./data.json";

const { fontFamily } = loadFont("normal", { weights: ["400", "600", "700"], subsets: ["latin"] });
const { fontFamily: mono } = loadMono("normal", { weights: ["400", "500"], subsets: ["latin"] });
const C = { bg: "#0b0f14", ink: "#e6edf3", dim: "#8b949e", ok: "#3fb950", bad: "#f85149", acc: "#58a6ff", warn: "#d29922" };

type TermLine = { t: number; text: string };
type Term = { lines: TermLine[]; speed: number; start: number };
type Sub = { text: string; from: number };
type Line = { text: string; src: string; from: number; dur: number; clip?: string; img?: string | null; subs: Sub[]; term?: Term };
type CardT = { at: number; big: string; small: string; color: string; top: number };
type Scene = { n: number; duration: number; lines: Line[]; cards: CardT[] };
const scenes = data.scenes as Scene[];
const IMGS: Record<string, string> = {
  "01": "01_architecture", "02": "02_symptom", "03": "03_kernel_tests_fail", "04": "04_failures_by_kernel",
  "05": "05_portable_kernels_pass", "06": "06_assembler_quirk", "07": "07_fix_in_build", "08": "08_kernel_tests_pass",
  "09": "09_speech_on_qnx", "10": "10_checks_before_after", "11": "11_speed", "12": "12_upstream_pr",
};
const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const fade = (f: number, a: number, len = 10) => interpolate(f, [a, a + len], [0, 1], clamp);

const Captions: React.FC<{ lines: Line[] }> = ({ lines }) => {
  const f = useCurrentFrame();
  const line = [...lines].reverse().find((l) => f >= l.from - 4);
  if (!line) return null;
  const sub = [...line.subs].reverse().find((x) => f >= x.from - 3) ?? line.subs[0];
  const end = line.from + line.dur + 6;
  const o = Math.min(fade(f, sub.from - 3, 5), interpolate(f, [end, end + 6], [1, 0], clamp));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1246, height: 190, display: "flex", alignItems: "center", justifyContent: "center", opacity: o }}>
      <div style={{ maxWidth: 2300, textAlign: "center", fontFamily, fontSize: 50, lineHeight: 1.3, color: line.clip === "fixed" ? C.ok : line.clip === "broken" ? C.bad : C.ink, fontWeight: 500 }}>
        {sub.text}
      </div>
    </div>
  );
};

// A real recorded terminal session, replayed with its recorded timing (or stretched by "speed").
const Terminal: React.FC<{ term: Term; from: number; to: number; title: string }> = ({ term, from, to, title }) => {
  const f = useCurrentFrame();
  const o = Math.min(fade(f, from, 10), interpolate(f, [to - 8, to], [1, 0], clamp));
  const shown = term.lines.filter((l) => term.start + (l.t / term.speed) * 30 <= f);
  const last = shown.slice(-24);
  const color = (t: string) => t.startsWith("$") ? C.acc : /"text": ""/.test(t) ? C.bad : /"text": "[A-Z]/.test(t) || /PASS/.test(t) ? C.ok
    : /0x20/.test(t) ? C.bad : /0x8\b/.test(t) ? C.ok : /Real-time factor|Audio duration/.test(t) ? C.warn : /^==/.test(t) ? C.dim : C.ink;
  const speedNote = Math.abs(term.speed - 1) < 0.01 ? "replayed at real speed" : `slowed down ${Math.round(1 / term.speed)}x`;
  return (
    <div style={{ position: "absolute", left: 213, top: 26, width: 2133, height: 1200, opacity: o, borderRadius: 20, overflow: "hidden",
      background: "#05080c", border: "2px solid #222a33", boxShadow: "0 20px 80px rgba(0,0,0,0.6)" }}>
      <div style={{ height: 64, background: "#161b22", display: "flex", alignItems: "center", gap: 14, padding: "0 28px", fontFamily: mono, fontSize: 28, color: C.dim }}>
        <span style={{ width: 16, height: 16, borderRadius: 8, background: C.bad }} /><span style={{ width: 16, height: 16, borderRadius: 8, background: C.warn }} />
        <span style={{ width: 16, height: 16, borderRadius: 8, background: C.ok }} />
        <span style={{ marginLeft: 18 }}>{title}</span><span style={{ marginLeft: "auto", color: C.warn }}>real recording · {speedNote}</span>
      </div>
      <div style={{ padding: "24px 32px", fontFamily: mono, fontSize: 30, lineHeight: 1.42, whiteSpace: "pre-wrap", wordBreak: "break-all" }}>
        {last.map((l, i) => <div key={i} style={{ color: color(l.text) }}>{l.text.length > 150 ? l.text.slice(0, 150) + "…" : l.text}</div>)}
      </div>
    </div>
  );
};

const Shot: React.FC<{ id: string; from: number; to: number }> = ({ id, from, to }) => {
  const f = useCurrentFrame();
  const o = Math.min(fade(f, from, 12), interpolate(f, [to - 8, to], [1, 0], clamp));
  const s = interpolate(f, [from, to], [1.0, 1.015], clamp);
  return (
    <div style={{ position: "absolute", left: 213, top: 26, width: 2133, height: 1200, opacity: o, transform: `scale(${s})`, transformOrigin: "50% 0%",
      borderRadius: 20, overflow: "hidden", boxShadow: "0 20px 80px rgba(0,0,0,0.6)", border: "2px solid #222a33" }}>
      <Img src={staticFile(`img/${IMGS[id]}.png`)} style={{ width: "100%", height: "100%" }} />
    </div>
  );
};

const Card: React.FC<{ big: string; small: string; color: string; at: number; top?: number }> = ({ big, small, color, at, top = 800 }) => {
  const f = useCurrentFrame();
  const o = Math.min(fade(f, at, 8), interpolate(f, [at + 120, at + 132], [1, 0], clamp));
  const y = interpolate(f, [at, at + 14], [30, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  return (
    <div style={{ position: "absolute", right: 280, top, opacity: o, transform: `translateY(${y}px)`, background: "#0b0f14",
      border: `3px solid ${color}`, borderRadius: 24, padding: "28px 44px", textAlign: "right" }}>
      <div style={{ fontFamily: mono, fontSize: 96, fontWeight: 500, color }}>{big}</div>
      <div style={{ fontFamily, fontSize: 36, color: C.ink, marginTop: 6 }}>{small}</div>
    </div>
  );
};

const ColdOpen: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start", paddingTop: 140, opacity: fade(f, 2, 12) }}>
      <div style={{ fontFamily: mono, fontSize: 40, color: C.dim, letterSpacing: 2 }}>A speech model on QNX 8.0 (QEMU, x86_64)</div>
    </AbsoluteFill>
  );
};

const ClipPanel: React.FC<{ clip: Line; top?: number }> = ({ clip, top = 380 }) => {
  const f = useCurrentFrame();
  const good = clip.clip === "fixed";
  const col = good ? C.ok : C.bad;
  const o = Math.min(fade(f, clip.from - 6, 8), interpolate(f, [clip.from + clip.dur, clip.from + clip.dur + 10], [1, 0], clamp));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", justifyContent: "center", opacity: o }}>
      <div style={{ background: "rgba(11,15,20,0.96)", border: `3px solid ${col}`, borderRadius: 28, padding: "44px 70px", display: "flex", alignItems: "center", gap: 44 }}>
        <div style={{ display: "flex", gap: 10, alignItems: "center", height: 140 }}>
          {Array.from({ length: 14 }).map((_, i) => (
            <div key={i} style={{ width: 14, borderRadius: 7, background: col,
              height: good ? 30 + 90 * Math.abs(Math.sin((f - clip.from) / 4 + i * 0.9)) : 130 - 20 * ((Math.floor(f / 2) + i) % 2) }} />
          ))}
        </div>
        <div style={{ fontFamily, fontSize: 54, color: C.ink }}>{good ? "After one setting change" : "First build"}<br />
          <span style={{ color: C.dim, fontSize: 40 }}>{good ? "Kokoro, generated on QNX 8.0" : "Kokoro, generated on QNX 8.0: noise, no error"}</span></div>
      </div>
    </div>
  );
};

const Title: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", paddingBottom: 160, opacity: fade(f, 0, 14) }}>
      <div style={{ fontFamily, fontSize: 120, fontWeight: 700, color: C.ink }}>sherpa-onnx for QNX 8.0</div>
      <div style={{ fontFamily, fontSize: 56, color: C.dim, marginTop: 24 }}>Offline speech on QNX 8.0, and the one flag that fixed it</div>
      <div style={{ fontFamily: mono, fontSize: 44, color: C.acc, marginTop: 60 }}>github.com/codewarriorGeek/sherpa-onnx-qnx</div>
      <div style={{ fontFamily: mono, fontSize: 36, color: C.dim, marginTop: 20 }}>upstream: k2-fsa/sherpa-onnx#4473 · codelab: docs/codelab.md</div>
    </AbsoluteFill>
  );
};

const TERM_TITLE: Record<string, string> = {
  broken: "QNX 8.0 target · onnxruntime as the community port builds it",
  fixed: "QNX 8.0 target · onnxruntime built with -Wa,--divide",
  asm: "build host · QNX SDP 8.0 assembler (ntox86_64-as)",
};

const SceneView: React.FC<{ s: Scene }> = ({ s }) => {
  const segs: { id: string; from: number; to: number; term?: Term }[] = [];
  s.lines.forEach((l, i) => {
    const id = l.img ?? null;
    const prev = segs[segs.length - 1];
    if (id && (!prev || prev.id !== id)) {
      const start = i === 0 ? 0 : l.from - 6;
      if (prev) prev.to = start + 8;
      segs.push({ id, from: start, to: s.duration, term: l.term });
    }
  });
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      {s.n === 1 ? <ColdOpen /> : null}
      {segs.map((g, i) => g.id === "title"
        ? <Sequence key={i} from={g.from} durationInFrames={g.to - g.from}><Title /></Sequence>
        : g.id.startsWith("term:") && g.term
          ? <Terminal key={i} term={g.term} from={g.from} to={g.to} title={TERM_TITLE[g.id.slice(5)] ?? ""} />
          : <Shot key={i} id={g.id} from={g.from} to={g.to} />)}
      {s.cards.map((c, i) => <Card key={i} big={c.big} small={c.small} color={c.color} at={c.at} top={c.top} />)}
      {s.lines.filter((l) => l.clip).map((l, i) => <ClipPanel key={i} clip={l} top={s.n === 7 ? 900 : 380} />)}
      {s.lines.map((l, i) => (
        <Sequence key={i} from={l.from} durationInFrames={l.dur + 2}>
          <Audio src={staticFile(l.src)} />
        </Sequence>
      ))}
      <Captions lines={s.lines} />
    </AbsoluteFill>
  );
};

export const SherpaVideo: React.FC = () => {
  let at = 0;
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      {scenes.map((s) => {
        const from = at;
        at += s.duration;
        return (
          <Sequence key={s.n} from={from} durationInFrames={s.duration}>
            <SceneView s={s} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
