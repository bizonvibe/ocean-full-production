import {timeMap, type TimeMap} from '../svg/motion';
import type {FootageSource, SceneSpec} from '../templates/types';
import {voiceToChapterMs} from './timing';
import type {Accent, ChapterConfig, MusicCue, MusicSpec, SfxSpec, Word} from './types';

/**
 * Сборка конфига главы от таймингов озвучки — общая логика для всех глав.
 *
 * Глава описывается раскадровкой: список планов с моментом начала (секунды главы).
 * План — либо сток (`stock(...)`), либо сцена ТЗ с якорями [секунда главы, секунда ТЗ].
 * Длительности, переходы, пересчёт времени сцен и звуковые акценты ТЗ считаются здесь.
 */

const norm = (s: string) => s.toLowerCase().replace(/ё/g, 'е').replace(/[^\p{L}\p{N}-]+/gu, '');

export type SceneComp = React.FC<{tz: TimeMap}>;

export type PlanSpec =
	| {start: number; xIn?: number; stock: {src: string; credit: string; opts?: Partial<FootageSource>}}
	| {start: number; xIn?: number; scene: SceneComp; anchors: [number, number][]};

export type ChapterInput = {
	id: string;
	/** Название для сообщений об ошибках. */
	label: string;
	words: Word[];
	silences: [number, number][];
	durationMs: number;
	/** Папка главы в public/ (voice.wav, music/, stock/). */
	base: string;
	leadS: number;
	/** Паузы после фраз: [слово, мс, номер вхождения]. */
	gaps: [string, number, number?][];
	/** Целевой темп, слов/мин: при более быстрой озвучке — паузы после концов предложений (до 0,9 с каждая). */
	paceWpm?: number;
	/** Раскадровка: получает at() — время слова на шкале главы. */
	plans: (h: Helpers) => PlanSpec[];
	sceneSfx?: {tz: number; src: string; volume: number}[];
	extraSfx?: (h: Helpers) => SfxSpec[];
	/** Одна музыка на главу (старые главы). Для новых — musicCues. */
	music?: MusicSpec;
	/**
	 * Музыка отрезками не длиннее MUSIC_CUE_MAX_S (40 с вместе с входом и выходом): треки по очереди,
	 * каждый следующий — другая композиция. Границы ставятся в паузы диктора около равных долей главы.
	 * lufs — замер трека (ffmpeg -af ebur128), громкость считает musicVolumeFor.
	 */
	musicCues?: {src: string; lufs: number; startFromSeconds?: number}[];
	accents?: Accent[];
	stockTarget?: number;
	imageTarget?: number;
	/** Хвост после последнего слова, с (по умолчанию 1,5): план под музыку в конце главы. */
	tailS?: number;
	/** Пуш-уведомление «Подпишись» (3 раза за фильм): время начала, с на шкале главы — обычно at('слово') + сдвиг. */
	subscribePush?: (h: Helpers) => number;
};

export type Helpers = {
	/** Начало слова на шкале главы, секунды. Слово — как его распознал WhisperX, точное совпадение. */
	at: (word: string, occ?: number) => number;
	/** Конец слова на шкале главы, секунды. */
	atEnd: (word: string, occ?: number) => number;
	/** Конец главы (секунды): озвучка + 1.5 с. */
	END: number;
};

export const buildChapter = (c: ChapterInput): ChapterConfig => {
	const hit = (match: string, occ = 1) => {
		const hits = c.words.filter((w) => norm(w.text) === norm(match));
		if (!hits[occ - 1]) throw new Error(`${c.label}: слово «${match}» (${occ}) не найдено в озвучке`);
		return hits[occ - 1];
	};
	const gaps = c.gaps.map(([word, padMs, occ]) => {
		const s = hit(word, occ ?? 1).startMs;
		// Тишина должна начаться до следующего слова (+200 мс допуска на неточность WhisperX),
		// иначе пауза уехала бы в середину следующей фразы.
		const next = c.words.find((w) => w.startMs > s);
		const quiet = c.silences.find(([a]) => a >= s && (!next || a < next.startMs + 200));
		if (!quiet) throw new Error(`${c.label}: нет тишины сразу после «${word}» — уберите эту паузу`);
		return {atMs: Math.round((quiet[0] + quiet[1]) / 2), padMs};
	});
	// Темп диктора (AGENTS.md: 110–125 слов/мин). Голос с утверждённой скоростью не ускоряем и не замедляем:
	// если он читает быстрее paceWpm, добавляем ровные паузы в тишине после концов предложений.
	if (c.paceWpm) {
		const pads = gaps.reduce((a, g) => a + g.padMs, 0);
		const need = (c.words.length / c.paceWpm) * 60000 - (c.durationMs + pads);
		if (need > 0) {
			const taken = new Set(gaps.map((g) => g.atMs));
			const ends = c.words.slice(0, -1).flatMap((w, i) => {
				if (!/[.!?…]["»)]*\s*$/.test(w.text.trim())) return [];
				const next = c.words[i + 1];
				const quiet = c.silences.filter(([a, b]) => a >= w.startMs && a < next.startMs + 200 && b - a >= 120).pop();
				if (!quiet) return [];
				const atMs = Math.round((quiet[0] + quiet[1]) / 2);
				return taken.has(atMs) ? [] : [atMs];
			});
			if (ends.length) {
				const each = Math.min(900, Math.round(need / ends.length));
				for (const atMs of ends) gaps.push({atMs, padMs: each});
				gaps.sort((a, b) => a.atMs - b.atMs);
			}
		}
	}
	const voice = {src: `${c.base}/voice.wav`, durationMs: c.durationMs, gaps, silences: c.silences};
	const tmp: ChapterConfig = {id: 'x', voiceover: voice, shots: []};
	const h: Helpers = {
		at: (w, o = 1) => c.leadS + voiceToChapterMs(tmp, hit(w, o).startMs) / 1000,
		atEnd: (w, o = 1) => c.leadS + voiceToChapterMs(tmp, hit(w, o).endMs) / 1000,
		END: c.leadS + voiceToChapterMs(tmp, c.durationMs) / 1000 + 1.5,
	};
	const plans = c.plans(h);
	const ends = plans.map((p, i) => (i + 1 < plans.length ? plans[i + 1].start : h.END));
	const transitions = plans.slice(1).map((p) => p.xIn ?? 10);

	const shots: SceneSpec[] = plans.map((p, i) => {
		const dur = ends[i] - p.start + (transitions[i] ?? 0) / 30;
		const frames = Math.round(dur * 30);
		if ('stock' in p) {
			const src = p.stock.src.startsWith('projects/') ? p.stock.src : `${c.base}/stock/${p.stock.src}`;
			return {
				type: 'footage',
				durationInFrames: frames,
				footage: {
					src,
					kind: /\.(mp4|webm|mov)$/i.test(src) ? 'video' : 'image',
					credit: p.stock.credit,
					dim: 0.08,
					zoom: [1.03, 1.12],
					panX: -24,
					...p.stock.opts,
				},
			};
		}
		const tz = timeMap(p.anchors.map(([chapterS, tzS]) => [chapterS - p.start, tzS]));
		const C = p.scene;
		return {type: 'custom', durationInFrames: frames, component: () => <C tz={tz} />};
	});

	// Звуковые акценты ТЗ: время ТЗ → время главы через якоря той сцены, в чей отрезок ТЗ попадает момент.
	const sfx: SfxSpec[] = c.extraSfx ? c.extraSfx(h) : [];
	for (const e of c.sceneSfx ?? []) {
		const plan = plans.find((p) => 'anchors' in p && e.tz >= p.anchors[0][1] && e.tz < p.anchors[p.anchors.length - 1][1]);
		if (!plan || !('anchors' in plan)) continue;
		const inv = timeMap(plan.anchors.map(([ch, z]) => [z, ch]));
		sfx.push({src: e.src, atMs: Math.round(inv(e.tz) * 1000), volume: e.volume});
	}

	// Сведение двух музык (crossfadeMusic): первая плавно уходит в ноль, затем вторая плавно входит.
	let music = c.music;
	const second = sfx.find((s) => s.crossfadeMusic);
	if (second && music) {
		const x = second.crossfadeMusic!;
		second.fadeInSeconds = second.fadeInSeconds ?? x;
		// Последовательно, без наложения: первый уходит в ноль к atMs второго, второй с этой точки набирает громкость.
		music = {...music, fadeOutAtMs: second.atMs, fadeOutSeconds: x};
	}

	const musicCues = c.musicCues ? layoutMusicCues(c, h, (ms) => c.leadS + voiceToChapterMs(tmp, ms) / 1000) : undefined;
	if (!musicCues && !music) throw new Error(`${c.label}: нет музыки (music или musicCues)`);

	return {
		id: c.id,
		voiceover: voice,
		words: c.words,
		leadInFrames: Math.round(c.leadS * 30),
		tailFrames: Math.round((c.tailS ?? 1.5) * 30),
		shots,
		transitions,
		music: musicCues ? undefined : music,
		musicCues,
		sfx,
		accents: c.accents,
		subscribePushAtMs: c.subscribePush ? Math.round(c.subscribePush(h) * 1000) : undefined,
		stockTarget: c.stockTarget,
		imageTarget: c.imageTarget,
	};
};

/**
 * Громкость музыки по измеренной громкости трека, LUFS: музыка ≈ −35,5 LUFS до мастеринга,
 * на 19,5 дБ тише голоса (−16 LUFS). С 11.12.2026 — прежний уровень (−32) ÷ 1,5 по линейному gain.
 */
export const MUSIC_TARGET_LUFS = -32 - 20 * Math.log10(1.5);
export const musicVolumeFor = (trackLufs: number) => Math.min(1, Math.pow(10, (MUSIC_TARGET_LUFS - trackLufs) / 20));

/** Максимум звучания одного музыкального отрезка подряд, с (вместе с входом и затуханием). */
export const MUSIC_CUE_MAX_S = 40;
/** Вход и выход каждого отрезка, в том числе первого и последнего (docs/03-montage-rules.md). */
const CUE_FADE_S = 5;

/**
 * Раскладка musicCues: N треков на главу длиной END. Границы — в паузах диктора (середина паузы
 * между словами, ближайшая к равной доле), каждый отрезок ≤ MUSIC_CUE_MAX_S. Каждый отрезок входит
 * с нуля за 5 с и уходит в ноль за 5 с; треки не перекрываются, последний затихает к концу главы.
 */
const layoutMusicCues = (c: ChapterInput, h: Helpers, toChapterS: (voiceMs: number) => number): MusicCue[] => {
	const cues = c.musicCues!;
	const n = cues.length;
	const T = h.END;
	if (T / n > MUSIC_CUE_MAX_S) {
		throw new Error(`${c.label}: ${n} музыкальных отрезков на ${T.toFixed(1)} с — нужен хотя бы ${Math.ceil(T / MUSIC_CUE_MAX_S)}`);
	}
	// Паузы диктора (тишина в озвучке ≥ 0,25 с и вставленные паузы) на шкале главы, середины.
	const mids = c.silences.filter(([a, b]) => b - a >= 250).map(([a, b]) => toChapterS((a + b) / 2));
	const bounds = [0];
	for (let k = 1; k < n; k++) {
		const prev = bounds[k - 1];
		const ideal = prev + (T - prev) / (n - k + 1);
		const lo = Math.max(prev + 2 * CUE_FADE_S + 2, T - (n - k) * MUSIC_CUE_MAX_S);
		const hi = prev + MUSIC_CUE_MAX_S;
		const ok = mids.filter((m) => m >= lo && m <= hi);
		const pick = ok.length ? ok.reduce((x, y) => (Math.abs(y - ideal) < Math.abs(x - ideal) ? y : x)) : Math.min(hi, Math.max(lo, ideal));
		bounds.push(pick);
	}
	bounds.push(T);
	return cues.map((q, i) => {
		const from = Math.round(bounds[i] * 30);
		const to = Math.round(bounds[i + 1] * 30);
		return {
			src: q.src,
			volume: musicVolumeFor(q.lufs),
			startFromSeconds: q.startFromSeconds,
			fromFrame: from,
			frames: to - from,
			fadeInFrames: Math.round(CUE_FADE_S * 30),
			fadeOutFrames: Math.round(CUE_FADE_S * 30),
		};
	});
};
