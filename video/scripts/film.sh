#!/usr/bin/env bash
# Склейка фильма с ЕДИНОЙ громкостью:
#   заставка → (слайд главы → глава) × N → концовка «Подпишись».
# Звук глав рендерится заново без помастерного выравнивания (голос везде −16 LUFS, музыка по одной формуле),
# заставка/слайды/концовка подгоняются под уровень глав, затем весь фильм мастерится ОДНИМ проходом
# (линейное усиление) — соотношение голоса и музыки одинаково во всех главах.
# Картинка глав берётся из готовых out/<prefix>-chNN.mp4 без перекодирования.
#
#   scripts/film.sh <имя-фильма> <prefix-файлов> <prefix-композиций> <число глав>
#   scripts/film.sh sperm-whale-film sperm-whale SpermWhale 7
#   CARD=Card-orcas-ch MID_AFTER=4 scripts/film.sh orcas-film orcas Orcas 8
# Переменные: CARD — префикс композиций слайдов глав (по умолчанию Card-ch);
#   MID_AFTER — после какой главы вставить «Подпишись» (Mid-Subscribe), пусто — без вставки.
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="${1:?имя}"; FILE="${2:?prefix файлов}"; COMP="${3:?prefix композиций}"; N="${4:?число глав}"
INTRO_LUFS=-17
CARD="${CARD:-Card-ch}"; MID_AFTER="${MID_AFTER:-}"
mkdir -p out
T=$(mktemp -d out/film-tmp.XXXXXX)
trap 'rm -rf "$T"' EXIT
CLOUD_SHELL=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
if [[ -z "${REMOTION_BROWSER:-}" && -x "$CLOUD_SHELL" ]]; then export REMOTION_BROWSER="$CLOUD_SHELL"; fi
npx tsc -p .

lufs() { ffmpeg -hide_banner -i "$1" -af ebur128 -f null - 2>&1 | grep -E '^\s+I:' | tail -1 | grep -oE '\-?[0-9.]+'; }
# Сегмент «оформления» (заставка/слайд/концовка): видео отдельно, звук — к целевой громкости.
# У Remotion и libx264 разные time_base. concat интерпретирует все пакеты в шкале первого файла.
video_only() {
    ffmpeg -v error -y -i "$1" -map 0:v -c copy -video_track_timescale 90000 "$2"
}

deco() { # <composition> <id> <target LUFS>
	npx remotion render "${REMOTION_ENTRY:-src/index.ts}" --concurrency="${CONCURRENCY:-4}" "$1" "$T/$2.mp4" --log=error
	video_only "$T/$2.mp4" "$T/$2.v.mp4"
	ffmpeg -v error -y -i "$T/$2.mp4" -map 0:a -ar 48000 -ac 2 -c:a pcm_s16le "$T/$2.raw.wav"
	local g; g=$(python3 -c "print(round($3-($(lufs "$T/$2.raw.wav")),2))")
	# Звук обрезается ровно по длине картинки — иначе на стыках копится рассинхрон.
	local vd; vd=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$T/$2.v.mp4")
	ffmpeg -v error -y -i "$T/$2.raw.wav" -af "volume=${g}dB,atrim=0:${vd},apad=whole_dur=${vd}" -ar 48000 -ac 2 -c:a pcm_s16le "$T/$2.wav"
	echo "  $2: звук ${g} дБ → $3 LUFS"
}

echo "Заставка, слайды, концовка…"
deco Intro-KokoCrabs intro $INTRO_LUFS
deco Outro-Subscribe outro $INTRO_LUFS
if [[ -n "$MID_AFTER" ]]; then deco Mid-Subscribe mid $INTRO_LUFS; fi
SEG=(intro)
for i in $(seq -f "%02g" 1 "$N"); do
	# Слайд главы — без звука: тишина ровно по длине картинки.
	npx remotion render "${REMOTION_ENTRY:-src/index.ts}" --concurrency="${CONCURRENCY:-4}" "$CARD$i" "$T/card$i.mp4" --log=error --muted
	video_only "$T/card$i.mp4" "$T/card$i.v.mp4"
	cd_=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$T/card$i.v.mp4")
	ffmpeg -v error -y -f lavfi -i "anullsrc=r=48000:cl=stereo" -t "$cd_" -c:a pcm_s16le "$T/card$i.wav"
	echo "Глава $i: звук без помастерного выравнивания…"
	npx remotion render "${REMOTION_ENTRY:-src/index.ts}" --concurrency="${CONCURRENCY:-4}" "$COMP-ch$i" "$T/ch$i.wav" --codec=wav --log=error
	video_only "out/$FILE-ch$i.mp4" "$T/ch$i.v.mp4"
	vd=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$T/ch$i.v.mp4")
	ffmpeg -v error -y -i "$T/ch$i.wav" -af "atrim=0:${vd},apad=whole_dur=${vd}" -ar 48000 -ac 2 -c:a pcm_s16le "$T/ch$i.n.wav"
	mv "$T/ch$i.n.wav" "$T/ch$i.wav"
	SEG+=("card$i" "ch$i")
	if [[ -n "$MID_AFTER" && "$((10#$i))" == "$MID_AFTER" ]]; then SEG+=(mid); fi
done
SEG+=(outro)

: > "$T/v.txt"; : > "$T/a.txt"
for s in "${SEG[@]}"; do
	echo "file '$(realpath "$T/$s.v.mp4")'" >> "$T/v.txt"
	echo "file '$(realpath "$T/$s.wav")'" >> "$T/a.txt"
done
echo "Склейка…"
ffmpeg -v error -y -f concat -safe 0 -i "$T/v.txt" -c copy "$T/video.mp4"
ffmpeg -v error -y -f concat -safe 0 -i "$T/a.txt" -c:a pcm_s16le "$T/audio.wav"
ffmpeg -v error -y -i "$T/video.mp4" -i "$T/audio.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest "$T/mux.mp4"
scripts/master.sh "$T/mux.mp4" "out/$NAME.mp4"
ffprobe -v error -show_entries format=duration,size -of compact "out/$NAME.mp4"
echo "Готово: out/$NAME.mp4"
