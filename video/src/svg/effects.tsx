import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Camera, ElStyle} from './SvgScene';
import {mix, p, wave, type TimeMap} from './motion';

/**
 * Кинематографические эффекты для сцен ТЗ — одинаковые во всех главах (docs/06-remotion-mechanics.md,
 * «Эффекты кадра»). Бесплатные и лёгкие для рендера: SVG и CSS, без 3D.
 *
 *   <SvgScene … layerStyle={(tt) => ({'10_far': depth(6), '30_hero': focusPull(tz(tt), 4, 1.2, 8, 0)})}
 *             camera={(tt) => glide(tz(tt), [[0, {scale: 1}], [6, {scale: 1.12, focus: [1100, 500]}]])}>
 *     <LightRays />
 *     <Caustics />
 *   </SvgScene>
 *   <MotionSfx tz={tz} cues={[[3.2, 'pop'], [5, 'draw']]} />
 */

// ─── Инерция камеры ──────────────────────────────────────────────────────────

/** Кривая «как у оператора»: нулевые скорость и ускорение в начале и конце (smootherstep). */
export const inertia = (x: number) => {
	const c = Math.max(0, Math.min(1, x));
	return c * c * c * (c * (c * 6 - 15) + 10);
};

type CamKey = [number, {scale?: number; focus?: [number, number]; rotate?: number}];

/**
 * Камера по ключевым точкам [время ТЗ, положение] с инерцией: плавный разгон и торможение между точками.
 * До первой и после последней точки камера стоит в крайнем положении (добавьте push/float для дыхания кадра).
 */
export const glide = (t: number, keys: CamKey[]): Camera => {
	const k = [...keys].sort((a, b) => a[0] - b[0]);
	const val = (c: CamKey[1]) => ({scale: c.scale ?? 1, focus: c.focus ?? ([960, 540] as [number, number]), rotate: c.rotate ?? 0});
	if (t <= k[0][0]) return val(k[0][1]);
	for (let i = 1; i < k.length; i++) {
		if (t <= k[i][0]) {
			const a = val(k[i - 1][1]);
			const b = val(k[i][1]);
			const e = inertia((t - k[i - 1][0]) / Math.max(1e-6, k[i][0] - k[i - 1][0]));
			return {
				scale: mix(a.scale, b.scale, e),
				focus: [mix(a.focus[0], b.focus[0], e), mix(a.focus[1], b.focus[1], e)],
				rotate: mix(a.rotate, b.rotate, e),
			};
		}
	}
	return val(k[k.length - 1][1]);
};

// ─── Глубина резкости ────────────────────────────────────────────────────────

/** Размытие слоя по глубине (px): дальний план 6–10, средний 2–4, герой 0. Для layerStyle. */
export const depth = (px: number): ElStyle => ({filter: px > 0.05 ? `blur(${px.toFixed(2)}px)` : undefined});

/** Перевод фокуса: размытие слоя меняется от from до to px за d с ТЗ, начиная с t0 (кривая инерции). */
export const focusPull = (t: number, t0: number, d: number, from: number, to: number): ElStyle =>
	depth(mix(from, to, inertia((t - t0) / Math.max(1e-6, d))));

/** Холст эффекта в 1/4 размера кадра, растянутый CSS-масштабом: фильтры считаются в 16 раз быстрее, края и так мягкие. */
const LowRes: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
	<AbsoluteFill style={{pointerEvents: 'none', ...style}}>
		<div style={{position: 'absolute', left: 0, top: 0, width: 480, height: 270, transform: 'scale(4)', transformOrigin: '0 0'}}>{children}</div>
	</AbsoluteFill>
);

// ─── Объёмный свет: лучи солнца в воде ───────────────────────────────────────

/**
 * Лучи света сверху: мягкие клинья с медленным покачиванием и мерцанием, режим screen.
 * strength — общая яркость (0.25 по умолчанию; у поверхности до 0.45, на глубине 0.1 или убрать).
 */
export const LightRays: React.FC<{strength?: number; count?: number; seed?: number; color?: string}> = ({
	strength = 0.25,
	count = 7,
	seed = 1,
	color = '#cfefff',
}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const rays = useMemo(
		() =>
			Array.from({length: count}, (_, i) => {
				const r = (n: number) => {
					const x = Math.sin((i + 1) * 12.9898 * (n + seed) + 78.233) * 43758.5453;
					return x - Math.floor(x);
				};
				return {x: 120 + (1680 * (i + r(1) * 0.8)) / count, w: 50 + r(2) * 110, tilt: -14 + r(3) * 10, period: 7 + r(4) * 6, phase: r(5), a: 0.5 + r(6) * 0.5};
			}),
		[count, seed],
	);
	const gid = `rays-${seed}`;
	return (
		<LowRes style={{mixBlendMode: 'screen'}}>
			<svg viewBox="0 0 1920 1080" width="480" height="270">
				<defs>
					<linearGradient id={`${gid}-v`} x1="0" y1="0" x2="0" y2="1">
						<stop offset="0" stopColor={color} stopOpacity="1" />
						<stop offset="0.55" stopColor={color} stopOpacity="0.35" />
						<stop offset="1" stopColor={color} stopOpacity="0" />
					</linearGradient>
					<filter id={`${gid}-soft`} x="-20%" y="-5%" width="140%" height="110%">
						<feGaussianBlur stdDeviation="20 5" />
					</filter>
				</defs>
				<g filter={`url(#${gid}-soft)`}>
					{rays.map((r, i) => {
						const sway = wave(t, r.period, 2.5, r.phase);
						const op = strength * r.a * (0.75 + 0.25 * Math.sin(2 * Math.PI * (t / (r.period * 0.6) + r.phase)));
						return (
							<polygon
								key={i}
								transform={`rotate(${(r.tilt + sway).toFixed(3)} ${r.x} -60)`}
								points={`${r.x - r.w * 0.25},-60 ${r.x + r.w * 0.25},-60 ${r.x + r.w},1140 ${r.x - r.w},1140`}
								fill={`url(#${gid}-v)`}
								opacity={op.toFixed(3)}
							/>
						);
					})}
				</g>
			</svg>
		</LowRes>
	);
};

// ─── Каустика: световые узоры под водой ──────────────────────────────────────

/**
 * Каустика — подвижная сетка световых линий, как на дне и на объектах у поверхности.
 * Шум считается в уменьшенном холсте (480×270) и растягивается: быстро и мягко.
 * strength — яркость (0.12 по умолчанию; дно у поверхности до 0.25). area — где видна: 'all' или 'bottom' (нижние 55 %).
 */
export const Caustics: React.FC<{strength?: number; scale?: number; speed?: number; area?: 'all' | 'bottom'; seed?: number}> = ({
	strength = 0.12,
	scale = 1,
	speed = 1,
	area = 'all',
	seed = 3,
}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = (frame / fps) * speed;
	const id = `caustics-${seed}`;
	const f = (0.028 / scale).toFixed(4);
	const mask =
		area === 'bottom' ? 'linear-gradient(to bottom, transparent 40%, black 70%)' : undefined;
	return (
		<LowRes style={{mixBlendMode: 'screen', opacity: strength, WebkitMaskImage: mask, maskImage: mask}}>
			<svg viewBox="0 0 480 270" width="480" height="270">
				<defs>
					<filter id={id} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
						{/* Две сетки «хребтов» шума движутся навстречу; светлые линии — там, где шум близок к нулю. */}
						<feTurbulence type="turbulence" baseFrequency={f} numOctaves="1" seed={seed} result="n1" />
						<feTurbulence type="turbulence" baseFrequency={f} numOctaves="1" seed={seed + 7} result="n2" />
						<feOffset in="n1" dx={(wave(t, 9, 10) + t * 2.2).toFixed(2)} dy={(t * 1.4).toFixed(2)} result="a" />
						<feOffset in="n2" dx={(-t * 1.8).toFixed(2)} dy={(wave(t, 11, 9, 0.3) - t * 1.1).toFixed(2)} result="b" />
						<feColorMatrix in="a" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.5 0.5 0 0 0" result="la" />
						<feColorMatrix in="b" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.5 0.5 0 0 0" result="lb" />
						<feComponentTransfer in="la" result="ra">
							<feFuncA type="table" tableValues="1 0.35 0 0 0 0 0 0 0 0" />
						</feComponentTransfer>
						<feComponentTransfer in="lb" result="rb">
							<feFuncA type="table" tableValues="1 0.35 0 0 0 0 0 0 0 0" />
						</feComponentTransfer>
						<feComposite in="ra" in2="rb" operator="arithmetic" k1="0" k2="1" k3="1" k4="0" result="lines" />
						<feFlood floodColor="#e6fbff" result="c" />
						<feComposite in="c" in2="lines" operator="in" />
						<feGaussianBlur stdDeviation="0.5" />
					</filter>
				</defs>
				<rect x="-20" y="-20" width="520" height="310" filter={`url(#${id})`} />
			</svg>
		</LowRes>
	);
};

// ─── Звук на движения ────────────────────────────────────────────────────────

/** Звук каждого движения из presets.ts: файл из public/sfx (scripts/sfx.sh) и громкость. fade — без звука. */
export const MOTION_SFX = {
	pop: {file: 'clack.wav', volume: 0.1},
	rise: {file: 'swish.wav', volume: 0.06},
	slide: {file: 'swish.wav', volume: 0.09},
	draw: {file: 'hiss.wav', volume: 0.05},
	count: {file: 'tick.wav', volume: 0.08},
	camera: {file: 'whoosh.wav', volume: 0.07},
	impact: {file: 'thud.wav', volume: 0.12},
} as const;
export type MotionSound = keyof typeof MOTION_SFX;

/**
 * Звуки движений сцены: cues — [секунда ТЗ, звук]. Время ТЗ пересчитывается в кадр сцены через tz
 * (как и анимация), поэтому звук совпадает с движением при любом растяжении сцены под диктора.
 * Ставить внутри компонента сцены, рядом с SvgScene.
 */
export const MotionSfx: React.FC<{tz: TimeMap; cues: [number, MotionSound][]; gain?: number}> = ({tz, cues, gain = 1}) => {
	const {fps, durationInFrames} = useVideoConfig();
	const frames = useMemo(
		() =>
			cues
				.map(([at, kind]) => {
					let f = 0;
					while (f < durationInFrames && tz(f / fps) < at) f++;
					return {f, kind};
				})
				.filter((c) => c.f < durationInFrames),
		[cues, tz, fps, durationInFrames],
	);
	return (
		<>
			{frames.map(({f, kind}, i) => (
				<Sequence key={i} from={f} durationInFrames={Math.min(90, durationInFrames - f)} layout="none">
					<Audio src={staticFile(`sfx/${MOTION_SFX[kind].file}`)} volume={MOTION_SFX[kind].volume * gain} />
				</Sequence>
			))}
		</>
	);
};

/** Прогресс 0…1 на [t0, t1] с кривой инерции — для своих плавных движений. */
export const inertiaP = (t: number, t0: number, t1: number) => p(t, t0, t1, inertia);
