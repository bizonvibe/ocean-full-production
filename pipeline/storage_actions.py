"""Runs on the private Actions runner. Never print signed URLs in workflow logs."""
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from video.scripts.upload_r2 import client, exists, link, next_folder
from .common import require, save


def deliver(s3, bucket, prefix, project, hashes):
    require(len(hashes) == 2, 'Expected the movie and description hashes')
    files = dict(zip([f'{project}-film.mp4', 'youtube.txt'], hashes))
    # Persist the destination before the first copy so a retry can resume either file.
    receipt_key = prefix + 'deliveries/' + '-'.join(hashes) + '.json'
    if exists(s3, bucket, receipt_key):
        receipt = json.loads(s3.get_object(Bucket=bucket, Key=receipt_key)['Body'].read())
    else:
        folder, _ = next_folder(s3, bucket)
        receipt = {'folder': folder, 'hashes': files}
        s3.put_object(Bucket=bucket, Key=receipt_key, Body=json.dumps(receipt).encode())
    for name, sha in files.items():
        dest = receipt['folder'] + '/' + name
        src = {'Bucket': bucket, 'Key': prefix + sha}
        size = s3.head_object(**src)['ContentLength']
        if not exists(s3, bucket, dest):
            content_type = 'video/mp4' if name.endswith('.mp4') else 'text/plain; charset=utf-8'
            s3.copy(src, bucket, dest, ExtraArgs={'MetadataDirective': 'REPLACE',
                    'Metadata': {'sha256': sha}, 'ContentType': content_type})
        saved = s3.head_object(Bucket=bucket, Key=dest)
        require(saved['Metadata'].get('sha256') == sha and saved['ContentLength'] == size,
                'Destination conflict or incomplete R2 copy')
    movie = next(iter(files))
    return {'receipt': receipt, 'url': link(s3, bucket, receipt['folder'] + '/' + movie, movie)}


def prepare(project, operation, hashes):
    require(re.fullmatch('[a-z0-9][a-z0-9-]*', project), 'Invalid project')
    require(isinstance(hashes, list) and 0 < len(hashes) <= 500 and
            all(re.fullmatch('[a-f0-9]{64}', h) for h in hashes), 'Invalid object list')
    s3, bucket = client()
    prefix = f'ocean-full-production/{project}/'
    if operation == 'deliver':
        return deliver(s3, bucket, prefix, project, hashes)
    require(operation in ('backup', 'restore'), 'Unknown operation')

    def transfer(sha):
        key = prefix + sha
        if operation == 'backup' and exists(s3, bucket, key):
            return None
        method = 'get_object' if operation == 'restore' else 'put_object'
        return s3.generate_presigned_url(method, Params={'Bucket': bucket, 'Key': key}, ExpiresIn=3600)

    with ThreadPoolExecutor(max_workers=6) as workers:
        return dict(zip(hashes, workers.map(transfer, hashes)))


if __name__ == '__main__':
    result = prepare(os.environ['PROJECT'], os.environ['OPERATION'], json.loads(os.environ['OBJECTS']))
    save(Path('.cache/transfer.json'), result)
