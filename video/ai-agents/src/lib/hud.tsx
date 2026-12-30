import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, HEAD, MONO, UI, back, clamp01, p, useT } from "./core";

/** Фон: сетка, свечение, частицы с параллаксом */
export const Backdrop: React.FC<{ hue?: string; seed?: string }> = ({ hue = C.blue, seed = "a" }) => {
  const t = useT();
  return (
    <AbsoluteFill style={{ background: C.bg, overflow: "hidden" }}>
      <AbsoluteFill style={{ background: `radial-gradient(1100px 700px at ${50 + Math.sin(t * 0.4) * 14}% 38%, ${hue}55, transparent 70%)` }} />
      <div style={{ position: "absolute", left: -960, right: -960, top: 560, height: 1200, transformOrigin: "50% 0", transform: "perspective(700px) rotateX(66deg)",
        backgroundImage: `linear-gradient(${C.line} 2px, transparent 2px), linear-gradient(90deg, ${C.line} 2px, transparent 2px)`,
        backgroundSize: "110px 110px", backgroundPosition: `0 ${t * 70}px`, opacity: 0.45,
        maskImage: "linear-gradient(transparent, black 35%, transparent 90%)" }} />
      <Dust seed={seed} />
    </AbsoluteFill>
  );
};

export const Dust: React.FC<{ n?: number; seed?: string }> = ({ n = 90, seed = "d" }) => {
  const t = useT();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {new Array(n).fill(0).map((_, i) => {
        const z = random(seed + i + "z");
        const x = (random(seed + i + "x") * 1920 + t * (10 + z * 45)) % 1920;
        const y = (random(seed + i + "y") * 1080 - t * (14 + z * 50) + 4000) % 1080;
        const s = 1.5 + z * z * 6;
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: s, height: s, borderRadius: s, background: C.cyan, opacity: 0.15 + z * 0.5, boxShadow: `0 0 ${s * 3}px ${C.cyan}` }} />;
      })}
    </AbsoluteFill>
  );
};

/** Заголовок сцены: слова выезжают из маски, по ним проходит блик */
export const Headline: React.FC<{ text: string; at: number; kicker?: string; size?: number; top?: number; center?: boolean }> = ({ text, at, kicker, size = 68, top, center }) => {
  const t = useT();
  if (t < at - 0.05) return null;
  const words = text.split(" ");
  const sweep = p(t, at + 0.5, 1.1);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 0, right: 0, height: 360, ...(top === undefined ? { bottom: 0, background: "linear-gradient(transparent, rgba(2,6,16,0.92))" } : { top: 0, background: "linear-gradient(rgba(2,6,16,0.9), transparent)" }), opacity: p(t, at, 0.5) }} />
      <div style={{ position: "absolute", left: 100, right: 100, textAlign: center ? "center" : "left", ...(top === undefined ? { bottom: 70 } : { top }) }}>
        {kicker ? (
          <div style={{ fontFamily: MONO, fontSize: 24, color: C.cyan, letterSpacing: 6, marginBottom: 14, opacity: p(t, at, 0.4), translate: `${(1 - p(t, at, 0.5)) * -40}px 0` }}>{kicker}</div>
        ) : null}
        <div style={{ fontFamily: HEAD, fontWeight: 800, fontSize: size, lineHeight: 1.18, color: "white" }}>
          {words.map((w, i) => {
            const k = p(t, at + i * 0.08, 0.6, back);
            return (
              <span key={i} style={{ display: "inline-block", overflow: "hidden", verticalAlign: "bottom", marginRight: size * 0.26, padding: "6px 2px" }}>
                <span style={{ display: "inline-block", translate: `0 ${(1 - k) * 110}%`, textShadow: `0 0 30px ${C.blue}` }}>{w}</span>
              </span>
            );
          })}
        </div>
        <div style={{ height: 6, width: 420 * p(t, at + 0.25, 0.7), background: `linear-gradient(90deg, ${C.cyan}, ${C.blue}, transparent)`, borderRadius: 3, marginTop: 10, marginLeft: center ? "auto" : 0, marginRight: center ? "auto" : 0, position: "relative", overflow: "hidden" }}>
          <div style={{ position: "absolute", left: `${sweep * 130 - 30}%`, width: "30%", top: 0, bottom: 0, background: "white" }} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Panel: React.FC<{ style?: React.CSSProperties; title?: string; children?: React.ReactNode; accent?: string }> = ({ style, title, children, accent = C.cyan }) => (
  <div style={{ position: "absolute", background: C.panel, border: `1.5px solid ${accent}66`, borderRadius: 18, boxShadow: `0 30px 80px rgba(0,0,0,0.55), 0 0 40px ${accent}33, inset 0 0 30px ${accent}14`, overflow: "hidden", fontFamily: UI, color: C.ice, ...style }}>
    {title ? (
      <div style={{ height: 46, display: "flex", alignItems: "center", gap: 10, padding: "0 18px", borderBottom: `1px solid ${accent}44`, fontFamily: MONO, fontSize: 18, color: accent }}>
        <span style={{ width: 10, height: 10, borderRadius: 9, background: accent, boxShadow: `0 0 12px ${accent}` }} />{title}
      </div>
    ) : null}
    {children}
  </div>
);

/** Курсор: идёт по точкам [t,x,y] и кликает */
export const Cursor: React.FC<{ path: [number, number, number][]; clicks: number[] }> = ({ path, clicks }) => {
  const t = useT();
  if (t < path[0][0]) return null;
  let x = path[0][1], y = path[0][2];
  for (let i = 1; i < path.length; i++) {
    const [ta, xa, ya] = path[i - 1], [tb, xb, yb] = path[i];
    if (t >= ta) { const k = p(t, ta, tb - ta); x = xa + (xb - xa) * k; y = ya + (yb - ya) * k - Math.sin(k * Math.PI) * 40; }
  }
  const c = clicks.find((ct) => t >= ct && t < ct + 0.5);
  const press = c !== undefined && t < c + 0.14 ? 0.82 : 1;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {c !== undefined ? [0, 0.1].map((d) => { const k = clamp01((t - c - d) / 0.4); return <div key={d} style={{ position: "absolute", left: x - 60 * k, top: y - 60 * k, width: 120 * k, height: 120 * k, borderRadius: 999, border: `3px solid ${C.cyan}`, opacity: 1 - k }} />; }) : null}
      <svg style={{ position: "absolute", left: x, top: y, scale: String(press), filter: "drop-shadow(0 6px 10px rgba(0,0,0,.6))" }} width="44" height="54" viewBox="0 0 22 27"><path d="M1 1 L1 21 L6.5 16.5 L10 25 L14 23.3 L10.6 15.2 L18 14.8 Z" fill="white" stroke="#062a55" strokeWidth="1.6" /></svg>
    </AbsoluteFill>
  );
};

export const typed = (s: string, t: number, at: number, cps = 30) => s.slice(0, Math.max(0, Math.floor((t - at) * cps)));

/** Угловые рамки HUD и телеметрия */
export const Hud: React.FC<{ label: string }> = ({ label }) => {
  const t = useT();
  const corner = (s: React.CSSProperties) => <div style={{ position: "absolute", width: 56, height: 56, borderColor: C.cyan, borderStyle: "solid", opacity: 0.6, ...s }} />;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ boxShadow: "inset 0 0 220px rgba(0,0,0,0.75)" }} />
      {corner({ left: 36, top: 36, borderWidth: "3px 0 0 3px" })}{corner({ right: 36, top: 36, borderWidth: "3px 3px 0 0" })}
      {corner({ left: 36, bottom: 36, borderWidth: "0 0 3px 3px" })}{corner({ right: 36, bottom: 36, borderWidth: "0 3px 3px 0" })}
      <div style={{ position: "absolute", right: 110, top: 52, fontFamily: MONO, fontSize: 18, color: C.cyan, opacity: 0.75, letterSpacing: 3 }}>
        {label} · {(t * 100).toFixed(0).padStart(4, "0")}
      </div>
    </AbsoluteFill>
  );
};
