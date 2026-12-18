#!/usr/bin/env python3
"""Сколько раз каждый стоковый файл используется во всём фильме (все главы проекта).

Правила: один и тот же файл — не больше 3 раз за фильм; один видеоклип — не в двух соседних главах
(между главами с ним должна быть хотя бы одна глава без него).
Считает вхождения имён файлов (.mp4/.mov/.webm/.jpg/.jpeg/.png/.webp) в строки src/stock конфигов
video/src/chapters/<проект>/chNN/chNN.config.tsx, включая константы (const X = 'файл').

    python3 video/scripts/stock_usage.py ancient-ocean-2 [--max 3]
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'src' / 'chapters'
FILE = re.compile(r"'([^'\n]+\.(?:mp4|mov|webm|jpe?g|png|webp))'", re.I)
CONST = re.compile(r"^const\s+(\w+)\s*=\s*'([^'\n]+\.(?:mp4|mov|webm|jpe?g|png|webp))'", re.I | re.M)


def usage(cfg: Path) -> Counter:
    if cfg.name == 'storyboard.json':
        shots = json.loads(cfg.read_text())['shots']
        return Counter(shot['file'] for shot in shots if 'file' in shot)
    text = cfg.read_text(encoding='utf-8')
    plans = text[text.find('plans:'):text.find('extraSfx')] if 'plans:' in text else text
    plans = '\n'.join(l for l in plans.splitlines() if not l.strip().startswith('//'))
    c = Counter(m.group(1) for m in FILE.finditer(plans))
    for name, f in CONST.findall(text):
        n = len(re.findall(rf'\b{name}\b', plans))
        if n:
            c[f] += n
    return c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--max', type=int, default=3)
    a = ap.parse_args()
    total: Counter = Counter()
    where: dict[str, list[str]] = {}
    configs = sorted((ROOT.parents[2] / 'projects' / a.project).glob('ch*/storyboard.json'))
    if not configs:
        configs = sorted((ROOT / a.project).glob('ch*/ch*.config.tsx'))
    if not configs:
        sys.exit('Нет глав проекта')
    for cfg in configs:
        for f, n in usage(cfg).items():
            total[f] += n
            where.setdefault(f, []).append(f'{cfg.parent.name}×{n}')
    chapters = {cfg.parent.name: usage(cfg) for cfg in configs}
    names = sorted(chapters)
    adjacent = 0
    for x, y in zip(names, names[1:]):
        for f in sorted(set(chapters[x]) & set(chapters[y])):
            if re.search(r'\.(mp4|mov|webm)$', f, re.I):
                adjacent += 1
                print(f'  ❌ соседние главы {x} и {y}: {f}')
    bad = 0
    for f, n in total.most_common():
        flag = '  ❌' if n > a.max else ''
        bad += n > a.max
        print(f'{n:3d}  {f}  ({", ".join(where[f])}){flag}')
    print(f'\nфайлов: {len(total)}, превышений (> {a.max}): {bad}, видео в соседних главах: {adjacent}')
    return 1 if bad or adjacent else 0


if __name__ == '__main__':
    sys.exit(main())
