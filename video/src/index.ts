import {registerRoot} from 'remotion';
import {makeRoot} from './Root';
import {exampleCh01} from './chapters/_example/ch01.config';

registerRoot(makeRoot([exampleCh01], [{n: 1, title: 'Океан', subtitle: 'Глубина'}]));
