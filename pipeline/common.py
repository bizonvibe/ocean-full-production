import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / 'video'
SCRIPTS = VIDEO / 'scripts'
BOOK = ROOT / 'brand/Sound Brand Book'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(f.name, path)


def run(*args):
    subprocess.run(args, check=True, cwd=ROOT)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def duration(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                                          'format=duration', '-of', 'csv=p=0', path]))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def output(project, part):
    return VIDEO / 'out' / f'{project.name}-{part}.mp4'


def chapters(project):
    return sorted(project.glob('ch[0-9][0-9]'))


def sources(ch):
    return sorted(p for p in ch.rglob('*') if p.is_file() and not p.name.startswith('.')
                  and '__pycache__' not in p.parts)


def fingerprint(ch, archived=None):
    # A clean voice runner has only tracked files and the SHA-256 manifest for large assets.
    files_by_name = {}
    for name, sha in (archived or {}).items():
        path = ROOT / name
        if path.is_relative_to(ch):
            files_by_name[str(path.relative_to(ch))] = sha
    for path in sources(ch):
        files_by_name[str(path.relative_to(ch))] = digest(path)
    files = sorted(files_by_name.items(), key=lambda pair: Path(pair[0]))
    return hashlib.sha256(json.dumps(files).encode()).hexdigest()


def selected_track(name):
    track = (BOOK / name).resolve()
    require(track.is_relative_to(BOOK) and track.suffix == '.mp3' and track.is_file(),
            f'Нет трека в Sound Brand Book: {name}')
    return track


def logged_run(name, *args, env=None):
    """Retain local diagnostics without streaming thousands of progress lines to chat."""
    path = ROOT / '.cache' / 'logs' / (name + '.log')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as log:
        result = subprocess.run(args, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        with path.open('rb') as log:
            log.seek(max(0, path.stat().st_size - 8192))
            tail = log.read().decode(errors='replace').splitlines()[-12:]
        tail = [line[-400:] for line in tail]
        raise ValueError(f'{name} ({result.returncode}), {path}\n' + '\n'.join(tail)[-1600:])
