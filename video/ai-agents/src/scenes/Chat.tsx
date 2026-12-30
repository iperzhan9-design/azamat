import React from "react";
import { AbsoluteFill } from "remotion";
import { C, MONO, back, cue, kf, p, useT } from "../lib/core";
import { Backdrop, Headline, Hud, Panel, typed } from "../lib/hud";
import { AgentIcon } from "../lib/art";

const Msg: React.FC<{ at: number; mine?: boolean; children: React.ReactNode }> = ({ at, mine, children }) => {
  const t = useT();
  if (t < at) return null;
  const k = p(t, at, 0.45, back);
  return (
    <div style={{ alignSelf: mine ? "flex-end" : "flex-start", maxWidth: 420, padding: "16px 22px", borderRadius: 24, borderBottomRightRadius: mine ? 6 : 24, borderBottomLeftRadius: mine ? 24 : 6, background: mine ? `linear-gradient(120deg, ${C.blue}, #0fa8d8)` : "#17325c", fontSize: 25, lineHeight: 1.4, color: "white", scale: String(0.4 + 0.6 * k), opacity: Math.min(1, k * 2), transformOrigin: mine ? "100% 100%" : "0 100%" }}>{children}</div>
  );
};

export const Chat: React.FC = () => {
  const t = useT();
  const m1 = cue("chat", "msg1"), an = cue("chat", "analyze"), ty = cue("chat", "typing"), r1 = cue("chat", "reply"), m2 = cue("chat", "msg2"), r2 = cue("chat", "reply2"), done = cue("chat", "done");
  const rows = [["Ниет", "Бағасы мен жеткізу"], ["Тауар", "Кроссовка, 42 өлшем"], ["Қоймада", "Бар ✓"], ["Қала", "Астана"]];
  return (
    <AbsoluteFill>
      <Backdrop seed="chat" hue="#0e8fb0" />
      <AbsoluteFill style={{ perspective: 1700 }}>
        <div style={{ position: "absolute", left: 200, top: 50, width: 560, height: 820, borderRadius: 64, background: "#050b17", border: "3px solid #39598c", boxShadow: `0 40px 100px #000, 0 0 60px ${C.blue}55`, padding: 16, fontFamily: "Inter", transform: `rotateY(${kf(t, [0, 1, 7.2], [70, 16, 4])}deg) scale(${kf(t, [0, 3, 7.2], [0.95, 0.98, 1.03])})` }}>
          <div style={{ height: "100%", borderRadius: 50, background: "#0a1830", overflow: "hidden", display: "flex", flexDirection: "column" }}>
            <div style={{ height: 96, background: "#10264a", display: "flex", alignItems: "center", gap: 18, padding: "0 30px", color: "white" }}><AgentIcon size={52} t={t} /><div><div style={{ fontWeight: 700, fontSize: 25 }}>Дүкен көмекшісі</div><div style={{ color: C.green, fontSize: 18 }}>ИИ · онлайн</div></div></div>
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "flex-end", gap: 14, padding: 22 }}>
              <Msg at={m1}>Сәлеметсіз бе! 42 өлшем бар ма? Астанаға жеткізу қанша?</Msg>
              {t > ty && t < r1 ? <div style={{ alignSelf: "flex-end", background: "#1b477f", borderRadius: 30, padding: "16px 24px", display: "flex", gap: 10 }}>{[0, 1, 2].map((i) => <div key={i} style={{ width: 14, height: 14, borderRadius: 14, background: "white", translate: `0 ${Math.sin(t * 12 - i) * 7}px` }} />)}</div> : null}
              <Msg at={r1} mine>Сәлеметсіз бе! Иә, 42 өлшем бар. Астанаға жеткізу — 2 күн, 1 500 ₸.</Msg>
              <Msg at={m2}>Керемет, тапсырыс беремін!</Msg>
              <Msg at={r2} mine>Қабылданды ✓ Төлем сілтемесін жібердім.</Msg>
            </div>
            <div style={{ height: 76, margin: 18, borderRadius: 40, border: `1px solid ${C.line}`, color: C.dim, fontSize: 21, padding: "0 26px", display: "flex", alignItems: "center" }}>Хабарлама жазу…</div>
          </div>
        </div>
        <Panel title="АГЕНТ ТАЛДАУЫ" style={{ left: 940, top: 140, width: 760, height: 540, transform: `rotateY(${kf(t, [0.8, 2, 7.2], [-60, -13, -5])}deg)`, opacity: p(t, an - 0.4, 0.5) }}>
          <div style={{ padding: 34 }}>
            <div style={{ display: "flex", gap: 6, height: 74, alignItems: "center" }}>
              {new Array(54).fill(0).map((_, i) => <div key={i} style={{ width: 7, borderRadius: 4, background: C.cyan, height: t > an && t < r2 ? 8 + Math.abs(Math.sin(t * 9 + i * 0.7) * Math.sin(i * 0.23 + t * 3)) * 62 : 6 }} />)}
            </div>
            {rows.map(([a, b], i) => (
              <div key={a} style={{ display: "flex", justifyContent: "space-between", fontSize: 28, padding: "18px 0", borderBottom: `1px solid ${C.line}`, opacity: p(t, an + 0.2 + i * 0.25, 0.3), translate: `${(1 - p(t, an + 0.2 + i * 0.25, 0.5)) * 80}px 0` }}>
                <span style={{ color: C.dim }}>{a}</span><span style={{ fontWeight: 700 }}>{b}</span>
              </div>
            ))}
            <div style={{ fontFamily: MONO, fontSize: 23, color: C.green, marginTop: 26 }}>{typed(t > done ? "> тапсырыс жүйеге жіберілді ✓" : "> жауап дайындалуда…", t, t > done ? done : ty, 36)}</div>
          </div>
        </Panel>
      </AbsoluteFill>
      {t > an && t < an + 1 ? <div style={{ position: "absolute", left: 180, width: 600, top: 80 + (t - an) * 760, height: 4, background: C.cyan, boxShadow: `0 0 30px 10px ${C.cyan}88` }} /> : null}
      <Headline at={cue("chat", "title")} text="Клиенттермен сөйлеседі" kicker="05 · ҚОЛДАУ" />
      <Hud label="LIVE CHAT" />
    </AbsoluteFill>
  );
};
