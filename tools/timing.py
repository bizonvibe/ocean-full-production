"""Раскладка текста диктора по сценам: python3 tools/timing.py <длительность_с> < segments.txt
Сегменты разделяются пустой строкой. Выводит слова, старт/конец каждой сцены (пропорционально словам)."""
import sys
dur = float(sys.argv[1]); gap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
segs = [s.strip() for s in sys.stdin.read().split('\n\n') if s.strip()]
words = [len(s.split()) for s in segs]
speak = dur - gap * len(segs)
t = 0.0
for i, (s, w) in enumerate(zip(segs, words)):
    d = speak * w / sum(words); print(f'S{i+1:02d} {t:6.1f} – {t+d+gap:6.1f}  ({w} сл., речь {t:.1f}–{t+d:.1f})  {s[:60]}')
    t += d + gap
print(sum(words), 'слов,', round(sum(words) / speak, 2), 'сл/с')
