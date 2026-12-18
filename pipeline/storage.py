"""Content-addressed media checkpoints. Only the manifest belongs in Git."""
import os
from pathlib import Path

from .common import ROOT, chapters, digest, output, read, require, save, sources


def media(project):
    for ch in chapters(project):
        for p in sources(ch):
            if p.suffix.lower() in ('.mp4', '.webm', '.mov', '.wav', '.mp3', '.jpg', '.jpeg', '.webp', '.png') or (
                    p.parent.name == 'voice' and p.suffix == '.json'):
                yield p
        if output(project, ch.name).is_file():
            yield output(project, ch.name)
    if output(project, 'film').is_file():
        yield output(project, 'film')


def sync(project, restore=False):
    from video.scripts.upload_r2 import client, exists
    s3, bucket = client()
    manifest = project / 'media.json'
    prefix = f'ocean-full-production/{project.name}/'
    if restore:
        for name, sha in read(manifest).items():
            p = (ROOT / name).resolve()
            require(p.is_relative_to(project) or p in [output(project, c.name) for c in chapters(project)]
                    or p == output(project, 'film'), 'Некорректный путь медиа')
            if p.exists():
                require(digest(p) == sha, f'Локальная версия отличается: {name}')
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            temp = p.with_name('.' + p.name + '.part')
            s3.download_file(bucket, prefix + sha, str(temp))
            require(digest(temp) == sha, f'Ошибка SHA256 {name}')
            temp.replace(p)
        return
    files = {}
    if manifest.exists():
        for name in read(manifest):
            require((ROOT / name).exists(), f'Сначала восстанови {name} через restore')
    for p in media(project):
        sha = digest(p)
        key = prefix + sha
        if not exists(s3, bucket, key):
            s3.upload_file(str(p), bucket, key)
        require(s3.head_object(Bucket=bucket, Key=key)['ContentLength'] == p.stat().st_size,
                f'Размер в R2 отличается: {p}')
        files[p.relative_to(ROOT).as_posix()] = sha
    save(manifest, files)
