// Sometimes the face of the one you love goes in front of the demon, and you are really fighting them.
// The face is the partner's own 3D head: a second skeleton in a quiet pose wears the same shapes and materials (no new shader), a small camera of its own draws it into one picture,
// and a soft sheet in front of the demon's head shows that picture (one shader). It looks at whoever looks at it. The partner's body beside you is not touched.
//   const face = createPartner(G, { f, D, S, ... })   made by fight.js for each fight, see the end of this file          G.fight.face(secs)   brings it at once (tests)
// Strike or cast at it: little happens to the demon, and it hurts between the two. Leave the sword down for two seconds, guard, or tap the couple: one sees through it.
// Event 'fight' with 'partner', { state: 'comes' | 'struck' | 'seen' | 'goes', who, demon }. Kept: G.state.partner { n fights, came, told, dry fights without it }, G.state.trade { due, demon }
import * as THREE from 'three';
import { NOISE, uniforms } from './shade.js';
import { LITE } from './plain.js';
import { damp, sat, ease, mix, wrap, smooth } from './num.js';
const { sin, cos, PI, min, max, exp, abs, random, atan2 } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), pick = L => L[Math.floor(random() * L.length)];

// ==== what it says: any of them, or only with his (max) or her (kuanyin) face
const SAYS = {
  shame: { any: ['Do you have to do that in front of people?', 'Everybody noticed, you know.', 'Why would you tell them that?', 'You’re embarrassed by me, aren’t you?', 'I saw that. Don’t pretend I didn’t.'], max: ['You told your friends about it, didn’t you?', 'I fixed it. You could at least not laugh.'], kuanyin: ['You didn’t even say you liked it.', 'So now I’m too much for you.'] },
  fear: { any: ['You said you’d call.', 'Something’s wrong. You’re not telling me.', 'Don’t say it’ll be fine. You don’t know that.', 'Did you even check the door?', 'What if this doesn’t work?'], max: ['I can’t look after everything.', 'And what if I can’t manage it this time?'], kuanyin: ['You’d tell me if it was bad. Wouldn’t you?', 'You drive off, and I sit here and count.'] },
  unworthy: { any: ['Is it ever good enough for you?', 'I tried. You didn’t notice.', 'You always know better.', 'You could do better than me. Say it.', 'Don’t help me. I can do it myself.'], max: ['Just tell me what I did wrong this time.', 'Nothing I do here is ever finished, is it?'], kuanyin: ['You say it’s nice. You say everything is nice.', 'Why am I always the one who has to ask?'] },
  rage: { any: ['You weren’t even listening.', 'How many times do I have to say it?', 'Oh, so now you’re angry?', 'Fine. Do it your way. You always do.', 'Don’t walk off while I’m talking.'], max: ['I’m not shouting. This is just my voice.', 'What do you want me to say?'], kuanyin: ['Don’t tell me to calm down.', 'I said it nicely. Three times.'] },
  jealousy: { any: ['You never laugh like that with me.', 'Who were you writing to?', 'You had time for them.', 'You looked. I saw you look.', 'Go on, tell me again how great they are.'], max: ['You tell everybody more than you tell me.', 'I suppose they never forget anything.'], kuanyin: ['You remembered their birthday.', 'With them you’re funny. With me you’re tired.'] },
  control: { any: ['That’s not where it goes.', 'If I don’t do it, nobody does.', 'I told you how I wanted it.', 'Can you please just do it properly?', 'Why didn’t you ask me first?'], max: ['Leave it. I’ll do it again later.', 'There’s a reason I do it that way.'], kuanyin: ['I shouldn’t have to make you a list.', 'You said five minutes. That was an hour ago.'] },
  abandon: { any: ['You’re here, but you’re not here.', 'I waited up for you.', 'You didn’t even turn around.', 'Go, then. You want to.', 'You’ll get tired of me. Wait and see.'], max: ['Say something. Don’t just go quiet.', 'You went to bed without saying good night.'], kuanyin: ['You look at that phone more than at me.', 'I could be gone a week before you’d ask.'] },
  grief: { any: ['You never talk about it anymore.', 'You moved on so fast.', 'We used to be happier. You know we did.', 'You didn’t cry. I noticed.', 'It’s never going to be like it was.'], max: ['I didn’t know what to say, so you think I don’t care.', 'I can’t fix this one. Stop waiting for me to.'], kuanyin: ['I cried, and you went and did the dishes.', 'You said we’d go back there one day.'] },
  numb: { any: ['Whatever. It doesn’t matter.', 'I’m fine. I said I’m fine.', 'Do what you want. I’m tired.', 'Can we not do this now?', 'I don’t know what I feel. Stop asking.'], max: ['What? Oh. Yes. Sure.', 'I’m just sitting here. Can’t I just sit here?'], kuanyin: ['You ask how I am, and then you look at a screen.', 'It’s nothing. It’s been nothing for weeks.'] }
};
// when one sees through it: 'me' whoever leads, 'you' the partner beside
const SEEN = {
  shame: [['you', 'You can look at me. I don’t mind.'], ['me', 'I like it when you do that in front of people.']], fear: [['me', 'I’d tell you if it was bad. I promise.'], ['you', 'I checked the door. Twice.']], unworthy: [['you', 'You’re not on trial with me.'], ['me', 'I did notice. I should have said so.']],
  rage: [['me', 'All right. Now I’m listening.'], ['you', 'I do say that. I’m sorry.']], jealousy: [['you', 'You’re the one I tell about it afterwards.'], ['me', 'I’d like the funny one back. I’ll start.']], control: [['me', 'Put it where you like. I’ll find it.'], ['you', 'It can go there. It’s only a cup.']],
  abandon: [['you', 'Still here. Same shoes and everything.'], ['me', 'I’m turning around. Look.']], grief: [['me', 'I miss it too. We could say so more often.'], ['you', 'I cried in the car. I should have told you.']], numb: [['you', 'Ask me again later. I’d like that.'], ['me', 'Come and be tired next to me.']],
  any: [['me', 'There you are. Right beside me.'], ['you', 'I was over here the whole time.'], ['me', 'I nearly won an argument with nobody.'], ['you', 'Thank you for looking twice.'], ['me', 'It had your face. It didn’t have your eyes.'], ['you', 'I’ve sounded like that. Not today.']]
};
const STRUCK = [['you', 'That one landed over here.'], ['you', 'Ow. I felt that.'], ['me', 'Sorry. That wasn’t meant for you.'], ['you', 'I’m on your side. This side.'], ['you', 'Careful. That’s somebody you like.'], ['me', 'Why did that feel like you?']];
const KNOW = 'That’s not me. But I know that face.', HINT = 'Lower the sword. Look who it is.';
const OFTEN = new Set(['jealousy', 'abandon', 'rage', 'control', 'shame']), NAME = w => w.name === 'Max' ? 'max' : 'kuanyin';
// how each demon holds that face. brow: + the inner ends rise (sad, afraid), - they come down (angry); lids: how far they hang; mouth: - the corners sink; tip: the chin goes down; side: where the light stands (degrees from the nose); his: how much of the mouth Max's own lips take (.38)
const MOOD = {
  shame: { brow: .7, lids: .30, mouth: -.20, tip: .10, side: 58 }, fear: { brow: 1, lids: -.05, mouth: -.10, tip: -.02, side: 62 }, unworthy: { brow: .8, lids: .22, mouth: -.24, tip: .06, side: 56 }, rage: { brow: -1, lids: .16, mouth: -.22, his: .19, tip: .10, side: 66 }, jealousy: { brow: -.5, lids: .24, mouth: -.18, his: .19, tip: .04, side: 68 },
  control: { brow: -.7, lids: .12, mouth: -.16, his: .19, tip: -.05, side: 60 }, abandon: { brow: 1, lids: .12, mouth: -.24, tip: .03, side: 54 }, grief: { brow: .9, lids: .28, mouth: -.24, tip: .08, side: 58 }, numb: { brow: .2, lids: .40, mouth: -.10, tip: .02, side: 50 }
};

// ==== the head
const WIDE = .235, FAR = 1.05, AT = 60;   // half the width of the picture in metres, how far its camera stands, how high over the desert the head hangs: away from every lamp and shadow
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1), q1 = Q(), q2 = Q(), v1 = V(), col = new THREE.Color();
class Head {
  constructor(G, w) {
    this.w = w; this.G = G; this.root = new THREE.Group(); this.root.visible = false; this.root.name = 'partnerface'; const bones = new Map(), skins = [], sk = new Map(); this.eyes = []; this.morphs = []; this.shapes = [];
    const twin = new Set(); w.man.traverse(o => { if (/_soft$/.test(o.name)) twin.add(o.name.slice(0, -5)); });   // the hard core under the soft hair costs as much as all the rest and nobody misses it here
    const want = o => !twin.has(o.name) && (/^(skin|browhair|brows|lash|eye|hair|long|baby|pearl|hoops|suit|cami|piping)/.test(o.name) && !/hands/.test(o.material.name) || /skin/.test(o.material.name) && !/hands/.test(o.material.name));
    const copy = (o, to) => { let n; if (o.isBone) { n = new THREE.Bone(); n.name = o.name; bones.set(o, n); const r = w.base[o.name]; n.position.copy(r?.p ?? o.position); n.quaternion.copy(r?.q ?? o.quaternion); n.scale.copy(o.scale); }
      else { if (o.isMesh && want(o)) { n = o.isSkinnedMesh ? new THREE.SkinnedMesh(o.geometry, o.material) : new THREE.Mesh(o.geometry, o.material); n.name = o.name; n.of = o; n.renderOrder = o.renderOrder; n.frustumCulled = n.castShadow = n.receiveShadow = false; this.shapes.push(n); if (o.isSkinnedMesh) skins.push([o, n]); if (o.morphTargetInfluences) { n.morphTargetDictionary = o.morphTargetDictionary; n.morphTargetInfluences = o.morphTargetInfluences.map(() => 0); this.morphs.push(n); } if (/^eye(?!brow|lash)/.test(o.name)) this.eyes.push(n); } else n = new THREE.Object3D(); n.position.copy(o.position); n.quaternion.copy(o.quaternion); n.scale.copy(o.scale); }
      to.add(n); for (const c of o.children) copy(c, n); }; for (const c of w.man.children) copy(c, this.root);
    for (const [o, n] of skins) { let s = sk.get(o.skeleton); if (!s) sk.set(o.skeleton, s = new THREE.Skeleton(o.skeleton.bones.map(b => bones.get(b)), o.skeleton.boneInverses)); n.bind(s, o.bindMatrix); } this.skeletons = [...sk.values()]; this.b = {}; for (const n of bones.values()) this.b[n.name] = n;
    // each bone of the face with its rest and the turn of what it hangs on: a turn about the axes of the head becomes a turn of its own
    this.root.updateMatrixWorld(true); this.rest = {}; for (const n of ['neck02', 'head', 'jaw', 'eyeL', 'eyeR', 'oculi01L', 'oculi01R', 'orbicularis03L', 'orbicularis03R', 'orbicularis04L', 'orbicularis04R']) { const b = this.b[n]; if (b) this.rest[n] = { q: b.quaternion.clone(), p: b.position.clone(), up: b.parent.getWorldQuaternion(Q()), down: b.parent.getWorldQuaternion(Q()).invert(), s: b.parent.getWorldScale(V()).x || 1 }; }
    const E = V(); let k = 0; for (const e of this.eyes) { e.geometry.computeBoundingBox(); E.add(e.geometry.boundingBox.getCenter(v1).applyMatrix4(e.matrixWorld)); k++; } if (k) E.divideScalar(k); else this.b.head.getWorldPosition(E).add(v1.set(0, .09, .09)); this.at = E;
    this.cam = new THREE.PerspectiveCamera(2 * Math.atan(WIDE / FAR) * 180 / PI, 1, .4, 2.4); this.cam.position.set(E.x, E.y - .012, E.z + FAR); this.cam.lookAt(E.x, E.y - .030, E.z); this.root.add(this.cam);
    this.t = random() * 9; this.blink = 1.2 + random(); this.dart = V(0, 0, .6); this.now = { brow: 0, lids: 0, mouth: 0, tip: 0, side: 60, turn: 0 }; this.shut = 0; this.wince = 0; this.talk = 0;
  }
  turn(n, x, y, z, add = false) { const r = this.rest[n], b = this.b[n]; if (!r) return; q1.setFromAxisAngle(X, x); if (y) q1.premultiply(q2.setFromAxisAngle(Y, y)); if (z) q1.premultiply(q2.setFromAxisAngle(Z, z)); b.quaternion.copy(add ? b.quaternion : r.q).premultiply(q2.copy(r.up)).premultiply(q1).premultiply(q2.copy(r.down)); }
  // m: how it feels, warm: 0 the demon's .. 1 its own again; sun: the side the light comes from in the big picture
  pose(dt, m, warm, sun) {
    const n = this.now, T = this.t += dt, go = (k, to, r = 3) => n[k] = damp(n[k], to, r, dt), still = this.G.still ? .4 : 1; go('brow', m.brow * (m.brow < 0 ? .52 : .85) * (1 - warm) + .12 * warm, 2.4); go('lids', m.lids * (1 - warm) + .05 * warm); go('mouth', mix(m.mouth * (this.w.lids ? m.his ?? .38 : .8), .52, warm), 2.2); go('tip', m.tip * (1 - warm)); go('side', mix(m.side, 30, warm) * (LITE ? 1 : .8), 1.8); this.wince = damp(this.wince, 0, 3.2, dt); this.talk = max(0, this.talk - dt);
    this.blink -= dt; if (this.blink < -.24) this.blink = 1.5 + random() * 2.8; const bt = -this.blink, c = max(bt > 0 ? smooth(0, .07, bt) * (1 - smooth(.11, .24, bt)) : 0, smooth(.25, .8, this.wince)), hang = sat(n.lids + .25 * this.wince), shut = c + (1 - c) * max(0, hang) * .62; this.shut = shut;
    if ((this.dart.z -= dt) < 0) this.dart.set((random() - .5) * .022, (random() - .5) * .014, .7 + random() * 2);   // eyes that hold a look still move a little
    const yaw = still * (.040 * sin(T * .43) + .022 * sin(T * .97 + 2)) + n.turn - .16 * this.wince * (sun || 1), pitch = n.tip + still * .018 * sin(T * .61 + 1) + .05 * this.wince, roll = still * .028 * sin(T * .37 + .6) + .05 * (m.brow > 0 ? 1 - warm : 0);
    this.turn('neck02', pitch * .35, yaw * .4, roll * .4); this.turn('head', pitch * .65, yaw * .6, roll * .6);
    for (const [s, k] of [['L', 1], ['R', -1]]) { this.turn('eye' + s, -pitch + this.dart.y + .008, -yaw - k * .030 + this.dart.x, 0); const w = this.w, L = w.lid, own = w.lids ? 0 : shut; this.turn('orbicularis03' + s, L[0] * own + (w.black && !w.lids ? .015 + .040 * (1 - shut) - .05 * max(0, -n.lids) * 4 : .015) * (w.lids ? 0 : 1), 0, 0); this.turn('orbicularis04' + s, -L[1] * own - (w.lids ? 0 : .02 * max(0, n.mouth)), 0, 0);
      const r = this.rest['oculi01' + s], b = this.b['oculi01' + s]; if (r) { this.turn('oculi01' + s, 0, 0, -k * .16 * n.brow); b.position.copy(r.p).add(v1.set(-k * .0012 * abs(n.brow), .0030 * n.brow + (n.brow < 0 ? .0006 * n.brow : 0), 0).divideScalar(r.s).applyQuaternion(r.down)); } }
    const open = this.talk > 0 ? .030 * abs(sin(T * 9.1) * sin(T * 5.3 + 1)) * sat(this.talk * 3) : 0; this.turn('jaw', open, 0, 0);
    for (const o of this.morphs) { const d = o.morphTargetDictionary, I = o.morphTargetInfluences, put = (k, v) => { if (d[k] !== undefined) I[d[k]] = v; }; put('smile', 0); put(d.smileclosed === undefined ? 'smile' : 'smileclosed', n.mouth * (d.smileclosed === undefined ? .8 : 1)); if (d.shut !== undefined) { put('shut', shut); put('shutmid', 4 * shut * (1 - shut)); put('shutsmile', shut * max(0, n.mouth)); } }
    const S = this.G.world.sun, az = S ? atan2(S.position.x - S.target.position.x, S.position.z - S.target.position.z) : 0; this.root.position.set(this.w.pos.x, AT, this.w.pos.z); this.root.rotation.y = wrap(az - (sun || 1) * n.side * PI / 180);
  }
  draw(R, rt) {
    if (this.G.world.sun?.castShadow && !this.G.world.sun.shadow.map) return;   // before the first picture of the world there is no shadow for the shaders to hold
    const { scene } = this.G, sm = R.shadowMap, was = [], old = R.getRenderTarget(), auto = sm.autoUpdate, need = sm.needsUpdate, a = R.getClearAlpha(), mw = scene.matrixWorldAutoUpdate, ec = []; R.getClearColor(col);
    for (const o of scene.children) if (o !== this.root && !o.isLight && o.visible) { o.visible = false; was.push(o); } this.root.visible = true; this.root.updateMatrixWorld(true);   // everything but the lamps steps aside for a moment: the same lights, so the same shaders
    for (const e of this.eyes) { const m = e.material, c = e.of.userData.c0; e.visible = this.shut < .955 || !!this.w.black; if (c) { ec.push([m, m.color.clone()]); m.color.copy(c).multiplyScalar(1 - .80 * smooth(.55, .92, this.shut)); } }
    sm.autoUpdate = sm.needsUpdate = false; scene.matrixWorldAutoUpdate = false; try { R.setClearColor(0, 0); R.setRenderTarget(rt); R.clear(); R.render(scene, this.cam); } finally {
      R.setRenderTarget(old); R.setClearColor(col, a); sm.autoUpdate = auto; sm.needsUpdate = need; scene.matrixWorldAutoUpdate = mw; this.root.visible = false; for (const o of was) o.visible = true; for (const [m, c] of ec) m.color.copy(c); }
  }
  free() { this.root.removeFromParent(); for (const s of this.skeletons) s.dispose(); }
}

// ==== the sheet it is shown on. It stands where the demon's head is, turned to the eye, and a little nearer. Made once and kept
let sheet = null; const U = uniforms({ tF: null, uAt: V(), uSize: 1, uFwd: 1, uK: 0, uT: 0, uWarm: 0, uAway: 0, uThin: 0, uHue: V(1, .5, .3), uTo: new THREE.Vector2() });
const VERT = 'varying vec2 vP;uniform vec3 uAt;uniform vec2 uTo;uniform float uSize,uFwd,uAway;void main(){vP=position.xy;vec4 m=viewMatrix*vec4(uAt,1.);float l=length(m.xyz),k=max(.2,(l-uFwd)/l);m.xyz*=k;m.xy+=position.xy*uSize*k*(1.+.10*uAway)+uTo*uAway*uAway*k;gl_Position=projectionMatrix*m;}';
const FRAG = NOISE + `varying vec2 vP;uniform sampler2D tF;uniform float uK,uT,uWarm,uAway,uThin;uniform vec3 uHue;
void main(){
 vec2 p=vP,e=(p-vec2(0.,-.02))/vec2(.74,p.y<-.02?1.04:.86);float r=length(e),n=fb(p*3.1+vec2(uT*.13,-uT*.45)),f=vn(p*vec2(2.,7.)+vec2(uT*.3,-uT*2.3));
 vec4 t=texture2D(tF,p*.5+.5);
 float m=smoothstep(1.02,.50,r+(n-.5)*.34*smoothstep(.35,.9,r));                                    // the edges are only half remembered
 m*=smoothstep(-.98,-.72,p.y+(n-.5)*.16-.14*p.x*p.x);                                               // and below the collar nothing is; the demon’s own mouth stays covered
 float come=smoothstep(0.,.35,uK*1.35-.35*r-.30*(n-.2));                                            // it comes from the eyes outwards
 float thin=uThin*smoothstep(.30,.75,f)*smoothstep(.40,.85,r);                                  // for a moment the other one looks through, but never across the face itself: that would look like a scar
 float a=m*come*(.97-thin);
 float gone=smoothstep(uAway*1.5-.30,uAway*1.5,n*.75+.40*(1.-r)+.12);a*=gone;                       // and it leaves as light
 vec3 c=t.rgb*${LITE ? '1.06' : '1.5'};float y=dot(c,vec3(.3,.55,.15));vec3 hue=uHue/max(uHue.r,max(uHue.g,uHue.b));
 c=mix(c,(y*.9+.03)*t.a*mix(vec3(1.),hue,.55),(1.-uWarm)*(.10+.42*smoothstep(.25,.95,r)));c=mix(c,c*vec3(1.10,1.02,.88)+.03*t.a*vec3(1.,.7,.4),uWarm);
 float rim=(1.-t.a)*smoothstep(1.,.35,r)*.16+(gone*(1.-gone)*4.)*uAway*.8;vec3 g=mix(hue*.55,vec3(1.,.78,.46),max(uWarm,uAway));
 a=clamp(a,0.,1.);gl_FragColor=vec4(c*a+g*rim*m*come,clamp(t.a*a+rim*m*come*.35,0.,1.));
 if(gl_FragColor.a<.004)discard;
}`;
function sheetOf(G) {
  if (sheet) return sheet; const m = new THREE.ShaderMaterial({ uniforms: U, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
  sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); sheet.name = 'partnersheet'; sheet.frustumCulled = false; sheet.renderOrder = 5; sheet.visible = false; sheet.raycast = () => {}; return sheet;
}

// ==== one fight. x: { f, D, S, arena, id, demon, big, say, hush, hint, opening, wound, snd, clear, camYaw }
export function createPartner(G, x) {
  const { f, D, arena, id } = x, st = G.state, P = st.partner ??= { n: 0, came: 0, told: false, dry: 0 }, m = MOOD[id] ?? MOOD.fear, T = q => { try { return q(); } catch (e) { console.warn('partner', e); } }, R = G.renderer;
  const fresh = !P.n && !st.healed?.length, often = OFTEN.has(id), chance = !P.came || P.dry > 1 ? 1 : (often ? .74 : .45) + (P.dry ? .22 : -.12), plan = []; P.n++;
  if (random() < chance) { const n = 1 + (random() < .5) + (random() < (often ? .4 : .15)), L = fresh ? [1, 2] : [0, 1, 2]; while (plan.length < n && L.length) plan.push(L.splice(Math.floor(random() * L.length), 1)[0]); plan.sort(); }
  let head = null, rt = null, state = null, t = 0, real_ = 0, k = 0, warm = 0, away = 0, thin = 0, thinAt = 0, life = 5, calm = 0, need = 2, step = 0, who = null, sun = 1, frames = 0, hits = 0, last = -9, came = 0, over = -99, wait = 3 + random() * 3, look = 0, hinted = -99, told = false, mark = 0, slow = false, flank = random() < .5 ? -1 : 1; const at_ = V(), GOLD = [1.3, 1.10, .74];
  const chest = w => V(w.pos.x, w.pos.y + 1.15, w.pos.z), speak = (L, o) => { const [q, s] = L; return x.say(s, { who: (q === 'me' ? G.me : who).name, ...o }); }, tell = s => G.emit('fight', 'partner', { state: s, who, demon: x.demon }), feel = (d, why) => T(() => G.feel?.change(d, { who: 'both', key: 'fight:partner', why }));
  const line = () => { const L = SAYS[id] ?? SAYS.rage, all = [...L.any, ...L[NAME(who)], ...L[NAME(who)]], old = P.said ??= [], free = all.filter(s => !old.includes(s)), s = pick(free.length ? free : all); old.push(s); if (old.length > 14) old.shift(); return s; };
  const api = {
    get on() { return state === 'comes' || state === 'stays'; }, get state() { return state; }, plan, get peek() { return { state, t, k, warm, away, life, calm, step, hits, who: who?.name, head, rt }; },
    // is it time? how: 'attack' before the demon throws something, 'struck' right after a blow. Never before the first lesson in guarding, never while anything else is going on
    due(how) { const teach = !st.taught?.guarded && (f.seen === 0 || f.seen === 1 && !f.phase); return !state && plan.length > 0 && plan[0] <= f.phase && !teach && !f.pause && !f.tries && !f.hitBack && !f.stagger && !f.down && f.open <= 0 && f.poise > .2 && f.since > (how === 'attack' ? wait : wait + 1) && f.t - over > 14; },
    come(secs) {
      if (state || f.pause || f.stagger || f.down || f.healing || f.leaving) return false; who = G.other; if (head?.w !== who) { head?.free(); head = T(() => new Head(G, who)); if (!head) { plan.length = 0; return false; } G.scene.add(head.root); }
      if (!rt) { const n = LITE ? 320 : 448; rt = new THREE.WebGLRenderTarget(n, n, { samples: LITE ? 2 : 4, colorSpace: THREE.SRGBColorSpace, internalFormat: 'RGBA8' }); rt.isXRRenderTarget = true; U.tF.value = rt.texture; }   // like the mirrors: it takes finished colours, so the people's own shaders serve
      x.clear(); f.busy.him = min(f.busy.him, f.t + .3); f.busy.her = min(f.busy.her, f.t + .3); state = 'comes'; t = real_ = k = warm = away = calm = step = hits = frames = 0; thin = 0; thinAt = 1.4 + random(); last = -9; came++; mark = f.t; plan.shift(); wait = 4 + random() * 3; told = !P.told; slow = false;
      life = secs ?? (told ? 7 : 4.6 + random() * 2.2); need = 2.0; { const e = G.cam.matrixWorld.elements, s = G.world.sun; sun = s && (s.position.x - s.target.position.x) * e[0] + (s.position.z - s.target.position.z) * e[2] < 0 ? -1 : 1; }
      const s = sheetOf(G); if (s.parent !== G.scene) G.scene.add(s); D.want = 2.55; D.k = 3; x.snd('bowl', D.p, .55); x.snd('creak', D.p, .35); P.came++; tell('comes'); return true; },
    // before each attack: is it here, or its turn? Then the attack waits until it has gone, and as long as the demon stands open afterwards
    async turn(alive, nap) { if (api.due('attack')) api.come(); if (!state) return; while (state && alive()) await nap(.1); while (f.open > 0 && alive()) await nap(.1); if (alive()) await nap(.5); },
    // where blows and spells go while it is there: past the face, at the rim of the demon's head beside the hair, now left, now right. A face is never hit in the middle
    rim(out) { const e = G.cam.matrixWorld.elements, s = U.uSize.value, a = flank * .60 * s, b = .10 * s, c = U.uFwd.value * .5; return out.copy(x.obj.position).add(v1.set(e[0] * a + e[4] * b + e[8] * c, e[1] * a + e[5] * b + e[9] * c, e[2] * a + e[6] * b + e[10] * c)); },
    // a blow or a spell of theirs arrives: true when the face takes it
    blow(w, power, at, big) {
      if (!api.on || f.t - mark < .25) return false; x.wound(power * .14, api.rim(at_), false, GOLD); flank = -flank; if (w && w !== G.me) return true; calm = 0; if (f.t - last < .9) return true; last = f.t; hits++; if (head) head.wince = 1; thin = .25;
      f.light = max(min(f.light, .12), f.light - .06); T(() => G.moves?.flinch(who, V(who.pos.x - D.p.x, 0, who.pos.z - D.p.z).normalize())); arena.spark(chest(who), 10, null, 1.6, .018); x.snd('bounce', who.pos, .4); look = 1.6; feel({ embarrassment: .05, sadness: .04, anger: .03 }, 'You struck the face of the one beside you'); tell('struck');
      if (told && step < 3) { if (step < 2) { step = 2; real_ = max(real_, 3.3); x.say(KNOW, { who: who.name, ms: 2700 }); } } else if (f.t - hinted > 1) speak(pick(STRUCK), { ms: 1900 }); if (hits > 3 && (!told || hits > 6 || step > 2 && f.t - hinted > 3.5)) api.go(); return true; },
    see() {
      if (!api.on) return; state = 'seen'; P.told = true; t = 0; warm = max(warm, .01); f.rate = min(f.rate, .5); f.rateTo = 1; x.hush(); x.opening(4.6, 'face'); f.light = min(1.25, f.light + .10); f.glow = 1; look = 3.4; x.snd('harp', who.pos, .8); T(() => G.arms?.bond(true)); T(() => G.moves?.hold?.(false));
      feel({ gratitude: .08, fear: -.05, anger: -.05 }, 'You saw who it was'); tell('seen'); if (told && step < 2) x.say(KNOW, { who: who.name, ms: 2900 }); else speak(pick(random() < .6 && SEEN[id] ? SEEN[id] : SEEN.any), { ms: 2900 }); },
    go(fast) { if (!state || state === 'goes') return; if (state === 'seen' && !fast) return; if (api.on) { if (step > 2) P.told = true; tell('goes'); } state = 'goes'; if (slow) { slow = false; f.rateTo = 1; } if (fast) k = min(k, .6); },
    looks: w => look > 0 && who && w === who ? atan2(G.me.pos.x - w.pos.x, G.me.pos.z - w.pos.z) : null,
    update(h, real, dead) {
      if (f.held) h = real = 0; if (look > 0) look -= real; if (!state) return; t += h; real_ += real; const stop = dead || f.pause || f.stagger || f.down; if (stop && state !== 'goes') { if (state === 'seen') { if (away > .5) stopSoft(); else away = max(away, .5); } else api.go(true); } if (api.on && who !== G.other) api.go();
      if (api.on) {
        k = min(1, k + real / .6); if (state === 'comes' && k >= 1) state = 'stays'; D.want = 2.55; D.charge = max(0, sin(PI * min(1, real_ / .8))) * .5;
        const swung = max(f.lastStrike ?? -9, f.magicAt ?? -9); if (swung > mark && f.t - swung < .1) calm = 0;
        if (step === 0 && real_ > .45) { step = told ? 1 : 3; const s = line(), ms = 1500 + s.length * 42; head.talk = min(2.2, .5 + s.length * .045); x.say(s, { who: who.name + '’s face', ms, min: .9 }); if (told) { slow = true; f.rateTo = .5; } }
        if (step === 1 && real_ > 3.3) { step = 2; x.say(KNOW, { who: who.name, ms: 2700, min: 1.4 }); look = 2.4; } if (step === 2 && real_ > 6.1) { step = 3; real_ = 6.1; calm = 0; need = 2.2; hinted = f.t; life = t + 5; x.hint(HINT, 4.2); }
        // two quiet seconds, or a hand on the other one. Whoever has long put the thing down is not looking either: then it just goes
        if (state === 'stays' && step > 2 && f.idle < 14) calm += real; const guard = f.guard.on && !f.helped && real_ > .9 && (f.guard.at > mark + .2 || real_ > 1.6);
        if (guard || calm > need && real_ > (told ? 0 : 2.9)) api.see(); else if (t > life && !(calm > .5 && t < life + 2.5)) api.go();
      } else if (state === 'seen') { warm = min(1, warm + real / .9); if (t > .75) { away = min(1, away + real / 1.5); if (away > .22 && random() < real * 36) arena.spark(v1.copy(D.p).addScaledVector(Y, -.25 - random() * .75), 3, [1.25, .92, .52], 1.1, .020, 0, chest(who)); } if (away >= 1) stopSoft(); }
      else { k -= real / (stop ? .35 : .8); if (k <= 0) end(); }
      if (!state) return; if ((thinAt -= real) < 0) { thin = .55 + .4 * random(); thinAt = .9 + random() * 1.9; } thin = damp(thin, 0, 3.4, real); const s = sheet; s.visible = k > .01;
      head.pose(real, m, warm, sun); if (frames++ % 2 === 0 && s.visible) T(() => head.draw(R, rt));
      U.uAt.value.copy(x.obj.position); U.uAt.value.y -= .05 * D.size; U.uSize.value = max(x.big, .46) * D.size * .98; U.uFwd.value = x.big * D.size * 1.25; U.uK.value = k; U.uT.value += real; U.uWarm.value = ease(warm); U.uAway.value = away; U.uThin.value = G.still ? 0 : thin * (1 - warm) * (state === 'seen' ? 0 : 1); U.uHue.value.fromArray(x.hue);
      if (away > 0) { const e = G.cam.matrixWorld.elements, c = chest(who).sub(U.uAt.value); U.uTo.value.set(c.x * e[0] + c.y * e[1] + c.z * e[2], c.x * e[4] + c.y * e[5] + c.z * e[6]).multiplyScalar(.55); } else U.uTo.value.set(0, 0);
    },
    // the fight is over, or was left: the picture goes back, and the exercise may be offered
    free() { if (state && state !== 'goes' && state !== 'seen') tell('goes'); state = null; if (sheet) { sheet.visible = false; sheet.removeFromParent(); } head?.free(); head = null; rt?.dispose(); rt = null; U.tF.value = null; P.dry = came ? 0 : (P.dry ?? 0) + 1; if (came) st.trade = { ...st.trade, due: true, demon: id }; }
  };
  const end = () => { state = null; k = away = warm = 0; over = f.t; if (sheet) sheet.visible = false; rt?.dispose(); rt = null; U.tF.value = null; }, stopSoft = () => { T(() => G.arms?.bond(false)); end(); };
  if (plan.length) T(() => { const s = sheetOf(G); G.scene.add(s); R.compileAsync(s, G.cam, G.scene)?.catch?.(() => {}); });   // its shader is ready long before it comes
  return api;
}
