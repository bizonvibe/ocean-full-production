#!/usr/bin/env node
/**
 * Предпросмотр готового кода сцен главы (anim/code/scenes.tsx) без монтажа.
 *
 *   node scripts/tz_preview.mjs <проект> NN [кадров-на-сцену=4] [--checkpoints] [--video]
 *
 * Берёт src/chapters/<проект>/chNN/scenes.tsx (туда его кладёт ocean.py collect) и тайминги сцен из
 * public/projects/<проект>/chNN/anim/scenes.json. Экспорт SceneNN ↔ сцена scene-NN_….
 * Результат: out/tz-preview/<проект>-chNN.jpg — лист кадров (по строке на сцену); с --video ещё MP4 каждой сцены.
 */
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const video = process.argv.includes('--video');
const [project, nnRaw, perRaw] = args;
if (!project || !nnRaw) {
	console.error('node scripts/tz_preview.mjs <проект> NN [кадров-на-сцену] [--checkpoints] [--video]');
	process.exit(1);
}
const nn = nnRaw.padStart(2, '0');
// По запросу берём обе границы и середину вместо центров равных интервалов.
const checkpoints = process.argv.includes('--checkpoints');
const per = checkpoints ? 3 : Number(perRaw || 4);
const chapterDir = path.join(ROOT, 'src/chapters', project, `ch${nn}`);
const scenesTsx = path.join(chapterDir, 'scenes.tsx');
const json = path.join(ROOT, 'public/projects', project, `ch${nn}`, 'anim/scenes.json');
for (const f of [scenesTsx, json]) if (!fs.existsSync(f)) throw new Error(`нет файла ${f} — сначала python3 ../ocean.py collect ${project} ${nn}`);

const spec = JSON.parse(fs.readFileSync(json, 'utf8'));
const src = fs.readFileSync(scenesTsx, 'utf8');
const exported = [...src.matchAll(/export const (Scene(\d+)[A-Za-z0-9_]*)\b/g)].map((m) => ({name: m[1], n: Number(m[2])}));
const list = exported.map(({name, n}) => {
	const sc = spec.scenes.find((s) => Number((s.id.match(/scene-(\d+)/) || [])[1]) === n);
	const dur = sc ? sc.endSec - sc.startSec : 8;
	return {name, id: `Tz-${String(n).padStart(2, '0')}${name.slice(`Scene${n}`.length) ? '-' + name : ''}`, dur: Math.max(1, dur + (sc ? sc.startSec : 0)), start: sc ? sc.startSec : 0};
});
if (!list.length) throw new Error('в scenes.tsx нет экспортов SceneNN');
const rel = path.relative(path.join(ROOT, 'src/tzpreview'), scenesTsx).replace(/\\/g, '/').replace(/\.tsx$/, '');
fs.writeFileSync(
	path.join(ROOT, 'src/tzpreview/target.ts'),
	`// Создано scripts/tz_preview.mjs ${project} ${nn} — не редактировать.\nimport * as S from '${rel}';\n` +
		`export const scenes = [\n${list.map((s) => `\t{id: '${s.id}', component: S.${s.name}, durationSec: ${s.dur.toFixed(2)}},`).join('\n')}\n];\n`,
);

const browserExecutable = process.env.REMOTION_BROWSER || (fs.existsSync('/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell') ? '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell' : undefined);
// WebGL для эффектов @remotion/effects (как setChromiumOpenGlRenderer('angle') в remotion.config.ts).
const chromiumOptions = {gl: 'angle'};
const serveUrl = await bundle({entryPoint: path.join(ROOT, 'src/tzpreview/index.tsx'), publicDir: path.join(ROOT, 'public')});
const outDir = path.join(ROOT, 'out/tz-preview', `${project}-ch${nn}`);
fs.mkdirSync(outDir, {recursive: true});
const rows = [];
for (const s of list) {
	const composition = await selectComposition({serveUrl, id: s.id, browserExecutable, chromiumOptions});
	const files = [];
	const last = composition.durationInFrames - 1;
	const first = Math.min(last, Math.round(s.start * composition.fps));
	const points = [first, Math.round((first + last) / 2), last];
	if (checkpoints) console.log(s.name, 'кадры ТЗ:', points.join(', '));
	for (let k = 0; k < per; k++) {
		// Кадры внутри своего отрезка ТЗ сцены (startSec…endSec), а не с нуля.
		const sec = s.start + ((s.dur - s.start) * (k + 0.5)) / per;
		const frame = checkpoints ? points[k] : Math.min(last, Math.round(sec * composition.fps));
		const output = path.join(outDir, `${s.id}-${checkpoints ? 'check-' : ''}${k}.png`);
		await renderStill({composition, serveUrl, output, frame, browserExecutable, chromiumOptions, scale: 0.25});
		files.push(output);
	}
	rows.push(files);
	if (video) {
		await renderMedia({composition, serveUrl, codec: 'h264', outputLocation: path.join(outDir, `${s.id}.mp4`), browserExecutable, chromiumOptions, frameRange: [Math.round(s.start * 30), composition.durationInFrames - 1]});
	}
	console.log(`${s.id}: ${s.name} ✓`);
}
// Лист: строка на сцену.
const sheet = path.join(ROOT, 'out/tz-preview', `${project}-ch${nn}${checkpoints ? '-checkpoints' : ''}.jpg`);
const inputs = rows.flat().flatMap((f) => ['-i', f]);
const layout = rows.flatMap((r, y) => r.map((_, x) => `${x * 480}_${y * 270}`)).join('|');
execFileSync('ffmpeg', ['-v', 'error', '-y', ...inputs, '-filter_complex', `xstack=inputs=${rows.flat().length}:layout=${layout}:fill=black`, sheet]);
console.log(`Лист: ${sheet}`);
