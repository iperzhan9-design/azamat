import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import timing from "../timing.json";
import "@fontsource/montserrat/cyrillic-ext-800.css";
import "@fontsource/montserrat/cyrillic-800.css";
import "@fontsource/montserrat/latin-800.css";
import "@fontsource/montserrat/cyrillic-ext-600.css";
import "@fontsource/montserrat/cyrillic-600.css";
import "@fontsource/montserrat/latin-600.css";
import "@fontsource/inter/cyrillic-ext-500.css";
import "@fontsource/inter/cyrillic-500.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/cyrillic-ext-700.css";
import "@fontsource/inter/cyrillic-700.css";
import "@fontsource/inter/latin-700.css";
import "@fontsource/jetbrains-mono/cyrillic-ext-500.css";
import "@fontsource/jetbrains-mono/cyrillic-500.css";
import "@fontsource/jetbrains-mono/latin-500.css";

export const C = {
  bg: "#030814", panel: "rgba(10,26,52,0.82)", line: "rgba(90,200,255,0.35)",
  blue: "#2b7bff", cyan: "#35e8ff", ice: "#dff6ff", dim: "#7fa6c9",
  green: "#43f5a6", violet: "#8b6bff", amber: "#ffc457", red: "#ff5470",
};
export const HEAD = "Montserrat, sans-serif";
export const UI = "Inter, sans-serif";
export const MONO = "'JetBrains Mono', monospace";

export const SCENES = timing.scenes;
/** Локальное время (сек) события сцены */
export const cue = (scene: string, name: string): number => {
  const c = SCENES.find((s) => s.id === scene)!.cues.find((x) => x.n === name);
  if (!c) throw new Error(`no cue ${scene}.${name}`);
  return c.t;
};
export const useT = () => useCurrentFrame() / useVideoConfig().fps;
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const out = Easing.bezier(0.16, 1, 0.3, 1);
export const inOut = Easing.bezier(0.76, 0, 0.24, 1);
export const back = Easing.bezier(0.34, 1.56, 0.64, 1);
/** 0→1 между start и start+dur */
export const p = (t: number, start: number, dur = 0.6, e: (x: number) => number = out) =>
  e(clamp01((t - start) / dur));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const kf = (t: number, ts: number[], vs: number[], e = inOut) =>
  interpolate(t, ts, vs, { easing: e, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
