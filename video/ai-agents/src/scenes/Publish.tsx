import React from "react";
import { AbsoluteFill, random } from "remotion";
import { C, MONO, back, cue, inOut, kf, p, useT } from "../lib/core";
import { Backdrop, Cursor, Headline, Hud, Panel } from "../lib/hud";
import { AgentIcon, Product } from "../lib/art";

const nets = [{ n: "Instagram", c: "#c26bff", x: 640 }, { n: "TikTok", c: "#35e8ff", x: 1060 }, { n: "YouTube", c: "#ff5470", x: 1480 }];

export const Publish: React.FC = () => {
  const t = useT();
  const cards = [1, 2, 3].map((i) => cue("publish", "card" + i));
  const click = cue("publish", "click"), likes = cue("publish", "likes"), all = cue("publish", "all");
  return (
    <AbsoluteFill>
      <Backdrop seed="pub" hue="#5b3bff" />
      <AbsoluteFill style={{ perspective: 1800 }}>
        <AbsoluteFill style={{ transform: `rotateX(${kf(t, [0, 2, 5.4], [18, 4, 0])}deg) rotateY(${kf(t, [0, 5.4], [14, -8])}deg) scale(${kf(t, [0, 1, 5.4], [1.25, 1, 1.04])})` }}>
          <svg style={{ position: "absolute" }} width="1920" height="1080">
            {nets.map((n, i) => <path key={n.n} d={`M 270 420 C 420 ${60 + i * 40}, ${n.x - 100} 40, ${n.x + 10} 180`} fill="none" stroke={n.c} strokeWidth="3" strokeDasharray="14 12" strokeDashoffset={-t * 80} opacity={p(t, 0.3 + i * 0.15, 0.6) * 0.8} />)}
          </svg>
          <div style={{ position: "absolute", left: 190, top: 300 }}><AgentIcon size={170} t={t} /></div>
          <div style={{ position: "absolute", left: 120, top: 505, width: 310, textAlign: "center", fontFamily: MONO, fontSize: 22, color: C.cyan }}>ЖАРИЯЛАУ АГЕНТІ</div>
          <div style={{ position: "absolute", left: 160, top: 600, width: 230, height: 68, borderRadius: 40, background: t > click ? C.green : C.blue, color: t > click ? "#04121f" : "white", display: "flex", alignItems: "center", justifyContent: "center", font: "700 26px Inter", scale: t > click && t < click + 0.15 ? "0.93" : "1" }}>{t > click ? "✓ Кесте қосылды" : "Жоспарлау"}</div>
          {nets.map((n, i) => (
            <Panel key={n.n} accent={n.c} title={n.n.toUpperCase()} style={{ left: n.x - 185, top: 190, width: 370, height: 610, translate: `0 ${(1 - p(t, i * 0.14, 0.7, back)) * 900}px` }}>
              {[0, 1].map((j) => <div key={j} style={{ position: "absolute", left: 20, top: 440 + j * 80, width: 328, height: 66, borderRadius: 12, background: "#0c2244", display: "flex", alignItems: "center", gap: 14, padding: 10 }}><Product kind={i + j + 1} size={46} /><div><div style={{ width: 180, height: 9, background: "#2c4a7c", borderRadius: 5 }} /><div style={{ width: 120, height: 9, background: "#1d355d", borderRadius: 5, marginTop: 9 }} /></div></div>)}
              <div style={{ position: "absolute", left: 20, top: 66, width: 328, height: 354, border: `2px dashed ${n.c}55`, borderRadius: 18 }} />
            </Panel>
          ))}
          {nets.map((n, i) => {
            const k = p(t, cards[i] - 0.35, 0.75, inOut);
            if (t < cards[i] - 0.35) return null;
            const x = 180 + (n.x - 165 - 180) * k, y = 330 + (256 - 330) * k - Math.sin(k * Math.PI) * 280;
            const landed = k >= 1;
            return (
              <div key={n.n} style={{ position: "absolute", left: x, top: y, width: 330, height: 354, borderRadius: 18, overflow: "hidden", background: "#0e2a55", border: `2px solid ${n.c}`, boxShadow: `0 0 ${landed ? 26 : 60}px ${n.c}88`, scale: String(0.4 + 0.6 * k), rotate: `${(1 - k) * -35}deg`, filter: `blur(${Math.sin(k * Math.PI) * 5}px)` }}>
                <Product kind={i} size={330} />
                <div style={{ position: "absolute", left: 14, top: 14, background: "rgba(3,10,24,.85)", color: C.green, borderRadius: 20, padding: "6px 16px", font: "700 20px Inter", scale: String(p(t, cards[i] + 0.4, 0.4, back)) }}>✓ Жарияланды</div>
                <div style={{ position: "absolute", left: 16, bottom: 12, font: "700 24px Inter", color: "white", textShadow: "0 2px 8px #000" }}>♥ {Math.round(kf(t, [likes, 5.4], [0, 248 + i * 137]))}</div>
              </div>
            );
          })}
          {t > likes ? new Array(36).fill(0).map((_, i) => {
            const k = ((t - likes) * (0.5 + random("h" + i) * 0.6) + random("o" + i)) % 1;
            const n = nets[i % 3];
            return <div key={i} style={{ position: "absolute", left: n.x - 150 + random("x" + i) * 300 + Math.sin(k * 9 + i) * 20, top: 640 - k * 500, fontSize: 18 + random("s" + i) * 26, color: n.c, opacity: (1 - k) * 0.9 }}>♥</div>;
          }) : null}
        </AbsoluteFill>
      </AbsoluteFill>
      <Cursor path={[[2.3, 600, 900], [click, 280, 632], [4.2, 340, 700]]} clicks={[click]} />
      {t > all ? <div style={{ position: "absolute", right: 100, top: 90, font: "700 30px Inter", color: C.green, scale: String(p(t, all, 0.4, back)) }}>✓ 3 желіде жарияланды</div> : null}
      <Headline at={cue("publish", "title")} text="Жариялайды" kicker="04 · ӘЛЕУМЕТТІК ЖЕЛІЛЕР" />
      <Hud label="AUTO PUBLISH" />
    </AbsoluteFill>
  );
};
