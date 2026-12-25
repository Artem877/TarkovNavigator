#!/usr/bin/env bash
# Usage: bash make_video.sh /path/to/scene-directory /path/to/original-music.wav output.mp4
set -euo pipefail
src="$(realpath "$1")"; audio="$(realpath "$2")"; out="$(realpath -m "$3")"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
dur=(4 5 5 5 5 6)
for i in 0 1 2 3 4 5; do
  n=$((dur[i]*30)); end=$(awk -v d="${dur[i]}" 'BEGIN {printf "%.2f", d-0.18}')
  ffmpeg -hide_banner -loglevel error -y -i "$src/scene-$i.png" -vf "scale=2160:3840,zoompan=z='1+0.026*on/$n':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=$n:s=1080x1920:fps=30,fade=t=in:st=0:d=0.16:color=0x101b17,fade=t=out:st=$end:d=0.18:color=0x101b17,format=yuv420p" -an -frames:v "$n" -c:v libx264 -preset fast -crf 21 -threads 3 "$work/s$i.mp4"
  printf "file '%s'\n" "$work/s$i.mp4" >> "$work/list.txt"
done
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$work/list.txt" -i "$audio" -map 0:v:0 -map 1:a:0 -c:v copy -af "volume=5dB,afade=t=in:st=0:d=0.2,afade=t=out:st=28.7:d=1.3" -c:a aac -b:a 160k -t 30 -movflags +faststart "$out"
