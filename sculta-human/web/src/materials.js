// One PBR library for the whole scene. Every surface, figure and set alike, goes through
// here, so each has base colour, normal, roughness and occlusion and is lit the same way.
import * as THREE from 'three/webgpu';
import {
  texture, uv, attribute, uniform, vec2, vec3, float, mix, smoothstep, saturate, normalView, positionView, positionViewDirection,
  mx_noise_float, mx_fractal_noise_float, positionWorld, normalMap, luminance, atan, faceDirection, cross, normalize, dFdx, dFdy
} from 'three/tsl';

export const gaze = uniform(new THREE.Vector2());

export async function loadMaterials(base, renderer, onItem) {
  const loader = new THREE.TextureLoader().setPath(base), aniso = Math.min(8, renderer.getMaxAnisotropy());
  const tex = async (name, srgb, wrap = true) => {
    const t = await loader.loadAsync(name + '.webp');
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.wrapS = THREE.RepeatWrapping; t.wrapT = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    t.anisotropy = aniso; onItem?.(name); return t;
  };
  const SETS = ['floor', 'concrete', 'clay', 'knit', 'wool', 'leather'], lib = {};
  const [skinCol, skinNrm, skinMrt, pore] = await Promise.all([
    tex('skin_col', true, false), tex('skin_nrm', false, false), tex('skin_mrt', false, false), tex('pore_nrm', false),
    ...SETS.map(async s => { const [c, n, a] = await Promise.all([tex(s + '_col', true), tex(s + '_nrm', false), tex(s + '_arm', false)]); lib[s] = { c, n, a }; })
  ]);

  // tint: linear target colour. The map's luminance, divided by its mean, supplies the variation.
  const surface = (set, { tint, mean, contrast = 1, normal = 1, rough = [0, 1], repeat = 1, metal = 0, ao = 1, ...rest }) => {
    const m = new THREE.MeshPhysicalNodeMaterial(rest), t = lib[set], st = uv().mul(repeat);
    const l = luminance(texture(t.c, st).rgb).div(mean), arm = texture(t.a, st);
    m.colorNode = vec3(...tint).mul(mix(float(1), l, contrast));
    m.normalNode = normalMap(texture(t.n, st), vec2(normal));
    m.roughnessNode = saturate(arm.g.mul(rough[1]).add(rough[0]));
    m.metalnessNode = float(metal);
    m.aoNode = mix(float(1), arm.r, ao);
    return m;
  };

  const M = {};
  M.knit = surface('knit', { tint: [0.030, 0.043, 0.060], mean: 0.17, contrast: 1.0, normal: 1.0, rough: [0.30, 0.65], side: THREE.DoubleSide, sheen: 0.4, sheenRoughness: 0.4, sheenColor: new THREE.Color(0.06, 0.08, 0.11) });
  M.knit_rib = surface('knit', { tint: [0.027, 0.039, 0.055], mean: 0.17, contrast: 1.0, normal: 1.0, rough: [0.30, 0.65], sheen: 0.4, sheenRoughness: 0.4, sheenColor: new THREE.Color(0.06, 0.08, 0.11) });
  M.twill = surface('wool', { tint: [0.120, 0.098, 0.072], mean: 0.183, contrast: 1.6, normal: 1.7, rough: [0.15, 0.80], side: THREE.DoubleSide, sheen: 0.25, sheenRoughness: 0.45, sheenColor: new THREE.Color(0.10, 0.09, 0.07) });
  M.leather = surface('leather', { tint: [0.090, 0.036, 0.016], mean: 0.038, contrast: 0.7, normal: 1.4, rough: [0.06, 0.62], clearcoat: 0.35, clearcoatRoughness: 0.32 });
  M.rubber = surface('leather', { tint: [0.018, 0.016, 0.014], mean: 0.038, contrast: 0.3, normal: 0.5, rough: [0.35, 0.6] });
  M.lace = surface('knit', { tint: [0.020, 0.013, 0.009], mean: 0.17, contrast: 0.5, normal: 1.2, rough: [0.4, 0.5] });
  M.concrete = surface('concrete', { tint: [0.215, 0.205, 0.190], mean: 0.129, contrast: 1.0, normal: 1.1, rough: [0.10, 0.85] });
  M.terracotta = surface('clay', { tint: [0.34, 0.115, 0.052], mean: 0.113, contrast: 0.7, normal: 1.3, rough: [-0.05, 0.95] });
  const smudge = { mean: 0.129, contrast: 0.12, normal: 0.06, ao: 0, metal: 1 };
  M.brass = surface('concrete', { ...smudge, tint: [0.80, 0.50, 0.19], rough: [0.03, 0.30] });
  M.chrome = surface('concrete', { ...smudge, tint: [0.90, 0.90, 0.92], rough: [-0.02, 0.10], normal: 0.012 });
  M.steel = surface('concrete', { ...smudge, tint: [0.36, 0.37, 0.39], rough: [0.15, 0.35], normal: 0.2 });

  // polished floor: worn concrete under a sealer, with damp patches that sharpen reflections
  M.floor = surface('floor', { tint: [0.085, 0.082, 0.078], mean: 0.17, contrast: 1.0, normal: 0.35 });
  const wet = smoothstep(0.0, 0.5, mx_fractal_noise_float(positionWorld.xz.mul(0.42), 3));
  M.floor.roughnessNode = saturate(texture(lib.floor.a, uv()).g.mul(0.55).sub(wet.mul(0.26)).add(0.06)).max(0.06);
  M.floor.colorNode = M.floor.colorNode.mul(wet.mul(-0.35).add(1));

  // marble: warped veins, honed
  const mp = positionWorld.mul(vec3(2.4, 3.2, 2.4)), warp = mx_fractal_noise_float(mp, 4);
  const vein = float(1).sub(smoothstep(0, 0.16, mx_noise_float(mp.mul(1.3).add(warp.mul(1.7))).abs())), fineV = float(1).sub(smoothstep(0, 0.07, mx_noise_float(mp.mul(3.1).add(warp.mul(2.4))).abs()));
  M.marble = surface('clay', { tint: [0.62, 0.60, 0.565], mean: 0.113, contrast: 0.15, normal: 0.10, rough: [0.0, 0.30], ao: 0.3 });
  M.marble.colorNode = mix(M.marble.colorNode, vec3(0.13, 0.13, 0.14), vein.mul(0.55).add(fineV.mul(0.25)).clamp(0, 0.8));

  // skin: MeshSSS adds light that crosses thin regions; thinness is baked in the B channel
  const skin = (color, rough, thin, detail) => {
    const m = new THREE.MeshSSSNodeMaterial({ sheen: 0.22, sheenRoughness: 0.45, sheenColor: new THREE.Color(0.32, 0.20, 0.16), specularIntensity: 0.85, ior: 1.42 });
    m.colorNode = color; m.roughnessNode = rough; m.normalNode = detail;
    m.thicknessColorNode = vec3(1.5, 0.42, 0.22).mul(color).mul(thin.mul(0.6).add(0.04));
    m.thicknessDistortionNode = float(0.35); m.thicknessAmbientNode = float(0.03);
    m.thicknessAttenuationNode = float(0.55); m.thicknessPowerNode = float(3.0); m.thicknessScaleNode = float(1.6);
    return m;
  };
  const mrt = texture(skinMrt, uv());
  M.skin = skin(texture(skinCol, uv()).rgb, mrt.g, mrt.b, normalMap(texture(skinNrm, uv()), vec2(0.75)));
  M.skin.aoNode = mrt.r;
  const pn = texture(pore, uv()), tone = vec3(0.545, 0.300, 0.205), nz = mx_noise_float(uv().mul(2.0));
  const nail = attribute('nail', 'float'), red = attribute('red', 'float');
  M.skin_hand = skin(mix(mix(tone, vec3(0.56, 0.235, 0.165), red.mul(0.6)).mul(nz.mul(0.14).add(1)), vec3(0.68, 0.43, 0.36), nail), mix(float(0.50), float(0.26), nail), float(0.35), normalMap(pn, vec2(0.55)));
  M.skin_ear = skin(vec3(0.555, 0.262, 0.185), float(0.48), float(0.9), normalMap(pn, vec2(0.35)));

  // eyes: iris painted around the gaze direction; clearcoat stands in for the wet cornea
  const e = normalize(attribute('eyeP', 'vec3')), dir = normalize(vec3(gaze.x.sin(), gaze.y.sin(), 1));
  const r = cross(e, dir).length().add(smoothstep(0.1, -0.1, e.dot(dir)).mul(9)), side = normalize(cross(vec3(0, 1, 0), dir)), upv = cross(dir, side);
  const ang = atan(e.dot(upv), e.dot(side)), R = float(0.485);
  const fib = mx_noise_float(vec2(ang.mul(16), r.mul(5))).mul(0.55).add(mx_noise_float(vec2(ang.mul(38), r.mul(9))).mul(0.45));
  const iris = mix(vec3(0.150, 0.082, 0.036), vec3(0.060, 0.098, 0.090), smoothstep(0.20, 0.36, r)).mul(fib.mul(0.75).add(1)).mul(smoothstep(R, R.sub(0.10), r).mul(0.85).add(0.15));
  const vessels = smoothstep(0.05, 0.0, mx_noise_float(e.mul(vec3(9, 26, 9))).abs()).mul(smoothstep(0.55, 0.95, r)).mul(0.25);
  const sclera = mix(vec3(0.62, 0.575, 0.535), vec3(0.50, 0.24, 0.20), vessels.add(smoothstep(0.75, 1.0, r).mul(0.35)));
  const ball = mix(iris, sclera, smoothstep(R.sub(0.025), R.add(0.02), r));
  M.eye = new THREE.MeshPhysicalNodeMaterial({ clearcoat: 1, clearcoatRoughness: 0.03 });
  const lid = smoothstep(0.52, 0.10, e.y).mul(0.62).add(0.38).mul(smoothstep(-0.60, -0.30, e.y).mul(0.3).add(0.7));
  M.eye.colorNode = mix(vec3(0.004), ball, smoothstep(0.165, 0.190, r)).mul(lid);
  M.eye.roughnessNode = float(0.35); M.eye.aoNode = lid;

  const strands = (root, tip, rough) => {
    const m = new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide, sheen: 0.2, sheenRoughness: 0.35, sheenColor: new THREE.Color(0.16, 0.085, 0.045), specularIntensity: 0.55 });
    const s = uv(); m.colorNode = mix(vec3(...root), vec3(...tip), s.x).mul(s.y.mul(1.1).add(0.35));
    m.roughnessNode = float(rough); m.aoNode = smoothstep(0, 0.55, s.x).mul(0.65).add(0.35);
    m.normalNode = normalView; // ribbons carry rounded normals; ignore face direction
    return m;
  };
  M.hair = strands([0.016, 0.0088, 0.0055], [0.058, 0.032, 0.018], 0.40);
  M.fine = strands([0.022, 0.013, 0.009], [0.030, 0.018, 0.012], 0.55);

  M.light = new THREE.MeshPhysicalNodeMaterial({ color: 0x000000, roughness: 0.4 });
  M.light.emissiveNode = vec3(1.0, 0.60, 0.29).mul(uniform(9));
  for (const [k, m] of Object.entries(M)) m.name = k;
  return M;
}
