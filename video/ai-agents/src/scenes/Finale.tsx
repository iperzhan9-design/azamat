import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, HEAD, UI, back, cue, p, useT } from "../lib/core";
import { Agent, Box, Floor, Link, Ring, Stage, camAt, project, V3 } from "../lib/three";
import { Backdrop, Headline, Hud } from "../lib/hud";

const nodes = ["Дүкен", "Контент", "Клиенттер", "Қойма", "Сайт", "Құжаттар", "Оқу орталығы", "Турагенттік"];
const pos = (i: number): V3 => { const a = (i / nodes.length) * Math.PI * 2 + 0.2; return [Math.cos(a) * 7, 0, Math.sin(a) * 7]; };

export const Finale: React.FC = () => {
  const t = useT();
  const net = cue("finale", "net"), core = cue("finale", "core"), l1 = cue("finale", "line1"), l2 = cue("finale", "line2"), cta = cue("finale", "cta"), off = cue("finale", "off");
  const a = -0.5 + t * 0.14;
  const R = [6, 17, 21];
  const cam = camAt([
    { t: 0, pos: [Math.sin(a) * R[0], 3, Math.cos(a) * R[0]], at: [0, 2, 0], fov: 40 },
    { t: 2.4, pos: [Math.sin(a) * R[1], 12, Math.cos(a) * R[1]], at: [0, 0.6, 0], fov: 36 },
    { t: 7.4, pos: [Math.sin(a) * R[2], 15, Math.cos(a) * R[2]], at: [0, 0.4, 0], fov: 34 },
  ], t);
  const dim = p(t, l1 - 0.2, 0.6);
  return (
    <AbsoluteFill>
      <Backdrop seed="fin" />
      <Stage cam={cam}>
        <Floor />
        {nodes.map((n, i) => {
          const k = p(t, net - 0.9 + i * 0.12, 0.6, back);
          const q = pos(i);
          return (
            <group key={n} position={q} scale={Math.max(0.001, k)}>
              <Box s={[2.2, 0.3, 2.2]} p={[0, 0.15, 0]} c="#14336b" />
              {[0, 1, 2].map((j) => {
                const h = 0.6 + random(n + j) * 1.6;
                return <group key={j}><Box s={[0.55, h, 0.55]} p={[-0.6 + j * 0.6, 0.3 + h / 2, (j % 2) * 0.5 - 0.3]} c="#2453a0" glow={0.15} /><Box s={[0.57, 0.07, 0.57]} p={[-0.6 + j * 0.6, 0.3 + h, (j % 2) * 0.5 - 0.3]} c={C.cyan} glow={1.6} /></group>;
              })}
            </group>
          );
        })}
        {nodes.map((n, i) => <Link key={n} a={[0, 2.6, 0]} b={[pos(i)[0], 1.2, pos(i)[2]]} k={p(t, net + i * 0.1, 0.7)} t={t + i * 0.13} lift={1.8} r={0.03} />)}
        <Agent p={[0, 2.6, 0]} t={t * 1.3} size={1.9 * (1 + 0.15 * p(t, core, 0.4, back))} />
        {[0, 1, 2].map((i) => { const k = ((t - core) * 0.7 + i / 3) % 1; return t > core ? <Ring key={i} p={[0, 0.08, 0]} r={1 + k * 9} o={(1 - k) * 0.7} /> : null; })}
      </Stage>
      {nodes.map((n, i) => {
        const q = project(cam, [pos(i)[0], 3, pos(i)[2]]);
        return <div key={n} style={{ position: "absolute", left: q.x - 110, top: q.y - 20, width: 220, textAlign: "center", fontFamily: UI, fontWeight: 700, fontSize: 24, color: "white", textShadow: `0 0 12px ${C.blue}, 0 2px 6px #000`, opacity: p(t, net + 0.3 + i * 0.1, 0.4) * (1 - dim) }}>{n}</div>;
      })}
      <AbsoluteFill style={{ background: "radial-gradient(1200px 560px at 50% 50%, rgba(2,8,20,0.9), rgba(2,8,20,0.35))", opacity: dim }} />
      <Headline at={l1} text="Сіз басқарасыз." size={112} top={250} center />
      {t > l2 ? <div style={{ position: "absolute", top: 450, width: "100%", textAlign: "center", fontFamily: HEAD, fontWeight: 800, fontSize: 112, color: C.cyan, textShadow: `0 0 50px ${C.blue}`, scale: String(1.6 - 0.6 * p(t, l2, 0.4, back)), opacity: p(t, l2, 0.2) }}>Агенттер орындайды.</div> : null}
      {t > cta ? (
        <div style={{ position: "absolute", top: 730, width: "100%", display: "flex", justifyContent: "center", scale: String(p(t, cta, 0.5, back)) }}>
          <div style={{ fontFamily: UI, fontWeight: 700, fontSize: 40, color: "white", padding: "22px 46px", borderRadius: 60, border: `2px solid ${C.cyan}`, background: "rgba(10,40,90,0.9)", boxShadow: `0 0 ${30 + Math.sin(t * 9) * 15}px ${C.cyan}88` }}>
            Қай жұмысты бірінші тапсырар едіңіз? Комментке жазыңыз ↓
          </div>
        </div>
      ) : null}
      <Hud label="NETWORK" />
      {t > off ? (
        <AbsoluteFill>
          <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 540 * p(t, off, 0.35), background: "black" }} />
          <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 540 * p(t, off, 0.35), background: "black" }} />
          <div style={{ position: "absolute", top: 538, height: 4, left: 960 * p(t, off + 0.25, 0.2), right: 960 * p(t, off + 0.25, 0.2), background: C.cyan, boxShadow: `0 0 30px ${C.cyan}` }} />
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};
