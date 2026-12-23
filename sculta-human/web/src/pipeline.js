// Frame graph
//   pre-pass   normals, metal/rough, velocity, depth
//   GTAO, screen-space contact shadows, stochastic GGX reflections (denoised over time)
//   beauty     HDRI + key/rim lights; the three buffers above feed the materials' own BRDF
//   post       height fog -> TRAA -> depth of field -> motion blur -> bloom -> lens -> AgX -> grade
import * as THREE from 'three/webgpu';
import {
  pass, mrt, normalView, metalness, roughness, velocity, velocityViewZ, screenUV, screenCoordinate, sample, packNormalToOctahedral, unpackOctahedralToNormal,
  vec2, vec3, vec4, float, uniform, mix, renderOutput, saturation, smoothstep, saturate, exp, getViewPosition, luminance, interleavedGradientNoise,
  builtinAOContext, builtinShadowContext, builtinIndirectSpecularContext, cameraNear, cameraFar, time, hash, convertToTexture
} from 'three/tsl';
import { ao } from 'three/addons/tsl/display/GTAONode.js';
import { sss } from 'three/addons/tsl/display/SSSNode.js';
import { ssr } from 'three/addons/tsl/display/SSRNode.js';
import { reprojectedBeauty } from 'three/addons/tsl/display/ReprojectedBeautyNode.js';
import { temporalReproject } from 'three/addons/tsl/display/TemporalReprojectNode.js';
import { recurrentDenoise } from 'three/addons/tsl/display/RecurrentDenoiseNode.js';
import { traa } from 'three/addons/tsl/display/TRAANode.js';
import { dof } from 'three/addons/tsl/display/DepthOfFieldNode.js';
import { motionBlur } from 'three/addons/tsl/display/MotionBlur.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { sharpen } from 'three/addons/tsl/display/SharpenNode.js';

export const EFFECTS = {
  ao: 'Ambient occlusion', contact: 'Contact shadows', ssr: 'Reflections', fog: 'Atmosphere', taa: 'Temporal AA',
  dof: 'Depth of field', blur: 'Motion blur', bloom: 'Bloom', grade: 'Lens and grade'
};
export const VIEWS = { final: 'Final', normal: 'Normals', rough: 'Metal / roughness', velocity: 'Velocity', depth: 'Depth', ao: 'Occlusion', contact: 'Contact shadow', ssr: 'Reflections' };

export function createPipeline(renderer, scene, camera, key, fogColors) {
  const rp = new THREE.RenderPipeline(renderer);
  rp.outputColorTransform = false;                      // tone mapping happens inside the graph
  const on = Object.fromEntries(Object.keys(EFFECTS).map(k => [k, true]));
  const u = {
    focus: uniform(3), focalRange: uniform(1.6), sharp: uniform(0.2), bokeh: uniform(1.6), shutter: uniform(0.5), exposure: uniform(1),
    fogDensity: uniform(0.040), fogHeight: uniform(0.30), camPos: uniform(new THREE.Vector3()), camWorld: uniform(new THREE.Matrix4()),
    projInv: uniform(new THREE.Matrix4()), keyDir: uniform(new THREE.Vector3())
  };

  const pre = pass(scene, camera);
  pre.transparent = false;
  pre.setMRT(mrt({ output: packNormalToOctahedral(normalView), metalrough: vec2(metalness, roughness), velocity: vec3(velocity, velocityViewZ) }));
  const nTex = pre.getTexture('output'); nTex.format = THREE.RGFormat; nTex.minFilter = nTex.magFilter = THREE.NearestFilter;
  const mrTex = pre.getTexture('metalrough'); mrTex.type = THREE.UnsignedByteType; mrTex.format = THREE.RGFormat;
  pre.getTexture('velocity').format = THREE.RGBAFormat;
  const pNormal = pre.getTextureNode(), pDepth = pre.getTextureNode('depth'), pVel = pre.getTextureNode('velocity'), pMR = pre.getTextureNode('metalrough');
  const decode = v => unpackOctahedralToNormal(v.rg), nrm = sample(st => decode(pNormal.sample(st)));

  const aoN = ao(pDepth, nrm, camera);
  aoN.radius.value = 0.22; aoN.thickness.value = 0.6; aoN.distanceExponent.value = 1.4; aoN.samples.value = 12; aoN.useTemporalFiltering = true;
  const csN = sss(pDepth, camera, key);
  csN.maxDistance.value = 0.12; csN.thickness.value = 0.012; csN.shadowIntensity.value = 0.95; csN.quality.value = 0.4; csN.useTemporalFiltering = true;

  const beauty = pass(scene, camera);
  const ssrN = ssr(reprojectedBeauty(beauty, pre), pDepth, nrm, { camera, stochastic: true, roughnessNode: pMR.g });
  ssrN.maxDistance.value = 7; ssrN.thickness.value = 0.18; ssrN.quality.value = 0.45; ssrN.maxLuminance.value = 14; ssrN.stepExponent = 2; ssrN.resolutionScale = 1;
  const hit = ssrN.getHitDistanceNode();
  const trN = temporalReproject(ssrN, pDepth, pNormal, pVel, camera, { mode: 'specular', accumulate: false, normalDecode: decode, hitDistance: hit });
  trN.maxFrames.value = 24; trN.clampIntensity.value = 0.35;
  const dnN = recurrentDenoise(trN, camera, { depth: pDepth, normal: nrm, raw: ssrN, hitDistance: hit, metalRoughness: pMR, mode: 'specular', accumulate: true });
  trN.setHistoryTexture(dnN);

  const viewPos = getViewPosition(screenUV, pDepth.sample(screenUV).r, u.projInv);
  const viewZ = viewPos.z;

  function build(view = 'final') {
    let ctx = null;
    if (on.ao) ctx = builtinAOContext(aoN.getTextureNode().sample(screenUV).r, ctx);
    if (on.contact) ctx = builtinShadowContext(csN.getTextureNode().sample(screenUV).r, key, ctx);
    if (on.ssr) ctx = builtinIndirectSpecularContext(dnN.getTextureNode().sample(screenUV), ctx);
    beauty.contextNode = ctx;

    const show = c => vec4(c.pow(1 / 2.2), 1);
    let out;
    if (view === 'normal') out = vec4(nrm.sample(screenUV).mul(0.5).add(0.5), 1);
    else if (view === 'rough') out = vec4(pMR.r, pMR.g, 0, 1);
    else if (view === 'velocity') out = vec4(pVel.xy.mul(40).abs().clamp(0, 1), 0.06, 1);
    else if (view === 'depth') out = vec4(vec3(exp(viewZ.mul(0.22))), 1);
    else if (view === 'ao') out = vec4(vec3(aoN.getTextureNode().sample(screenUV).r), 1);
    else if (view === 'contact') out = vec4(vec3(csN.getTextureNode().sample(screenUV).r), 1);
    else if (view === 'ssr') out = show(dnN.getTextureNode().sample(screenUV).rgb.clamp(0, 1)).add(beauty.getTextureNode().mul(1e-6)); // reading the beauty keeps the history alive
    else {
      let c = beauty.getTextureNode();
      if (on.fog) {
        // exponential height fog integrated along the view ray, tinted by the key light and the warm hall
        const world = u.camWorld.mul(vec4(viewPos, 1)).xyz, ray = world.sub(u.camPos), dist = ray.length().min(80), dir = ray.normalize();
        const fy = dir.y.mul(u.fogHeight).mul(dist), integral = float(1).sub(exp(fy.negate())).div(fy.abs().max(1e-3).mul(fy.sign().add(0.0001).sign()));
        const od = u.fogDensity.mul(exp(u.camPos.y.mul(u.fogHeight).negate())).mul(dist).mul(integral).max(0);
        const g = saturate(dir.dot(u.keyDir)), phase = g.pow(6).mul(0.8).add(g.pow(40).mul(0.6));
        const deep = smoothstep(4, 30, dist), tint = mix(vec3(...fogColors.near), vec3(...fogColors.far), deep).add(vec3(...fogColors.sun).mul(phase));
        c = vec4(mix(c.rgb, tint, float(1).sub(exp(od.negate()))), 1);
      }
      if (on.taa) c = traa(c, pDepth, pVel, camera);
      if (on.dof) {
        // keep a slab of +-`sharp` metres fully in focus, then fall off
        const off = viewZ.negate().sub(u.focus), z = u.focus.add(off.sign().mul(off.abs().sub(u.sharp).max(0))).negate();
        c = dof(c, z, u.focus, u.focalRange, u.bokeh);
      }
      if (on.blur) c = motionBlur(convertToTexture(c), pVel.xy.mul(u.shutter).clamp(-0.06, 0.06), 12);
      if (on.bloom) { c = convertToTexture(c); c = c.add(bloom(c, 0.10, 0.55, 1.2)); }
      if (on.grade) {
        // lens: slight lateral colour towards the corners
        const src = convertToTexture(c), d = screenUV.sub(0.5), ca = d.mul(d.dot(d)).mul(0.0045);
        c = vec4(src.sample(screenUV.add(ca)).r, src.sample(screenUV).g, src.sample(screenUV.sub(ca)).b, 1);
        c = c.mul(float(1).sub(smoothstep(0.35, 0.95, d.length()).mul(0.55)));
      }
      c = renderOutput(vec4(c.rgb.mul(u.exposure), 1), THREE.AgXToneMapping, THREE.SRGBColorSpace);
      if (on.grade) {
        let g = c.rgb; const l = luminance(g);
        g = mix(g, g.mul(g).mul(vec3(3).sub(g.mul(2))), 0.62);                             // filmic contrast
        g = g.add(mix(vec3(-0.010, 0.002, 0.016), vec3(0.018, 0.006, -0.014), smoothstep(0.08, 0.7, l))); // teal shadows, warm highlights
        g = saturation(g, 1.16);
        c = vec4(g, 1);
        if (on.taa) c = sharpen(c, 0.7);
        const n = hash(screenCoordinate.x.add(screenCoordinate.y.mul(1931)).add(time.mul(60).floor().mod(64).mul(7919))).sub(0.5);
        c = vec4(c.rgb.add(n.mul(0.028).mul(float(1).sub(luminance(c.rgb).mul(0.7)))), 1);
      }
      out = c;
    }
    rp.outputNode = out;
    rp.needsUpdate = true;
  }

  function quality(level) {
    const q = { low: [0.5, 8, 0.2, 0.2, 0.5], medium: [0.75, 10, 0.3, 0.3, 0.75], high: [1, 14, 0.45, 0.45, 1] }[level];
    aoN.resolutionScale = q[0]; aoN.samples.value = q[1]; csN.quality.value = q[2]; ssrN.quality.value = q[3]; csN.resolutionScale = q[4]; ssrN.resolutionScale = q[4];
  }

  function update() {
    camera.updateMatrixWorld();
    u.camPos.value.setFromMatrixPosition(camera.matrixWorld); u.camWorld.value.copy(camera.matrixWorld);
    u.projInv.value.copy(camera.projectionMatrixInverse);
    u.keyDir.value.copy(key.position).sub(key.target.position).normalize();
  }
  return { rp, on, u, build, update, quality, render: () => { update(); rp.render(); } };
}
