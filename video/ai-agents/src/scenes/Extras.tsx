import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, HEAD, MONO, UI, back, clamp01, cue, inOut, p, useT } from "../lib/core";
import { Backdrop, Hud, typed } from "../lib/hud";
import { AgentIcon } from "../lib/art";

/* Изометрия: (x, y, z) → экран */
const iso = (x: number, y: number, z = 0): [number, number] => [960 + (x - y) * 0.866, 460 + (x + y) * 0.5 - z];
const pts = (a: [number, number][]) => a.map((q) => q.join(",")).join(" ");
const Cube: React.FC<{ x: number; y: number; z?: number; w: number; d: number; h: number; c?: string; o?: number }> = ({ x, y, z = 0, w, d, h, c = "#2b7bff", o = 1 }) => (
  <g opacity={o}>
    <polygon points={pts([iso(x, y + d, z), iso(x + w, y + d, z), iso(x + w, y + d, z + h), iso(x, y + d, z + h)])} fill={c} style={{ filter: "brightness(0.65)" }} />
    <polygon points={pts([iso(x + w, y, z), iso(x + w, y + d, z), iso(x + w, y + d, z + h), iso(x + w, y, z + h)])} fill={c} style={{ filter: "brightness(0.42)" }} />
    <polygon points={pts([iso(x, y, z + h), iso(x + w, y, z + h), iso(x + w, y + d, z + h), iso(x, y + d, z + h)])} fill={c} stroke="#bff4ff" strokeWidth="1.5" />
  </g>
);
const Tag: React.FC<{ x: number; y: number; children: React.ReactNode; k: number; c?: string }> = ({ x, y, children, k, c = C.cyan }) => (
  <div style={{ position: "absolute", left: x, top: y, scale: String(k), opacity: clamp01(k), fontFamily: UI, fontWeight: 700, fontSize: 26, color: "white", background: "rgba(6,18,40,.92)", border: `2px solid ${c}`, borderRadius: 14, padding: "12px 22px", boxShadow: `0 0 28px ${c}55`, whiteSpace: "nowrap" }}>{children}</div>
);
type S = { t: number };

const Edu: React.FC<S> = ({ t }) => (
  <>
    <svg width="1920" height="1080">
      <Cube x={-380} y={-230} w={760} d={460} h={24} c="#17356f" />
      {[0, 1, 2].map((r) => [0, 1, 2, 3].map((c) => { const k = p(t, 0.05 + (r + c) * 0.06, 0.4, back); return <g key={r + "" + c}><Cube x={-300 + c * 165} y={-150 + r * 130} z={24} w={90} d={60} h={30 * k} c="#2453a0" /><Cube x={-285 + c * 165} y={-150 + r * 130} z={24 + 30 * k} w={60} d={10} h={45 * k} c={t > 0.6 + (r + c) * 0.08 ? "#35e8ff" : "#1b2b4d"} /></g>; }))}
    </svg>
    <div style={{ position: "absolute", left: 760, top: 130, width: 400, height: 170, borderRadius: 16, border: `2px solid ${C.cyan}`, background: "#0a1c3c", translate: `0 ${Math.sin(t * 5) * 8}px` }}>
      <svg width="400" height="170"><polygon points="175,45 175,125 245,85" fill={C.cyan} /><rect x="30" y="145" width={340 * clamp01(t / 1.4)} height="8" fill={C.green} /></svg>
    </div>
    <Tag x={1330} y={340} k={p(t, 0.45, 0.4, back)}>Үй тапсырмасы тексерілді ✓</Tag>
    <Tag x={250} y={420} k={p(t, 0.75, 0.4, back)} c={C.green}>Сабақ кестесі жіберілді</Tag>
  </>
);
const Estate: React.FC<S> = ({ t }) => (
  <>
    <svg width="1920" height="1080">
      <Cube x={-400} y={-260} w={800} d={520} h={20} c="#17356f" />
      {[[-300, -180, 190], [-40, -200, 250], [200, -90, 145]].map(([x, y, h], i) => {
        const hh = h * p(t, i * 0.12, 0.8, back);
        return <g key={i}><Cube x={x} y={y} z={20} w={150} d={150} h={hh} c={i === 1 ? "#19b8c9" : "#2b5fc0"} />{[1, 2, 3, 4, 5].map((f) => f * 48 < hh ? <polyline key={f} points={pts([iso(x + 10, y + 150, 20 + f * 48), iso(x + 140, y + 150, 20 + f * 48)])} stroke="#dff6ff" strokeWidth="9" strokeDasharray="18 14" fill="none" /> : null)}</g>;
      })}
    </svg>
    <Tag x={1270} y={260} k={p(t, 0.4, 0.4, back)}>Клиент: «2 бөлмелі пәтер керек»</Tag>
    <Tag x={1330} y={380} k={p(t, 0.8, 0.4, back)} c={C.green}>3 нұсқа жіберілді ✓</Tag>
    <Tag x={290} y={330} k={p(t, 1.0, 0.35, back)} c={C.amber}>Көрсетілім: сенбі, 11:00</Tag>
  </>
);
const Travel: React.FC<S> = ({ t }) => {
  const k = inOut(clamp01(t / 1.25));
  const x = 640 + 640 * k, y = 560 - Math.sin(k * Math.PI) * 340;
  return (
    <>
      <svg width="1920" height="1080">
        <circle cx="960" cy="470" r="310" fill="#0c2a5c" stroke={C.cyan} strokeWidth="3" />
        {[0, 1, 2, 3, 4, 5].map((i) => <ellipse key={i} cx="960" cy="470" rx={Math.abs(Math.cos(t * 0.9 + i * 0.52)) * 310} ry="310" fill="none" stroke="#2b7bff" strokeWidth="2" />)}
        {[-200, -100, 0, 100, 200].map((dy) => <line key={dy} x1={960 - Math.sqrt(310 * 310 - dy * dy)} x2={960 + Math.sqrt(310 * 310 - dy * dy)} y1={470 + dy} y2={470 + dy} stroke="#2b7bff" strokeWidth="2" />)}
        <path d="M640 560 Q960 -120 1280 560" fill="none" stroke={C.amber} strokeWidth="5" strokeDasharray="16 12" pathLength={undefined} />
        <g transform={`translate(${x} ${y}) rotate(${-40 + k * 80})`}><path d="M-40 -6 L18 -6 L40 0 L18 6 L-40 6 Z M-6 -6 L-24 -40 L-10 -40 L14 -6 Z M-6 6 L-24 40 L-10 40 L14 6 Z M-40 -6 L-50 -22 L-40 -22 L-28 -6 Z" fill="white" /></g>
      </svg>
      <Tag x={250} y={300} k={p(t, 0.2, 0.4, back)}>Өтінім: Астана → Анталья</Tag>
      <Tag x={1350} y={300} k={p(t, 0.75, 0.4, back)} c={C.green}>Турлар іріктелді ✓</Tag>
    </>
  );
};
const Stock: React.FC<S> = ({ t }) => {
  const sx = -330 + clamp01(t / 1.2) * 660;
  return (
    <>
      <svg width="1920" height="1080">
        <Cube x={-400} y={-240} w={800} d={480} h={20} c="#17356f" />
        {[0, 1, 2].map((r) => [0, 1, 2, 3, 4].map((c) => {
          const x = -330 + c * 140, done = sx > x + 40;
          const drop = (1 - p(t, random("q" + r + c) * 0.25, 0.4, back)) * 400;
          return <Cube key={r + "" + c} x={x} y={-180 + r * 140} z={20 + drop} w={90} d={90} h={60 + Math.floor(random("h" + r + c) * 3) * 30} c={done ? "#1fbf82" : "#a87b48"} />;
        }))}
        <polygon points={pts([iso(sx, -250, 0), iso(sx, 250, 0), iso(sx, 250, 220), iso(sx, -250, 220)])} fill={C.cyan} opacity="0.25" stroke={C.cyan} strokeWidth="4" />
      </svg>
      <Tag x={1340} y={300} k={p(t, 0.2, 0.4, back)}><span style={{ fontFamily: MONO, fontSize: 40 }}>{Math.round(clamp01(t / 1.2) * 248)}</span> тауар есепте</Tag>
      <Tag x={270} y={380} k={p(t, 0.8, 0.4, back)} c={C.amber}>Қор азайды: тапсырыс беру керек</Tag>
    </>
  );
};
const Docs: React.FC<S> = ({ t }) => {
  const scan = clamp01((t - 0.25) / 0.8);
  return (
    <>
      {[2, 1, 0].map((i) => <div key={i} style={{ position: "absolute", left: 500 + i * 36, top: 170 - i * 28, width: 420, height: 560, borderRadius: 14, background: i ? "#9fbbe0" : "#f2f7ff", rotate: `${-6 + i * 4 - (1 - p(t, i * 0.08, 0.5, back)) * 40}deg`, translate: `${(1 - p(t, i * 0.08, 0.5)) * -900}px 0`, overflow: "hidden", boxShadow: "0 30px 60px rgba(0,0,0,.5)" }}>
        {i === 0 ? <>
          <div style={{ position: "absolute", left: 40, top: 36, font: `800 34px ${HEAD}`, color: "#10244a" }}>ШОТ № 184</div>
          {new Array(11).fill(0).map((_, j) => <div key={j} style={{ position: "absolute", left: 40, top: 110 + j * 38, height: 13, width: 160 + random("d" + j) * 180, borderRadius: 6, background: j / 11 < scan ? "#2b7bff" : "#b9c9e0" }} />)}
          <div style={{ position: "absolute", left: 0, right: 0, top: scan * 560, height: 6, background: C.cyan, boxShadow: `0 0 40px 16px ${C.cyan}99` }} />
        </> : null}
      </div>)}
      {[["Жеткізуші", "ЖШС «Алатау»"], ["Сома", "148 000 ₸"], ["Мерзімі", "12 қаңтар"], ["Күйі", "Тіркелді ✓"]].map(([a, b], i) => (
        <Tag key={a} x={1130 + (1 - p(t, 0.45 + i * 0.18, 0.4)) * 300} y={220 + i * 110} k={p(t, 0.45 + i * 0.18, 0.35, back)} c={i === 3 ? C.green : C.cyan}><span style={{ color: C.dim }}>{a}: </span>{b}</Tag>
      ))}
    </>
  );
};
const Crm: React.FC<S> = ({ t }) => {
  const k = p(t, 0.45, 0.7, inOut);
  const names = ["Айгерім", "Нұрлан", "Дана", "Ерлан", "Мадина", "Тимур", "Сәуле", "Арман", "Жанар", "Бекзат", "Алия", "Дамир"];
  const stage = ["Жаңа", "Келіссөз", "Төледі"];
  return (
    <>
      {stage.map((s, i) => <div key={s} style={{ position: "absolute", left: 420 + i * 370, top: 130, width: 340, textAlign: "center", font: `700 30px ${UI}`, color: [C.cyan, C.amber, C.green][i], opacity: k, borderBottom: `3px solid ${[C.cyan, C.amber, C.green][i]}`, paddingBottom: 10 }}>{s}</div>)}
      {names.map((n, i) => {
        const x0 = 300 + random("x" + i) * 1200, y0 = 150 + random("y" + i) * 500;
        const x1 = 420 + (i % 3) * 370, y1 = 210 + Math.floor(i / 3) * 122;
        const a = p(t, i * 0.03, 0.4, back);
        return <div key={n} style={{ position: "absolute", left: x0 + (x1 - x0) * k, top: y0 + (y1 - y0) * k, width: 340, height: 100, scale: String(a), rotate: `${(random("r" + i) - 0.5) * 40 * (1 - k)}deg`, borderRadius: 16, background: "rgba(14,40,80,.95)", border: `1.5px solid ${C.line}`, display: "flex", alignItems: "center", gap: 18, padding: "0 20px", font: `700 25px ${UI}`, color: "white" }}>
          <div style={{ width: 56, height: 56, borderRadius: 56, background: `hsl(${190 + i * 11},80%,55%)`, color: "#04121f", display: "flex", alignItems: "center", justifyContent: "center" }}>{n[0]}</div>{n}</div>;
      })}
    </>
  );
};
const Tube: React.FC<S> = ({ t }) => {
  const steps = ["Идея", "Сценарий", "Монтаж", "Мұқаба", "Жариялау"];
  return (
    <>
      <div style={{ position: "absolute", left: 710, top: 110, width: 500, height: 280, borderRadius: 24, border: `3px solid ${C.red}`, background: "#140b1e", boxShadow: `0 0 70px ${C.red}55`, transform: `perspective(900px) rotateY(${(1 - p(t, 0, 0.6)) * 90}deg)` }}>
        <svg width="494" height="274"><rect x="197" y="90" width="100" height="70" rx="20" fill={C.red} /><polygon points="235,106 235,144 268,125" fill="white" /><rect x="24" y="244" width="446" height="8" rx="4" fill="#3b2740" /><rect x="24" y="244" width={446 * clamp01(t / 1.4)} height="8" rx="4" fill={C.red} /></svg>
      </div>
      <svg width="1920" height="1080" style={{ position: "absolute" }}><line x1="300" x2={300 + 1320 * clamp01(t / 1.15)} y1="540" y2="540" stroke={C.cyan} strokeWidth="6" /></svg>
      {steps.map((s, i) => {
        const on = t > i * 0.27;
        return <div key={s} style={{ position: "absolute", left: 200 + i * 330, top: 500, width: 200, textAlign: "center", font: `700 28px ${UI}`, color: "white" }}>
          <div style={{ margin: "0 auto", width: 80, height: 80, borderRadius: 80, background: on ? C.cyan : "#12294f", border: `3px solid ${C.cyan}`, color: "#04121f", fontSize: 38, lineHeight: "80px", scale: String(on ? 1 + 0.3 * (1 - p(t, i * 0.27, 0.35)) : 0.8) }}>{on ? "✓" : ""}</div>
          <div style={{ marginTop: 18 }}>{s}</div></div>;
      })}
    </>
  );
};

const list = [
  { C: Edu, name: "Онлайн білім беру орталығы", hue: "#3a4dff" },
  { C: Estate, name: "Жылжымайтын мүлік агенттігі", hue: "#0e8fb0" },
  { C: Travel, name: "Туристік агенттік", hue: "#2b7bff" },
  { C: Stock, name: "Қойма есебі", hue: "#146c5a" },
  { C: Docs, name: "Құжаттарды өңдеу", hue: "#5b3bff" },
  { C: Crm, name: "Клиенттер базасы", hue: "#1456b8" },
  { C: Tube, name: "YouTube контенті", hue: "#8a1f4a" },
];

export const Extras: React.FC = () => {
  const t = useT();
  const at = list.map((_, i) => cue("extras", "e" + i));
  const i = Math.max(0, at.filter((a) => t >= a).length - 1);
  const lt = t - at[i];
  const { C: Comp, name, hue } = list[i];
  const inK = p(lt, 0, 0.3);
  const outK = p(lt, 1.34, 0.16, inOut);
  // каждый раз новый въезд
  const enter = [
    `scale(${1.6 - 0.6 * inK})`, `translateX(${(1 - inK) * 1400}px) skewX(${(1 - inK) * -25}deg)`, `rotate(${(1 - inK) * 60}deg) scale(${0.3 + 0.7 * inK})`,
    `translateY(${(1 - inK) * -900}px)`, `perspective(1200px) rotateY(${(1 - inK) * -85}deg)`, `scale(${0.1 + 0.9 * inK})`, `perspective(1200px) rotateX(${(1 - inK) * 85}deg)`,
  ][i];
  return (
    <AbsoluteFill>
      <Backdrop seed={"ex" + i} hue={hue} />
      <AbsoluteFill style={{ transform: enter, filter: `blur(${(1 - inK) * 14 + outK * 16}px)` }}>
        <AbsoluteFill style={{ scale: String(1 + lt * 0.04 + outK * 0.25) }}><Comp t={lt * 1.45} /></AbsoluteFill>
      </AbsoluteFill>
      <div style={{ position: "absolute", left: 100, bottom: 80, display: "flex", alignItems: "center", gap: 28 }}>
        <AgentIcon size={84} t={t} />
        <div>
          <div style={{ font: `500 22px ${MONO}`, color: C.cyan, letterSpacing: 5 }}>ТАҒЫ ҚАЙДА? · {i + 1}/7</div>
          <div style={{ font: `800 58px ${HEAD}`, color: "white", textShadow: `0 0 30px ${C.blue}`, marginTop: 6 }}>{typed(name, lt, 0.08, 55)}</div>
        </div>
      </div>
      <div style={{ position: "absolute", left: 0, bottom: 0, height: 8, width: (t / 10.5) * 1920, background: C.cyan }} />
      <Hud label="USE CASES" />
    </AbsoluteFill>
  );
};
