// The set: an endless concrete hall that recycles itself around the walking figure.
import * as THREE from 'three/webgpu';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { sceneMaterials, softShadow } from './materials.js';

const BAY = 5, BAYS = 12, PROPS_EVERY = BAY * BAYS;

// World-scale box projection, so texel density matches on every face.
function boxUV(g, size) {
	const p = g.attributes.position, n = g.attributes.normal, uv = new Float32Array(p.count * 2);
	for (let i = 0; i < p.count; i++) {
		const [x, y, z] = [p.getX(i), p.getY(i), p.getZ(i)], [a, b, c] = [Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i))];
		const [u, v] = a >= b && a >= c ? [z, -y] : b >= c ? [x, z] : [x, -y];
		uv[i * 2] = u / size; uv[i * 2 + 1] = v / size;
	}
	g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}
const box = (w, h, d, r, size) => boxUV(new RoundedBoxGeometry(w, h, d, 4, r), size);

export class Set {
	constructor(scene, tex) {
		const m = this.materials = sceneMaterials(tex);
		const add = (parent, geo, mat, x, y, z) => { const o = new THREE.Mesh(geo, mat); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o; };

		const plane = new THREE.PlaneGeometry(240, 240).rotateX(-Math.PI / 2);
		this.floor = add(scene, boxUV(plane, 2.4), m.floor, 0, 0, 0); this.floor.castShadow = false;

		const column = box(.8, 7, .8, .035, 2.2), beam = box(9.6, .7, .55, .03, 2.2), base = box(1, .16, 1, .02, 1.5);
		this.bays = [];
		for (let i = 0; i < BAYS; i++) {
			const g = new THREE.Group(); scene.add(g); this.bays.push(g); g.position.z = (i - BAYS / 2) * BAY + 1;
			for (const x of [-4.4, 4.4]) { add(g, column, m.column, x, 3.5, 0); add(g, base, m.column, x, .08, 0); }
			add(g, beam, m.column, 0, 6.6, 0);
		}

		this.props = new THREE.Group(); scene.add(this.props);
		add(this.props, new THREE.SphereGeometry(.3, 96, 64), m.chrome, 1.02, .3, .25);
		add(this.props, new THREE.SphereGeometry(.11, 64, 48), m.brass, .62, .11, .86);
		const stool = new THREE.Group(); stool.position.set(-1.25, 0, -.55); stool.rotation.y = .5; this.props.add(stool);
		add(stool, box(.56, .34, .56, .06, .8), m.leather, 0, .35, 0); add(stool, box(.6, .05, .6, .012, .9), m.wood, 0, .155, 0);
		for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) add(stool, new THREE.CylinderGeometry(.018, .013, .13, 20), m.brass, x * .23, .065, z * .23);

		// the pendulum gives object-motion velocity something to do while the figure stands still
		this.pendulum = new THREE.Group(); this.pendulum.position.set(1.5, 6.3, -1.9); this.props.add(this.pendulum);
		add(this.pendulum, new THREE.CylinderGeometry(.006, .006, 4.9, 12), m.steel, 0, -2.45, 0);
		add(this.pendulum, new THREE.SphereGeometry(.17, 64, 48), m.brass, 0, -5, 0);

		// louvre flag in front of the key: shapes the shadow pattern and the light shafts
		this.flag = new THREE.Group(); scene.add(this.flag);
		for (const x of [-3.1, -2.45, -1.8, 1.5, 2.15, 2.8]) add(this.flag, box(.3, 7, .04, .01, 1), m.steel, x, 0, 0);
		add(this.flag, box(7, .3, .04, .01, 1), m.steel, 0, 2.6, 0);

		this.light = new THREE.DirectionalLight(0xffffff, 1); this.light.castShadow = true; scene.add(this.light, this.light.target);
		const s = this.light.shadow; s.mapSize.set(2048, 2048); s.filterNode = softShadow; s.bias = -.0004; s.normalBias = .012;
		Object.assign(s.camera, { left: -4.6, right: 4.6, top: 4.6, bottom: -4.6, near: .5, far: 26 }); s.camera.updateProjectionMatrix();
	}

	update(t, z, keyDir) {
		this.pendulum.rotation.set(.3 * Math.sin(t * 1.4 + .6), 0, .08 * Math.sin(t * 1.4));
		for (const b of this.bays) b.position.z += Math.round((z - 6 - b.position.z) / (BAY * BAYS)) * BAY * BAYS;
		this.props.position.z = Math.round(z / PROPS_EVERY) * PROPS_EVERY;
		this.floor.position.z = Math.round(z / 48) * 48;
		this.light.target.position.set(0, .9, z - .3); this.light.position.copy(this.light.target.position).addScaledVector(keyDir, 14);
		this.flag.position.copy(this.light.target.position).addScaledVector(keyDir, 7); this.flag.lookAt(this.light.position);
	}
}
