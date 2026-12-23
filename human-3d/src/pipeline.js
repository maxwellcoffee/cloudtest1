// Frame graph. Every visible pixel goes through the same passes:
//
//   prepass   normal + roughness, velocity, depth
//   GTAO, screen-space contact shadows                         -> fed into scene lighting
//   scene     HDR radiance, diffuse radiance + skin mask, F0
//   SSR       GGX-sampled ray march
//   composite skin diffusion, reflections (replacing image-based specular), height fog, light shafts
//   TAA -> depth of field -> motion blur -> bloom -> lens, AgX film curve, grade, grain
import * as THREE from 'three/webgpu';
import {
	pass, mrt, output, velocity, normalView, roughness, property, builtinAOContext, builtinShadowContext, pmremTexture, rtt, uniform, uv, screenCoordinate, screenSize,
	vec2, vec3, vec4, float, int, Fn, If, Loop, Break, mix, exp, dot, normalize, cross, reflect, max, min, abs, sqrt, cos, sin, clamp, smoothstep, luminance, pow, select, length, log,
	getViewPosition, getScreenPosition, perspectiveDepthToViewZ, interleavedGradientNoise, agxToneMapping, workingToColorSpace, step, hash, convertToTexture,
} from 'three/tsl';
import { ao } from 'three/addons/tsl/display/GTAONode.js';
import { sss } from 'three/addons/tsl/display/SSSNode.js';
import { traa } from 'three/addons/tsl/display/TRAANode.js';
import { dof } from 'three/addons/tsl/display/DepthOfFieldNode.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { godrays } from 'three/addons/tsl/display/GodraysNode.js';
import { skinMask, frameIndex } from './materials.js';

const TAU = Math.PI * 2, GOLDEN = 2.399963;

export const EFFECTS = {
	taa: 'Temporal anti-aliasing', ao: 'Ambient occlusion', contact: 'Contact shadows', ssr: 'Reflections', skin: 'Skin scattering', fog: 'Atmosphere',
	shafts: 'Light shafts', dof: 'Depth of field', motion: 'Motion blur', bloom: 'Bloom', lens: 'Lens and grain',
};
export const BUFFERS = { final: 'Final image', radiance: 'Scene light only', normal: 'Normals', roughness: 'Roughness', velocity: 'Velocity', ao: 'Occlusion', contact: 'Contact shadows', ssr: 'Reflections', diffuse: 'Diffuse light' };

export class Pipeline {
	constructor(renderer, scene, camera, light, envTexture) {
		Object.assign(this, { renderer, scene, camera, light });
		this.on = Object.fromEntries(Object.keys(EFFECTS).map(k => [k, true])); this.view = 'final'; this.probe = null;
		this.u = {
			frame: frameIndex, exposure: uniform(1), aoOn: uniform(1), contactOn: uniform(1), env: uniform(1), haze: uniform(.2), shaft: uniform(new THREE.Color()), focus: uniform(4), aperture: uniform(1), range: uniform(1.2),
			shutter: uniform(.5), keyDir: uniform(new THREE.Vector3()), proj: uniform(camera.projectionMatrix), projInv: uniform(camera.projectionMatrixInverse), world: uniform(camera.matrixWorld), near: uniform(camera.near), far: uniform(camera.far), eye: uniform(new THREE.Vector3()),
		};

		const pre = this.pre = pass(scene, camera, { samples: 0 });
		pre.name = 'Prepass'; pre.transparent = false;
		pre.setMRT(mrt({ output: vec4(normalView, roughness), velocity }));
		this.normal = pre.getTextureNode(); this.depth = pre.getTextureNode('depth'); this.velocity = pre.getTextureNode('velocity');

		this.gtao = ao(this.depth, this.normal, camera); this.gtao.resolutionScale = 1; this.gtao.useTemporalFiltering = true;
		this.gtao.radius.value = .32; this.gtao.thickness.value = 1.2; this.gtao.scale.value = 1.15; this.gtao.samples.value = 8;
		this.contact = sss(this.depth, camera, light); this.contact.useTemporalFiltering = true;
		this.contact.maxDistance.value = .14; this.contact.thickness.value = .018; this.contact.quality.value = .6; this.contact.shadowIntensity.value = .9;
		this.aoTex = this.gtao.getTextureNode(); this.contactTex = this.contact.getTextureNode();

		const main = this.main = pass(scene, camera, { samples: 0 });
		main.name = 'Scene';
		main.setMRT(mrt({ output, diffuse: vec4(property('vec3', 'totalDiffuse'), skinMask), f0: vec4(property('color', 'SpecularColorBlended'), 1) }));
		const px = screenCoordinate.div(screenSize);
		main.contextNode = builtinAOContext(mix(float(1), this.aoTex.sample(px).r, this.u.aoOn), builtinShadowContext(mix(float(1), this.contactTex.sample(px).r, this.u.contactOn), light));
		this.color = main.getTextureNode(); this.diffuse = main.getTextureNode('diffuse'); this.f0 = main.getTextureNode('f0');
		main.getTexture('f0').type = THREE.UnsignedByteType;

		this.shafts = godrays(this.depth, camera, light); this.shafts.raymarchSteps.value = 36; this.shafts.density.value = 7; this.shafts.distanceAttenuation.value = .4; this.shafts.maxDensity.value = .8;
		this.envDiffuse = dir => pmremTexture(envTexture, dir, float(.92)); this.envSpecular = (dir, r) => pmremTexture(envTexture, dir, r);
		this.post = new THREE.RenderPipeline(renderer); this.post.outputColorTransform = false;
		this.build();
	}

	noise(offset = 0) { return interleavedGradientNoise(screenCoordinate.xy.add(this.u.frame.mod(64).add(offset).mul(5.588238))); }
	viewZ(d) { return perspectiveDepthToViewZ(d, this.u.near, this.u.far); }

	// One GGX-distributed reflection ray per pixel, marched with growing steps and refined by bisection.
	reflections() {
		const { u, depth, normal, color } = this, STEPS = 30, REACH = 11;
		return Fn(() => {
			const st = uv(), d = depth.sample(st).r.toVar(), g = normal.sample(st).toVar(), result = vec4(0).toVar(), rough = g.a;
			If(d.lessThan(1).and(rough.lessThan(.62)), () => {
				const P = getViewPosition(st, d, u.projInv).toVar(), N = normalize(g.xyz).toVar(), I = normalize(P).toVar();
				const a = rough.mul(rough), e1 = this.noise(17).mul(.75), phi = this.noise(41).mul(TAU);
				const cosT = sqrt(e1.oneMinus().div(e1.mul(a.mul(a).sub(1)).add(1))), sinT = sqrt(max(cosT.mul(cosT).oneMinus(), 0));
				const T = normalize(cross(select(abs(N.y).lessThan(.99), vec3(0, 1, 0), vec3(1, 0, 0)), N)), B = cross(N, T);
				const H = normalize(T.mul(cos(phi).mul(sinT)).add(B.mul(sin(phi).mul(sinT))).add(N.mul(cosT)));
				const R0 = reflect(I, H), R = normalize(select(dot(R0, N).greaterThan(.02), R0, reflect(I, N))).toVar();
				const O = P.add(N.mul(P.z.abs().mul(.0025).add(.002))).toVar(), jitter = this.noise(3), last = float(0).toVar(), hit = float(-1).toVar();
				Loop({ start: int(0), end: int(STEPS), type: 'int', condition: '<' }, ({ i }) => {
					const k = float(i).add(jitter).add(.35).div(STEPS), t = k.mul(k).mul(REACH).toVar(), S = O.add(R.mul(t)).toVar();
					If(S.z.greaterThan(u.near.negate()), () => { Break(); });
					const s = getScreenPosition(S, u.proj).toVar();
					If(s.x.lessThan(0).or(s.x.greaterThan(1)).or(s.y.lessThan(0)).or(s.y.greaterThan(1)), () => { Break(); });
					const gap = this.viewZ(depth.sample(s).r).sub(S.z).toVar();
					If(gap.greaterThan(0).and(gap.lessThan(t.sub(last).mul(1.3).add(.05))), () => { hit.assign(t); Break(); });
					last.assign(t);
				});
				If(hit.greaterThan(0), () => {
					Loop({ start: int(0), end: int(5), type: 'int', condition: '<' }, () => {
						const m = last.add(hit).mul(.5).toVar(), S = O.add(R.mul(m)), behind = this.viewZ(depth.sample(getScreenPosition(S, u.proj)).r).greaterThan(S.z);
						hit.assign(select(behind, m, hit)); last.assign(select(behind, last, m));
					});
					const s = getScreenPosition(O.add(R.mul(hit)), u.proj).toVar(), edge = smoothstep(0, .08, s.x).mul(smoothstep(0, .08, s.x.oneMinus())).mul(smoothstep(0, .06, s.y)).mul(smoothstep(0, .06, s.y.oneMinus()));
					const facing = dot(normalize(normal.sample(s).xyz), R).lessThan(.15);
					result.assign(vec4(min(color.sample(s).rgb, vec3(12)), edge.mul(smoothstep(.62, .42, rough)).mul(smoothstep(REACH, REACH * .5, hit)).mul(select(facing, float(1), float(0)))));
				});
			});
			return result;
		})();
	}

	composite(ssr) {
		const { u, depth, normal, color, diffuse, f0, on } = this;
		return Fn(() => {
			const st = uv(), d = depth.sample(st).r.toVar(), c = color.sample(st).rgb.toVar(), P = getViewPosition(st, d, u.projInv).toVar();
			const ray = normalize(u.world.mul(vec4(normalize(P), 0)).xyz).toVar(), solid = d.lessThan(1), n1 = this.noise(9).mul(TAU).toVar();

			// Subsurface scattering: gather diffuse radiance with a Burley profile (red travels furthest), depth- and skin-aware.
			if (on.skin) {
				const here = diffuse.sample(st).toVar();
				If(solid.and(here.a.greaterThan(.01)), () => {
					const sum = here.rgb.mul(.35).toVar(), weight = vec3(.35).toVar(), spread = vec3(.0013, .00055, .0003).mul(here.a), aspect = screenSize.y.div(screenSize.x);
					const scale = u.proj.element(1).element(1).mul(.5).div(P.z.negate());
					Loop({ start: int(0), end: int(22), type: 'int', condition: '<' }, ({ i }) => {
						const r = log(float(i).add(.5).div(22).oneMinus()).negate().mul(.0036).toVar(), phi = float(i).mul(GOLDEN).add(n1);
						const q = st.add(vec2(cos(phi).mul(aspect), sin(phi)).mul(r.mul(scale))).toVar(), s = diffuse.sample(q), dz = this.viewZ(depth.sample(q).r).sub(P.z);
						const len = sqrt(r.mul(r).add(dz.mul(dz))), prof = exp(vec3(len).negate().div(spread)).add(exp(vec3(len).negate().div(spread.mul(3))));
						const w = prof.div(exp(r.negate().div(.0036))).mul(step(.01, s.a)).mul(.5);
						sum.addAssign(s.rgb.mul(w)); weight.addAssign(w);
					});
					c.addAssign(sum.div(weight).sub(here.rgb));
				});
			}

			// Reflections: traced radiance replaces the image-based specular it occludes, weighted by the split-sum BRDF.
			if (ssr) If(solid, () => {
				const g = normal.sample(st).toVar(), rough = g.a, N = normalize(g.xyz), sum = vec4(0).toVar(), weight = float(1e-4).toVar();
				const reach = rough.mul(26).add(.5).div(screenSize.y), aspect = screenSize.y.div(screenSize.x);
				Loop({ start: int(0), end: int(10), type: 'int', condition: '<' }, ({ i }) => {
					const phi = float(i).mul(GOLDEN).add(n1), q = st.add(vec2(cos(phi).mul(aspect), sin(phi)).mul(sqrt(float(i).div(10)).mul(reach)));
					const s = ssr.sample(q), w = pow(max(dot(normalize(normal.sample(q).xyz), N), 0), 24).mul(exp(abs(this.viewZ(depth.sample(q).r).sub(P.z)).mul(-8))).div(luminance(s.rgb).add(1)).toVar();
					sum.addAssign(vec4(s.rgb.mul(s.a), s.a).mul(w)); weight.addAssign(w);
				});
				sum.divAssign(weight);
				const NoV = clamp(dot(N, normalize(P).negate()), 0, 1), k = vec4(-1, -.0275, -.572, .022).mul(rough).add(vec4(1, .0425, 1.04, -.04)), a004 = min(k.x.mul(k.x), pow(2, NoV.mul(-9.28))).mul(k.x).add(k.y);
				const ab = vec2(-1.04, 1.04).mul(a004).add(k.zw), brdf = f0.sample(st).rgb.mul(ab.x).add(ab.y), R = u.world.mul(vec4(reflect(normalize(P), N), 0)).xyz;
				c.addAssign(brdf.mul(sum.rgb.sub(this.envSpecular(R, rough).mul(u.env).mul(sum.a))));
			});
			c.assign(max(c, vec3(0)));

			// Exponential height fog, lit by the same HDRI, so distance and backdrop dissolve into one another.
			const sky = this.envDiffuse(ray).mul(u.env).mul(.3).toVar();
			if (on.fog) {
				const dist = select(solid, length(P), float(400)), fall = .16, y = ray.y.mul(fall), safe = select(abs(y).lessThan(1e-4), float(1e-4), y);
				const depthOpt = u.haze.mul(.16).mul(exp(u.eye.y.mul(-fall))).mul(exp(max(safe.mul(dist), -20).negate()).oneMinus()).div(safe);
				c.assign(mix(select(solid, c, sky), sky, exp(max(depthOpt.sub(.08), 0).negate()).oneMinus()));
			} else c.assign(select(solid, c, sky));
			if (on.shafts) {
				const h = .55, cosT = dot(ray, u.keyDir), phase = float(1 - h * h).div(pow(float(1 + h * h).sub(cosT.mul(2 * h)), 1.5)).mul(.25).add(.12), tex = this.shafts.getTextureNode(), beam = float(0).toVar();
				for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) beam.addAssign(tex.sample(st.add(vec2(x, y).mul(this.noise(5).add(.6)).mul(1.6).div(screenSize))).r.mul(.25));
				c.addAssign(u.shaft.mul(beam.mul(phase)));
			}
			return vec4(c, 1);
		})();
	}

	// Shutter-based blur along the dominant nearby velocity; depth weighting stops still foregrounds from smearing.
	motionBlur(src) {
		const { u, depth, velocity: vel } = this;
		return Fn(() => {
			const st = uv(), toUV = vec2(.5, -.5), own = vel.sample(st).xy.mul(toUV).mul(u.shutter).toVar(), v = own.toVar(), best = length(own.mul(screenSize)).toVar(), z0 = this.viewZ(depth.sample(st).r).toVar();
			Loop({ start: int(1), end: int(14), type: 'int', condition: '<' }, ({ i }) => {
				const phi = float(i).mul(GOLDEN), q = st.add(vec2(cos(phi), sin(phi)).mul(sqrt(float(i).div(14)).mul(26)).div(screenSize)), s = vel.sample(q).xy.mul(toUV).mul(u.shutter), l = length(s.mul(screenSize));
				If(l.greaterThan(best).and(this.viewZ(depth.sample(q).r).greaterThan(z0.sub(.05))), () => { best.assign(l); v.assign(s); });
			});
			v.mulAssign(min(float(1), float(48).div(max(best, .001))));
			const sum = src.sample(st).rgb.toVar(), weight = float(1).toVar(), j = this.noise(23);
			If(best.greaterThan(.6), () => {
				Loop({ start: int(0), end: int(12), type: 'int', condition: '<' }, ({ i }) => {
					const o = float(i).add(j).div(12).sub(.5), q = st.add(v.mul(o)), z = this.viewZ(depth.sample(q).r), l = length(vel.sample(q).xy.mul(toUV).mul(u.shutter).mul(screenSize));
					const front = smoothstep(-.06, .06, z.sub(z0)), covers = smoothstep(0, 1, l.sub(best.mul(abs(o)).mul(.9)).add(.5)), w = mix(smoothstep(0, 1, length(own.mul(screenSize)).sub(best.mul(abs(o)).mul(.9)).add(.5)), covers, front);
					sum.addAssign(src.sample(q).rgb.mul(w)); weight.addAssign(w);
				});
			});
			return vec4(sum.div(weight), 1);
		})();
	}

	finish(src, glow) {
		const { u, on } = this;
		return Fn(() => {
			const t = vec2(1).div(screenSize), st = clamp(uv(), t.mul(2.5), t.mul(2.5).oneMinus()), p = st.sub(.5), r2 = dot(p, p), c = vec3(0).toVar();
			if (on.lens) {
				const o = p.mul(r2.mul(.0026)); c.assign(vec3(src.sample(st.add(o)).r, src.sample(st).g, src.sample(st.sub(o)).b));
			} else c.assign(src.sample(st).rgb);
			const near = src.sample(st.add(vec2(t.x, 0))).rgb.add(src.sample(st.sub(vec2(t.x, 0))).rgb).add(src.sample(st.add(vec2(0, t.y))).rgb).add(src.sample(st.sub(vec2(0, t.y))).rgb).mul(.25);
			c.assign(max(c.add(clamp(c.sub(near).mul(on.taa ? .38 : 0), c.mul(-.25), c.mul(.25))), 0));   // restores acuity lost to temporal filtering
			if (glow) c.addAssign(glow.rgb);
			if (on.lens) c.mulAssign(pow(float(1).div(r2.mul(.75).add(1)), 2));                              // cos^4-style falloff
			c.assign(agxToneMapping(c, u.exposure));
			// film grade: contrast around mid grey, slight saturation, cool shadows and warm highlights
			const l = luminance(c); c.assign(max(mix(vec3(l), c, 1.3), 0)); c.assign(pow(c.div(.18), vec3(1.38)).mul(.18));
			c.mulAssign(mix(vec3(.94, .99, 1.07), vec3(1.025, 1, .965), smoothstep(.02, .5, l)));
			const s = workingToColorSpace(clamp(c, 0, 1), THREE.SRGBColorSpace).rgb.toVar();
			if (on.lens) s.addAssign(hash(screenCoordinate.x.add(screenCoordinate.y.mul(4099)).add(u.frame.mod(97).mul(7919))).sub(.5).mul(.028).mul(l.mul(1.2).oneMinus().clamp(.25, 1)));
			return vec4(s.add(this.noise(1).sub(.5).div(255)), 1);
		})();
	}

	build() {
		const { on, u } = this; u.aoOn.value = +on.ao; u.contactOn.value = +on.contact;
		const ssr = on.ssr ? rtt(this.reflections()) : null; this.camera.clearViewOffset();
		let img = rtt(this.composite(ssr));
		if (on.taa) { const t = this.taa = traa(img, this.depth, this.velocity, this.camera); t.depthThreshold = .002; img = t.getTextureNode(); }
		if (on.dof) img = dof(img, this.viewZ(this.depth.r), u.focus, u.range, u.aperture);
		if (on.motion) img = this.motionBlur(convertToTexture(img));
		img = rtt(img);
		const glow = on.bloom ? bloom(img, .16, .72, 1.1) : null; if (glow) glow.smoothWidth.value = .6;
		const st = uv(), show = { normal: () => this.normal.sample(st).xyz.mul(.5).add(.5), roughness: () => vec3(this.normal.sample(st).a), velocity: () => this.velocity.sample(st).xy.mul(18).abs().toVec3?.() ?? vec3(this.velocity.sample(st).xy.mul(18).add(.5), .5),
			ao: () => vec3(this.aoTex.sample(st).r), contact: () => vec3(this.contactTex.sample(st).r), ssr: () => ssr ? ssr.sample(st).rgb.mul(ssr.sample(st).a) : vec3(0), diffuse: () => this.diffuse.sample(st).rgb, radiance: () => this.color.sample(st).rgb };
		const film = ['radiance', 'diffuse', 'ssr'].includes(this.view);
		// the full chain stays referenced, so temporal history and jitter keep running behind a buffer view
		this.post.outputNode = this.view === 'final' ? this.finish(img, glow) : vec4(film ? workingToColorSpace(agxToneMapping(show[this.view](), u.exposure), THREE.SRGBColorSpace).rgb : show[this.view](), 1);
		if (this.probe) this.post.outputNode = this.probe = rtt(this.post.outputNode);       // lets tools read frames back without a canvas
		this.post.needsUpdate = true; this.warm = 4;
	}

	render(dt) {
		const { u, camera } = this; u.frame.value++; camera.updateMatrixWorld(); u.eye.value.setFromMatrixPosition(camera.matrixWorld);
		u.shutter.value = dt > 0 ? Math.min(1 / 48 / dt, 2) : 0;                 // 180-degree shutter at 24 fps, independent of display rate
		// A rebuilt graph needs a few frames before its last pass has valid input. Those go to a throwaway
		// target; the canvas keeps showing the previous image, so switching effects never flashes black.
		if (this.warm > 0) { this.warm--; this.renderer.setRenderTarget(this.scratch ??= new THREE.RenderTarget(4, 4)); this.post.render(); this.renderer.setRenderTarget(null); } else this.post.render();
	}
}
