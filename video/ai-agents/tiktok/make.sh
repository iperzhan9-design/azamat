#!/bin/bash
# 9:16 из готового 16:9: размытый фон + видео по центру + заголовки
set -e
cd "$(dirname "$0")/.."
[ -f tiktok/overlay.png ] || node tiktok/frame.cjs
ffmpeg -y -loglevel error -i out/ai-agents-16x9.mp4 -i tiktok/overlay.png -filter_complex \
 "[0:v]split[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=12,scale=1080:1920,eq=brightness=-0.22[bg];[b]scale=1080:608[fg];[bg][fg]overlay=0:680[v];[v][1:v]overlay=0:0[o]" \
 -map "[o]" -map 0:a -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy -movflags +faststart out/ai-agents-tiktok-9x16.mp4
