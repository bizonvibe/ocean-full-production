#!/usr/bin/env python3
"""
Единая цветокоррекция фильмов KoKo Crabs → assets/grade/koko-ocean.cube (3D LUT 33³, формат .cube).
Мягкий «документальный» вид: лёгкая S-кривая контраста, бирюзовые тени, тёплые света, +6 % насыщенности.
Применяется в scripts/render.sh ко всем главам (GRADE=0 — без коррекции). Пересоздать: python3 scripts/make_lut.py
"""
from pathlib import Path

N = 33
OUT = Path(__file__).resolve().parents[1] / 'assets/grade/koko-ocean.cube'


def clamp(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def curve(x):
    s = x * x * (3 - 2 * x)          # smoothstep — S-кривая
    return x * 0.86 + s * 0.14         # 14 % S-кривой: контраст без «пережога»


def grade(r, g, b):
    r, g, b = curve(r), curve(g), curve(b)
    l = 0.2126 * r + 0.7152 * g + 0.0722 * b
    sh, hi = (1 - l) ** 2, l ** 2       # вес теней и светов
    r += -0.012 * sh + 0.018 * hi      # тени — в бирюзу, света — теплее
    g += 0.006 * sh + 0.008 * hi
    b += 0.020 * sh - 0.014 * hi
    l = 0.2126 * r + 0.7152 * g + 0.0722 * b
    sat = 1.06
    return tuple(clamp(l + (c - l) * sat) for c in (r, g, b))


def main():
    lines = ['TITLE "KoKo Crabs ocean grade"', f'LUT_3D_SIZE {N}', 'DOMAIN_MIN 0 0 0', 'DOMAIN_MAX 1 1 1']
    for bi in range(N):                # .cube: красный меняется быстрее всех
        for gi in range(N):
            for ri in range(N):
                lines.append('%.6f %.6f %.6f' % grade(ri / (N - 1), gi / (N - 1), bi / (N - 1)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text('\n'.join(lines) + '\n')
    print(f'{OUT} ({N}³)')


if __name__ == '__main__':
    main()
