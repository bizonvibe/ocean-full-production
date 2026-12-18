import React from 'react';
import {Composition, registerRoot} from 'remotion';
import type {TimeMap} from '../svg/motion';
import {scenes} from './target';

/**
 * Предпросмотр сцен ТЗ без монтажа: каждая сцена — отдельная композиция Tz-<номер> во времени ТЗ (tz = t).
 * target.ts создаёт scripts/tz_preview.mjs (в git не идёт).
 */
const identity: TimeMap = (t) => t;

const Root: React.FC = () => (
	<>
		{scenes.map((s) => {
			const C = s.component;
			const W: React.FC = () => <C tz={identity} />;
			return <Composition key={s.id} id={s.id} component={W} durationInFrames={Math.max(1, Math.round(s.durationSec * 30))} fps={30} width={1920} height={1080} />;
		})}
	</>
);

registerRoot(Root);
