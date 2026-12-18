import {Composition} from 'remotion';
import {ChapterVideo} from './chapter/ChapterVideo';
import {ChannelIntro} from './intro/ChannelIntro';
import {OutroSubscribe} from './intro/OutroSubscribe';
import {MidSubscribe} from './intro/MidSubscribe';
import {PUSH_FRAMES, SubscribePush} from './intro/SubscribePush';
import {ChannelBanner} from './intro/ChannelBanner';
import {Still} from 'remotion';
import {ChapterCard} from './intro/ChapterCard';
import {chapterDuration, checkChapter} from './chapter/timing';
import type {ChapterConfig} from './chapter/types';
import type {CardProps} from './intro/ChapterCard';


const VIDEO = {fps: 30, width: 1920, height: 1080} as const;
export const makeRoot = (chapters: ChapterConfig[], cards: CardProps[]): React.FC => () => (
	<>
		{chapters.map((c) => {
			checkChapter(c);
			return (
				<Composition
					key={c.id}
					id={c.id}
					component={() => <ChapterVideo config={c} />}
					durationInFrames={chapterDuration(c)}
					{...VIDEO}
				/>
			);
		})}
		{/* Заставка канала KoKo Crabs (3.2 с) */}
		<Composition id="Intro-KokoCrabs" component={ChannelIntro} durationInFrames={96} {...VIDEO} />
		{/* Слайды перед главами (3 с) */}
		{cards.map((c) => (
			<Composition key={c.n} id={`Card-ch${String(c.n).padStart(2, '0')}`} component={() => <ChapterCard {...c} />} durationInFrames={90} {...VIDEO} />
		))}
		{/* Шапка YouTube-канала 2560×1440 (Still) и вариант с разметкой безопасной зоны */}
		<Still id="Banner-KokoCrabs" component={ChannelBanner} width={2560} height={1440} />
		<Still id="Banner-KokoCrabs-safe" component={() => <ChannelBanner showSafe />} width={2560} height={1440} />
		{/* Концовка «Подпишись» (4 с) */}
		<Composition id="Outro-Subscribe" component={OutroSubscribe} durationInFrames={120} {...VIDEO} />
		{/* «Подпишись» в середине фильма: remaining — сколько глав впереди. */}
		<Composition id="Mid-Subscribe" component={MidSubscribe} durationInFrames={60} defaultProps={{remaining: 4}} {...VIDEO} />
		{/* Пуш-уведомление «Подпишись» поверх главы (прозрачный фон) и пример на видео. */}
		<Composition id="Subscribe-Push" component={SubscribePush} durationInFrames={PUSH_FRAMES} {...VIDEO} />
	</>
);
