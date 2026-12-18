"""Content-addressed media checkpoints. Only the manifest belongs in Git."""

import os

from . import remote_storage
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


def local_access():
    keys = ('R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY', 'R2_BUCKET')
    return all(os.getenv(key) for key in keys) and bool(os.getenv('R2_ACCOUNT_ID') or os.getenv('R2_ENDPOINT'))


def sync(project, restore=False):
    local = local_access()
    if local:
        from video.scripts.upload_r2 import client, exists
        s3, bucket = client()
    paths = {}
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
            if not local:
                paths[p] = sha
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            temp = p.with_name('.' + p.name + '.part')
            s3.download_file(bucket, prefix + sha, str(temp))
            require(digest(temp) == sha, f'Ошибка SHA256 {name}')
            temp.replace(p)
        if paths:
            remote_storage.sync(project, paths, restore=True)
        return
    files = {}
    if manifest.exists():
        for name in read(manifest):
            require((ROOT / name).exists(), f'Сначала восстанови {name} через restore')
    for p in media(project):
        sha = digest(p)
        files[p.relative_to(ROOT).as_posix()] = sha
        if not local:
            paths[p] = sha
            continue
        key = prefix + sha
        if not exists(s3, bucket, key):
            s3.upload_file(str(p), bucket, key)
        require(s3.head_object(Bucket=bucket, Key=key)['ContentLength'] == p.stat().st_size,
                f'Размер в R2 отличается: {p}')
    if paths:
        remote_storage.sync(project, paths)
    save(manifest, files)
