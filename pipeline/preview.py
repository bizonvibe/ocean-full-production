"""Disposable review assets. The final assembly and R2 manifest never read this directory."""
import subprocess
import tempfile
from pathlib import Path

from .common import ROOT, digest, read, require, save
from .quality import streams


def make(ch, master, record, *, compact=True):
    folder = ROOT / 'previews' / ch.parent.name
    folder.mkdir(parents=True, exist_ok=True)
    # New revisions never reuse a previous chapter's link, even on a failed encode.
    stem = f"{ch.name}-{record['video'][:12]}"
    movie = folder / (stem + '.mp4')
    receipt = movie.with_suffix('.json')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        if compact:
            if not (movie.is_file() and receipt.exists() and
                    read(receipt) == {'source': record['video'], 'copy': digest(movie)}):
                temp = Path(tmp) / movie.name
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', master,
                                '-map', '0:v:0', '-map', '0:a:0', '-vf', 'scale=1280:720',
                                '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                                '-b:v', '1550k', '-maxrate', '1950k', '-bufsize', '3000k',
                                '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', temp], check=True)
                info = streams(temp)
                v, a = info['video'], info['audio']
                require((v['width'], v['height'], v['codec_name'], a['codec_name']) ==
                        (1280, 720, 'h264', 'aac') and all(
                            abs(float(s['duration']) - record['seconds']) < .15 for s in (v, a)),
                        'Проверь длительность и формат копии')
                temp.replace(movie)
                save(receipt, {'source': record['video'], 'copy': digest(movie)})
            print(f"Чат · {movie.stat().st_size / 1e6:.1f} МБ · {movie}")

        shots = read(ch / 'storyboard.json')['shots']
        frames = [round(s['start'] * 30) for s in shots] + [int(record['seconds'] * 30)]
        samples = sorted({n for x, y in zip(frames, frames[1:])
                          for n in (x, (x + y) // 2, y - 1) if x <= n < y})
        sheet = folder / (stem + '-shots.jpg')
        if samples and not sheet.exists():
            select = '+'.join(f'eq(n\\,{n})' for n in samples)
            vf = f'select={select},scale=288:162,tile=6x{(len(samples)+5)//6}'
            temp = Path(tmp) / sheet.name
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', master,
                            '-vf', vf, '-frames:v', '1', '-q:v', '2', temp], check=True)
            temp.replace(sheet)
        if samples:
            print('Кадры ·', sheet)
