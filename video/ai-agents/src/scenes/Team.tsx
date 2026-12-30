import React from "react";
import { AbsoluteFill } from "remotion";
import { C, UI, back, cue, p, useT } from "../lib/core";
import { Agent, Box, Cyl, Floor, Link, Person, Ring, Screen, Stage, camAt, project, V3 } from "../lib/three";
import { Backdrop, Headline, Hud } from "../lib/hud";

const desks = [
  { x: -5.4, z: 0.8, role: "Маркетолог", task: "Жарнама жоспары", agent: "Маркетинг агенті", shirt: "#8b6bff", c: "#8b6bff" },
  { x: 0, z: -1.8, role: "SMM маманы", task: "Посттар кестесі", agent: "Контент агенті", shirt: "#2b9bd8", c: "#35e8ff" },
  { x: 5.4, z: 0.8, role: "Сату менеджері", task: "Клиенттерге жауап", agent: "Сату агенті", shirt: "#d8ecff", c: "#43f5a6" },
];
const HUB: V3 = [0, 1.1, 2.8];

const Label: React.FC<{ x: number; y: number; title: string; sub: string; c: string; k: number }> = ({ x, y, title, sub, c, k }) =>
  k <= 0 ? null : (
    <div style={{ position: "absolute", left: x - 170, top: y - 40, width: 340, textAlign: "center", scale: String(k), opacity: Math.min(1, k), fontFamily: UI }}>
      <div style={{ display: "inline-block", background: "rgba(6,18,40,0.88)", border: `2px solid ${c}`, borderRadius: 14, padding: "10px 22px", boxShadow: `0 0 30px ${c}66` }}>
        <div style={{ fontSize: 28, fontWeight: 700, color: "white" }}>{title}</div>
        <div style={{ fontSize: 19, color: c }}>{sub}</div>
      </div>
    </div>
  );

export const Team: React.FC = () => {
  const t = useT();
  const agentAt = [cue("team", "agent1"), cue("team", "agent2"), cue("team", "agent3")];
  const deskAt = [cue("team", "desk1"), cue("team", "desk2"), cue("team", "desk3")];
  const alert = cue("team", "alert"), hub = cue("team", "hub"), link = cue("team", "link");
  const cam = camAt([
    { t: 0, pos: [-12, 4, 8], at: [-4, 0.8, 0], fov: 36 },
    { t: 2.6, pos: [4, 7, 17], at: [0, 1, 0], fov: 34 },
    { t: 4.6, pos: [0, 11.5, 18], at: [0, 0.9, 0.6], fov: 34 },
    { t: 8.4, pos: [6, 11, 16], at: [0, 0.8, 0.8], fov: 36 },
  ], t);
  const lk = p(t, link, 0.9);
  return (
    <AbsoluteFill>
      <Backdrop seed="team" hue="#3a4dff" />
      <Stage cam={cam}>
        <Floor />
        {desks.map((d, i) => {
          const k = p(t, deskAt[i], 0.6, back);
          const fade = 1 - p(t, agentAt[i], 0.5) * 0.75;
          return (
            <group key={d.role} position={[d.x, 0, d.z]} scale={Math.max(0.001, k)}>
              <Cyl r={2} h={0.12} p={[0, 0.06, 0]} c="#132b55" seg={6} />
              <Ring p={[0, 0.14, 0]} r={1.85} c={t > agentAt[i] ? d.c : C.blue} o={0.8} />
              <Box s={[1.9, 0.09, 0.9]} p={[0, 0.95, 0]} c="#2c4a7c" />
              {[-0.85, 0.85].map((x) => <Box key={x} s={[0.08, 0.85, 0.8]} p={[x, 0.52, 0]} c="#1c3158" />)}
              <Box s={[1, 0.62, 0.05]} p={[0, 1.45, -0.18]} c="#0d1b33" />
              <Screen p={[0, 1.45, -0.148]} w={0.94} h={0.56} variant={i + Math.floor(t * 2) * 3} />
              <Box s={[0.6, 0.03, 0.2]} p={[0, 1.01, 0.2]} c="#8fb8e8" />
              <Person p={[0, 0.12, 0.75]} shirt={d.shirt} t={t} sit rot={Math.PI} o={fade} />
              <Agent p={[0, 3.1 + (1 - p(t, agentAt[i], 0.7, back)) * 5, 0]} t={t} k={p(t, agentAt[i], 0.5, back)} c={d.c} />
            </group>
          );
        })}
        <group position={[HUB[0], 0, HUB[2]]} scale={p(t, hub, 0.7, back)}>
          <Cyl r={1.1} h={0.3} p={[0, 0.15, 0]} c="#14336b" seg={8} />
          <Ring p={[0, 0.33, 0]} r={1.35 + Math.sin(t * 5) * 0.06} />
          <Agent p={[0, 1.4, 0]} t={t * 1.4} c="#dff6ff" size={1.15} />
        </group>
        {desks.map((d, i) => <Link key={i} a={[d.x, 3.1, d.z]} b={[HUB[0], 1.4, HUB[2]]} k={lk} t={t + i * 0.2} color={d.c} />)}
        <Link a={[-5.4, 3.1, 0.8]} b={[0, 3.1, -1.8]} k={p(t, link + 0.5, 0.8)} t={t} color={C.blue} lift={0.8} r={0.015} />
        <Link a={[5.4, 3.1, 0.8]} b={[0, 3.1, -1.8]} k={p(t, link + 0.7, 0.8)} t={t} color={C.blue} lift={0.8} r={0.015} />
      </Stage>
      {desks.map((d, i) => {
        const isA = t >= agentAt[i];
        const pt = project(cam, [d.x, isA ? 4.4 : 2.7, d.z]);
        return <Label key={d.role} {...pt} title={isA ? d.agent : d.role} sub={isA ? "● белсенді" : d.task} c={d.c} k={isA ? p(t, agentAt[i], 0.4, back) : p(t, deskAt[i] + 0.3, 0.4, back)} />;
      })}
      {t > hub ? <Label {...project(cam, [HUB[0], 0.1, HUB[2] + 1.4])} title="Орталық жүйе" sub="барлық процесс бір жерде" c={C.ice} k={p(t, hub + 0.3, 0.4, back)} /> : null}
      {t > alert && t < alert + 0.5 ? <AbsoluteFill style={{ background: C.cyan, opacity: 0.25 * (1 - (t - alert) / 0.5) }} /> : null}
      <Headline at={cue("team", "title")} text="Бірнеше жұмысты ИИ агенттеріне тапсыруға болады" kicker="02 · КОМАНДА" size={52} />
      <Hud label="AGENT MESH" />
    </AbsoluteFill>
  );
};
