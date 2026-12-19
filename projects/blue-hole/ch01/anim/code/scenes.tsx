import {SvgScene} from '../../../svg/SvgScene';
import {draw, fade, float, push, rise, useSceneTime} from '../../../svg/presets';
import {ease, mix, p, wave, type TimeMap} from '../../../svg/motion';
import {MotionSfx} from '../../../svg/effects';
import {DIR} from './paths';

type Scene = React.FC<{tz: TimeMap}>;
const layers = ['00_background', '30_subject', '80_dust', '90_labels'];

export const Scene01: Scene = ({tz}) => {
    const t = useSceneTime(tz);
    return <>
        <SvgScene dir={DIR + '/scene-01_span'} layers={layers}
            camera={() => push(t, 0, 6, [960, 510], 1, 1.12)}
            animate={() => ({
                ruler: draw(t, 0.45, 1.7),
                caption: rise(t, 1.7, 22, 0.55),
                scale: fade(t, 2.75, 0.75),
                dust: float(t, 20, 7),
            })} />
        <MotionSfx tz={tz} cues={[[0.45, 'draw'], [1.7, 'rise']]} />
    </>;
};

export const Scene02: Scene = ({tz}) => {
    const t = useSceneTime(tz);
    return <>
        <SvgScene dir={DIR + '/scene-02_depth'} layers={layers}
            camera={() => push(t, 6, 12, [845, 726], 1.14, 1)}
            animate={() => ({
                ruler: draw(t, 6.3, 2.4),
                building: rise(t, 7, 40, 1.1),
                caption: rise(t, 8, 16, 0.62),
                scale: fade(t, 9.1, 0.8),
                dust: float(t, 27, 8),
            })} />
        <MotionSfx tz={tz} cues={[[6.3, 'draw'], [8, 'rise']]} />
    </>;
};

export const Scene03: Scene = ({tz}) => {
    const t = useSceneTime(tz);
    const travel = p(t, 12, 18, ease.outSine);
    const transform = `translate(${mix(-130, 96, travel)}px, ${mix(-206, 18, travel)}px)`;
    return <>
        <SvgScene dir={DIR + '/scene-03_sub'} layers={layers}
            camera={() => push(t, 12, 18, [1050, 667], 1, 1.14)}
            animate={() => ({
                craft: {transform},
                beacon: {transform, opacity: 0.58 + wave(t, 1.7, 0.4)},
                lamp: {...fade(t, 13.15, 0.7), origin: [820, 510],
                    transform: `rotate(${mix(-13, 3, p(t, 13.2, 17.75, ease.inOutSine))}deg)`},
                dust: float(t, 55, 14),
            })} />
        <MotionSfx tz={tz} cues={[[12.2, 'camera'], [13.15, 'pop']]} />
    </>;
};

export const Scene04: Scene = ({tz}) => {
    const t = useSceneTime(tz);
    return <>
        <SvgScene dir={DIR + '/scene-04_oxygen'} layers={layers}
            camera={() => push(t, 18, 24, [681, 730], 1, 1.13)}
            animate={() => ({
                bubbles: float(t, 28, 10),
                dust: float(t, 33, 15),
                ruler: draw(t, 18.3, 2),
                surface: fade(t, 18.5, 0.8),
                caption: rise(t, 21, 26, 0.55),
                scale: fade(t, 21.9, 0.7),
            })} />
        <MotionSfx tz={tz} cues={[[18.3, 'draw'], [21, 'rise']]} />
    </>;
};
