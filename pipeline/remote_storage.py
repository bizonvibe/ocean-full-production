"""Use scoped R2 transfers from a private GitHub Actions run when keys live only in GitHub."""
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

from .common import ROOT, digest, logged_run, output, read, require, run, save


def result(run_id):
    with tempfile.TemporaryDirectory() as tmp:
        tag = f'ocean-transfer-{run_id}'
        run('gh', 'release', 'download', tag, '-p', 'transfer.json', '-D', tmp)
        data = read(Path(tmp) / 'transfer.json')
        run('gh', 'release', 'delete', tag, '--yes')
        return data


def request(project, operation, hashes):
    request_id = uuid.uuid4().hex
    run('gh', 'workflow', 'run', 'storage.yml', '--ref', 'main',
        '-f', 'request=' + request_id, '-f', 'project=' + project.name,
        '-f', 'operation=' + operation, '-f', 'objects=' + json.dumps(hashes))
    for _ in range(24):
        runs = subprocess.check_output(['gh', 'run', 'list', '--workflow', 'storage.yml',
                                        '--json', 'databaseId,displayTitle', '--limit', '50'], cwd=ROOT)
        for item in json.loads(runs):
            if item['displayTitle'] == 'Ocean media ' + request_id:
                run_id = str(item['databaseId'])
                logged_run('storage-' + run_id, 'gh', 'run', 'watch', run_id, '--interval', '10', '--exit-status')
                return result(run_id)
        time.sleep(5)
    raise TimeoutError('GitHub Actions: ' + request_id)


def transfer(path, url, sha, restore):
    # Keep URLs out of process arguments and error messages.
    if restore:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name('.' + path.name + '.part')
        with urllib.request.urlopen(url, timeout=300) as response, temp.open('wb') as f:
            shutil.copyfileobj(response, f)
        require(digest(temp) == sha, f'Ошибка SHA256 {path}')
        temp.replace(path)
    else:
        with path.open('rb') as f:
            put = urllib.request.Request(url, method='PUT', data=f,
                                         headers={'Content-Length': str(path.stat().st_size)})
            with urllib.request.urlopen(put, timeout=300) as response:
                require(response.status == 200, f'Ошибка загрузки {path}')


def sync(project, paths, restore=False):
    hashes = list(dict.fromkeys(paths.values()))
    for i in range(0, len(hashes), 500):
        batch = hashes[i:i + 500]
        urls = request(project, 'restore' if restore else 'backup', batch)
        for path, sha in paths.items():
            if sha in batch and urls[sha]:
                transfer(path, urls[sha], sha, restore)
                if not restore:
                    urls[sha] = None


def deliver(project, credits):
    paths = {path: digest(path) for path in (output(project, 'film'), credits)}
    sync(project, paths)
    data = request(project, 'deliver', list(paths.values()))
    save(project / 'delivery.json', data['receipt'])
    print(data['url'])
