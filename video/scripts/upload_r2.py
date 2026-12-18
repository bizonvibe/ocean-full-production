#!/usr/bin/env python3
"""
Выложить готовый фильм в Cloudflare R2 в папку с датой и выдать ссылку на скачивание.

  python3 scripts/upload_r2.py out/<проект>-film.mp4 --name "Название-фильма-1080p.mp4" \
      [--extra ../credits/<проект>-youtube.txt] [--dry-run]

Папка — дата ГГГГ-ММ-ДД в корне бакета: скрипт находит самую позднюю такую папку и прибавляет 2 дня
(если папок с датой ещё нет — сегодняшняя дата). В R2 нет настоящих папок: папка появляется вместе с файлом.
Если в этой папке уже есть файл с тем же именем — остановка, ничего не перезаписывается.

Ключи (GitHub Secrets репозитория, в облачной сессии — переменные окружения с теми же именами):
  R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET; необязательно R2_ENDPOINT.
Ссылка — presigned URL на 7 дней с response-content-disposition=attachment (браузер скачивает, а не играет).
Ссылку отдавать только пользователю. Ключи никогда не печатать.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.exceptions import ClientError

DATE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})/$')
STEP_DAYS = 2
LINK_SECONDS = 7 * 24 * 3600


def client():
    miss = [k for k in ('R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY', 'R2_BUCKET') if not os.environ.get(k)]
    endpoint = os.environ.get('R2_ENDPOINT', '').strip()
    if not endpoint:
        if not os.environ.get('R2_ACCOUNT_ID'):
            miss.append('R2_ACCOUNT_ID')
        else:
            endpoint = f"https://{os.environ['R2_ACCOUNT_ID'].strip()}.r2.cloudflarestorage.com"
    if miss:
        sys.exit('Нет ключей R2 в окружении: ' + ', '.join(miss) +
                 '. Они лежат в GitHub Secrets; в облачной сессии их нужно добавить в окружение с теми же именами.')
    s3 = boto3.client('s3', endpoint_url=endpoint, region_name='auto',
                      aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'].strip(),
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'].strip())
    return s3, os.environ['R2_BUCKET'].strip()


def next_folder(s3, bucket):
    dates = []
    for page in s3.get_paginator('list_objects_v2').paginate(Bucket=bucket, Delimiter='/'):
        for p in page.get('CommonPrefixes', []):
            m = DATE_RE.match(p['Prefix'])
            if m:
                try:
                    dates.append(dt.date.fromisoformat(m.group(1)))
                except ValueError:
                    pass
    if not dates:
        return dt.date.today().isoformat(), None
    last = max(dates)
    return (last + dt.timedelta(days=STEP_DAYS)).isoformat(), last.isoformat()


def exists(s3, bucket, key):
    try:
        s3.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') in ('404', 'NoSuchKey', 'NotFound'):
            return False
        raise


def link(s3, bucket, key, name):
    ascii_name = re.sub(r'[^A-Za-z0-9._-]+', '-', name).strip('-') or 'film.mp4'
    cd = f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{urllib.parse.quote(name)}'
    return s3.generate_presigned_url('get_object', ExpiresIn=LINK_SECONDS,
                                     Params={'Bucket': bucket, 'Key': key, 'ResponseContentDisposition': cd})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('film', type=Path)
    ap.add_argument('--name', help='имя файла в R2 (по умолчанию — имя локального файла)')
    ap.add_argument('--extra', type=Path, action='append', default=[], help='доп. файлы в ту же папку (описание YouTube)')
    ap.add_argument('--dry-run', action='store_true', help='только показать папку, ничего не загружать')
    ap.add_argument('--receipt', type=Path, help='сохранить дату и контрольные суммы для повторной выдачи')
    a = ap.parse_args()
    for f in [a.film, *a.extra]:
        if not f.is_file():
            sys.exit(f'Нет файла: {f}')

    s3, bucket = client()
    files = [(a.film, a.name or a.film.name)] + [(f, f.name) for f in a.extra]
    hashes = {}
    for src, name in files:
        with src.open('rb') as stream:
            hashes[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
    receipt = json.loads(a.receipt.read_text()) if a.receipt and a.receipt.exists() else {}
    resume = receipt.get('hashes') == hashes
    if resume:
        folder = receipt['folder']
    else:
        folder, _ = next_folder(s3, bucket)
    print(f'Папка R2: {folder}/')
    if a.dry_run:
        return
    if a.receipt and not resume:
        temp = a.receipt.with_suffix('.tmp')
        temp.write_text(json.dumps({'folder': folder, 'hashes': hashes}, indent=2))
        temp.replace(a.receipt)
    cfg = TransferConfig(multipart_chunksize=64 * 1024 * 1024)
    for src, name in files:
        key = f'{folder}/{name}'
        ctype = 'video/mp4' if name.lower().endswith('.mp4') else 'text/plain; charset=utf-8'
        if exists(s3, bucket, key):
            metadata = s3.head_object(Bucket=bucket, Key=key).get('Metadata', {})
            if not resume or metadata.get('sha256') != hashes[name]:
                sys.exit(f'Конфликт в R2: {key}')
        else:
            s3.upload_file(str(src), bucket, key, ExtraArgs={'ContentType': ctype,
                           'Metadata': {'sha256': hashes[name]}}, Config=cfg)
        size = s3.head_object(Bucket=bucket, Key=key)['ContentLength']
        if size != src.stat().st_size:
            sys.exit(f'{key}: размер в R2 {size} ≠ локальный {src.stat().st_size}')
        print(f'Загружено: {key} ({size / 1e6:.0f} МБ)')
    print('Ссылка на скачивание (7 дней):')
    print(link(s3, bucket, f'{folder}/{files[0][1]}', files[0][1]))


if __name__ == '__main__':
    main()
