import json
import re
import subprocess
from collections import Counter, defaultdict
from fractions import Fraction

from .common import chapters, duration, read, require, selected_track


def streams(path):
    data = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path])
    return {s['codec_type']: s for s in json.loads(data)['streams']}


def check_movie(path):
    info = streams(path)
    video = info['video']
    require((video['codec_name'], video['width'], video['height'], Fraction(video['avg_frame_rate']))
            == ('h264', 1920, 1080, 30), f'Проверь формат {path}')
    require(info['audio']['codec_name'] == 'aac', 'Ожидается AAC')
    result = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-xerror', '-i', path,
                             '-vf', 'blackdetect=d=0.8:pix_th=0.05', '-af', 'ebur128=peak=true',
                             '-f', 'null', '-'], capture_output=True, text=True, check=True)
    log = result.stderr
    require('black_start:' not in log, 'Чёрный экран ≥ 0,8 с')
    loudness = float(re.findall(r'I:\s+([-\d.inf]+) LUFS', log)[-1])
    require(abs(loudness + 14) <= 0.7, f'Громкость {loudness} LUFS')
    require(abs(float(video['duration']) - float(info['audio']['duration'])) < 0.15,
            'Длительности аудио и видео расходятся')
    return {'seconds': duration(path), 'LUFS': loudness}


def check_reuse(project):
    uses = defaultdict(list)
    for ch in chapters(project):
        for shot in read(ch / 'storyboard.json')['shots']:
            if shot.get('kind') in ('video', 'image') and shot.get('source'):
                history = uses[shot['source']]
                n = int(ch.name[2:])
                if shot['kind'] == 'video' and history:
                    require(n - history[-1] >= 2, f"Повтор видео {shot['source']} в {ch.name}")
                history.append(n)
                require(len(history) <= 3, f"Больше трёх повторов {shot['source']}")


def check_edit(ch):
    board = read(ch / 'storyboard.json')
    shots = board['shots']
    require(shots and shots[0]['start'] == 0, 'Первый план должен начинаться в 0')
    if ch.name == 'ch01':
        require(shots[0]['kind'] == 'video', 'Фильм должен начинаться живым видео')
    voice = ch / 'voice'
    length = duration(voice / 'voice.wav')
    words = read(voice / 'voice.captions.json')
    require(words and words[-1]['endMs'] <= 1000 * length + 200, 'Проверь тайминги диктора')
    end = length + board.get('leadS', 0.5) + 1.5 + sum(g[1] for g in board.get('gaps', [])) / 1000
    tracks = board['tracks']
    require(len(tracks) * 40 >= end, 'Недостаточно музыки')
    for i, track in enumerate(tracks):
        selected_track(track)
        require(not i or track != tracks[i - 1], 'Два одинаковых трека подряд')
    totals = Counter()
    licenses = (ch / 'stock/LICENSES.txt').read_text().splitlines()
    for i, shot in enumerate(shots):
        stop = shots[i + 1]['start'] if i + 1 < len(shots) else end
        seconds = stop - shot['start']
        require(0 < seconds <= 8.5, f'План {i + 1} длится {seconds:.2f} с')
        kind = shot['kind']
        totals[kind] += seconds
        if kind == 'animation':
            require(re.fullmatch(r'Scene\d+', shot['scene']) and len(shot['anchors']) >= 2,
                    'Укажи SceneNN и якоря')
            require((ch / 'anim/code/scenes.tsx').is_file(), 'Отсутствует код анимации')
            continue
        name = shot['file']
        path = ch / 'stock' / name
        require(kind in ('video', 'image') and path.name == name and path.is_file(), f'Проверь {name}')
        require(shot['credit'].strip() and shot['source'].strip(), f'Нет подписи или источника {name}')
        require(any(line.startswith(name + ' — ') and 'http' in line for line in licenses),
                f'Нет записи в LICENSES.txt для {name}')
        require((kind == 'video') == (path.suffix.lower() == '.mp4'), f'Проверь тип {name}')
        if kind == 'video':
            video = streams(path)['video']
            require(video['height'] >= 720 and video['width'] > video['height'], f'Размер {name}')
            require(duration(path) >= seconds + shot.get('offset', 0) - 0.04, f'Слишком короткий {name}')
        if name.startswith('ии-'):
            require(shot['credit'] == 'AI Generation', 'Добавь подпись AI Generation')
    for kind, target in [('video', .6), ('image', .2), ('animation', .2)]:
        share = totals[kind] / end
        require(abs(share - target) <= .10, f'{kind}: доля {share:.0%}, цель {target:.0%}')
    check_reuse(ch.parent)
    return board
