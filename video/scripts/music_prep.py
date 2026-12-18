#!/usr/bin/env python3
"""Подготовка музыкального трека к главе (правила AGENTS.md: «Пики музыки», docs/03-montage-rules.md).

  python3 scripts/music_prep.py <вход.mp3> <выход.wav> [--seconds 45]

1. Выравнивание по кратковременной громкости: dynaudnorm с окном ≈ 3,5 с (кадр 0,5 с × 7),
   подъём тихих мест не больше +6 дБ — громкие места под голосом уходят вниз, провалы не тонут.
2. Лимитер только на музыке (до смешивания с голосом и эффектами): порог на 2 дБ ниже пика
   выровненного трека, без компенсации усиления — ловит редкие пики (подавление 1–3 дБ).
3. Печатает LUFS результата по первым --seconds секундам (сколько трек звучит в главе):
   это значение идёт в musicCues[].lufs, громкость считает musicVolumeFor.
"""
import argparse
import re
import subprocess


def ff(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *args], capture_output=True, text=True, check=True).stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--seconds', type=float, default=45)
    a = ap.parse_args()
    lev = 'dynaudnorm=f=500:g=7:m=2:p=0.9'
    log = ff(['-i', a.src, '-af', f'{lev},volumedetect', '-f', 'null', '-'])
    peak = float(re.findall(r'max_volume: (-?[\d.]+) dB', log)[-1])
    limit = 10 ** ((peak - 2) / 20)
    ff(['-y', '-i', a.src, '-af', f'{lev},alimiter=limit={limit:.4f}:attack=5:release=80:level=disabled',
        '-ar', '48000', '-ac', '2', a.out])
    log = ff(['-t', str(a.seconds), '-i', a.out, '-af', 'ebur128', '-f', 'null', '-'])
    lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', log)[-1])
    print(f'{lufs:.1f}')


if __name__ == '__main__':
    main()
