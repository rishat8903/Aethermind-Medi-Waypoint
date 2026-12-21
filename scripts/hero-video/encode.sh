#!/bin/sh
# Usage: HOLD=<sec> encode.sh <outDir> <name>  -> <outDir>/<name>.webm, .mp4, .jpg
set -e
D=$1; N=$2; HOLD=${HOLD:-2}
START=$(node -e "console.log(require(require('path').resolve('$D/marks.json')).start/1000+0.4)")
# Screencast frames have uneven timing: make a constant-rate intermediate first.
awk '{ if ($0 ~ /^duration -/) print "duration 0.001"; else print }' $D/frames/list.txt > $D/frames/list2.txt
ffmpeg -v error -y -f concat -safe 0 -i $D/frames/list2.txt -fps_mode cfr -r 30 -c:v libx264 -crf 12 -pix_fmt yuv420p $D/cfr.mp4
VF="trim=start=$START,setpts=(PTS-STARTPTS)/1.6,fps=30,scale=390:-2:flags=lanczos,tpad=stop_mode=clone:stop_duration=$HOLD"
ffmpeg -v error -y -i $D/cfr.mp4 -vf "$VF" -an -c:v libvpx-vp9 -b:v 0 -crf 34 -row-mt 1 -deadline good -pix_fmt yuv420p $D/$N.webm
ffmpeg -v error -y -i $D/cfr.mp4 -vf "$VF" -an -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -movflags +faststart $D/$N.mp4
ffmpeg -v error -y -i $D/poster.png -vf "scale=390:-2:flags=lanczos" -q:v 4 $D/$N.jpg
ls -la $D/$N.* | awk '{print $5, $9}'
ffprobe -v error -show_entries format=duration -of csv=p=0 $D/$N.mp4
