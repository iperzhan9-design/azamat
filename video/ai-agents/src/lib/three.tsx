import React, { useLayoutEffect, useMemo } from "react";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { random, useVideoConfig } from "remotion";
import { C, clamp01, inOut } from "./core";

export type V3 = [number, number, number];
export type Key = { t: number; pos: V3; at: V3; fov?: number };

export const camAt = (keys: Key[], t: number): Required<Key> => {
  let i = 0;
  while (i < keys.length - 2 && t > keys[i + 1].t) i++;
  const a = keys[i], b = keys[i + 1];
  const k = inOut(clamp01((t - a.t) / (b.t - a.t)));
  const mix = (u: V3, v: V3): V3 => [u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k, u[2] + (v[2] - u[2]) * k];
  return { t, pos: mix(a.pos, b.pos), at: mix(a.at, b.at), fov: (a.fov ?? 32) + ((b.fov ?? 32) - (a.fov ?? 32)) * k };
};

/** Проекция 3D-точки в пиксели кадра, чтобы HTML-подписи сидели на объектах */
export const project = (cam: Required<Key>, point: V3, w = 1920, h = 1080) => {
  const c = new THREE.PerspectiveCamera(cam.fov, w / h, 0.1, 200);
  c.position.set(...cam.pos); c.lookAt(...cam.at); c.updateMatrixWorld();
  const v = new THREE.Vector3(...point).project(c);
  return { x: (v.x * 0.5 + 0.5) * w, y: (-v.y * 0.5 + 0.5) * h };
};

const Rig: React.FC<{ cam: Required<Key> }> = ({ cam }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  useLayoutEffect(() => {
    camera.position.set(...cam.pos); camera.lookAt(...cam.at); camera.fov = cam.fov; camera.updateProjectionMatrix();
  });
  return null;
};

export const Stage: React.FC<{ cam: Required<Key>; children: React.ReactNode }> = ({ cam, children }) => {
  const { width, height } = useVideoConfig();
  return (
    <ThreeCanvas width={width} height={height} shadows="percentage" camera={{ fov: cam.fov, position: cam.pos, near: 0.1, far: 200 }} style={{ position: "absolute" }}>
      <Rig cam={cam} />
      <fog attach="fog" args={[C.bg, 28, 70]} />
      <hemisphereLight args={["#9fd0ff", "#0a1024", 1.1]} />
      <directionalLight position={[7, 13, 6]} intensity={2.2} color="#e8f4ff" castShadow shadow-mapSize={[1024, 1024]}
        shadow-camera-left={-14} shadow-camera-right={14} shadow-camera-top={14} shadow-camera-bottom={-14} shadow-bias={-0.0005} />
      <pointLight position={[-7, 4, 3]} intensity={60} color={C.blue} />
      <pointLight position={[7, 3, -5]} intensity={45} color={C.cyan} />
      {children}
    </ThreeCanvas>
  );
};

const geoCache = new Map<string, THREE.BufferGeometry>();
const rbox = (w: number, h: number, d: number, r: number) => {
  const key = [w, h, d, r].join();
  if (!geoCache.has(key)) geoCache.set(key, new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.05, h / 2.05, d / 2.05)));
  return geoCache.get(key)!;
};

export const Box: React.FC<{ s: V3; p?: V3; c: string; glow?: number; r?: number; rot?: V3; o?: number; metal?: number }> = ({ s, p = [0, 0, 0], c, glow = 0, r = 0.05, rot, o = 1, metal = 0.15 }) => (
  <mesh position={p} rotation={rot} castShadow={o > 0.9} receiveShadow geometry={rbox(s[0], s[1], s[2], r)}>
    <meshStandardMaterial color={c} emissive={c} emissiveIntensity={glow} roughness={0.45} metalness={metal} transparent={o < 1} opacity={o} />
  </mesh>
);
export const Cyl: React.FC<{ r: number; h: number; p?: V3; c: string; glow?: number; rot?: V3; o?: number; seg?: number }> = ({ r, h, p = [0, 0, 0], c, glow = 0, rot, o = 1, seg = 24 }) => (
  <mesh position={p} rotation={rot} castShadow={o > 0.9} receiveShadow>
    <cylinderGeometry args={[r, r, h, seg]} />
    <meshStandardMaterial color={c} emissive={c} emissiveIntensity={glow} roughness={0.4} metalness={0.3} transparent={o < 1} opacity={o} />
  </mesh>
);
export const Ball: React.FC<{ r: number; p?: V3; c: string; glow?: number; o?: number }> = ({ r, p = [0, 0, 0], c, glow = 0, o = 1 }) => (
  <mesh position={p} castShadow={o > 0.9}>
    <sphereGeometry args={[r, 24, 18]} />
    <meshStandardMaterial color={c} emissive={c} emissiveIntensity={glow} roughness={0.45} transparent={o < 1} opacity={o} />
  </mesh>
);

export const Floor: React.FC<{ size?: number; y?: number }> = ({ size = 70, y = 0 }) => (
  <group position={[0, y, 0]}>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={[size, size]} />
      <meshStandardMaterial color="#0b1a36" roughness={0.75} metalness={0.25} />
    </mesh>
    <gridHelper args={[size, size / 1.5, "#1d4f8f", "#12305c"]} position={[0, 0.005, 0]} />
  </group>
);

export const Person: React.FC<{ p: V3; shirt: string; t: number; walk?: boolean; sit?: boolean; o?: number; rot?: number }> = ({ p, shirt, t, walk, sit, o = 1, rot = 0 }) => {
  const sw = walk ? Math.sin(t * 8 + p[0]) * 0.5 : 0;
  const bob = walk ? Math.abs(Math.sin(t * 8 + p[0])) * 0.06 : Math.sin(t * 2 + p[0]) * 0.015;
  return (
    <group position={[p[0], p[1] + bob - (sit ? 0.25 : 0), p[2]]} rotation={[0, rot, 0]}>
      {[-0.13, 0.13].map((x, i) => (
        <group key={i} position={[x, 0.6, 0]} rotation={[sit ? -1.4 : sw * (i ? -1 : 1), 0, 0]}>
          <Box s={[0.18, 0.6, 0.2]} p={[0, -0.3, 0]} c="#1b2b4d" o={o} />
        </group>
      ))}
      <Box s={[0.52, 0.66, 0.32]} p={[0, 0.93, 0]} c={shirt} r={0.14} o={o} />
      {[-0.34, 0.34].map((x, i) => (
        <group key={i} position={[x, 1.18, 0]} rotation={[sit ? -0.9 + Math.sin(t * 14 + i * 2) * 0.08 : -sw * (i ? -1 : 1), 0, 0]}>
          <Box s={[0.14, 0.55, 0.16]} p={[0, -0.25, 0]} c={shirt} r={0.07} o={o} />
        </group>
      ))}
      <Ball r={0.21} p={[0, 1.5, 0]} c="#e7b894" o={o} />
      <Box s={[0.42, 0.14, 0.42]} p={[0, 1.67, -0.02]} c="#241a1c" r={0.07} o={o} />
    </group>
  );
};

/** Текстура экрана / вывески, рисуется на canvas */
export const useCanvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, deps: unknown[]) =>
  useMemo(() => {
    const el = document.createElement("canvas"); el.width = w; el.height = h;
    draw(el.getContext("2d")!);
    const tex = new THREE.CanvasTexture(el); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    return tex;
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps

export const Screen: React.FC<{ p: V3; w: number; h: number; rot?: V3; variant: number }> = ({ p, w, h, rot, variant }) => {
  const tex = useCanvasTex(256, 160, (g) => {
    g.fillStyle = "#08234a"; g.fillRect(0, 0, 256, 160);
    g.fillStyle = "#35e8ff"; g.fillRect(12, 12, 90, 10);
    for (let i = 0; i < 9; i++) {
      g.fillStyle = i % 3 === 0 ? "#2b7bff" : "#7fc8ff";
      if (variant % 3 === 0) g.fillRect(16 + i * 26, 140 - 20 - random(variant + "s" + i) * 90, 18, 20 + random(variant + "s" + i) * 90);
      else if (variant % 3 === 1) g.fillRect(12 + (i % 3) * 80, 34 + Math.floor(i / 3) * 40, 72, 32);
      else g.fillRect(12, 34 + i * 13, 60 + random(variant + "s" + i) * 170, 7);
    }
  }, [variant]);
  return (
    <mesh position={p} rotation={rot}>
      <planeGeometry args={[w, h]} />
      <meshBasicMaterial map={tex} toneMapped={false} />
    </mesh>
  );
};

/** Светящаяся связь с бегущими импульсами */
export const Link: React.FC<{ a: V3; b: V3; k: number; t: number; color?: string; lift?: number; r?: number }> = ({ a, b, k, t, color = C.cyan, lift = 1.2, r = 0.025 }) => {
  const curve = useMemo(() => new THREE.QuadraticBezierCurve3(new THREE.Vector3(...a), new THREE.Vector3((a[0] + b[0]) / 2, Math.max(a[1], b[1]) + lift, (a[2] + b[2]) / 2), new THREE.Vector3(...b)),
    [a[0], a[1], a[2], b[0], b[1], b[2], lift]); // eslint-disable-line react-hooks/exhaustive-deps
  const geo = useMemo(() => new THREE.TubeGeometry(curve, 48, r, 8), [curve, r]);
  if (k <= 0) return null;
  geo.setDrawRange(0, Math.floor(48 * clamp01(k)) * 8 * 6);
  return (
    <group>
      <mesh geometry={geo}><meshBasicMaterial color={color} toneMapped={false} /></mesh>
      {k > 0.98 ? [0, 0.33, 0.66].map((o) => {
        const q = curve.getPoint((t * 0.7 + o) % 1);
        return (
          <group key={o} position={q}>
            <mesh><sphereGeometry args={[r * 3.2, 12, 10]} /><meshBasicMaterial color="#ffffff" toneMapped={false} /></mesh>
            <mesh><sphereGeometry args={[r * 8, 12, 10]} /><meshBasicMaterial color={color} transparent opacity={0.25} depthWrite={false} blending={THREE.AdditiveBlending} /></mesh>
          </group>
        );
      }) : null}
    </group>
  );
};

export const Ring: React.FC<{ p: V3; r: number; c?: string; rot?: V3; o?: number; tube?: number; arc?: number }> = ({ p, r, c = C.cyan, rot = [Math.PI / 2, 0, 0], o = 1, tube = 0.025, arc = Math.PI * 2 }) => (
  <mesh position={p} rotation={rot}>
    <torusGeometry args={[r, tube, 8, 64, arc]} />
    <meshBasicMaterial color={c} transparent opacity={o} toneMapped={false} />
  </mesh>
);

/** ИИ-агент: ядро, оболочка, орбиты, луч */
export const Agent: React.FC<{ p: V3; t: number; k?: number; c?: string; size?: number; beam?: boolean }> = ({ p, t, k = 1, c = C.cyan, size = 1, beam = true }) => {
  if (k <= 0) return null;
  return (
    <group position={[p[0], p[1] + Math.sin(t * 2.2 + p[0]) * 0.08, p[2]]} scale={k * size}>
      <mesh rotation={[t * 0.8, t, 0]}><icosahedronGeometry args={[0.36, 0]} /><meshStandardMaterial color={c} emissive={c} emissiveIntensity={1.3} flatShading /></mesh>
      <mesh rotation={[-t * 0.5, -t * 0.7, 0]}><icosahedronGeometry args={[0.62, 1]} /><meshBasicMaterial color={c} wireframe transparent opacity={0.4} /></mesh>
      <Ring p={[0, 0, 0]} r={0.85} c={c} rot={[1.2, t * 1.4, 0]} tube={0.015} />
      <Ring p={[0, 0, 0]} r={0.98} c={C.blue} rot={[1.9, -t, 0.4]} tube={0.012} />
      <mesh><sphereGeometry args={[0.75, 20, 16]} /><meshBasicMaterial color={c} transparent opacity={0.1} depthWrite={false} blending={THREE.AdditiveBlending} /></mesh>
      {beam ? <mesh position={[0, -1.2, 0]}><cylinderGeometry args={[0.1, 0.55, 2, 24, 1, true]} /><meshBasicMaterial color={c} transparent opacity={0.12} side={THREE.DoubleSide} depthWrite={false} blending={THREE.AdditiveBlending} /></mesh> : null}
    </group>
  );
};
