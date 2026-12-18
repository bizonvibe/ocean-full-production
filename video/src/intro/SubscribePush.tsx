import {AbsoluteFill, Audio, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {fonts} from '../theme';
import {CYAN, DEEP, Emblem} from './ChannelIntro';

/**
 * «Пуш-уведомление» о подписке поверх главы — как у блогеров: снизу по центру выезжает плашка
 * (аватарка канала, название, кнопка «ПОДПИСАТЬСЯ», колокольчик), курсор нажимает кнопку, затем колокольчик,
 * колокольчик качается, плашка уезжает вниз. 5 с (150 кадров), фон прозрачный — накладывается на видео главы.
 *
 * 0–14 выезд снизу · 14–30 курсор к кнопке · 32 нажатие → «ВЫ ПОДПИСАНЫ» · 40–56 курсор к колокольчику
 * 58 нажатие → колокольчик закрашен и качается · 100–112 курсор уходит · 128–150 плашка уезжает вниз.
 */
export const PUSH_FRAMES = 150;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const easeInOut = (x: number) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2);
const RED = '#e8262d';

const BellIcon: React.FC<{filled: number; swing: number}> = ({filled, swing}) => (
	<svg width={54} height={58} viewBox="-30 -32 60 64" style={{transform: `rotate(${swing}deg)`, transformOrigin: '50% 12%', overflow: 'visible'}}>
		<path d="M0,-28 L0,-22" stroke="#eafaff" strokeWidth={4} strokeLinecap="round" />
		<path
			d="M-17,12 Q-17,-22 0,-22 Q17,-22 17,12 L22,18 L-22,18 Z"
			fill={`rgba(234,250,255,${filled})`}
			stroke="#eafaff"
			strokeWidth={4}
			strokeLinejoin="round"
		/>
		<path d="M-6,24 Q0,30 6,24" fill="none" stroke="#eafaff" strokeWidth={4} strokeLinecap="round" />
		{/* «Звон» — дуги по бокам после нажатия */}
		{filled > 0.5
			? [-1, 1].map((s) => (
					<g key={s} opacity={Math.min(1, (filled - 0.5) * 2)}>
						<path d={`M${s * 26},-14 Q${s * 32},-4 ${s * 26},6`} fill="none" stroke={CYAN} strokeWidth={3} strokeLinecap="round" />
						<path d={`M${s * 33},-19 Q${s * 41},-4 ${s * 33},11`} fill="none" stroke={CYAN} strokeWidth={3} strokeLinecap="round" opacity={0.6} />
					</g>
				))
			: null}
	</svg>
);

const Cursor: React.FC<{press: number}> = ({press}) => (
	<svg width={44} height={52} viewBox="0 0 22 26" style={{transform: `scale(${1 - 0.15 * press})`, transformOrigin: '10% 10%', filter: 'drop-shadow(0 3px 6px rgba(0,0,0,0.6))'}}>
		<path d="M2,1 L2,20 L7,15.5 L10.5,23.5 L14,22 L10.5,14 L17,14 Z" fill="#ffffff" stroke="#111" strokeWidth={1.2} strokeLinejoin="round" />
	</svg>
);

export const SubscribePush: React.FC = () => {
	const f = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();

	// Выезд / уезд плашки.
	const inS = spring({frame: f, fps, config: {damping: 15, stiffness: 140}});
	const out = interpolate(f, [128, 150], [0, 1], {...clamp, easing: (x) => x * x});
	const y = interpolate(inS, [0, 1], [260, 0]) + out * 280;
	const opacity = Math.min(1, inS * 1.5) * (1 - out);

	// Плашка: размеры и координаты (по центру снизу).
	const W = 940;
	const H = 132;
	const left = (width - W) / 2;
	const top = height - H - 70;
	const btnX = left + 600; // центр кнопки
	const bellX = left + 860; // центр колокольчика
	const midY = top + H / 2;

	// Нажатия.
	const subClick = f >= 32 && f < 38 ? Math.sin((Math.PI * (f - 32)) / 6) : 0;
	const subscribed = interpolate(f, [33, 39], [0, 1], clamp);
	const bellClick = f >= 58 && f < 64 ? Math.sin((Math.PI * (f - 58)) / 6) : 0;
	const bellFilled = interpolate(f, [59, 64], [0, 1], clamp);
	const swing = f >= 59 && f < 100 ? 22 * Math.sin((f - 59) * 0.75) * Math.exp(-(f - 59) / 16) : 0;

	// Курсор: появляется справа снизу, едет к кнопке, потом к колокольчику, уходит.
	const toBtn = easeInOut(interpolate(f, [14, 30], [0, 1], clamp));
	const toBell = easeInOut(interpolate(f, [40, 56], [0, 1], clamp));
	const away = easeInOut(interpolate(f, [100, 114], [0, 1], clamp));
	const cx = interpolate(toBtn, [0, 1], [width * 0.72, btnX]) + toBell * (bellX - btnX) + away * 160;
	const cy = interpolate(toBtn, [0, 1], [height + 40, midY]) + away * 220;
	const cursorOpacity = interpolate(f, [12, 16], [0, 1], clamp) * (1 - away);

	// Лёгкое «дыхание» свечения рамки.
	const glow = 0.35 + 0.15 * Math.sin(f / 9);

	return (
		<AbsoluteFill style={{pointerEvents: 'none'}}>
			<div
				style={{
					position: 'absolute',
					left,
					top,
					width: W,
					height: H,
					transform: `translateY(${y}px)`,
					opacity,
					borderRadius: 30,
					background: 'linear-gradient(180deg, rgba(14,34,52,0.92), rgba(4,14,26,0.92))',
					border: `1.5px solid rgba(127,233,255,${glow})`,
					boxShadow: `0 18px 50px rgba(0,0,0,0.55), 0 0 30px rgba(127,233,255,${glow * 0.35})`,
					display: 'flex',
					alignItems: 'center',
					padding: '0 26px',
					gap: 22,
					boxSizing: 'border-box',
				}}
			>
				{/* Аватарка канала */}
				<div
					style={{
						width: 92,
						height: 92,
						borderRadius: '50%',
						background: `radial-gradient(circle at 50% 40%, #0f3a5a, ${DEEP} 75%)`,
						border: `2px solid ${CYAN}`,
						display: 'flex',
						alignItems: 'center',
						justifyContent: 'center',
						overflow: 'hidden',
						flexShrink: 0,
					}}
				>
					<div style={{transform: 'scale(0.25)', margin: -135}}>
						<Emblem draw={1} glow={0.3} />
					</div>
				</div>

				{/* Название и подпись */}
				<div style={{display: 'flex', flexDirection: 'column', gap: 6, width: 310}}>
					<div style={{fontFamily: fonts.display, fontWeight: 700, fontSize: 30, color: '#eafaff', letterSpacing: '0.04em'}}>KoKo Crabs</div>
					<div style={{fontFamily: fonts.body, fontWeight: 600, fontSize: 21, color: 'rgba(234,250,255,0.7)'}}>
						{subscribed < 0.5 ? 'Тайны океана' : 'Спасибо за подписку!'}
					</div>
				</div>

				{/* Кнопка */}
				<div
					style={{
						position: 'absolute',
						left: 600 - 130,
						width: 260,
						height: 64,
						borderRadius: 32,
						background: subscribed < 0.5 ? RED : 'rgba(234,250,255,0.16)',
						display: 'flex',
						alignItems: 'center',
						justifyContent: 'center',
						gap: 10,
						transform: `scale(${1 - 0.06 * subClick})`,
						boxShadow: subscribed < 0.5 ? `0 0 ${18 + 10 * Math.sin(f / 5)}px rgba(232,38,45,0.55)` : 'none',
						fontFamily: fonts.body,
						fontWeight: 800,
						fontSize: 22,
						letterSpacing: '0.06em',
						color: '#ffffff',
					}}
				>
					{subscribed < 0.5 ? (
						'ПОДПИСАТЬСЯ'
					) : (
						<>
							<svg width={22} height={22} viewBox="0 0 22 22">
								<path d="M4,11 L9,16 L18,6" fill="none" stroke="#eafaff" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
							</svg>
							ВЫ ПОДПИСАНЫ
						</>
					)}
				</div>

				{/* Колокольчик */}
				<div style={{position: 'absolute', left: 860 - 27, top: H / 2 - 30, transform: `scale(${1 - 0.1 * bellClick})`}}>
					<BellIcon filled={bellFilled} swing={swing} />
				</div>
			</div>

			{/* Курсор */}
			<div style={{position: 'absolute', left: cx - 4, top: cy - 4, opacity: cursorOpacity * (1 - out)}}>
				<Cursor press={Math.max(subClick, bellClick)} />
			</div>

			{/* Звуки: выезд, клик по кнопке и «дзынь» колокольчика */}
			<Sequence from={0} durationInFrames={20}>
				<Audio src={staticFile('sfx/swish.wav')} volume={0.12} />
			</Sequence>
			<Sequence from={32} durationInFrames={15}>
				<Audio src={staticFile('sfx/click.wav')} volume={0.2} />
			</Sequence>
			<Sequence from={58} durationInFrames={15}>
				<Audio src={staticFile('sfx/click.wav')} volume={0.2} />
			</Sequence>
			<Sequence from={60} durationInFrames={60}>
				<Audio src={staticFile('sfx/ding.wav')} volume={0.15} />
			</Sequence>
		</AbsoluteFill>
	);
};

/** Пример для просмотра: уведомление поверх стокового видео. */
export const SubscribePushPreview: React.FC<{bg: string; from: number}> = ({bg, from}) => (
	<AbsoluteFill style={{backgroundColor: DEEP}}>
		<OffthreadVideo src={staticFile(bg)} startFrom={Math.round(from * 30)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
		<SubscribePush />
	</AbsoluteFill>
);
