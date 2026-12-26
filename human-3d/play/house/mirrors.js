// No mirror of the house ever goes blind. house.js keeps the nearest one alive; every other glass in view keeps the last picture that was drawn for it (it lies on the glass where the rays
// really met it, so it stays right while one stands still) and gets a new one when the eye has moved on, in turns: still only one extra rendering in a frame, far fewer when all mirrors are far away.
import * as THREE from 'three';
const V = () => new THREE.Vector3();
// what each glass can show; the part files of these rooms are switched on for the moment of its picture
const SHOWS = { m_living: ['living_n', 'living_s', 'movement'], m_movement: ['movement', 'living_n', 'living_s', 'dining', 'kitchen'], m_bath: ['bathroom', 'hall'], m_bed: ['bedroom', 'hall'], m_arch: ['bedroom', 'hall'] };

export function createMirrors(G) {
  const all = [], known = new Set(), eye = V(), p = V(), tmp = V(), q4 = new THREE.Vector4(), M = new THREE.Matrix4(); let now = 0, busy = false, turn = null, drawn = false;
  function join(m) {
    known.add(m); const r = m.r, s = { m, t: -9, eye: V(), has: false, want: false, spots: [] }, draw = r.onBeforeRender, b = (r.geometry.computeBoundingBox(), r.geometry.boundingBox); all.push(s);
    for (const u of [.02, .5, .98]) for (const v of [.02, .5, .98]) s.spots.push(V().set(b.min.x + (b.max.x - b.min.x) * u, b.min.y + (b.max.y - b.min.y) * v, 0));
    s.shoot = (renderer, scene, cam) => { busy = true; drawn = true; const parts = G.house.parts, on = (SHOWS[m.id] ?? []).map(k => parts[k]?.root).filter(o => o && !o.visible), was = r.visible; pic.visible = false; for (const o of on) o.visible = true;
      try { draw.call(r, renderer, scene, cam); } finally { busy = false; for (const o of on) o.visible = false; pic.visible = true; r.visible = was; } s.has = true; s.want = false; s.t = now; s.eye.setFromMatrixPosition(cam.matrixWorld); };
    r.onBeforeRender = (renderer, scene, cam) => { if (busy || (s.has && drawn && turn && turn !== s && now - s.t < .08)) return; s.shoot(renderer, scene, cam); };   // the live one gives its turn away now and then: its last picture still fits for one frame
    const pic = s.pic = new THREE.Mesh(r.geometry, r.material); pic.name = 'mirror_still'; pic.raycast = () => {}; pic.position.copy(r.position); pic.quaternion.copy(r.quaternion); pic.scale.copy(r.scale); r.parent.add(pic); pic.updateMatrixWorld(true); if (!m.dull.name) m.dull.material.visible = false;
    pic.onBeforeRender = (renderer, scene, cam) => { if (busy || r.visible) return; const k = due(s, cam); if (k === 2 || (k === 1 && turn === s && !drawn)) s.shoot(renderer, scene, cam); else if (k) s.want = true; };
  }
  // 0 the picture still fits, 1 it wants a new one when there is time, 2 at once
  function due(s, cam) {
    eye.setFromMatrixPosition(cam.matrixWorld); p.copy(eye).sub(s.pic.getWorldPosition(tmp)); const d = p.length(), n = s.m.n; if (p.x * n.x + p.z * n.z < .02) return 0; if (!s.has) return G.house.inside(eye) || !drawn ? 2 : 1;
    const go = s.eye.distanceTo(eye); if (go > .25 * d) return drawn ? 1 : 2; const T = s.m.r.material.uniforms.textureMatrix.value, E = M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).multiply(s.pic.matrixWorld);   // a part of the glass that the last picture did not reach
    for (const v of s.spots) { q4.set(v.x, v.y, 0, 1).applyMatrix4(E); if (q4.w <= 0 || Math.abs(q4.x) > q4.w || Math.abs(q4.y) > q4.w) continue; q4.set(v.x, v.y, 0, 1).applyMatrix4(T); if (q4.w <= 0 || q4.x < 0 || q4.y < 0 || q4.x > q4.w || q4.y > q4.w) return drawn ? 1 : 2; }
    return now - s.t > (go > .015 * d ? .1 : 1) ? 1 : 0;
  }
  const off = G.addUpdate?.(dt => {
    now += dt; drawn = false; turn = null; const H = G.house; if (!H?.mirrors) return; for (const m of H.mirrors) if (!known.has(m)) join(m);
    for (const s of all) { s.pic.visible = H.parts[s.m.room === 'living' ? 'living_n' : s.m.room]?.root.visible ?? false; if (s.want && (!turn || s.t < turn.t)) turn = s; s.want = false; }
  });
  return { all, dispose() { off?.(); for (const s of all) s.pic.removeFromParent(); } };
}
