// Things you can touch. add({ id, object | at, r, label, use, when }) returns the item; remove(item) forgets it.
//   object  an Object3D (tapped by ray, its centre carries the mark)      at     or a fixed world position
//   r       reach in metres (default 1.7)                                  label  a word or two
//   Nothing is touched through a wall; an item whose object never arrived is left alone.
//   use(item, G)  what happens (may be async; others wait for it)          when() optional: is it available right now?
import * as THREE from 'three';
export function createInteract(G) {
  const items = new Set(), ray = new THREE.Raycaster(), p = new THREE.Vector3(), q = new THREE.Vector3(), f = new THREE.Vector3(), box = new THREE.Box3(), s = new THREE.Vector3(); let focus = null, busy = false;
  const where = (it, out) => { if (it.at) return out.copy(it.at); if (it.anchor) return it.object.localToWorld(out.copy(it.anchor)); box.setFromObject(it.object); if (box.isEmpty()) return it.object.getWorldPosition(out); box.getCenter(out); it.anchor = it.object.worldToLocal(out.clone()); return out; };
  const ok = it => { try { return !it.off && !!(it.at || it.object) && (!it.object || it.object.visible) && (!it.when || it.when()); } catch (e) { if (!it.bad) { it.bad = true; console.error('touch', it.id, e); } return false; } };
  // is there wall between a and b (openings and thin blinds aside)? The front leaf and windows count as wall for the hand
  const wall = (a, b) => { const H = G.house; if (!H?.plan || G.mode === 'fight') return false; const ax = a.x - H.HOME.x, az = a.z - H.HOME.z, bx = b.x - H.HOME.x, bz = b.z - H.HOME.z;
    for (const w of H.plan.walls) { const [px, pz] = w.a, L = Math.hypot(w.b[0] - px, w.b[1] - pz), ux = (w.b[0] - px) / L, uz = (w.b[1] - pz) / L, sa = (ax - px) * uz - (az - pz) * ux, sb = (bx - px) * uz - (bz - pz) * ux; if (sa * sb >= 0 || Math.abs(sb) < .075 || Math.abs(sa) < .03) continue; const t = sa / (sa - sb), s = (ax + (bx - ax) * t - px) * ux + (az + (bz - az) * t - pz) * uz; if (s < 0 || s > L || w.open.some(o => o.kind !== 'window' && s > o.s && s < o.e)) continue; return true; } return false; };
  async function run(it) { if (busy || !it) return; busy = !it.free; try { await it.use(it, G); } catch (e) { console.error(e); } finally { busy = false; } }
  return {
    items, where, run, get focus() { return focus; }, get busy() { return busy; },
    add(it) { it.r ??= 1.7; items.add(it); return it; }, remove(it) { items.delete(it); if (focus === it) focus = null; },
    update(i) {
      const cam = G.cam, quiet = busy || G.ui.choosing || G.mode === 'intro' || G.mode === 'fight'; cam.getWorldDirection(f); const from = G.view.first > .5 ? cam.position : p.copy(G.me.pos).setY(G.me.pos.y + 1.2).clone(); let best = null, bs = .30;
      if (!quiet) for (const it of items) { if (!ok(it)) continue; where(it, q); const d = q.distanceTo(from); if (d > it.r) continue; s.copy(q).sub(cam.position).normalize(); const a = s.dot(f), k = a - .06 * d / it.r + (it.first ?? 0); if (a > .55 && k > bs && !(it.kind !== 'demon' && wall(from, q))) { bs = k; best = it; } }
      focus = best; const w = G.canvas.clientWidth, h = G.canvas.clientHeight; let sx = null, sy = null;
      if (best) { where(best, q).project(cam); if (q.z < 1) { sx = (q.x * .5 + .5) * w; sy = (.5 - q.y * .5) * h; } } G.ui.mark(sx, sy, best ? (typeof best.label === 'function' ? best.label() : best.label) : '');
      if (quiet) return;
      if (i.press.has('act') && best) return run(best);
      for (const t of i.taps) { ray.setFromCamera(new THREE.Vector2(t.x, t.y), cam); let hit = null, hd = 1e9;
        for (const it of items) { if (!ok(it) || !it.object || where(it, q).distanceTo(from) > it.r + (it.kind === 'demon' ? 0 : 1)) continue; let h_ = null; try { h_ = ray.intersectObject(it.pick ?? it.object, true)[0]; } catch { continue; } if (h_ && h_.distance < hd && !(it.kind !== 'demon' && wall(from, q))) { hd = h_.distance; hit = it; } }
        if (!hit && best && sx !== null && Math.hypot((t.x * .5 + .5) * w - sx, (.5 - t.y * .5) * h - sy) < 70) hit = best; if (hit) return run(hit); }
    }
  };
}
