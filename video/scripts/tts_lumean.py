#!/usr/bin/env python3
"""
Озвучка главы голосом канала: Иван Назаров, ElevenLabs eleven_v4 через Lumean (api.lumean.app).

  python3 scripts/tts_lumean.py projects/<проект>/chNN/voice/voice.txt out/voice.wav --tag <проект>/NN

Настройки голоса (утверждены пользователем на «Антарктиде», 11.12.2026) — константы ниже,
описаны в docs/02-style-guide.md. Меняются только по решению пользователя.

Текст режется по абзацам на куски до --max-chars; каждый кусок — отдельный заказ в Lumean
с одной и той же инструкцией подачи. Куски склеиваются с паузой --gap, голос нормализуется
к −16 LUFS, WAV 48 кГц моно. Рядом пишется voice.json ({"durationMs": ...}).

Заказы именуются по хэшу текста и настроек: повторный запуск с тем же текстом не платит
второй раз, а скачивает уже готовые заказы.

Ключ API — только переменная окружения LUMEAN_API_KEY (в GitHub Actions — из Secrets).
В код, конфиги и чат ключ не пишем.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = 'https://api.lumean.app/api/public'
TEMPLATE = 'KoKo Crabs Antarctica CH01 Lumean RU V1'   # утверждённый приватный шаблон ElevenLabs
VOICE_NAME = 'Ivan Nazarov'
VOICE_ID = 'lxY8Pn0yWs1Ve9rBceah'
MODEL = 'eleven_v4'
VOICE_SETTINGS = {'stability': 0.57, 'similarity_boost': 0.75, 'use_speaker_boost': True, 'speed': 0.94}
STYLE_TAG = '[warm, calm, quietly intriguing documentary storyteller, even speaking voice]'

KEY = os.environ.get('LUMEAN_API_KEY', '').strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect())


class APIError(Exception):
    def __init__(self, status, details):
        self.status = status
        msg = str(details)
        if KEY:
            msg = msg.replace(KEY, '[redacted]')
        super().__init__(f'{status} {msg[:400]}')


def api(path, payload=None):
    req = urllib.request.Request(
        BASE + path,
        headers={'X-API-KEY': KEY, 'Accept': 'application/json', 'Accept-Language': 'ru',
                 'Content-Type': 'application/json'},
        data=json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None)
    for attempt in range(6):
        try:
            with OPENER.open(req, timeout=30) as r:
                return json.load(r).get('data')
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                time.sleep(5 * 2 ** attempt)
                continue
            try:
                j = json.load(e)
                msg = {k: j.get(k) for k in ('reason', 'message', 'errors') if j.get(k)}
            except Exception:
                msg = 'non-JSON API error'
            raise APIError(e.code, msg) from None
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 5:
                time.sleep(5 * 2 ** attempt)
                continue
            raise


def query(path, **args):
    return api(path + '?' + urllib.parse.urlencode(args))


def items(d):
    return d if isinstance(d, list) else (d or {}).get('items', [])


def obj_id(o):
    n = o.get('id') or o.get('order_id') or o.get('uuid')
    if not isinstance(n, str) or not re.fullmatch(r'[0-9a-fA-F-]{36}', n):
        raise RuntimeError('В ответе API нет id')
    return n


def tts_config():
    return {'mode': 'mode_v1', 'model_id': MODEL, 'voice_id': VOICE_ID, 'advanced_voice_settings': True,
            'voice_settings': dict(VOICE_SETTINGS)}


def template_id():
    tpl = next((x for x in items(query('/templates', search=TEMPLATE, per_page=30)) if x.get('name') == TEMPLATE), None)
    if not tpl:
        tpl = api('/templates', {'service_key': 'elevenlabs', 'name': TEMPLATE, 'is_public': False,
                                 'config': {'tts_settings': tts_config()}})
    return obj_id(tpl)


def find_order(name):
    return next((z for z in items(query('/orders', search=name, per_page=30)) if z.get('name') == name), None)


def order(tid, name, text):
    o = find_order(name)
    if o:
        print(f'  заказ уже есть: {name}', flush=True)
        return obj_id(o)
    payload = {'template_id': tid, 'name': name, 'input_text': text,
               'config_override': {'tts_settings': tts_config()}}
    try:
        o = api('/orders', payload)   # без автопополнения и подтверждения PAYG
    except (APIError, TimeoutError, urllib.error.URLError):
        time.sleep(3)
        o = find_order(name)          # запрос мог пройти, а ответ потеряться — не платим дважды
        if not o:
            raise
    return obj_id(o)


def fetch(oid, dst: Path, limit_s=900) -> Path:
    end = time.monotonic() + limit_s
    while time.monotonic() < end:
        o = api('/orders/' + oid)
        st = o.get('status')
        model = ((o.get('template') or {}).get('config') or {}).get('tts_settings', {}).get('model_id')
        if model and model != MODEL:
            raise RuntimeError(f'Заказ {oid}: модель {model} вместо {MODEL}')
        files = (o.get('result') or {}).get('files') or []
        if files and st in ('completed', 'succeeded', 'success'):
            paths = [x if isinstance(x, str) else x.get('path', '') for x in files]
            path = next((x for x in paths if re.search(r'\.(mp3|wav|m4a|aac|ogg|flac)$', x, re.I)), None)
            if not path:
                raise RuntimeError('В готовом заказе нет аудиофайла')
            url = api('/storage/url', {'path': path, 'download': True})['url']
            h = urllib.parse.urlsplit(url)
            if h.scheme != 'https' or not h.hostname or not (h.hostname == 'lumean.app' or h.hostname.endswith('.lumean.app')):
                raise RuntimeError('Неожиданный хост скачивания')
            with OPENER.open(urllib.request.Request(url, headers={'Accept': '*/*'}), timeout=120) as z:
                body = z.read(50 * 1024 * 1024)
            if len(body) < 12000 or body.startswith(b'<'):
                raise RuntimeError('Скачан не аудиофайл')
            out = dst.with_suffix('.' + path.rsplit('.', 1)[-1].lower())
            out.write_bytes(body)
            return out
        if st in ('failed', 'cancelled', 'canceled', 'error', 'expired'):
            raise RuntimeError(f'Заказ {oid}: статус {st}')
        time.sleep(8)
    raise RuntimeError(f'Заказ {oid} не готов за {limit_s} с')


def split(text: str, max_chars: int) -> list[str]:
    paras = [' '.join(p.split()) for p in text.split('\n\n') if p.strip()]
    total = sum(len(p) + 1 for p in paras)
    n = max(1, -(-total // max_chars))
    target = min(max_chars, -(-total // n) + 150)
    chunks: list[str] = []
    for p in paras:
        if chunks and len(chunks[-1]) + len(p) + 1 <= target:
            chunks[-1] += ' ' + p
        else:
            chunks.append(p)
    return chunks


def duration(p: Path) -> float:
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                                check=True, capture_output=True, text=True).stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('input', help='файл с текстом диктора')
    ap.add_argument('out', help='выходной .wav')
    ap.add_argument('--tag', required=True, help='метка заказов, например ancient-ocean-2/01')
    ap.add_argument('--max-chars', type=int, default=1600, help='макс. длина одного заказа, символов')
    ap.add_argument('--gap', type=float, default=0.6, help='пауза между кусками, с')
    a = ap.parse_args()
    if not KEY:
        sys.exit('Нет LUMEAN_API_KEY')

    perm = set((api('/key') or {}).get('permissions', []))
    need = {'templates.read', 'orders.read', 'orders.write', 'orders.download'}
    if '*' not in perm and not need.issubset(perm):
        sys.exit(f'У ключа нет прав: {sorted(need - perm)}')

    chunks = split(Path(a.input).read_text(encoding='utf-8'), a.max_chars)
    tid = template_id()
    sig = hashlib.sha1(json.dumps([VOICE_ID, MODEL, VOICE_SETTINGS, STYLE_TAG, chunks], ensure_ascii=False).encode()).hexdigest()[:10]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        oids = []
        for i, c in enumerate(chunks, 1):
            name = f'KoKo Crabs {a.tag} Ivan V4 {sig} {i}/{len(chunks)}'
            print(f'Кусок {i}/{len(chunks)} ({len(c)} симв.)…', flush=True)
            oids.append(order(tid, name, STYLE_TAG + ' ' + c))
        parts = [fetch(oid, Path(td) / f'part{i}') for i, oid in enumerate(oids, 1)]
        wavs = []
        for i, p in enumerate(parts):
            w = Path(td) / f'p{i}.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(p), '-ar', '48000', '-ac', '1', str(w)], check=True)
            wavs.append(w)
        gap = Path(td) / 'gap.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', str(a.gap), str(gap)], check=True)
        lst = Path(td) / 'list.txt'
        seq = []
        for i, w in enumerate(wavs):
            if i:
                seq.append(gap)
            seq.append(w)
        lst.write_text(''.join(f"file '{x}'\n" for x in seq))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                        # Единая громкость голоса −16 LUFS: музыка в главе выставляется относительно неё.
                        '-af', 'highpass=f=60,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '1', str(out)], check=True)
    dur = duration(out)
    meta = {'durationMs': round(dur * 1000), 'voice': VOICE_NAME, 'voiceId': VOICE_ID, 'model': MODEL,
            'provider': 'Lumean / ElevenLabs', 'voiceSettings': VOICE_SETTINGS, 'style': STYLE_TAG,
            'chunks': len(chunks), 'orders': oids}
    out.with_suffix('.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f'Готово: {out} ({dur:.2f} с)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
