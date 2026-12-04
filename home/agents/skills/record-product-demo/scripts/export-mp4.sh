#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--help" ]]; then
  printf '%s\n' 'Usage: export-mp4.sh INPUT_VIDEO OUTPUT.mp4 [ALIGNED_AUDIO]'
  exit 0
fi
if (( $# < 2 || $# > 3 )) || [[ "$2" != *.mp4 ]]; then
  printf '%s\n' 'Usage: export-mp4.sh INPUT_VIDEO OUTPUT.mp4 [ALIGNED_AUDIO]' >&2
  exit 2
fi

input="$1"
output="$2"
audio="${3:-}"
[[ "$output" == /* ]] || output="./$output"
if [[ -e "$output" || -L "$output" ]]; then
  printf 'Output already exists: %s\n' "$output" >&2
  exit 2
fi
if [[ ! -f "$input" || ( -n "$audio" && ! -f "$audio" ) ]]; then
  printf '%s\n' 'The input video or audio file does not exist.' >&2
  exit 2
fi

work_dir="$(mktemp -d "$(dirname "$output")/.demo-export.XXXXXX")"
trap 'rm -f "$work_dir/video.mp4"; rmdir "$work_dir"' EXIT
temporary="$work_dir/video.mp4"

inputs=(-i "$input")
audio_flags=(-map '0:a:0?')
if [[ -n "$audio" ]]; then
  inputs+=(-i "$audio")
  audio_flags=(-map 1:a:0 -af apad -shortest)
fi

ffmpeg -nostdin -hide_banner -loglevel error "${inputs[@]}" -map 0:v:0 "${audio_flags[@]}" \
  -vf 'pad=ceil(iw/2)*2:ceil(ih/2)*2' -c:v libx264 \
  -pix_fmt yuv420p -crf 20 -preset veryfast -c:a aac -movflags +faststart "$temporary"

ffmpeg -nostdin -v error -xerror -i "$temporary" -map 0:v:0 -map '0:a:0?' -f null -
ffprobe -v error -show_entries stream=codec_name,width,height:format=duration -of json "$temporary"
ln "$temporary" "$output"
printf 'Exported %s\n' "$output"
