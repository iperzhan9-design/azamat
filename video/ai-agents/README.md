# ИИ агенттері кәсіпті қалай автоматтандырады?

Remotion ролигі: 1920×1080, 60 FPS, ~72 с. Тек дыбыстық эффектілер (музыка мен дауыс жоқ).

```bash
npm i
python3 sfx/make_sfx.py   # public/sfx.wav (numpy керек)
npx remotion studio       # алдын ала қарау
./render.sh               # out/ai-agents-16x9.mp4  (GPU жоқ серверде: GL=swangle ./render.sh)
./tiktok/make.sh          # out/ai-agents-tiktok-9x16.mp4
```

- `gen_timing.py` → `src/timing.json`: көріністердің ұзақтығы мен әр дыбыстың уақыты. Анимация да, дыбыс та осыдан оқиды. Уақытты өзгерткен соң дыбысты қайта жасаңыз және `out/parts` қалтасын тазалаңыз.
- `src/scenes/`: әр кадр бөлек файлда. Мәтіндер сол жерде өзгертіледі.

Remotion лицензиясы: жеке адамдар мен шағын командаларға тегін, үлкенірек компанияларға ақылы (remotion.dev/license).
