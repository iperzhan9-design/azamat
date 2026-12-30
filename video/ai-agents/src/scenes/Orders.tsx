import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, MONO, UI, back, cue, inOut, kf, p, useT } from "../lib/core";
import { Agent, Box, Cyl, Floor, Link, Ring, Stage, camAt, project } from "../lib/three";
import { Backdrop, Headline, Hud, Panel } from "../lib/hud";

const Rack: React.FC<{ x: number; z: number; seed: string; k: number }> = ({ x, z, seed, k }) => (
  <group position={[x, 0, z]} scale={[1, Math.max(0.01, k), 1]}>
    {[-1.1, 1.1].map((dx) => [-0.4, 0.4].map((dz) => <Box key={dx + "" + dz} s={[0.09, 3.2, 0.09]} p={[dx, 1.6, dz]} c="#2b7bff" />))}
    {[0.4, 1.4, 2.4].map((y, r) => (
      <group key={y}>
        <Box s={[2.3, 0.07, 0.9]} p={[0, y, 0]} c="#1f3d6d" />
        {[-0.7, 0, 0.7].map((bx, i) => random(seed + r + i) > 0.18 ? <Box key={i} s={[0.58, 0.55, 0.62]} p={[bx, y + 0.32, 0]} c={random(seed + "c" + r + i) > 0.5 ? "#b98a55" : "#9b7244"} /> : null)}
      </group>
    ))}
  </group>
);

const Truck: React.FC<{ x: number; z: number }> = ({ x, z }) => (
  <group position={[x, 0, z]}>
    <Box s={[2.6, 1.6, 1.5]} p={[0, 1.25, 0]} c="#dff0ff" />
    <Box s={[2.62, 0.12, 1.52]} p={[0, 1.15, 0]} c={C.cyan} glow={1.2} />
    <Box s={[0.95, 1.15, 1.45]} p={[1.85, 1.02, 0]} c="#2b7bff" />
    <Box s={[0.05, 0.5, 1.25]} p={[2.34, 1.25, 0]} c="#9fe8ff" glow={0.6} />
    {[-0.8, 0.3, 1.9].map((wx) => [-0.75, 0.75].map((wz) => <group key={wx + "" + wz} position={[wx, 0.38, wz]} rotation={[0, 0, -x * 2.6]}><Cyl r={0.38} h={0.25} rot={[Math.PI / 2, 0, 0]} c="#0b1222" /><Box s={[0.4, 0.07, 0.28]} c="#7fa6c9" /></group>))}
  </group>
);

const steps = ["Қабылданды", "Жиналды", "Тексерілді", "Қапталды", "Жолда"];

export const Orders: React.FC = () => {
  const t = useT();
  const arm = cue("orders", "arm"), pick = cue("orders", "pick"), conv = cue("orders", "conveyor"), scan = cue("orders", "scan"), pack = cue("orders", "pack"), truck = cue("orders", "truck"), sent = cue("orders", "sent");
  const cam = camAt([
    { t: 0, pos: [-16, 11, 17], at: [0, 1, 0], fov: 34 },
    { t: 1.8, pos: [-7, 3.6, 8], at: [-3.6, 1.2, 0], fov: 38 },
    { t: 3.2, pos: [-3.5, 4.2, 8.5], at: [-2.4, 1, 0.5], fov: 36 },
    { t: 5.2, pos: [3, 4.5, 9.5], at: [1.2, 0.8, 1], fov: 36 },
    { t: 6.4, pos: [8, 5.5, 13], at: [4.5, 0.6, 1], fov: 36 },
    { t: 8.4, pos: [6, 7, 16], at: [6, 0.4, 0], fov: 36 },
  ], t);
  // робот-рука: поворот к стеллажу → захват → к конвейеру
  const yaw = kf(t, [arm, pick, pick + 0.25, conv], [0.2, 1.75, 1.75, -0.45]);
  const shoulder = kf(t, [arm, pick - 0.3, pick, pick + 0.4, conv], [0.2, 0.5, 0.95, 0.35, 0.9]);
  const elbow = kf(t, [arm, pick, pick + 0.4, conv], [1.2, 1.0, 1.4, 1.25]);
  const bx = t < conv ? -3.2 : kf(t, [conv, pack, truck - 0.1, truck + 0.3], [-3.2, 1.6, 3.6, 4.6], inOut);
  const truckX = t < truck + 0.35 ? 6.1 : 6.1 + Math.pow(t - truck - 0.35, 2) * 2.2;
  const boxed = t >= pack;
  const step = [0.3, pick, scan, pack, truck].filter((s) => t >= s).length;
  const ag = project(cam, [0, 3.9, -0.6]);
  return (
    <AbsoluteFill>
      <Backdrop seed="ord" />
      <Stage cam={cam}>
        <Floor />
        {[-6, -3.2, -0.4, 2.4, 5.2].map((x, i) => <Rack key={x} x={x} z={-3.4} seed={"r" + i} k={p(t, 0.05 + i * 0.1, 0.7, back)} />)}
        <Rack x={-7.6} z={-0.6} seed="side" k={p(t, 0.5, 0.7, back)} />
        {/* конвейер */}
        <Box s={[7.2, 0.25, 1.1]} p={[0.2, 0.75, 1.4]} c="#172e56" />
        {[-3, -0.6, 1.8, 3.6].map((x) => <Box key={x} s={[0.15, 0.65, 0.9]} p={[x, 0.33, 1.4]} c="#24416e" />)}
        {new Array(22).fill(0).map((_, i) => <Cyl key={i} r={0.07} h={1} p={[-3.3 + ((i * 0.33 + (t > conv ? (t - conv) * 1.2 : 0)) % 7), 0.9, 1.4]} rot={[Math.PI / 2, 0, 0]} c="#5b86bd" seg={10} />)}
        <Box s={[7.2, 0.05, 0.05]} p={[0.2, 0.9, 1.98]} c={C.cyan} glow={2} />
        {/* рука */}
        <group position={[-3.7, 0, -0.3]}>
          <Cyl r={0.5} h={0.5} p={[0, 0.25, 0]} c="#27508f" />
          <group position={[0, 0.55, 0]} rotation={[0, yaw, 0]}>
            <group rotation={[0, 0, -shoulder]}>
              <Box s={[0.3, 1.7, 0.3]} p={[0, 0.85, 0]} c="#dff0ff" />
              <group position={[0, 1.7, 0]} rotation={[0, 0, -elbow]}>
                <Cyl r={0.24} h={0.42} rot={[Math.PI / 2, 0, 0]} c={C.cyan} glow={1} />
                <Box s={[0.22, 1.4, 0.22]} p={[0, 0.7, 0]} c="#2b7bff" />
                <group position={[0, 1.45, 0]}>
                  {[-1, 1].map((s) => <Box key={s} s={[0.08, 0.4, 0.14]} p={[s * (t > pick && t < conv ? 0.2 : 0.34), 0.15, 0]} c="#dff0ff" />)}
                  {t > pick && t < conv ? <Box s={[0.34, 0.34, 0.34]} p={[0, 0.25, 0]} c={C.violet} glow={0.5} /> : null}
                </group>
              </group>
            </group>
          </group>
        </group>
        {t >= conv && t < truck + 0.3 ? (
          <group position={[bx, 1.22, 1.4]}>
            {boxed
              ? <><Box s={[0.75, 0.6, 0.7]} c="#c39560" /><Box s={[0.77, 0.62, 0.14]} c={C.blue} glow={0.6} /></>
              : <Box s={[0.42, 0.42, 0.42]} c={C.violet} glow={0.5} />}
          </group>
        ) : null}
        {/* сканер */}
        <Box s={[0.1, 1.5, 0.1]} p={[0.2, 1.4, 0.75]} c="#35507c" /><Box s={[0.1, 1.5, 0.1]} p={[0.2, 1.4, 2.05]} c="#35507c" /><Box s={[0.3, 0.16, 1.45]} p={[0.2, 2.2, 1.4]} c="#35507c" />
        {t > scan - 0.1 && t < scan + 0.7 ? <mesh position={[0.2, 1.5, 1.4]}><boxGeometry args={[0.02, 1.4, 1.2]} /><meshBasicMaterial color={C.red} transparent opacity={0.55} /></mesh> : null}
        {boxed && t < pack + 0.6 ? <Ring p={[bx, 0.95, 1.4]} r={(t - pack) * 2.4} o={1 - (t - pack) / 0.6} /> : null}
        <Truck x={truckX} z={1.6} />
        <Agent p={[0, 3.6, -0.6]} t={t} k={p(t, 0.4, 0.6, back)} size={0.8} />
        <Link a={[0, 3.6, -0.6]} b={[-3.7, 1.4, -0.3]} k={p(t, arm - 0.4, 0.5)} t={t} lift={0.5} r={0.012} />
        <Link a={[0, 3.6, -0.6]} b={[0.2, 2.3, 1.4]} k={p(t, scan - 0.5, 0.5)} t={t} lift={0.3} r={0.012} />
        <Link a={[0, 3.6, -0.6]} b={[truckX, 2.1, 1.6]} k={t < sent ? p(t, truck - 0.3, 0.4) : 0} t={t} lift={0.8} r={0.012} />
      </Stage>
      <div style={{ position: "absolute", left: ag.x + 50, top: ag.y - 20, fontFamily: MONO, fontSize: 20, color: C.cyan, opacity: p(t, 0.8, 0.4) }}>ҚОЙМА АГЕНТІ</div>
      <Panel title="ТАПСЫРЫС #2047" style={{ left: 100, top: 100, width: 390, height: 370, translate: `${(1 - p(t, cue("orders", "order"), 0.6, back)) * -600}px 0` }}>
        <div style={{ padding: "16px 24px" }}>
          {steps.map((s, i) => {
            const on = i < step;
            return (
              <div key={s} style={{ display: "flex", alignItems: "center", gap: 16, height: 56, fontSize: 25, fontFamily: UI, color: on ? "white" : C.dim }}>
                <div style={{ width: 32, height: 32, borderRadius: 32, border: `2px solid ${on ? C.green : "#35507c"}`, background: on ? C.green : "transparent", color: "#04121f", textAlign: "center", lineHeight: "32px", fontWeight: 700 }}>{on ? "✓" : ""}</div>{s}
              </div>
            );
          })}
        </div>
      </Panel>
      <Headline at={cue("orders", "title")} text="Тапсырыстарды өңдейді" kicker="06 · ҚОЙМА" />
      <Hud label="WAREHOUSE" />
    </AbsoluteFill>
  );
};
