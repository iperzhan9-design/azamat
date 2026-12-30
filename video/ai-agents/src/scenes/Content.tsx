import React from "react";
import { AbsoluteFill } from "remotion";
import { C, HEAD, MONO, back, cue, kf, p, useT } from "../lib/core";
import { Backdrop, Cursor, Headline, Hud, Panel, typed } from "../lib/hud";
import { AgentIcon, Product } from "../lib/art";

export const Content: React.FC = () => {
  const t = useT();
  const click = cue("content", "click"), banner = cue("content", "banner"), text = cue("content", "text"), ready = cue("content", "ready");
  const imgs = [1, 2, 3, 4].map((i) => cue("content", "img" + i));
  const rotY = kf(t, [0, 2.5, 6.6], [-22, -5, 9]);
  const sc = kf(t, [0, 1.2, 3.8, 6.6], [0.8, 0.96, 1, 1.05]);
  const prog = kf(t, [click, ready], [0, 100], (x) => x);
  const bk = p(t, banner, 0.8, back);
  return (
    <AbsoluteFill>
      <Backdrop seed="cnt" />
      <AbsoluteFill style={{ perspective: 2000 }}>
        <AbsoluteFill style={{ transformStyle: "preserve-3d", transform: `scale(${sc}) rotateY(${rotY}deg) rotateX(${kf(t, [0, 6.6], [8, 2])}deg)` }}>
          <Panel title="КОНТЕНТ АГЕНТІ · студия" style={{ left: 120, top: 80, width: 470, height: 720 }}>
            <div style={{ padding: 28 }}>
              <div style={{ display: "flex", gap: 22, alignItems: "center" }}><AgentIcon size={90} t={t * (t > click ? 2 : 0.6)} /><div style={{ fontSize: 26, fontWeight: 700 }}>{t < click ? "Дайын тұр" : t < ready ? "Жасап жатыр…" : "Контент дайын"}</div></div>
              <div style={{ marginTop: 30, fontSize: 20, color: C.dim }}>Тапсырма</div>
              <div style={{ marginTop: 8, padding: 18, height: 100, border: `1px solid ${C.line}`, borderRadius: 12, fontSize: 24 }}>{typed("Жаңа кроссовкаға жарнама дайында", t, 0.15, 36)}<span style={{ color: C.cyan }}>|</span></div>
              <div style={{ marginTop: 22, height: 70, borderRadius: 14, background: `linear-gradient(90deg, ${C.blue}, #0fc4e0)`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 28, fontWeight: 700, scale: t > click && t < click + 0.15 ? "0.95" : "1" }}>Генерациялау</div>
              <div style={{ marginTop: 34, height: 12, borderRadius: 8, background: "#10284e" }}><div style={{ width: prog + "%", height: 12, borderRadius: 8, background: C.cyan, boxShadow: `0 0 18px ${C.cyan}` }} /></div>
              <div style={{ fontFamily: MONO, fontSize: 22, color: C.cyan, marginTop: 12 }}>{Math.round(prog)}%</div>
              {["Суреттер", "Баннер", "Мәтін"].map((s, i) => { const done = t > [imgs[3] + 0.4, banner + 0.7, ready][i]; return <div key={s} style={{ fontSize: 23, marginTop: 12, color: done ? C.green : C.dim }}>{done ? "✓" : "○"} {s}</div>; })}
            </div>
          </Panel>
          <Panel title="ТАУАР СУРЕТТЕРІ" style={{ left: 620, top: 80, width: 590, height: 620, translate: "0 0 60px" }}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 20, padding: 24 }}>
              {imgs.map((at, i) => {
                const k = p(t, at, 0.55, back);
                const reveal = p(t, at, 0.7);
                return (
                  <div key={i} style={{ width: 260, height: 260, position: "relative", borderRadius: 20, background: "#0b1f40", overflow: "hidden", scale: String(0.9 + 0.1 * Math.min(1, k)) }}>
                    <div style={{ clipPath: `inset(0 0 ${(1 - reveal) * 100}% 0)`, opacity: t > at ? 1 : 0 }}><Product kind={i} size={260} /></div>
                    {t > at && reveal < 0.99 ? <div style={{ position: "absolute", top: reveal * 260, left: 0, right: 0, height: 5, background: C.cyan, boxShadow: `0 0 24px 8px ${C.cyan}` }} /> : null}
                  </div>
                );
              })}
            </div>
          </Panel>
          <Panel title="БАННЕР + МӘТІН" style={{ left: 1240, top: 80, width: 560, height: 720, translate: "0 0 120px" }}>
            <div style={{ margin: 24, height: 380, borderRadius: 18, overflow: "hidden", position: "relative", background: "linear-gradient(135deg,#0a2a66,#2b7bff)", opacity: t > banner ? 1 : 0.15 }}>
              <div style={{ position: "absolute", right: -10, bottom: 0, translate: `${(1 - bk) * 400}px 0`, rotate: `${(1 - bk) * 40 - 8}deg` }}><Product kind={0} size={290} /></div>
              <div style={{ position: "absolute", left: 28, top: 30, fontFamily: HEAD, fontWeight: 800, fontSize: 52, lineHeight: 1.1, translate: `0 ${(1 - p(t, banner + 0.2, 0.6, back)) * -250}px` }}>ЖАҢА<br />КОЛЛЕКЦИЯ</div>
              <div style={{ position: "absolute", left: 28, bottom: 30, background: C.amber, color: "#211300", borderRadius: 40, padding: "12px 26px", fontWeight: 700, fontSize: 28, scale: String(p(t, banner + 0.5, 0.5, back)) }}>−20%</div>
            </div>
            <div style={{ padding: "0 28px", fontSize: 25, lineHeight: 1.5 }}>{typed("Жеңіл қадам — жаңа күш! Жаңа кроссовкалар дүкенде. Бүгін тапсырыс беріңіз. #жаңаколлекция", t, text, 55)}</div>
          </Panel>
        </AbsoluteFill>
      </AbsoluteFill>
      <Cursor path={[[0.4, 1500, 1000], [click, 400, 462], [2.6, 420, 470], [ready - 0.4, 1500, 720]]} clicks={[click]} />
      <Headline at={cue("content", "title")} text="Контент дайындайды" kicker="03 · ӨНДІРІС" />
      <Hud label="CONTENT AI" />
    </AbsoluteFill>
  );
};
