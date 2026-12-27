#!/usr/bin/env bash
# Build branded video and a short, continuously looping README preview from the clean RTX render.
set -euo pipefail
cd "$(dirname "$0")/.."
input=${1:-renders/G_motor.mp4}
avatar=${2:-docs/media/Jacob_Ga.jpg}
out=${3:-docs/media}
command -v gifsicle >/dev/null || { echo "Install Gifsicle with --lossy support" >&2; exit 1; }
[[ ! "$input" -ef "$out/G_motor.mp4" ]] || { echo "Choose a separate output directory" >&2; exit 1; }
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
font=${FONT_BOLD:-/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-bold.otf}
test -f "$font" || { echo "Set FONT_BOLD to an installed Helvetica-compatible bold font" >&2; exit 1; }
run() { ffmpeg -nostdin -loglevel error -y -filter_complex_threads 3 "$@"; }
# Precompute a soft top vignette and bottom-left label shading only once.
run -f lavfi -i 'color=c=0x050c14:s=1920x1080,format=rgba' -vf \
  "geq=r=5:g=12:b=20:a='198*pow(max(0,1-Y/370),1.42)*(0.65+0.35*pow(abs(X-960)/960,0.7))+200*pow(max(0,(Y-800)/280),1.35)*max(0,1-X/1280)'" \
  -frames:v 1 "$tmp/shade.png"
run -i "$avatar" -vf "scale=460:460,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip(229-hypot(X-229.5,Y-229.5),0,1)',scale=102:102:flags=lanczos" -frames:v 1 "$tmp/logo.png"
base="fontfile=$font:fontcolor=white:shadowcolor=black@0.32:shadowx=1:shadowy=2"
header="[0:v][1:v]overlay=0:0[shaded];[shaded][2:v]overlay=1518:51,drawtext=$base:fontsize=112:text='G_motor':x=70:y=54,drawtext=$base:fontsize=24:text='CONTRIBUTOR':x=1646:y=65,drawtext=$base:fontsize=43:text='Jacob_Ga':x=1645:y=103"
labels=('Unitree S288' 'DJI M3508 P19' 'Unitree GO-M8010-6' 'DJI GM6020' 'DJI M2006 P36' 'DJI Snail 2305')
for i in "${!labels[@]}"; do
    t=$((3+3*i))
    fade="clip(min((t-$t)/0.33,($t+2.6-t)/0.33),0,1)"
    header+=",drawtext=$base:fontsize=44:text='${labels[$i]}':x=72:y=984:alpha='$fade':enable='between(t,$t,$t+2.6)'"
done
run -i "$input" -i "$tmp/shade.png" -i "$tmp/logo.png" -filter_complex "$header" -an \
  -c:v libx264 -threads 8 -crf 19 -preset medium -pix_fmt yuv420p -movflags +faststart "$out/G_motor.mp4"

# Hold the opening shot for 1.5 s, then show a second of motion for each motor.
# Sample each close-up from the 24 fps camera dwell, omitting the zoom transitions.
select_frames="lt(n,36)"
for start in 90 162 234 306 378 450; do
    select_frames+="+between(n,$start,$((start+23)))"
done
run -i "$out/G_motor.mp4" -filter_complex \
  "select='$select_frames',setpts=N/24/TB,fps=10,scale=768:432:flags=lanczos,hqdn3d=1.8:1.6:4:4,split=2[m][n];[m]palettegen=max_colors=224[p];[n][p]paletteuse=dither=none:diff_mode=rectangle" \
  -loop 0 "$tmp/loop.gif"
gifsicle -O3 --lossy=35 "$tmp/loop.gif" -o "$out/G_motor.gif"
