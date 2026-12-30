import React from "react";
import { AbsoluteFill } from "remotion";
import { C, HEAD, back, cue, inOut, kf, p, useT } from "../lib/core";
import { Backdrop, Cursor, Headline, Hud } from "../lib/hud";
import { Product } from "../lib/art";

export const Web: React.FC = () => {
  const t = useT();
  const wire = cue("web", "wire"), menu = cue("web", "menu"), banner = cue("web", "banner"), cards = cue("web", "cards"), theme = cue("web", "theme"), co = cue("web", "checkout"), click = cue("web", "click"), ok = cue("web", "ok");
  const dark = p(t, theme, 0.7, inOut);
  const ink = dark > 0.5 ? "#e8f4ff" : "#14233d";
  const surface = dark > 0.5 ? "#10244a" : "#ffffff";
  const accent = dark > 0.5 ? "#35e8ff" : "#2b7bff";
  const slide = p(t, co, 0.8, inOut);
  const Block: React.FC<{ at: number; style: React.CSSProperties; from: string; children?: React.ReactNode }> = ({ at, style, from, children }) => {
    const k = p(t, at, 0.6, back);
    const [fx, fy] = from.split(",").map(Number);
    return (
      <div style={{ position: "absolute", ...style }}>
        <div style={{ position: "absolute", inset: 0, border: `2px dashed ${C.cyan}`, borderRadius: 14, opacity: p(t, wire, 0.4) * (1 - p(t, at, 0.3)), clipPath: `inset(0 ${(1 - p(t, wire, 0.8)) * 100}% 0 0)` }} />
        {t > at ? <div style={{ position: "absolute", inset: 0, translate: `${fx * (1 - k)}px ${fy * (1 - k)}px`, opacity: Math.min(1, k * 2) }}>{children}</div> : null}
      </div>
    );
  };
  return (
    <AbsoluteFill>
      <Backdrop seed="web" />
      <AbsoluteFill style={{ perspective: 2200 }}>
        <div style={{ position: "absolute", left: 260, top: 6, width: 1400, height: 830, borderRadius: 22, overflow: "hidden", background: dark > 0.5 ? "#081631" : "#eef4fc", border: "2px solid #44679c", boxShadow: `0 50px 120px #000, 0 0 70px ${C.blue}55`, fontFamily: "Inter", color: ink,
          transform: `rotateX(${kf(t, [0, 1.2, 4.8, 7.2], [55, 8, 3, 0])}deg) rotateZ(${kf(t, [0, 1.2], [-12, 0])}deg) rotateY(${kf(t, [1.2, 3.8, 7.2], [-12, 8, 0])}deg) scale(${kf(t, [0, 1.2, 4.6, 5.8, 7.2], [0.65, 0.89, 0.89, 0.93, 0.94])})` }}>
          <div style={{ height: 52, background: "#14233d", display: "flex", alignItems: "center", gap: 10, padding: "0 20px" }}>
            {["#ff5470", "#ffc457", "#43f5a6"].map((c) => <div key={c} style={{ width: 14, height: 14, borderRadius: 14, background: c }} />)}
            <div style={{ marginLeft: 20, width: 520, height: 30, borderRadius: 16, background: "#0a1630", color: C.dim, fontSize: 17, lineHeight: "30px", paddingLeft: 18 }}>sizdin-dukeniniz.kz</div>
          </div>
          <div style={{ position: "absolute", top: 52, left: 0, width: 2800, height: 778, translate: `${-1400 * slide}px 0` }}>
            <div style={{ position: "absolute", width: 1400, height: 778 }}>
              <Block at={menu} from="0,-120" style={{ left: 40, top: 22, width: 1320, height: 66 }}>
                <div style={{ height: 66, borderRadius: 14, background: surface, display: "flex", alignItems: "center", gap: 46, padding: "0 30px", fontSize: 22, fontWeight: 700 }}><span style={{ color: accent, fontFamily: HEAD, fontSize: 28 }}>ДҮКЕН</span><span>Басты бет</span><span>Тауарлар</span><span>Жеткізу</span><span>Байланыс</span><span style={{ marginLeft: "auto" }}>Себет (1)</span></div>
              </Block>
              <Block at={banner} from="-1400,0" style={{ left: 40, top: 108, width: 1320, height: 300 }}>
                <div style={{ height: 300, borderRadius: 20, background: dark > 0.5 ? "linear-gradient(120deg,#14124a,#0b6c8f)" : "linear-gradient(120deg,#1c56c9,#38b6ff)", color: "white", position: "relative", overflow: "hidden" }}>
                  <div style={{ position: "absolute", left: 50, top: 56, fontFamily: HEAD, fontWeight: 800, fontSize: 60 }}>Жаңа маусым<div style={{ fontSize: 28, fontFamily: "Inter", fontWeight: 500, marginTop: 10 }}>Жеңіл әрі ыңғайлы кроссовкалар</div><div style={{ display: "inline-block", marginTop: 24, background: "white", color: "#10244a", fontSize: 24, borderRadius: 40, padding: "12px 34px", fontFamily: "Inter" }}>Сатып алу</div></div>
                  <div style={{ position: "absolute", right: 90, top: 12, rotate: `${-8 + Math.sin(t * 2) * 4}deg` }}><Product kind={0} size={276} /></div>
                </div>
              </Block>
              {[0, 1, 2, 3].map((i) => (
                <Block key={i} at={cards + i * 0.14} from={`0,${500 + i * 60}`} style={{ left: 40 + i * 334, top: 430, width: 316, height: 320 }}>
                  <div style={{ height: 320, borderRadius: 18, background: surface, padding: 14, boxShadow: "0 10px 30px rgba(0,0,0,.18)" }}>
                    <div style={{ height: 208, overflow: "hidden", borderRadius: 12 }}><Product kind={i} size={288} /></div>
                    <div style={{ fontSize: 22, fontWeight: 700, marginTop: 12 }}>{["Кроссовка", "Құлаққап", "Сөмке", "Смарт сағат"][i]}</div>
                    <div style={{ display: "flex", justifyContent: "space-between", marginTop: 8, fontSize: 21 }}><span style={{ color: accent, fontWeight: 700 }}>{["24 500", "18 900", "12 300", "32 000"][i]} ₸</span><span style={{ background: accent, color: dark > 0.5 ? "#04121f" : "white", borderRadius: 20, padding: "0 16px" }}>+</span></div>
                  </div>
                </Block>
              ))}
            </div>
            <div style={{ position: "absolute", left: 1400, width: 1400, height: 778 }}>
              <div style={{ position: "absolute", left: 70, top: 40, fontFamily: HEAD, fontWeight: 800, fontSize: 40 }}>Тапсырыс беру</div>
              {[["Аты-жөні", "Айгерім С."], ["Телефон", "+7 7•• ••• •• ••"], ["Мекенжай", "Астана, Мәңгілік Ел даңғылы"]].map(([l, v], i) => (
                <div key={l} style={{ position: "absolute", left: 70, top: 120 + i * 130, width: 720 }}>
                  <div style={{ fontSize: 20, opacity: 0.7 }}>{l}</div>
                  <div style={{ marginTop: 8, height: 70, borderRadius: 14, background: surface, border: `2px solid ${accent}66`, fontSize: 26, lineHeight: "70px", paddingLeft: 22 }}>{v.slice(0, Math.max(0, Math.floor((t - co - 0.3 - i * 0.2) * 45)))}</div>
                </div>
              ))}
              <div style={{ position: "absolute", left: 870, top: 110, width: 460, height: 480, borderRadius: 20, background: surface, padding: 30 }}>
                <Product kind={0} size={260} />
                <div style={{ fontSize: 24, marginTop: 26, display: "flex", justifyContent: "space-between" }}><span>Кроссовка × 1</span><b>24 500 ₸</b></div>
                <div style={{ fontSize: 24, marginTop: 14, display: "flex", justifyContent: "space-between" }}><span>Жеткізу</span><b>1 500 ₸</b></div>
                <div style={{ fontSize: 32, marginTop: 22, display: "flex", justifyContent: "space-between", color: accent }}><span>Барлығы</span><b>26 000 ₸</b></div>
              </div>
              <div style={{ position: "absolute", left: 70, top: 540, width: 720, height: 84, borderRadius: 18, background: t > click ? C.green : accent, color: "#04121f", fontSize: 30, fontWeight: 700, display: "flex", alignItems: "center", justifyContent: "center", scale: t > click && t < click + 0.16 ? "0.95" : "1" }}>{t > ok ? "✓ Тапсырыс қабылданды" : "Тапсырыс беру"}</div>
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Cursor path={[[0.5, 1700, 900], [menu, 900, 160], [banner + 0.2, 500, 420], [theme - 0.1, 1450, 160], [co, 1100, 500], [click, 700, 672]]} clicks={[theme, click]} />
      <Headline at={cue("web", "title")} text="Сайт жасап, дизайнын реттейді" kicker="07 · ВЕБ-САЙТ" />
      <Hud label="SITE BUILDER" />
    </AbsoluteFill>
  );
};
