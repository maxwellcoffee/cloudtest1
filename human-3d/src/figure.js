// The human: loads the rigged GLB, builds its materials and drives a procedural idle / walk.
// Bones have identity rest rotations, so every pose is written as a character-space orientation.
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { figureMaterials } from './materials.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const Q = () => new THREE.Quaternion();
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
const rot = (axis, deg) => Q().setFromAxisAngle(axis, deg * Math.PI / 180);
const mulq = (...q) => q.reduce((a, b) => a.multiply(b), Q());
const lerp = THREE.MathUtils.lerp;

// Periodic Catmull-Rom through [phase, value] keys.
function cycle(keys) {
	const n = keys.length;
	const at = i => [keys[((i % n) + n) % n][0] + Math.floor(i / n), keys[((i % n) + n) % n][1]];
	return p => {
		p -= Math.floor(p);
		let i = 0; while (i < n - 1 && keys[i + 1][0] <= p) i++;
		const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2), t = (p - b[0]) / (c[0] - b[0]), h = c[0] - b[0];
		const m0 = (c[1] - a[1]) / (c[0] - a[0]) * h, m1 = (d[1] - b[1]) / (d[0] - b[0]) * h, t2 = t * t, t3 = t2 * t;
		return (2 * t3 - 3 * t2 + 1) * b[1] + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * c[1] + (t3 - t2) * m1;
	};
}
// Sagittal joint angles over one stride from heel strike (degrees; flexion / dorsiflexion positive).
const HIP = cycle([[0, 27], [.12, 25], [.3, 8], [.5, -11], [.6, -6], [.75, 17], [.87, 29]]);
const KNEE = cycle([[0, 5], [.13, 17], [.38, 5], [.5, 11], [.62, 40], [.72, 60], [.85, 28], [.95, 5]]);
const ANKLE = cycle([[0, 0], [.07, -6], [.25, 4], [.45, 10], [.62, -17], [.75, -2], [.87, 2]]);
const TOE = cycle([[0, 6], [.12, 0], [.42, 0], [.58, 26], [.7, 4], [.88, 8]]);

export async function loadFigure(tex, manager) {
	const gltf = await new GLTFLoader(manager).loadAsync('assets/human.glb');
	const root = gltf.scene, mats = figureMaterials(tex), meshes = [];
	root.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
	for (const m of meshes) {
		m.material = mats[m.name];
		m.castShadow = m.name !== 'brows' && m.name !== 'lashes'; m.receiveShadow = true; m.frustumCulled = false;
		if (m.name === 'eyes') splitCornea(m, mats.cornea);
	}
	return new Figure(root, meshes);
}

// The cornea shares the eye mesh; its UVs sit in the transparent disc at the texture corner.
function splitCornea(eye, material) {
	const g = eye.geometry, uv = g.attributes.uv, idx = g.index.array, ball = [], dome = [];
	for (let i = 0; i < idx.length; i += 3) (uv.getX(idx[i]) > .86 && uv.getY(idx[i]) > .86 ? dome : ball).push(idx[i], idx[i + 1], idx[i + 2]);
	const c = g.clone();
	g.setIndex(ball); c.setIndex(dome);
	const cornea = new THREE.SkinnedMesh(c, material);
	cornea.name = 'cornea'; cornea.frustumCulled = false; cornea.bind(eye.skeleton, eye.bindMatrix);
	eye.parent.add(cornea);
}

class Figure {
	constructor(root, meshes) {
		this.root = root; this.object = new THREE.Group(); this.object.add(root);
		this.bones = {}; this.rest = {}; this.tail = {}; this.order = [];
		root.updateWorldMatrix(true, true);
		root.traverse(b => {
			if (!b.isBone) return;
			this.order.push(b.name); this.bones[b.name] = b;
			this.rest[b.name] = b.getWorldPosition(V()); this.tail[b.name] = V(...b.userData.tail);
		});
		this.base = this.bones.root.position.clone();
		this.morphs = meshes.filter(m => m.morphTargetDictionary);
		this.time = 0; this.phase = 0; this.walk = 0; this.walkTarget = 0; this.blinkAt = 3.6; this.look = V(0, 0, 1); this.prev = null; this.speed = 0;
		this.headPos = V(); this.hipPos = V();
		this.fingers = this.fingerAxes();
	}

	fingerAxes() {
		const out = [];
		for (const s of ['L', 'R']) {
			const a = this.rest[`finger2-1_${s}`], b = this.rest[`finger5-1_${s}`], f = this.tail[`finger3-1_${s}`];
			const across = V().subVectors(b, a).normalize(), palm = V().crossVectors(across, f).normalize();
			if (palm.y > 0) palm.negate();                                   // rest pose has palms facing down
			for (let d = 1; d <= 5; d++) for (let k = 1; k <= 3; k++) {
				const name = `finger${d}-${k}_${s}`, dir = this.tail[name].clone().normalize();
				out.push({ name, d, k, axis: V().crossVectors(dir, d === 1 ? palm.clone().add(across.clone().multiplyScalar(1.2)).normalize() : palm).normalize() });
			}
		}
		return out;
	}

	// Character-space orientation per bone; anything unset inherits its parent.
	pose(t, w) {
		const q = {}, breath = Math.sin(t * 1.55), p = this.phase, two = Math.PI * 2;
		const sway = Math.sin(t * .47) + .4 * Math.sin(t * .83 + 1), i = 1 - w;
		const pelvis = mulq(rot(Y, w * 5 * Math.cos(two * p) - i * 5), rot(Z, w * 2.5 * Math.sin(two * p) + i * (2.6 + .35 * sway)), rot(X, w * 4 + i * 1));
		q.root = pelvis;
		const chestYaw = -w * 6 * Math.cos(two * p) + i * (3 + .6 * sway), lean = w * 3 + i * (-1.5 + .5 * breath);
		q.spine05 = mulq(rot(Y, chestYaw * .1 - i * 3), rot(Z, i * .6), rot(X, lean * .3));
		q.spine04 = mulq(rot(Y, chestYaw * .35), rot(Z, i * -1), rot(X, lean * .5));
		q.spine03 = mulq(rot(Y, chestYaw * .6), rot(Z, i * -2), rot(X, lean * .8));
		q.spine02 = q.spine01 = mulq(rot(Y, chestYaw), rot(Z, i * -2.4), rot(X, lean + .4 * breath * i));
		const yaw = Math.atan2(this.look.x, this.look.z) * 57.3, pitch = -Math.asin(THREE.MathUtils.clamp(this.look.y, -1, 1)) * 57.3;
		const hy = THREE.MathUtils.clamp(yaw * .6, -38, 38) + 1.2 * Math.sin(t * .31), hp = THREE.MathUtils.clamp(pitch * .6, -14, 14) + .7 * Math.sin(t * .53 + 2);
		q.neck01 = mulq(rot(Y, lerp(chestYaw, hy, .3)), rot(X, 5 + hp * .3)); q.neck02 = mulq(rot(Y, lerp(chestYaw, hy, .5)), rot(X, 4 + hp * .5));
		q.neck03 = mulq(rot(Y, hy * .8), rot(X, 2 + hp * .7)); q.head = mulq(rot(Y, hy), rot(Z, i * 1.6), rot(X, 1 + hp));
		const sac = 1.1 * Math.sin(Math.floor(t * 1.3) * 12.9) * i;
		q.eye_L = q.eye_R = mulq(rot(Y, THREE.MathUtils.clamp(yaw, hy - 22, hy + 22) + sac), rot(X, THREE.MathUtils.clamp(pitch, hp - 14, hp + 14)));

		for (const [s, sx, ph] of [['L', 1, p], ['R', -1, p + .5]]) {
			// legs: the right leg carries the idle stance, the left is relaxed and turned out
			const free = s === 'L' ? 1 : 0;
			const hip = lerp(free ? 9 : -1, HIP(ph), w), knee = lerp(free ? 15 : 2, KNEE(ph), w), ankle = ANKLE(ph) * w;
			const out = sx * lerp(free ? 17 : 9, 5, w), ab = sx * lerp(free ? -1.2 : -3.6, -6, w);
			const thigh = mulq(rot(Y, out + w * 3 * Math.cos(two * p)), rot(Z, ab + 0), rot(X, -hip));
			const shin = mulq(thigh, rot(X, knee));
			q[`upperleg01_${s}`] = q[`upperleg02_${s}`] = thigh; q[`lowerleg01_${s}`] = q[`lowerleg02_${s}`] = shin;
			const flat = mulq(rot(Y, out)), swing = mulq(shin, rot(X, -ankle));
			q[`foot_${s}`] = flat.clone().slerp(swing, w); q[`toe1-1_${s}`] = mulq(q[`foot_${s}`], rot(X, -TOE(ph) * w));
			// arms: aim each segment, swing opposite to the leg
			const chest = q.spine01, sw = w * (-19 * Math.cos(two * (ph + .02)) + 3), arm = V(sx * lerp(.2, .17, w), -1, lerp(-.03, 0, w)).normalize().applyAxisAngle(X, -sw / 57.3);
			const bend = lerp(17 + 1.2 * sway * sx, 20 + 13 * Math.max(0, -Math.cos(two * ph)), w);
			const fore = V(sx * lerp(.04, .02, w), -1, 0).normalize().applyAxisAngle(X, -(sw + bend) / 57.3);
			this.aim(q, [`upperarm01_${s}`, `upperarm02_${s}`], arm, sx * 3, chest);
			this.aim(q, [`lowerarm01_${s}`, `lowerarm02_${s}`], fore, sx * 1, chest);
			this.aim(q, [`wrist_${s}`], fore.clone().applyAxisAngle(X, -.08), sx * -6, chest);
			q[`clavicle_${s}`] = mulq(chest, rot(Z, sx * (-3 + .5 * breath)));
			q[`shoulder01_${s}`] = mulq(chest, rot(Z, sx * (-9 + .5 * breath)));
		}
		return q;
	}

	aim(q, names, dir, twist, frame) {
		const d = dir.clone().applyQuaternion(frame);
		for (const n of names) {
			const r = this.tail[n].clone().normalize();
			q[n] = Q().setFromUnitVectors(r, d).multiply(Q().setFromAxisAngle(r, twist / 57.3));
		}
	}

	update(dt, lookAt) {
		this.time += dt; const t = this.time;
		this.walk += THREE.MathUtils.clamp(this.walkTarget - this.walk, -dt * 1.1, dt * 1.1);
		const w = THREE.MathUtils.smoothstep(this.walk, 0, 1);
		this.phase += dt / 1.12 * Math.min(1, w * 1.6);
		if (w === 0) this.phase = .32;                                      // start from mid-stance on the standing leg

		if (lookAt) {
			const to = lookAt.clone().sub(this.headPos).normalize(), behind = to.z < .15;
			this.look.lerp(behind ? V(.12, -.03, 1).normalize() : to, 1 - Math.exp(-dt * 3.2)).normalize();
		}

		const q = this.pose(t, w), B = this.bones;
		for (const n of this.order) {
			const b = B[n], pq = b.parent.isBone ? q[b.parent.name] : Q();
			if (!q[n]) q[n] = pq.clone();
			b.quaternion.copy(pq).invert().multiply(q[n]);
		}
		for (const f of this.fingers) {
			const curl = f.d === 1 ? [2, 6, 8][f.k - 1] : [5 + f.d * 2, 10 + f.d * 2, 7][f.k - 1];
			B[f.name].quaternion.setFromAxisAngle(f.axis, curl / 57.3);
		}
		this.plant(q, w, dt);
		this.face(t, dt);
		this.object.updateMatrixWorld(true);
		B.head.getWorldPosition(this.headPos); this.headPos.y += .08; B.root.getWorldPosition(this.hipPos);
	}

	// Ground contact drives root motion: the lowest sole point sets height and stays fixed in x/z,
	// so feet never slide and walking speed follows from the gait itself.
	plant(q, w, dt) {
		const B = this.bones; B.root.position.copy(this.base); this.root.updateMatrixWorld(true);
		const inv = this.object.matrixWorld.clone().invert(), pts = [];
		for (const s of ['L', 'R']) {
			const a = this.rest[`foot_${s}`], j = this.rest[`toe1-1_${s}`];
			for (const [bone, r, dx, y, z] of [[`foot_${s}`, a, 0, 0, a.z - .055], [`foot_${s}`, a, 0, 0, j.z], [`toe1-1_${s}`, j, 0, 0, j.z + .07]])
				pts.push(V(dx, y - r.y, z - r.z).applyMatrix4(B[bone].matrixWorld).applyMatrix4(inv));
		}
		let low = 0; pts.forEach((p, i) => { if (p.y < pts[low].y) low = i; });
		B.root.position.y -= pts[low].y;
		if (this.prev && dt > 0) {
			const o = this.object.position, dz = this.prev[low].z - pts[low].z;
			if (w > 0) this.speed = lerp(this.speed, Math.max(0, dz / dt), 1 - Math.exp(-dt * 5)); else this.speed = 0;
			o.z += w > 0 ? this.speed * dt : dz;
			o.x = lerp(o.x + this.prev[low].x - pts[low].x, 0, 1 - Math.exp(-dt * 1.5));
		}
		this.prev = pts;
	}

	face(t, dt) {
		if (t > this.blinkAt + .22) this.blinkAt = t + 1.6 + 3.2 * Math.abs(Math.sin(t * 7.3));
		const k = (t - this.blinkAt) / .2, blink = k > 0 && k < 1 ? Math.sin(Math.PI * Math.pow(k, .7)) : 0;
		const v = { blink: .06 + .94 * blink, smile: .16 + .1 * Math.sin(t * .37), browUp: .1 + .14 * Math.max(0, Math.sin(t * .29 + 1)) };
		for (const m of this.morphs) for (const [k2, i] of Object.entries(m.morphTargetDictionary)) m.morphTargetInfluences[i] = v[k2];
	}
}
