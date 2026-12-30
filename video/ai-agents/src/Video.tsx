import React from "react";
import { AbsoluteFill, Sequence, random, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Audio } from "@remotion/media";
import { C, SCENES, clamp01, inOut, out } from "./lib/core";
import { Hook } from "./scenes/Hook";
import { Shop } from "./scenes/Shop";
import { Team } from "./scenes/Team";
import { Content } from "./scenes/Content";
import { Publish } from "./scenes/Publish";
import { Chat } from "./scenes/Chat";
import { Orders } from "./scenes/Orders";
import { Web } from "./scenes/Web";
import { Extras } from "./scenes/Extras";
import { Finale } from "./scenes/Finale";

const map: Record<string, React.FC> = { hook: Hook, shop: Shop, team: Team, content: Content, publish: Publish, chat: Chat, orders: Orders, web: Web, extras: Extras, finale: Finale };

export const STARTS = SCENES.reduce<number[]>((a, _s, i) => [...a, i ? a[i - 1] + SCENES[i - 1].dur : 0], []);
export const TOTAL = SCENES.reduce((a, s) => a + s.dur, 0);

const IN = 0.34, OUT = 0.22;

/** Свой переход на каждой склейке: конец прошлой сцены + начало следующей */
const Shot: React.FC<{ kind: string; next?: string; dur: number; children: React.ReactNode }> = ({ kind, next, dur, children }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const a = 1 - out(clamp01(t / IN)); // 1 → 0 на входе
  const b = next ? inOut(clamp01((t - (dur - OUT)) / OUT)) : 0; // 0 → 1 на выходе
  const s: React.CSSProperties = {};
  if (a > 0.001) {
    if (kind === "glitch" || kind === "glitch2") { s.translate = `${(random(kind + f) - 0.5) * 160 * a}px 0`; s.filter = `hue-rotate(${a * 120}deg) contrast(${1 + a})`; }
    if (kind === "whip") { s.translate = `${a * 1900}px 0`; s.filter = "url(#mblur)"; }
    if (kind === "zoom") { s.scale = String(1 + a * 1.6); s.filter = `blur(${a * 24}px)`; }
    if (kind === "slice") { s.translate = `0 ${a * 1080}px`; s.filter = `blur(${a * 10}px)`; }
    if (kind === "sweep") { s.clipPath = `polygon(0 0, ${(1 - a) * 140}% 0, ${(1 - a) * 140 - 40}% 100%, 0 100%)`; }
    if (kind === "iris") { s.clipPath = `circle(${(1 - a) * 75}% at 50% 50%)`; }
    if (kind === "cube") { s.transform = `perspective(1600px) translateX(${a * 960}px) rotateY(${a * 80}deg)`; }
    if (kind === "flash") { s.scale = String(1 + a * 0.3); }
    if (kind === "boot") { s.filter = `brightness(${1 - a})`; }
  }
  if (b > 0.001) {
    if (next === "whip") { s.translate = `${-b * 1900}px 0`; s.filter = "url(#mblur)"; }
    else if (next === "zoom") { s.scale = String(1 + b * 1.4); s.filter = `blur(${b * 22}px)`; }
    else if (next === "slice") { s.translate = `0 ${-b * 1080}px`; s.filter = `blur(${b * 10}px)`; }
    else if (next === "cube") { s.transform = `perspective(1600px) translateX(${-b * 960}px) rotateY(${-b * 80}deg)`; }
    else if (next === "iris") { s.scale = String(1 - b * 0.5); s.filter = `blur(${b * 8}px)`; }
    else if (next === "glitch" || next === "glitch2") { s.translate = `${(random(next + f) - 0.5) * 220 * b}px 0`; s.filter = `hue-rotate(${-b * 150}deg) saturate(${1 + b * 3})`; }
    else if (next === "flash") { s.scale = String(1 - b * 0.15); }
    else { s.filter = `brightness(${1 + b}) blur(${b * 6}px)`; }
  }
  const glitching = ((kind === "glitch" || kind === "glitch2") && a > 0.05) || ((next === "glitch" || next === "glitch2") && b > 0.05);
  const flash = kind === "flash" ? a : next === "flash" ? b : 0;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={s}>{children}</AbsoluteFill>
      {glitching ? new Array(9).fill(0).map((_, i) => <div key={i} style={{ position: "absolute", left: 0, right: 0, top: random("g" + i + f) * 1080, height: 4 + random("h" + i + f) * 46, background: i % 2 ? C.cyan : C.violet, opacity: 0.35, translate: `${(random("x" + i + f) - 0.5) * 500}px 0`, mixBlendMode: "screen" }} />) : null}
      {kind === "sweep" && a > 0.001 ? <div style={{ position: "absolute", top: -100, bottom: -100, width: 90, left: `${(1 - a) * 140 - 22}%`, rotate: "33deg", background: `linear-gradient(90deg, transparent, ${C.ice}, transparent)` }} /> : null}
      {kind === "iris" && a > 0.001 ? <div style={{ position: "absolute", left: 960 - (1 - a) * 1650, top: 540 - (1 - a) * 1650, width: (1 - a) * 3300, height: (1 - a) * 3300, borderRadius: "50%", border: `10px solid ${C.cyan}`, boxShadow: `0 0 60px ${C.cyan}` }} /> : null}
      {flash > 0 ? <AbsoluteFill style={{ background: C.ice, opacity: flash * 0.9 }} /> : null}
    </AbsoluteFill>
  );
};

export const Video: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <svg width="0" height="0"><filter id="mblur" x="-20%" width="140%"><feGaussianBlur stdDeviation="38 0" /></filter></svg>
      {SCENES.map((s, i) => {
        const Comp = map[s.id];
        return (
          <Sequence key={s.id} name={s.id} from={Math.round(STARTS[i] * fps)} durationInFrames={Math.round(s.dur * fps)}>
            <Shot kind={s.transition} next={SCENES[i + 1]?.transition} dur={s.dur}><Comp /></Shot>
          </Sequence>
        );
      })}
      <Audio src={staticFile("sfx.wav")} />
    </AbsoluteFill>
  );
};
