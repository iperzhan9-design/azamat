import React from "react";
import * as THREE from "three";
import { AbsoluteFill, random } from "remotion";
import { C, HEAD, MONO, cue, p, useT, back, inOut } from "../lib/core";
import { Agent, Ring, Stage, camAt } from "../lib/three";
import { Backdrop, Hud, Panel } from "../lib/hud";

const Swarm: React.FC<{ t: number; k: number }> = ({ t, k }) => (
  <>
    {new Array(260).fill(0).map((_, i) => {
      const a = random("a" + i) * 6.28 + t * (0.3 + random("v" + i) * 0.6);
      const r = 1.7 + random("r" + i) * 2.4 + (1 - k) * 14;
      const y = (random("y" + i) - 0.5) * 3 * (1 + (1 - k) * 3);
      return (
        <mesh key={i} position={[Math.cos(a) * r, y + 1, Math.sin(a) * r]} scale={0.015 + random("s" + i) * 0.035}>
          <boxGeometry args={[1, 1, 1]} />
          <meshBasicMaterial color={i % 3 ? C.cyan : C.blue} toneMapped={false} blending={THREE.AdditiveBlending} />
        </mesh>
      );
    })}
  </>
);

const Big: React.FC<{ children: string; at: number; size: number; color?: string; y: number }> = ({ children, at, size, color = "white", y }) => {
  const t = useT();
  const k = p(t, at, 0.45, back);
  if (t < at) return null;
  return (
    <div style={{ position: "absolute", top: y, left: 0, right: 0, textAlign: "center", fontFamily: HEAD, fontWeight: 800, fontSize: size, color, scale: String(1.5 - 0.5 * k), opacity: Math.min(1, k), filter: `blur(${(1 - p(t, at, 0.3)) * 18}px)`, textShadow: `0 0 40px ${C.blue}, 0 6px 30px #000` }}>{children}</div>
  );
};

export const Hook: React.FC = () => {
  const t = useT();
  const title = cue("hook", "title");
  const cam = camAt([
    { t: 0, pos: [0, 1.2, 4], at: [0, 1, 0], fov: 50 },
    { t: title, pos: [3.5, 2.5, 9], at: [0, 1, 0], fov: 40 },
    { t: 4.6, pos: [-2, 2, 11], at: [0, 1, 0], fov: 36 },
  ], t);
  const gather = p(t, 0.1, 1.6, inOut);
  const phase2 = t >= title;
  return (
    <AbsoluteFill>
      <Backdrop seed="hook" />
      <Stage cam={cam}>
        <Swarm t={t} k={gather} />
        <Agent p={[0, 1, 0]} t={t * 1.5} k={p(t, 0.4, 0.9, back)} size={phase2 ? 1.25 : 1} beam={false} />
        {[2.1, 2.7, 3.4].map((r, i) => <Ring key={r} p={[0, 1, 0]} r={r * p(t, 0.5 + i * 0.2, 1)} rot={[1.35 + i * 0.12, t * 0.3 * (i + 1), 0]} o={0.35} tube={0.012} />)}
      </Stage>
      <AbsoluteFill style={{ background: "radial-gradient(900px 420px at 50% 50%, rgba(2,8,20,0.72), transparent)" }} />
      {!phase2 ? (
        <>
          <div style={{ position: "absolute", top: 150, width: "100%", textAlign: "center", fontFamily: MONO, fontSize: 64, color: C.cyan, letterSpacing: 10, opacity: p(t, cue("hook", "clock"), 0.2) }}>
            03:14<span style={{ opacity: Math.sin(t * 12) > 0 ? 1 : 0.25 }}>▮</span>
          </div>
          <Big at={cue("hook", "line1")} size={92} y={300}>Сіз ұйықтап жатырсыз.</Big>
          <Big at={cue("hook", "line2")} size={78} y={640} color={C.cyan}>Ал кәсібіңіз жұмыс істеп жатыр.</Big>
          <Panel style={{ right: 130, top: 440, width: 430, height: 118, translate: `${(1 - p(t, cue("hook", "order"), 0.5, back)) * 700}px 0` }} accent={C.green}>
            <div style={{ padding: "22px 28px", fontSize: 30, fontWeight: 700 }}>✓ Жаңа тапсырыс<div style={{ fontSize: 22, color: C.dim, fontWeight: 500, marginTop: 6 }}>ИИ агенті қабылдады</div></div>
          </Panel>
        </>
      ) : (
        <>
          <Big at={title} size={150} y={230} color={C.cyan}>ИИ АГЕНТТЕРІ</Big>
          <Big at={title + 0.18} size={82} y={450}>КӘСІПТІ ҚАЛАЙ</Big>
          <Big at={title + 0.34} size={82} y={560}>АВТОМАТТАНДЫРАДЫ?</Big>
        </>
      )}
      <Hud label="SYSTEM BOOT" />
    </AbsoluteFill>
  );
};
