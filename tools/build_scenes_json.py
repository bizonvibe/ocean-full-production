"""Собирает scenes.json главы из её README.md (ТЗ) и проверяет, что все id из ТЗ есть в SVG.

Использование: python3 tools/build_scenes_json.py projects/<topic>/chNN/anim
"""
import json, os, re, sys


def secs(s):
    s = s.replace('⚓', '').strip()
    m = re.findall(r'\d+(?:\.\d+)?', s)
    return [float(x) for x in m]


def table(block, header_word):
    """Строки markdown-таблицы, идущей после строки с header_word."""
    i = block.find(header_word)
    if i < 0:
        return []
    rows = []
    for line in block[i:].splitlines()[1:]:
        line = line.strip()
        if not line.startswith('|'):
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if set(''.join(cells)) <= set('-: '):
            continue
        rows.append(cells)
    return rows[1:]  # без заголовка


def ids_in(cell):
    return re.findall(r'`([a-z][a-z0-9-]*)`', cell)


def main(chapter_dir):
    md = open(os.path.join(chapter_dir, 'README.md'), encoding='utf-8').read()
    title = re.search(r'^# (.+)$', md, re.M).group(1)
    folder = os.path.normpath(chapter_dir)
    if os.path.basename(folder) == 'anim':
        folder = os.path.dirname(folder)
    num = int(re.match(r'(?:ch)?(\d+)', os.path.basename(folder)).group(1))
    scenes, errors = [], []
    for block in re.split(r'\n## Сцена ', md)[1:]:
        head = block.splitlines()[0]
        sid = re.search(r'\(`(scene-[^`]+)`\)', head).group(1)
        start, end = secs(re.search(r'\*\*Тайминг:\*\*([^\n]+)', block).group(1))[:2]
        nar = re.search(r'\*\*Диктор \(([^)]*)\):\*\*\s*«(.+?)»', block, re.S)
        goal = re.search(r'\*\*Цель:\*\*\s*([^\n]+)', block)
        layers = []
        for cells in table(block, '**Слои:**'):
            f = re.search(r'`([^`]+\.svg)`', cells[0]).group(1)
            layers.append({'file': 'layers/' + f, 'z': int(f[:2]), 'elements': ids_in(cells[1]), 'description': cells[2]})
        anims = []
        for cells in table(block, '**Покадровый план:**'):
            t = secs(cells[0])
            anims.append({'startSec': t[0], 'endSec': t[1] if len(t) > 1 else t[0],
                          'anchor': '⚓' in cells[0] + cells[1], 'targets': ids_in(cells[1]) or [cells[1]],
                          'action': cells[2], 'params': cells[3]})
        extra = {}
        for key, name in (('ambient', 'Постоянное движение'), ('camera', 'Камера'), ('transitionOut', 'Переход'), ('sfx', 'Звук')):
            m = re.search(r'\*\*' + name + r'[^*]*:\*\*\s*([^\n]+)', block)
            if m:
                extra[key] = m.group(1).split(' **')[0].strip()
        scenes.append({'id': sid, 'title': head.split(' (`')[0].split('—', 1)[-1].strip(),
                       'startSec': start, 'endSec': end,
                       'narration': ' '.join(nar.group(2).split()) if nar else '',
                       'narrationSec': secs(nar.group(1))[:2] if nar else [],
                       'goal': goal.group(1).strip() if goal else '',
                       'photoPrompt': os.path.exists(os.path.join(chapter_dir, sid, 'prompt.md')),
                       'layers': layers, 'animations': anims, **extra})
        # проверка id
        svg_ids = set()
        for l in layers:
            p = os.path.join(chapter_dir, sid, l['file'])
            if not os.path.exists(p):
                errors.append(f'{sid}: нет файла {l["file"]}')
                continue
            svg_ids |= set(re.findall(r'id="([^"]+)"', open(p, encoding='utf-8').read()))
        for a in anims:
            for t in a['targets']:
                if re.fullmatch(r'[a-z][a-z0-9-]*', t) and t not in svg_ids:
                    errors.append(f'{sid}: id `{t}` из ТЗ не найден в слоях')
    out = {'chapter': num, 'title': title, 'fps': 30, 'width': 1920, 'height': 1080,
           'durationSec': max(s['endSec'] for s in scenes), 'scenes': scenes}
    prev = 0.0
    for sc in sorted(scenes, key=lambda x: x['startSec']):
        if sc['startSec'] < prev or sc['endSec'] <= sc['startSec']:
            errors.append(f"Проверь границы сцены {sc['id']}")
        prev = sc['endSec']
    with open(os.path.join(chapter_dir, 'scenes.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f'{len(scenes)} сцен → scenes.json')
    for e in errors:
        print('ОШИБКА:', e)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
