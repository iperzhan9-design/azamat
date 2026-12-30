import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, HEAD, back, cue, kf, p, useT } from "../lib/core";
import { Box, Cyl, Floor, Person, Ring, Screen, Stage, camAt, project, useCanvasTex, V3 } from "../lib/three";
import { Backdrop, Headline, Hud, Panel } from "../lib/hud";

const colors = ["#2b7bff", "#35e8ff", "#8b6bff", "#e8f4ff", "#ffc457", "#43f5a6"];

const Shelf: React.FC<{ pos: V3; k: number; rot?: number; seed: string }> = ({ pos, k, rot = 0, seed }) => (
  <group position={[pos[0], pos[1] - (1 - k) * 3, pos[2]]} rotation={[0, rot, 0]} scale={[1, Math.max(0.01, k), 1]}>
    {[-1.3, 1.3].map((x) => <Box key={x} s={[0.08, 2.1, 0.6]} p={[x, 1.05, 0]} c="#3a5a8c" />)}
    {[0.25, 0.9, 1.55, 2.1].map((y, r) => (
      <group key={y}>
        <Box s={[2.7, 0.07, 0.62]} p={[0, y, 0]} c="#24416e" />
        <Box s={[2.7, 0.025, 0.02]} p={[0, y - 0.02, 0.32]} c={C.cyan} glow={1.4} />
        {r < 3 ? new Array(6).fill(0).map((_, i) => {
          const h = 0.24 + random(seed + r + i) * 0.28;
          const c = colors[Math.floor(random(seed + "c" + r + i) * colors.length)];
          return i % 3 === 2
            ? <Cyl key={i} r={0.14} h={h} p={[-1.05 + i * 0.42, y + h / 2 + 0.04, 0]} c={c} />
            : <Box key={i} s={[0.3, h, 0.34]} p={[-1.05 + i * 0.42, y + h / 2 + 0.04, 0]} c={c} />;
        }) : null}
      </group>
    ))}
  </group>
);

export const Shop: React.FC = () => {
  const t = useT();
  const land = cue("shop", "land"), sh = cue("shop", "shelves"), pe = cue("shop", "people"), reg = cue("shop", "register"), sc = cue("shop", "scan");
  const cam = camAt([
    { t: 0, pos: [6, 17, 14], at: [0, 0, 0], fov: 34 },
    { t: 2.2, pos: [13, 10, 13], at: [0, -0.3, 0], fov: 34 },
    { t: 3.6, pos: [8, 6.5, 12], at: [0.5, -0.2, 0], fov: 34 },
    { t: 5.0, pos: [1.5, 3.6, 9], at: [2.2, 0.6, 1], fov: 34 },
    { t: 6.6, pos: [4, 2.6, 6], at: [2.8, 0.9, 1.4], fov: 36 },
  ], t);
  const sign = useCanvasTex(512, 128, (g) => {
    g.fillStyle = "#06183a"; g.fillRect(0, 0, 512, 128); g.strokeStyle = "#35e8ff"; g.lineWidth = 8; g.strokeRect(6, 6, 500, 116);
    g.fillStyle = "#dff6ff"; g.font = "800 72px Montserrat"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("ДҮКЕН", 256, 68);
  }, []);
  const k = (d: number) => p(t, sh + d, 0.8, back);
  const walk = (a: V3, b: V3, t0: number, d: number): V3 => { const q = p(t, t0, d, (x) => x); return [a[0] + (b[0] - a[0]) * q, 0, a[2] + (b[2] - a[2]) * q]; };
  const reg3 = project(cam, [3.2, 2.2, 1.6]);
  return (
    <AbsoluteFill>
      <Backdrop seed="shop" />
      <Stage cam={cam}>
        <Floor />
        <group position={[0, (1 - p(t, land, 0.45)) * 3, 0]}>
          <Box s={[10, 0.16, 7.4]} p={[0, 0.08, 0]} c="#142a52" />
          <Box s={[10, 3, 0.18]} p={[0, 1.6, -3.7]} c="#173260" />
          <Box s={[0.18, 3, 7.4]} p={[-5, 1.6, 0]} c="#132a55" />
          <Box s={[10, 0.05, 0.05]} p={[0, 3.12, -3.6]} c={C.cyan} glow={1.8} />
          <Box s={[0.05, 0.05, 7.4]} p={[-4.9, 3.12, 0]} c={C.blue} glow={1.8} />
          <mesh position={[0, 3.55, -3.55]} scale={p(t, land + 0.25, 0.5, back)}><planeGeometry args={[3.6, 0.9]} /><meshBasicMaterial map={sign} toneMapped={false} /></mesh>
        </group>
        <Shelf pos={[-3, 0.16, -3.2]} k={k(0)} seed="a" />
        <Shelf pos={[0.2, 0.16, -3.2]} k={k(0.15)} seed="b" />
        <Shelf pos={[-4.5, 0.16, 0]} k={k(0.3)} rot={Math.PI / 2} seed="c" />
        <Shelf pos={[-1.4, 0.16, -0.6]} k={k(0.45)} seed="d" />
        <group scale={p(t, 0.2, 0.6, back)}>
          <Box s={[2.4, 1, 0.9]} p={[3.2, 0.66, 1.6]} c="#20467d" />
          <Box s={[2.42, 0.06, 0.92]} p={[3.2, 1.19, 1.6]} c="#dff6ff" />
          <Box s={[2.4, 0.04, 0.02]} p={[3.2, 0.4, 2.07]} c={C.cyan} glow={2} />
          <Box s={[0.5, 0.18, 0.4]} p={[3.5, 1.3, 1.6]} c="#10213f" />
          <Screen p={[3.5, 1.65, 1.7]} w={0.66} h={0.45} rot={[-0.15, 0, 0]} variant={1} />
          <Box s={[0.72, 0.5, 0.05]} p={[3.5, 1.65, 1.66]} rot={[-0.15, 0, 0]} c="#0d1b33" />
          <Person p={[3.4, 0.16, 0.75]} shirt="#2b7bff" t={t} />
        </group>
        {t > pe ? (
          <>
            <Person p={walk([0, 0, 6], [2.9, 0, 2.6], pe, 2.4)} shirt="#8b6bff" t={t} walk={t < pe + 2.4} rot={Math.PI - 0.3} />
            <Person p={walk([-6, 0, 1.6], [-2.6, 0, 1.6], pe + 0.2, 3)} shirt="#43a0c8" t={t} walk={t < pe + 3.2} rot={Math.PI / 2} />
            <Person p={walk([3, 0, -2], [1.4, 0, 0.6], pe + 0.5, 4)} shirt="#d8ecff" t={t} walk={t < pe + 4.5} rot={-0.6} />
          </>
        ) : null}
        {t > sc ? <Ring p={[2.2, 0.2 + ((t - sc) % 1.2) * 1.8, 1.6]} r={1.3} o={0.7} /> : null}
      </Stage>
      {t > reg ? (
        <Panel style={{ left: reg3.x + 40, top: Math.max(100, reg3.y - 170), width: 340, height: 120, scale: String(p(t, reg, 0.5, back)) }} accent={C.green}>
          <div style={{ padding: "18px 24px", fontSize: 24, fontWeight: 700 }}>Касса · сатылым
            <div style={{ fontFamily: HEAD, fontSize: 40, color: C.green, marginTop: 4 }}>{Math.round(kf(t, [reg, reg + 1.4], [0, 24500])).toLocaleString("ru-RU")} ₸</div>
          </div>
        </Panel>
      ) : null}
      <Headline at={cue("shop", "title")} text="Сіз тауар сатасыз…" kicker="01 · ДҮКЕН" size={84} />
      <Hud label="STORE 3D" />
    </AbsoluteFill>
  );
};
