import React from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { loadFont } from "@remotion/google-fonts/Geist";
import { loadFont as loadMono } from "@remotion/google-fonts/GeistMono";
import data from "./data.json";

const { fontFamily } = loadFont("normal", { weights: ["400", "600", "700"], subsets: ["latin"] });
const { fontFamily: mono } = loadMono("normal", { weights: ["400", "500"], subsets: ["latin"] });
const C = { bg: "#0b0f14", ink: "#e6edf3", dim: "#8b949e", ok: "#3fb950", bad: "#f85149", acc: "#58a6ff", warn: "#d29922" };

type Line = { text: string; src: string; from: number; dur: number; clip?: boolean };
type Scene = { n: number; images: string[]; duration: number; lines: Line[] };
const scenes = data.scenes as Scene[];
const IMGS: Record<string, string> = {
  "01": "01_architecture", "02": "02_symptom", "03": "03_kernel_tests_fail", "04": "04_failures_by_kernel",
  "05": "05_portable_kernels_pass", "06": "06_assembler_quirk", "07": "07_fix_in_build", "08": "08_kernel_tests_pass",
  "09": "09_speech_on_qnx", "10": "10_checks_before_after", "11": "11_speed", "12": "12_upstream_pr",
};
const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const fade = (f: number, a: number, len = 10) => interpolate(f, [a, a + len], [0, 1], clamp);

// big number cards, timed to the start of a narration line: [scene, line, big, small, colour]
const CARDS: [number, number, string, string, string][] = [
  [4, 1, "-0.5", "returned, where 55,967 was expected", C.bad],
  [6, 0, "32 / 4 = 32", "without --divide", C.bad],
  [7, 1, "27,931 of 27,931", "kernel tests pass with --divide", C.ok],
  [8, 1, "9 of 9", "checks vs the official Linux build (unfixed: 4 of 9)", C.ok],
];

const Captions: React.FC<{ lines: Line[] }> = ({ lines }) => {
  const f = useCurrentFrame();
  const line = [...lines].reverse().find((l) => f >= l.from - 4);
  if (!line) return null;
  const end = line.from + line.dur + 6;
  const o = Math.min(fade(f, line.from - 4, 6), interpolate(f, [end, end + 6], [1, 0], clamp));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1246, height: 190, display: "flex", alignItems: "center", justifyContent: "center", opacity: o }}>
      <div style={{ maxWidth: 2300, textAlign: "center", fontFamily, fontSize: 46, lineHeight: 1.3, color: line.clip ? C.ok : C.ink, fontWeight: 500 }}>
        {line.text}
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

const Card: React.FC<{ big: string; small: string; color: string; at: number }> = ({ big, small, color, at }) => {
  const f = useCurrentFrame();
  const o = Math.min(fade(f, at, 8), interpolate(f, [at + 120, at + 132], [1, 0], clamp));
  const y = interpolate(f, [at, at + 14], [30, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  return (
    <div style={{ position: "absolute", right: 280, top: 800, opacity: o, transform: `translateY(${y}px)`, background: "rgba(11,15,20,0.94)",
      border: `3px solid ${color}`, borderRadius: 24, padding: "28px 44px", textAlign: "right" }}>
      <div style={{ fontFamily: mono, fontSize: 96, fontWeight: 500, color }}>{big}</div>
      <div style={{ fontFamily, fontSize: 36, color: C.ink, marginTop: 6 }}>{small}</div>
    </div>
  );
};

const Hook: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = fade(f, 4, 14);
  const dim = 0.1;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", inset: 0, opacity: dim, filter: "blur(6px)" }}><Shot id="03" from={0} to={dur} /></div>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", opacity: o, paddingBottom: 160 }}>
        <div style={{ fontFamily: mono, fontSize: 230, color: C.bad, fontWeight: 500, letterSpacing: -4 }}>3,507</div>
        <div style={{ fontFamily, fontSize: 64, color: C.ink, marginTop: 10 }}>of onnxruntime's 27,931 kernel tests fail on QNX 8.0 x86_64</div>
        <div style={{ fontFamily, fontSize: 48, color: C.dim, marginTop: 24, opacity: fade(f, 150, 14) }}>No crash. No error. Just wrong numbers.</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Title: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", paddingBottom: 160, opacity: fade(f, 0, 14) }}>
      <div style={{ fontFamily, fontSize: 120, fontWeight: 700, color: C.ink }}>sherpa-onnx for QNX 8.0</div>
      <div style={{ fontFamily, fontSize: 56, color: C.dim, marginTop: 24 }}>Offline speech AI, measured and correct</div>
      <div style={{ fontFamily: mono, fontSize: 44, color: C.acc, marginTop: 60 }}>github.com/codewarriorGeek/sherpa-onnx-qnx</div>
      <div style={{ fontFamily: mono, fontSize: 36, color: C.dim, marginTop: 20 }}>upstream: k2-fsa/sherpa-onnx#4473 · codelab: docs/codelab.md</div>
    </AbsoluteFill>
  );
};

const SceneView: React.FC<{ s: Scene }> = ({ s }) => {
  const f = useCurrentFrame();
  const switchAt = s.images.length > 1 ? s.lines[1].from - 6 : s.duration;
  const clip = s.lines.find((l) => l.clip);
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      {s.n === 1 ? <Hook dur={s.duration} /> : null}
      {s.n === 11 ? <Title /> : null}
      {s.n !== 1 && s.images.length > 0 ? <Shot id={s.images[0]} from={0} to={switchAt + 8} /> : null}
      {s.images.length > 1 ? <Shot id={s.images[1]} from={switchAt} to={s.duration} /> : null}
      {CARDS.filter((c) => c[0] === s.n).map((c, i) => (
        <Card key={i} big={c[2]} small={c[3]} color={c[4]} at={s.lines[c[1]].from + 10} />
      ))}
      {clip ? (
        <div style={{ position: "absolute", left: 0, right: 0, top: 250, display: "flex", justifyContent: "center", opacity: Math.min(fade(f, clip.from - 6, 8), interpolate(f, [clip.from + clip.dur, clip.from + clip.dur + 10], [1, 0], clamp)) }}>
          <div style={{ background: "rgba(11,15,20,0.95)", border: `3px solid ${C.ok}`, borderRadius: 28, padding: "40px 64px", display: "flex", alignItems: "center", gap: 40 }}>
            <div style={{ display: "flex", gap: 10, alignItems: "center", height: 120 }}>
              {Array.from({ length: 14 }).map((_, i) => (
                <div key={i} style={{ width: 14, borderRadius: 7, background: C.ok, height: 30 + 80 * Math.abs(Math.sin((f - clip.from) / 4 + i * 0.9)) }} />
              ))}
            </div>
            <div style={{ fontFamily, fontSize: 52, color: C.ink }}>Generated on QNX 8.0<br /><span style={{ color: C.dim, fontSize: 40 }}>Kokoro, voice bm_george, 5.1 s in 1.96 s</span></div>
          </div>
        </div>
      ) : null}
      {s.lines.map((l, i) => (
        <Sequence key={i} from={l.from} durationInFrames={l.dur + 2}>
          <Audio src={staticFile(l.src)} />
        </Sequence>
      ))}
      {s.n !== 11 ? <Captions lines={s.lines} /> : null}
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
