import * as THREE from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadTextures } from './materials.js';
import { loadFigure } from './figure.js';
import { Environment, HDRIS } from './environment.js';
import { Set as Stage } from './set.js';
import { Pipeline, EFFECTS, BUFFERS } from './pipeline.js';

const $ = id => document.getElementById(id), params = new URLSearchParams(location.search);
const SHOTS = {                                   // offsets from the figure's ground point; h follows the head
	full: { label: 'Full figure', at: [-.05, .95, 0], from: [.75, 1.35, 5.6], fov: 28, range: 3.6, aperture: 1.1 },
	portrait: { label: 'Portrait', at: [.02, 1.58, .02], from: [.62, 1.64, 1.75], fov: 24, range: .8, aperture: 1.8 },
	eyes: { label: 'Close-up', at: [.02, 1.69, .05], from: [.3, 1.7, .98], fov: 20, range: .4, aperture: 1.6 },
	low: { label: 'Low angle', at: [0, .82, 0], from: [-1.7, .32, 3.4], fov: 34, range: 2.4, aperture: 1.6 },
};
const QUALITY = { auto: 'Automatic', high: 'High', medium: 'Medium', low: 'Low' };
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

async function start() {
	const renderer = new THREE.WebGPURenderer({ canvas: $('view'), antialias: false, forceWebGL: params.has('webgl'), powerPreference: 'high-performance' });
	renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.NoToneMapping;
	await renderer.init(); renderer.onDeviceLost = i => { console.error('GPU device lost:', i.message); $('status').textContent = 'The graphics device was reset. Reload the page to continue.'; delete document.body.dataset.ready; };

	const manager = new THREE.LoadingManager(); manager.onProgress = (_, n, of) => { $('bar').value = n / of; $('status').textContent = `Loading ${n} of ${of} files`; };
	const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, .1, 90);
	const tex = await loadTextures(manager), stage = new Stage(scene, tex), env = new Environment(scene, stage.light);
	const [figure] = await Promise.all([loadFigure(tex, manager), env.load('softbox', manager)]);
	scene.add(figure.object);
	const pipe = new Pipeline(renderer, scene, camera, stage.light, env.texture);

	const controls = new OrbitControls(camera, $('view')); Object.assign(controls, { enableDamping: true, dampingFactor: .06, minDistance: .55, maxDistance: 9, maxPolarAngle: 1.62, enablePan: false });
	const state = { shot: 'full', light: 'softbox', motion: 'stand', quality: 'auto', scale: 1, exposure: 0, z: 0, move: null }, tmp = new THREE.Vector3();

	const place = (name, instant) => {
		const s = SHOTS[name]; state.shot = name;
		const tall = Math.max(1, (name === 'full' ? .62 : .85) / camera.aspect), base = new THREE.Vector3(0, 0, state.z), at = base.clone().add(tmp.set(...s.at));
		const goal = { at, from: at.clone().add(tmp.set(...s.from).sub(new THREE.Vector3(...s.at)).multiplyScalar(tall)), fov: s.fov, range: s.range, aperture: s.aperture };
		if (instant || calm) { controls.target.copy(goal.at); camera.position.copy(goal.from); camera.fov = goal.fov; pipe.u.range.value = goal.range; pipe.u.aperture.value = goal.aperture; state.move = null; }
		else state.move = { t: 0, goal, at: controls.target.clone(), from: camera.position.clone(), fov: camera.fov, range: pipe.u.range.value, aperture: pipe.u.aperture.value };
	};
	const relight = async name => {
		const e = await env.load(name); state.light = name;
		pipe.u.env.value = e.fill; pipe.u.haze.value = e.haze * .28; pipe.u.keyDir.value.copy(env.direction); pipe.u.shaft.value.copy(stage.light.color).multiplyScalar(stage.light.intensity * .09);
	};
	const resize = () => {
		const w = innerWidth, h = innerHeight, cap = { high: 2, medium: 1.25, low: .75, auto: 1.5 }[state.quality];
		renderer.setPixelRatio(Math.min(devicePixelRatio, cap) * (state.quality === 'auto' ? state.scale : 1)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
	};

	let slow = 0, ms = 16;
	const adapt = dt => {                              // automatic quality: trade resolution for frame rate, never effects
		ms += (dt * 1000 - ms) * (dt > .06 ? .3 : .05); if (state.quality !== 'auto' || document.hidden) return;
		slow += dt; if (slow < 1.2) return; slow = 0;
		const next = ms > 60 ? state.scale * .7 : ms > 24 ? state.scale * .85 : ms < 13 ? state.scale * 1.08 : state.scale, s = THREE.MathUtils.clamp(next, .45, 1);
		if (Math.abs(s - state.scale) > .02) { state.scale = s; resize(); }
	};

	const step = dt => {
		const m = state.move; let before = state.z;
		if (m) {
			m.t = Math.min(1, m.t + dt / 1.6); const e = m.t * m.t * m.t * (m.t * (m.t * 6 - 15) + 10), mix = THREE.MathUtils.lerp;
			controls.target.lerpVectors(m.at, m.goal.at, e); camera.position.lerpVectors(m.from, m.goal.from, e); camera.fov = mix(m.fov, m.goal.fov, e);
			pipe.u.range.value = mix(m.range, m.goal.range, e); pipe.u.aperture.value = mix(m.aperture, m.goal.aperture, e); if (m.t === 1) state.move = null;
		}
		figure.update(dt, camera.position); state.z = figure.object.position.z;
		const dz = state.z - before; controls.target.z += dz; camera.position.z += dz;
		if (m) for (const v of [m.at, m.from, m.goal.at, m.goal.from]) v.z += dz;
		camera.updateProjectionMatrix(); controls.update(); stage.update(figure.time, state.z, env.direction);
		const eyes = tmp.copy(figure.headPos).add(new THREE.Vector3(0, .02, .09)), axis = camera.getWorldDirection(new THREE.Vector3());
		pipe.u.focus.value = Math.max(.3, eyes.sub(camera.position).dot(axis)); pipe.u.exposure.value = Math.pow(2, state.exposure) * 1.95;
		pipe.render(dt);
	};

	const group = (id, items, current, pick) => {
		$(id).replaceChildren(...Object.entries(items).map(([k, label]) => {
			const b = document.createElement('button'); b.type = 'button'; b.id = `${id}-${k}`; b.textContent = label.label ?? label; b.setAttribute('aria-pressed', k === current);
			b.onclick = () => { for (const o of $(id).children) o.setAttribute('aria-pressed', o === b); pick(k); }; return b;
		}));
	};
	const walk = k => { state.motion = k; figure.walkTarget = +(k === 'walk'); };
	group('shot', SHOTS, 'full', k => place(k)); group('light', HDRIS, 'softbox', k => relight(k)); group('motion', { stand: 'Stand', walk: 'Walk' }, 'stand', walk);
	const options = (id, items, pick) => { for (const [k, v] of Object.entries(items)) $(id).add(new Option(v, k)); $(id).onchange = e => pick(e.target.value); };
	options('buffer', BUFFERS, k => { pipe.view = k; pipe.build(); }); options('quality', QUALITY, k => { state.quality = k; state.scale = 1; resize(); });
	$('exposure').oninput = e => { state.exposure = +e.target.value; $('ev').textContent = `${state.exposure > 0 ? '+' : ''}${state.exposure.toFixed(1)} EV`; };
	for (const [k, label] of Object.entries(EFFECTS)) {
		const l = document.createElement('label'), i = document.createElement('input'); i.type = 'checkbox'; i.checked = true; i.id = 'fx-' + k; i.onchange = () => { pipe.on[k] = i.checked; pipe.build(); }; l.append(i, label); $('effects').append(l);
	}
	$('toggle').onclick = () => { const open = $('panel').toggleAttribute('data-open'); $('toggle').setAttribute('aria-expanded', open); $('toggle').textContent = open ? 'Hide settings' : 'Settings'; };
	addEventListener('keydown', e => { if (e.key === 'h' && !/INPUT|SELECT/.test(e.target.tagName)) document.body.toggleAttribute('data-clean'); });

	addEventListener('resize', () => { resize(); if (!state.move) place(state.shot, true); });
	if (params.has('scale')) { state.quality = 'high'; renderer.setPixelRatio(+params.get('scale')); }
	else resize();
	renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; await relight('softbox'); place('full', true);
	window.app = { THREE, renderer, scene, camera, controls, figure, stage, env, pipe, state, step, place, relight, walk };
	if (params.has('manual')) { document.body.dataset.ready = ''; return; }

	$('status').textContent = 'Compiling shaders'; let prev = 0;
	renderer.setAnimationLoop(now => {
		const real = prev ? (now - prev) / 1000 : 1 / 60; prev = now; step(Math.min(real, .1)); if (real < 1.5) adapt(real);   // longer gaps are tab switches
		document.body.dataset.ready = '';
		if (pipe.u.frame.value % 20 === 1) $('stats').textContent = `${renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2'}, ${renderer.domElement.width} × ${renderer.domElement.height}, ${ms.toFixed(1)} ms`;
	});
}
start().catch(e => { console.error(e); $('status').textContent = `This browser could not start the renderer: ${e.message}`; $('bar').hidden = true; });
