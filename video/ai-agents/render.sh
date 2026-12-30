#!/bin/bash
# Бөліктеп рендер (үзілсе, дайын бөліктер қайта есептелмейді), соңында дыбыс қосылады.
set -e
cd "$(dirname "$0")"
mkdir -p out/parts
TOTAL=$(python3 -c "import json;print(round(sum(s['dur'] for s in json.load(open('src/timing.json'))['scenes'])*60))")
npx remotion bundle --log=error >/dev/null
: > out/parts/list.txt
for ((a=0; a<TOTAL; a+=480)); do
  b=$((a+479)); ((b>=TOTAL)) && b=$((TOTAL-1))
  f=out/parts/p$(printf %05d $a).mp4
  if [ ! -f "$f" ]; then
    npx remotion render build/ AiAgents "$f.tmp.mp4" --frames=$a-$b --muted --concurrency=4 --gl=${GL:-angle} --crf=19 ${BROWSER:+--browser-executable=$BROWSER} --log=error >out/parts/last.log 2>&1
    mv "$f.tmp.mp4" "$f"
  fi
  echo "file '$(basename $f)'" >> out/parts/list.txt
  echo "$(date +%T) frames $b/$TOTAL"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i out/parts/list.txt -i public/sfx.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart out/ai-agents-16x9.mp4
echo DONE
