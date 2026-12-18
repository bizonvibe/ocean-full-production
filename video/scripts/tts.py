#!/usr/bin/env python3
"""
Озвучка главы через Gemini TTS (Google AI Studio).

  python3 scripts/tts.py <текст.txt> public/projects/<проект>/chNN/voice.wav
  python3 scripts/tts.py --text "Короткая проба" out/voice-test.wav --voice Orus
  python3 scripts/tts.py --compare "Проба голоса" out/voices/   # пробы нескольких мужских голосов

Результат: WAV 48 кГц моно + рядом voice.json с длительностью ({"durationMs": ...}) — её вписывают
в конфиг главы (voiceover.durationMs). Затем тайминги слов: scripts/transcribe.py voice.wav.

Текст разбивается на абзацы (по пустой строке); каждый озвучивается отдельным запросом,
между абзацами вставляется пауза --gap (с). Так длинные главы не упираются в лимит модели,
а паузы между мыслями получаются ровными.

Ключ API: в облачной среде его подставляет прокси (network secret окружения для хоста
generativelanguage.googleapis.com, заголовок x-goog-api-key). Локально и в GitHub Actions — переменные GEMINI_API_KEY и GEMINI_API_KEY_2
(второй ключ используется, когда первый упёрся в квоту).
В код, конфиги и чат ключ не пишем.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

API = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
DEFAULT_MODEL = 'gemini-2.5-flash-preview-tts'  # у Pro на бесплатном тарифе лимит 0 запросов
DEFAULT_VOICE = 'Orus'
# Мужские голоса Gemini TTS, подходящие для спокойного документального диктора.
MALE_CANDIDATES = ['Charon', 'Orus', 'Iapetus', 'Algenib', 'Gacrux', 'Sadaltager', 'Schedar']
STYLE = (
    'Прочитай по-русски как тёплый, доброжелательный рассказчик документального фильма: низкий мягкий мужской голос, '
    'спокойно и с лёгкой улыбкой в голосе, будто увлечённо рассказываешь интересную историю другу. '
    'Размеренный темп, естественные паузы, без театральности. Текст:\n'
)


def _keys() -> list[str]:
    """Ключи по порядку: основной, запасной. В облаке Claude Code ключ подставляет прокси."""
    keys = [os.environ.get(k, '').strip() for k in ('GEMINI_API_KEY', 'GEMINI_API_KEY_2')]
    keys = [k for k in keys if k]
    return keys or ['injected-by-proxy']


def _post(url: str, body: dict, key: str) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': key},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def tts_models(key: str) -> list[str]:
    """Список моделей с поддержкой TTS (на случай, если модель по умолчанию переименовали)."""
    req = urllib.request.Request(
        'https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000', headers={'x-goog-api-key': key})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return [m['name'].split('/')[-1] for m in data.get('models', []) if 'tts' in m['name']]


_model_override: str | None = None
# Своя temperature для TTS обрезала озвучку после первого абзаца — оставляем значение модели.
TEMPERATURE: float | None = None


def synth(text: str, voice: str, model: str, style: str) -> bytes:
    """Один запрос → сырые PCM s16le 24 кГц моно.
    Квота исчерпана (429) → следующий ключ; модель не найдена (404) → подбор доступной TTS-модели."""
    global _model_override
    body = {
        'contents': [{'parts': [{'text': style + text}]}],
        'generationConfig': {
            'responseModalities': ['AUDIO'],
            'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}},
        },
    }
    # Меньше случайности — куски одной главы звучат ближе друг к другу.
    if TEMPERATURE is not None:
        body['generationConfig']['temperature'] = TEMPERATURE
    keys = _keys()
    ki = 0
    for attempt in range(8):
        m = _model_override or model
        try:
            data = _post(API.format(model=m), body, keys[ki])
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:500]
            if e.code == 429 and ki + 1 < len(keys):
                ki += 1
                print(f'  квота ключа {ki} исчерпана — переключаюсь на ключ {ki + 1}', flush=True)
                continue
            if e.code == 429 and 'limit: 0' in msg and 'flash' not in m:
                _model_override = DEFAULT_MODEL
                ki = 0
                print(f'  у {m} нет бесплатной квоты — перехожу на {DEFAULT_MODEL}', flush=True)
                continue
            if e.code == 404 and _model_override is None:
                avail = tts_models(keys[ki])
                print(f'  модель {m} не найдена; доступные TTS-модели: {avail}', flush=True)
                pro = [x for x in avail if 'pro' in x] or avail
                if not pro:
                    sys.exit('Нет доступных TTS-моделей')
                _model_override = pro[0]
                continue
            if e.code == 400 and 'temperature' in body['generationConfig']:
                print('  модель не принимает temperature — запрос без неё', flush=True)
                del body['generationConfig']['temperature']
                continue
            if e.code in (429, 500, 503) and attempt < 7:
                time.sleep(min(60, 5 * 2 ** attempt))
                continue
            sys.exit(f'Gemini TTS: HTTP {e.code}: {msg}')
    else:
        sys.exit('Gemini TTS: не удалось получить ответ')
    cand = (data.get('candidates') or [{}])[0]
    parts = cand.get('content', {}).get('parts', [])
    pcm = b''.join(base64.b64decode(p['inlineData']['data']) for p in parts if 'inlineData' in p)
    if not pcm:
        raise EmptyAudio(json.dumps(data, ensure_ascii=False)[:300])
    return pcm


class EmptyAudio(Exception):
    pass


def words_in(text: str) -> int:
    return len([w for w in text.split() if any(ch.isalnum() for ch in w)])


def synth_checked(text: str, voice: str, model: str, style: str, tries: int = 3) -> list[bytes]:
    """Озвучка куска с проверкой: модель иногда возвращает пустой ответ или обрывает чтение
    после первого абзаца. Короткий результат (< 65 % ожидаемой длины при ~125 сл/мин) — повтор;
    если не помогло — кусок озвучивается по абзацам."""
    expected = words_in(text) / 2.1
    best = None
    for t in range(tries):
        try:
            pcm = synth(text, voice, model, style)
        except EmptyAudio as e:
            print(f'  пустой ответ модели (попытка {t + 1}): {e}', flush=True)
            time.sleep(5)
            continue
        dur = len(pcm) / 48000
        print(f'  получено {dur:.1f} с при ожидаемых ~{expected:.0f} с', flush=True)
        if dur >= 0.65 * expected:
            return [pcm]
        best = pcm
        print('  озвучка оборвана — повтор', flush=True)
    paras = [p for p in text.split('\n\n') if p.strip()]
    if len(paras) > 1:
        print('  озвучиваю этот кусок по абзацам', flush=True)
        out = []
        for p in paras:
            out += synth_checked(p, voice, model, style, tries)
        return out
    if best is None:
        sys.exit('Gemini TTS: модель не вернула аудио')
    return [best]


# Полосы для выравнивания тембра кусков (центры, Гц) и предел поправки.
MATCH_BANDS = [120, 250, 500, 1000, 2000, 3500, 6000, 9000]
MATCH_MAX_DB = 6.0


def _ffmpeg_pcm(pcm: bytes, af: str) -> bytes:
    return subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-',
                           '-af', af, '-f', 's16le', '-ar', '24000', '-ac', '1', '-'],
                          input=pcm, capture_output=True, check=True).stdout


def _rms_db(pcm: bytes, af: str = 'anull') -> float:
    log = subprocess.run(['ffmpeg', '-hide_banner', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-',
                          '-af', f'{af},astats=metadata=0:measure_overall=RMS_level', '-f', 'null', '-'],
                         input=pcm, capture_output=True).stderr.decode(errors='replace')
    vals = __import__('re').findall(r'RMS level dB: (-?[0-9.]+|-inf)', log)
    v = vals[-1] if vals else '-inf'
    return -120.0 if 'inf' in v else float(v)


def band_profile(pcm: bytes) -> list[float]:
    """Тембр куска: уровень речи в полосах относительно общего уровня, дБ."""
    total = _rms_db(pcm)
    return [_rms_db(pcm, f'bandpass=f={f}:width_type=o:w=1') - total for f in MATCH_BANDS]


def match_chunks(pcm_chunks: list[bytes]) -> tuple[list[bytes], list[dict]]:
    """Склейка без скачков: каждый кусок приводится к громкости и тембру первого.
    Gemini озвучивает каждый запрос заново, и соседние куски отличаются громкостью и окраской голоса."""
    norm = [_ffmpeg_pcm(c, 'loudnorm=I=-18:TP=-2:LRA=11') for c in pcm_chunks]
    if len(norm) < 2:
        return norm, []
    ref = band_profile(norm[0])
    out, report = [norm[0]], []
    for i, c in enumerate(norm[1:], 2):
        prof = band_profile(c)
        gains = [max(-MATCH_MAX_DB, min(MATCH_MAX_DB, r - p)) for r, p in zip(ref, prof)]
        entries = ';'.join(f'entry({f},{g:.2f})' for f, g in zip(MATCH_BANDS, gains))
        eq = _ffmpeg_pcm(c, f"firequalizer=gain_entry='{entries}',loudnorm=I=-18:TP=-2:LRA=11")
        after = band_profile(eq)
        diff_before = max(abs(r - p) for r, p in zip(ref, prof))
        diff_after = max(abs(r - p) for r, p in zip(ref, after))
        print(f'  кусок {i}: тембр отличался до {diff_before:.1f} дБ, после выравнивания {diff_after:.1f} дБ', flush=True)
        report.append({'chunk': i, 'maxBandDiffDb': round(diff_before, 1), 'afterDb': round(diff_after, 1)})
        out.append(eq)
    return out, report


def to_wav(pcm_chunks: list[bytes], gap_s: float, out: Path) -> float:
    """Склеивает куски PCM с паузами и пишет WAV 48 кГц; возвращает длительность в секундах."""
    silence = b'\x00\x00' * int(24000 * gap_s)
    raw = silence.join(pcm_chunks)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.pcm') as tmp:
        tmp.write(raw)
        tmp.flush()
        subprocess.run(
            ['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', tmp.name,
             # Единая громкость голоса −16 LUFS: музыка и звуки в главе выставляются относительно неё.
             '-af', 'highpass=f=60,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '1', str(out)],
            check=True,
        )
    dur = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return float(dur)


def spectral_drift(path: Path):
    """Средний центр спектра голоса в первых и последних 20 с — признак «уплывания» синтеза."""
    def centroid(ss: float) -> float | None:
        log = subprocess.run(
            ['ffmpeg', '-hide_banner', '-ss', str(max(0, ss)), '-t', '20', '-i', str(path), '-af',
             'aspectralstats=measure=centroid,ametadata=print:key=lavfi.aspectralstats.1.centroid', '-f', 'null', '-'],
            capture_output=True, text=True).stderr
        vals = [float(v) for v in __import__('re').findall(r'centroid=([0-9.]+)', log)]
        return sum(vals) / len(vals) if vals else None
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                               capture_output=True, text=True).stdout or 0)
    if dur < 60:
        return None
    a, b = centroid(0), centroid(dur - 20)
    return (a, b) if a and b else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('input', nargs='?', help='файл с текстом диктора')
    ap.add_argument('out', help='выходной .wav (для --compare — папка)')
    ap.add_argument('--text', help='текст прямо в аргументе вместо файла')
    ap.add_argument('--voice', default=DEFAULT_VOICE)
    ap.add_argument('--model', default=DEFAULT_MODEL)
    ap.add_argument('--gap', type=float, default=0.6, help='пауза между кусками текста, с')
    ap.add_argument('--max-chars', type=int, default=1600,
                    help='макс. длина одного запроса, символов (~1 мин речи: на длинных кусках голос модели «уплывает»)')
    ap.add_argument('--style', default=STYLE, help='инструкция для голоса перед текстом')
    ap.add_argument('--compare', metavar='TEXT', help='озвучить TEXT голосами из --voices (по умолчанию MALE_CANDIDATES)')
    ap.add_argument('--voices', help='список голосов через запятую для --compare')
    a = ap.parse_args()

    if a.compare:
        outdir = Path(a.out)
        outdir.mkdir(parents=True, exist_ok=True)
        for v in (a.voices.split(',') if a.voices else MALE_CANDIDATES):
            print(f'{v}…', flush=True)
            d = to_wav([synth(a.compare, v, a.model, a.style)], 0, outdir / f'{v}.wav')
            print(f'{v}: {d:.1f} с → {outdir / (v + ".wav")}')
        return 0

    text = a.text if a.text else Path(a.input).read_text(encoding='utf-8')
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    if not paragraphs:
        sys.exit('Пустой текст')
    # Экономим квоту и держим ровную интонацию: абзацы объединяются в куски до --max-chars,
    # обычно вся глава уходит одним запросом (паузы между абзацами диктор делает сам).
    # Куски примерно равной длины: шов посередине главы, а не короткий «хвост» отдельным запросом.
    total = sum(len(p) + 2 for p in paragraphs)
    n = max(1, -(-total // a.max_chars))
    target = min(a.max_chars, -(-total // n) + 150)
    chunks_txt: list[str] = []
    for para in paragraphs:
        if chunks_txt and len(chunks_txt[-1]) + len(para) + 2 <= target:
            chunks_txt[-1] += '\n\n' + para
        else:
            chunks_txt.append(para)
    paragraphs = chunks_txt
    chunks = []
    for i, p in enumerate(paragraphs, 1):
        print(f'Кусок {i}/{len(paragraphs)} ({len(p)} симв.)…', flush=True)
        chunks += synth_checked(p, a.voice, a.model, a.style)
    chunks, seams = match_chunks(chunks)
    out = Path(a.out)
    dur = to_wav(chunks, a.gap, out)
    meta = {'durationMs': round(dur * 1000), 'voice': a.voice, 'model': _model_override or a.model, 'paragraphs': len(paragraphs),
            'seams': seams}
    drift = spectral_drift(out)
    if drift:
        meta['centroidStartHz'], meta['centroidEndHz'] = drift
        if drift[1] > drift[0] * 1.4:
            print(f'⚠️  Голос «уплыл»: центр спектра {drift[0]:.0f} → {drift[1]:.0f} Гц — перегенерируйте с меньшим --max-chars')
    out.with_suffix('.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f'Готово: {out} ({dur:.2f} с), метаданные → {out.with_suffix(".json")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
