#!/usr/bin/env bash
# Check a finished tour and copy it out. Usage: bash check.sh FILM_DIR DEST_DIR NAME
# Prints a few short lines and writes FILM_DIR/frames.jpg (12 frames from the real video).
set -e; export PATH="$PATH:/c/ffmpeg"; cd "$1"
get() { ffprobe -v error -select_streams "$1" -show_entries stream=duration -of csv=p=0 tour.mp4 | tr -d '\r,'; }
V=$(get v); A=$(get a); echo "video ${V}s  audio ${A}s  (should match)"
ffmpeg -hide_banner -i tour.mp4 -vn -af "ebur128,silencedetect=n=-50dB:d=3" -f null - 2>&1 | grep -E "^ +I: |silence_duration"
ffmpeg -y -v error -i tour.mp4 -vf "fps=12/$V,scale=480:-1,tile=4x3" -frames:v 1 frames.jpg
mkdir -p "$2"; cp tour.mp4 "$2/$3.mp4"; cp tour.srt "$2/$3.srt"; ls -la "$2" | grep "$3"
