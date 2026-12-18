import {useCurrentFrame, useVideoConfig} from 'remotion';
import type {Camera, ElStyle} from './SvgScene';
import {ease, mix, p, wave, type TimeMap} from './motion';
import {inertia} from './effects';

/**
 * Типовые движения для сцен ТЗ на SvgScene — ОДИНАКОВЫЕ во всех главах и у всех агентов.
 * Время — секунды ТЗ (t = tz(секунда сцены)). Длительности и кривые — стандарт канала
 * (таблица в docs/06-remotion-mechanics.md, раздел «Стандарт движения»). Значения взяты из
 * самых частых движений готовых глав. Своё движение писать, только если ТЗ требует особого.
 *
 *   const t = useSceneTime(tz);
 *   animate={() => ({title: fade(t, 2.1), whale: pop(t, 3, [960, 540]), counter: count(t, 4, 1.2, 30)})}
 *   camera={(tt) => push(tz(tt), 0, 8, [960, 540])}
 */

/** Стандартные длительности, с. */
export const DUR = {
	fade: 0.4,
	pop: 0.35,
	rise: 0.5,
	slide: 0.5,
	draw: 0.8,
	count: 1.2,
} as const;

/** Время ТЗ на текущем кадре сцены. */
export const useSceneTime = (tz: TimeMap) => {
	const f = useCurrentFrame();
	const {fps} = useVideoConfig();
	return tz(f / fps);
};

/** Появление: прозрачность 0 → 1 за d (outCubic). Подписи, слои, фон. */
export const fade = (t: number, t0: number, d: number = DUR.fade): ElStyle => ({opacity: p(t, t0, t0 + d, ease.outCubic)});

/** Исчезновение: 1 → 0 за d (inCubic). */
export const fadeOut = (t: number, t0: number, d: number = DUR.fade): ElStyle => ({opacity: 1 - p(t, t0, t0 + d, ease.inCubic)});

/** Появление и исчезновение одного элемента: вход в t0, уход в t1. */
export const fadeInOut = (t: number, t0: number, t1: number, d: number = DUR.fade): ElStyle => ({
	opacity: Math.min(p(t, t0, t0 + d, ease.outCubic), 1 - p(t, t1, t1 + d, ease.inCubic)),
});

/** «Выскакивание» объекта или значка: масштаб 0.6 → 1 с перелётом (outBack 1.6), вокруг origin. */
export const pop = (t: number, t0: number, origin: [number, number], d: number = DUR.pop): ElStyle => ({
	opacity: p(t, t0, t0 + 0.2),
	transform: `scale(${mix(0.6, 1, p(t, t0, t0 + d, ease.outBack(1.6)))})`,
	origin,
});

/** Подъём снизу на dy px с появлением (подписи, плашки). */
export const rise = (t: number, t0: number, dy = 12, d: number = DUR.rise): ElStyle => ({
	opacity: p(t, t0, t0 + d),
	transform: `translateY(${mix(dy, 0, p(t, t0, t0 + d, ease.outCubic))}px)`,
});

/** Выезд по горизонтали из from px (минус — слева) с появлением. */
export const slideX = (t: number, t0: number, from: number, d: number = DUR.slide): ElStyle => ({
	opacity: p(t, t0, t0 + 0.2),
	transform: `translateX(${mix(from, 0, p(t, t0, t0 + d, ease.outCubic))}px)`,
});

/** Прорисовка линий (стрелки, линейки, контуры) за d. */
export const draw = (t: number, t0: number, d: number = DUR.draw): ElStyle => ({
	opacity: p(t, t0, t0 + 0.1),
	draw: p(t, t0, t0 + d, ease.outCubic),
});

/** Число по-русски с неразрывными пробелами между разрядами: 12 500. */
export const num = (n: number, digits = 0) =>
	n.toLocaleString('ru-RU', {minimumFractionDigits: digits, maximumFractionDigits: digits}).replace(/\s/g, ' ');

/** Счётчик: текст от from до to за d (outCubic). Для `text` элемента с числом. */
export const count = (t: number, t0: number, d: number, to: number, from = 0, digits = 0): ElStyle => ({
	text: num(mix(from, to, p(t, t0, t0 + d, ease.outCubic)), digits),
});

/** Плёночное зерно: мелкое дрожание слоя `95_grain`, слой исключить из камеры (cameraExclude). */
export const grain = (t: number): ElStyle => ({
	transform: `translate(${Math.round(wave(t, 0.13, 3))}px, ${Math.round(wave(t, 0.17, 3, 0.3))}px)`,
});

/** Плавное «дыхание» объекта в покое: смещение по вертикали на amp px с периодом period с. */
export const float = (t: number, amp = 4, period = 4, phase = 0): ElStyle => ({
	transform: `translateY(${wave(t, period, amp, phase).toFixed(2)}px)`,
});

/**
 * Камера: медленный наезд за сцену (по умолчанию 1 → 1.05, кривая инерции) вокруг origin.
 * Сцена не стоит: каждая сцена ТЗ без своей камеры получает этот наезд.
 */
export const push = (t: number, t0: number, t1: number, origin: [number, number] = [960, 540], from = 1, to = 1.05): Camera => ({
	scale: mix(from, to, p(t, t0, t1, inertia)),
	origin,
});
