// Прозрачный оверлей 1080x1920 с заголовками для вертикальной версии
const { chromium } = require("playwright");
const { readFileSync } = require("fs");
const font = (f) => `url(data:font/woff2;base64,${readFileSync(`node_modules/@fontsource/montserrat/files/montserrat-${f}-800-normal.woff2`).toString("base64")})`;
const faces = ["cyrillic-ext", "cyrillic", "latin"].map((s, i) => `@font-face{font-family:M${i};src:${font(s)}}`).join("");
const html = `<style>${faces}body{margin:0;width:1080px;height:1920px;font-family:M0,M1,M2;color:#fff;text-align:center}
div{position:absolute;left:40px;right:40px;text-shadow:0 0 40px #2b7bff}</style>
<div style="top:300px;font-size:92px;line-height:1.15"><span style="color:#35e8ff">ИИ АГЕНТТЕРІ</span><br><span style="font-size:60px">кәсіпті қалай<br>автоматтандырады?</span></div>
<div style="top:1360px;font-size:46px;line-height:1.35">Қай жұмысты бірінші<br>тапсырар едіңіз?<br><span style="color:#35e8ff">Комментке жазыңыз ↓</span></div>`;
(async () => {
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
await p.setContent(html); await p.evaluate(() => document.fonts.ready);
await p.screenshot({ path: "tiktok/overlay.png", omitBackground: true });
await b.close();
})();
