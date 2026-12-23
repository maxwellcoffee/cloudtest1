// Every surface in the scene is built here, so all of them share one contract:
// albedo + tangent-space normal + packed AO/roughness/metal, plus a skin mask for subsurface diffusion.
import * as THREE from 'three/webgpu';
import { texture, uv, vec3, vec4, float, normalMap, property, Fn, mix, normalize, positionWorld, uniform, interleavedGradientNoise, screenCoordinate, vogelDiskSample } from 'three/tsl';

export const skinMask = property('float', 'SkinMask');
export const frameIndex = uniform(0);

// Wide key-light penumbra: 9 taps on a disc that turns every frame, resolved by temporal accumulation.
export const softShadow = Fn(({ depthTexture, shadowCoord }) => {
	const phi = interleavedGradientNoise(screenCoordinate.xy.add(frameIndex.mod(64).mul(5.588238))).mul(Math.PI * 2);
	let sum = float(0);
	for (let i = 0; i < 9; i++) sum = sum.add(texture(depthTexture, shadowCoord.xy.add(vogelDiskSample(i, 9, phi).mul(5.5 / 2048))).compare(shadowCoord.z));
	return sum.div(9);
});

const TEX = {
	color: ['skin_diff.jpg', 'outfit_diff.jpg', 'shoes_diff.jpg', 'hair_diff.webp', 'brows_diff.webp', 'lashes_diff.webp', 'eyes_diff.webp', 'floor_diff.jpg', 'column_diff.jpg', 'leather_diff.jpg', 'wood_diff.jpg'],
	data: ['skin_nor.jpg', 'skin_orm.jpg', 'pores_nor.jpg', 'outfit_nor.jpg', 'outfit_orm.jpg', 'outfit_mask.jpg', 'denim_nor.jpg', 'shell_nor.jpg', 'shoes_nor.jpg', 'shoes_orm.jpg', 'hair_nor.jpg', 'hair_orm.jpg',
		'floor_nor.jpg', 'floor_orm.jpg', 'column_nor.jpg', 'column_orm.jpg', 'leather_nor.jpg', 'leather_orm.jpg', 'wood_nor.jpg', 'wood_orm.jpg'],
};

export async function loadTextures(manager) {
	const loader = new THREE.TextureLoader(manager), out = {};
	await Promise.all(Object.entries(TEX).flatMap(([kind, list]) => list.map(async f => {
		const t = await loader.loadAsync('assets/tex/' + f);
		t.colorSpace = kind === 'color' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
		t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.flipY = false;
		out[f.split('.')[0]] = t;
	})));
	return out;
}

const unpack = t => t.xyz.mul(2).sub(1);
const pack = n => n.mul(.5).add(.5);
// Partial-derivative blend of a detail normal onto a base normal.
const detail = (base, d, k) => pack(normalize(vec3(base.xy.add(d.xy.mul(k)), base.z)));

/**
 * @param {object} o  diff / nor / orm textures (or constant nodes), repeat, skin mask and MeshPhysical extras
 */
export function surface({ diff, nor, orm, repeat = 1, tint = vec3(1), rough = 1, metal = null, normalScale = 1, micro = null, skin = 0, alpha = false, props = {} }) {
	const m = new THREE.MeshPhysicalNodeMaterial(props), st = uv().mul(repeat);
	const d = diff.isTexture ? texture(diff, st) : vec4(diff, 1);
	m.colorNode = Fn(() => { skinMask.assign(float(skin)); return vec4(d.rgb.mul(tint), alpha ? d.a : 1); })();
	const n = unpack(texture(nor, st)), base = normalize(vec3(n.xy.mul(normalScale), n.z));
	m.normalNode = normalMap(micro ? micro(base) : pack(base));
	const p = texture(orm, st);
	m.aoNode = p.r; m.roughnessNode = p.g.mul(rough).clamp(.03, 1); m.metalnessNode = metal === null ? p.b : float(metal);
	// strands: the cutoff changes every frame, so temporal accumulation turns it into true partial coverage
	if (alpha) m.alphaTestNode = interleavedGradientNoise(screenCoordinate.xy.add(frameIndex.mod(64).mul(5.588238))).mul(.36).add(.3);
	return m;
}

export function figureMaterials(t) {
	const st = uv(), outfitMask = texture(t.outfit_mask, st).r;
	const strands = { side: THREE.DoubleSide, specularIntensity: .45 };
	const cornea = new THREE.MeshPhysicalNodeMaterial({ color: 0, roughness: .04, ior: 1.376, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
	cornea.colorNode = Fn(() => { skinMask.assign(0); return vec4(0, 0, 0, 1); })();
	return {
		skin: surface({
			diff: t.skin_diff, nor: t.skin_nor, orm: t.skin_orm, skin: 1, tint: vec3(.93, .84, .79), props: { ior: 1.42, sheen: .12, sheenRoughness: .45, sheenColor: new THREE.Color(1, .85, .76) },
			micro: b => detail(b, unpack(texture(t.pores_nor, st.mul(22))), .32),
		}),
		outfit: surface({
			diff: t.outfit_diff, nor: t.outfit_nor, orm: t.outfit_orm, normalScale: 1.25, props: { side: THREE.DoubleSide, sheen: .35, sheenRoughness: .55, sheenColor: new THREE.Color(.55, .58, .62) },
			micro: b => detail(b, mix(unpack(texture(t.shell_nor, st.mul(26))).mul(.9), unpack(texture(t.denim_nor, st.mul(11))).mul(.8), outfitMask), 1),
		}),
		shoes: surface({ diff: t.shoes_diff, nor: t.shoes_nor, orm: t.shoes_orm, tint: vec3(.62, .55, .5), props: { side: THREE.DoubleSide, clearcoat: .25, clearcoatRoughness: .35 } }),
		hair: surface({ diff: t.hair_diff, nor: t.hair_nor, orm: t.hair_orm, alpha: true, tint: vec3(.5, .42, .37), normalScale: .45, rough: 1.1, props: strands }),
		brows: surface({ diff: t.brows_diff, nor: t.pores_nor, orm: t.hair_orm, alpha: true, normalScale: 0, tint: vec3(1), props: strands }),
		lashes: surface({ diff: t.lashes_diff, nor: t.pores_nor, orm: t.hair_orm, alpha: true, normalScale: 0, props: strands }),
		eyes: surface({ diff: t.eyes_diff, nor: t.pores_nor, orm: t.skin_orm, normalScale: 0, rough: .7, metal: 0, skin: .25, tint: vec3(.86, .85, .85) }),
		cornea,
	};
}

export function sceneMaterials(t) {
	const metal = (color, rough, k) => surface({ diff: vec3(...color), nor: t.column_nor, orm: t.column_orm, repeat: 1.5, normalScale: k, rough, metal: 1 });
	// polished concrete: large-scale wear breaks up the gloss
	const floor = surface({ diff: t.floor_diff, nor: t.floor_nor, orm: t.floor_orm, tint: vec3(.36, .36, .37), normalScale: .55, metal: 0 });
	const wear = texture(t.column_orm, positionWorld.xz.mul(.11)).g;
	floor.roughnessNode = texture(t.floor_orm, uv()).g.mul(wear.mul(.9).add(.05)).clamp(.09, .8);
	return {
		floor,
		column: surface({ diff: t.column_diff, nor: t.column_nor, orm: t.column_orm, metal: 0, tint: vec3(.72), normalScale: 1.2 }),
		leather: surface({ diff: t.leather_diff, nor: t.leather_nor, orm: t.leather_orm, metal: 0, tint: vec3(.8, .62, .52), rough: .85 }),
		wood: surface({ diff: t.wood_diff, nor: t.wood_nor, orm: t.wood_orm, metal: 0, props: { clearcoat: .3, clearcoatRoughness: .3 } }),
		chrome: metal([.93, .94, .95], .07, .015),
		brass: metal([.91, .70, .38], .32, .12),
		steel: metal([.36, .37, .39], .62, .3),
	};
}
