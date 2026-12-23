// HDRI lighting. The brightest emitter is lifted out of the panorama and becomes a shadow-casting
// directional light carrying exactly the energy removed, so image light and key light never double up.
import * as THREE from 'three/webgpu';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

export const HDRIS = {
	softbox: { file: 'studio_small_09', label: 'Softbox studio', fill: .42, key: 2.3, haze: .42 },
	loft: { file: 'photo_studio_loft_hall', label: 'Loft, sunlight', fill: .6, key: 1.65, haze: .7 },
	daylight: { file: 'brown_photostudio_02', label: 'Window daylight', fill: .6, key: 1.9, haze: .75 },
};
const KEY_AZIMUTH = Math.atan2(.62, -.78);          // camera-left, in front of the figure
const KEY_CONE = Math.cos(24 * Math.PI / 180), MEAN_RADIANCE = .42;

export class Environment {
	constructor(scene, light) { this.scene = scene; this.light = light; this.cache = {}; this.texture = null; this.direction = new THREE.Vector3(-.6, .6, .5).normalize(); }

	async load(name, manager) {
		const src = this.cache[name] ??= split(await new HDRLoader(manager).loadAsync(`assets/hdr/${HDRIS[name].file}.hdr`));
		if (!this.texture) {
			const t = this.texture = new THREE.DataTexture(src.data.slice(), src.width, src.height, THREE.RGBAFormat, THREE.HalfFloatType);
			t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.LinearSRGBColorSpace; t.flipY = true;
			t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping;
		} else this.texture.image.data.set(src.data);
		this.texture.needsUpdate = true; this.texture.needsPMREMUpdate = true;
		this.scene.environment = this.texture; this.scene.environmentIntensity = HDRIS[name].fill;
		this.direction.copy(src.direction);
		this.light.color.copy(src.color); this.light.intensity = src.irradiance * HDRIS[name].key;
		return HDRIS[name];
	}
}

function split(hdr) {
	const { width: w, height: h, data } = hdr.image, n = w * h, half = THREE.DataUtils, C = hdr.image.data.length / n;
	const rgb = new Float32Array(n * 3), lum = new Float32Array(n), dOmega = new Float32Array(h), dir = new Float32Array(n * 3);
	let total = 0;
	for (let y = 0; y < h; y++) {
		const el = Math.PI * (.5 - (y + .5) / h); dOmega[y] = Math.cos(el) * (Math.PI / h) * (2 * Math.PI / w);
		for (let x = 0; x < w; x++) {
			const i = y * w + x, az = ((x + .5) / w - .5) * 2 * Math.PI;
			for (let c = 0; c < 3; c++) rgb[i * 3 + c] = half.fromHalfFloat(data[i * C + c]);
			lum[i] = .2126 * rgb[i * 3] + .7152 * rgb[i * 3 + 1] + .0722 * rgb[i * 3 + 2]; total += lum[i] * dOmega[y];
			dir[i * 3] = Math.cos(el) * Math.cos(az); dir[i * 3 + 1] = Math.sin(el); dir[i * 3 + 2] = Math.cos(el) * Math.sin(az);
		}
	}
	const mean = total / (4 * Math.PI), clip = mean * 5, scale = MEAN_RADIANCE / mean;

	// strongest emitter: energy above the clip level, binned on a coarse grid
	const gw = 32, gh = 16, grid = new Float32Array(gw * gh);
	for (let y = 0; y < h * .52; y++) for (let x = 0; x < w; x++) grid[(y * gh / h | 0) * gw + (x * gw / w | 0)] += Math.max(0, lum[y * w + x] - clip) * dOmega[y];
	const peak = grid.indexOf(Math.max(...grid)), pi = ((peak / gw | 0) + .5) / gh * h | 0, pj = (peak % gw + .5) / gw * w | 0;
	const p = new THREE.Vector3().fromArray(dir, (pi * w + pj) * 3), key = new THREE.Vector3(), E = [0, 0, 0];
	for (let pass = 0; pass < 2; pass++) {
		key.set(0, 0, 0); if (pass) E.fill(0);
		for (let i = 0; i < n; i++) {
			if (lum[i] <= clip || dir[i * 3] * p.x + dir[i * 3 + 1] * p.y + dir[i * 3 + 2] * p.z < KEY_CONE) continue;
			const f = 1 - clip / lum[i], o = dOmega[i / w | 0];
			key.x += dir[i * 3] * lum[i] * f * o; key.y += dir[i * 3 + 1] * lum[i] * f * o; key.z += dir[i * 3 + 2] * lum[i] * f * o;
			if (pass) for (let c = 0; c < 3; c++) { E[c] += rgb[i * 3 + c] * f * o; rgb[i * 3 + c] *= 1 - f; }
		}
		p.copy(key).normalize();
	}

	// spin the panorama so the emitter always lights the figure from the same side
	const shift = Math.round((KEY_AZIMUTH - Math.atan2(p.z, p.x)) / (2 * Math.PI) * w), out = new Uint16Array(n * 4), one = half.toHalfFloat(1);
	for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
		const s = (y * w + ((x - shift) % w + w) % w) * 3, d = (y * w + x) * 4;
		for (let c = 0; c < 3; c++) out[d + c] = half.toHalfFloat(Math.min(rgb[s + c] * scale, 6e4));
		out[d + 3] = one;
	}
	const el = Math.max(Math.asin(p.y), 33 * Math.PI / 180), m = Math.max(...E, 1e-6);
	return {
		data: out, width: w, height: h, irradiance: m * scale, color: new THREE.Color().setRGB(E[0] / m, E[1] / m, E[2] / m, THREE.LinearSRGBColorSpace),
		direction: new THREE.Vector3(Math.cos(el) * Math.cos(KEY_AZIMUTH), Math.sin(el), Math.cos(el) * Math.sin(KEY_AZIMUTH)),
	};
}
