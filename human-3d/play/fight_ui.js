// What the fight writes on the screen: a question with its two asides and three answers, a two-part line, and a way out at the top edge.
// It never takes an answer by accident: nothing is lit at first, and a press or a tap only counts after a moment in which nobody pressed.
const css = `
#fq{position:fixed;inset:0;z-index:1;pointer-events:none;color:#fff6ea;font:500 clamp(16px,1.15vw + 10px,22px)/1.35 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #000c,0 0 14px #000a}
#fq .box{position:absolute;left:0;right:0;bottom:0;display:grid;justify-items:center;gap:10px;padding:64px max(16px,env(safe-area-inset-right)) max(4vh,env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));text-align:center;text-wrap:balance;background:linear-gradient(#0c060400,#0c060470 38%,#0c0604b0);opacity:0;transition:opacity .35s}
#fq .box.on{opacity:1}
#fq p{margin:0;max-width:720px}
#fq .sub{opacity:0;transition:opacity .5s;color:#ffe9c8}
#fq .sub.on{opacity:1}
#fq .small{font-size:.78em}
#fq b{font-weight:600;color:#ffd9a0}
#fq .asides{display:grid;gap:2px;font-size:.88em;max-width:760px}
#fq .asides p{opacity:0;transition:opacity .5s}
#fq .asides p.on{opacity:.94}
#fq .opts{display:grid;gap:8px;width:min(480px,100%);opacity:0;transition:opacity .5s}
#fq .opts.on{opacity:1}
#fq button{font:inherit;color:inherit;text-shadow:inherit;min-height:44px;border:0;border-radius:4px;background:#1a100ab0;padding:7px 18px;cursor:pointer;transition:background .15s,box-shadow .4s}
#fq .box.on .opts.on button,#fq .out.on{pointer-events:auto}
#fq button i{display:block;font-size:.76em;font-style:italic;color:#e9cfae}
#fq button.lit{box-shadow:0 0 0 1.5px #ffd9a0cc,0 0 16px #ffb35c66}
#fq button.at,#fq .opts button:hover{background:#b4541ee6}
#fq button:focus-visible{outline:2px solid #ffd9a0;outline-offset:2px}
#fq .out{position:absolute;top:max(8px,env(safe-area-inset-top));right:max(12px,env(safe-area-inset-right));font-size:.8em;min-width:44px;background:#1a100a66;opacity:0;transition:opacity .4s}
#fq .out.on{opacity:.8}
#fq .out.on:hover{opacity:1}
@media (max-height:480px) and (min-width:560px){
 #fq{font-size:15px;line-height:1.25}
 #fq .box{gap:7px;padding-top:40px;padding-bottom:max(8px,env(safe-area-inset-bottom))}
 #fq .opts{grid-template-columns:repeat(3,1fr);width:min(800px,100%)}
 #fq .asides{grid-template-columns:1fr 1fr;gap:18px;width:min(800px,100%)}
 #fq p{max-width:800px} #fq button{padding:5px 10px} #fq .out{min-height:44px}}
@media (prefers-reduced-motion:reduce){#fq *{transition:none!important}}`;
const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]), who = n => n ? `<b>${esc(n)}</b> ` : '', QUIET = .6;

export function createPanel(G) {
  document.head.append(Object.assign(document.createElement('style'), { textContent: css }));
  const el = document.createElement('div'); el.id = 'fq'; el.innerHTML = '<div class="box" role="status"></div><button type="button" class="out">Not today</button>'; document.body.append(el);
  const box = el.querySelector('.box'), out = el.querySelector('.out'); let q = null, beat = null, saved = null, quiet = 9, nav = false, outAge = 0;
  // every finger or button that goes down, anywhere, starts the quiet over
  let before = 9; addEventListener('pointerdown', () => { if (!el.isConnected) return; before = quiet; quiet = 0; }, true);
  const show = on => box.classList.toggle('on', on), kids = () => q ? [...q.el.children] : [];
  const light = i => { if (!q) return; q.at = i; kids().forEach((b, k) => b.classList.toggle('at', k === i)); };
  const end = i => { if (!q) return; const { done } = q; q = null; show(false); G.input.lock = true; done(i); };
  const api = {
    onOut: null, how: null, get asking() { return !!q; }, get age() { return q?.age ?? 0; }, get at() { return q?.at ?? -1; }, light, end,
    // { prompt, asides: [[name, line]], opts: [{ text, note, lit }], wait } -> index
    ask({ prompt, asides = [], opts, wait = 1.5 }) {
      api.off(); return new Promise(done => {
        box.innerHTML = `<p>${esc(prompt)}</p>` + (asides.length ? `<div class="asides">${asides.map(([n, t]) => `<p>${who(n)}${esc(t)}</p>`).join('')}</div>` : '') + '<div class="opts" role="group"></div>'; const o = box.lastChild;
        opts.forEach((c, i) => { const b = document.createElement('button'); b.type = 'button'; if (c.lit) b.className = 'lit'; b.innerHTML = esc(c.text) + (c.note ? `<i>${esc(c.note)}</i>` : ''); b.onclick = e => { if (q?.el !== o || q.age < q.wait + QUIET || e.detail && before < QUIET) return; end(i); }; b.onpointerenter = e => { if (e.pointerType === 'mouse' && q?.el === o && q.moved) light(i); }; b.onpointermove = e => { if (e.pointerType === 'mouse' && q?.el === o && (e.movementX || e.movementY)) { q.moved = true; if (q.at !== i) light(i); } }; o.append(b); });
        q = { done, el: o, age: 0, at: -1, n: opts.length, noise: 0, wait, asides: [...box.querySelectorAll('.asides p')], idle: 0 }; nav = false; G.input.lock = false; G.input.release(); show(true); }); },
    // one line, then what it means under it. small: the second part in small print
    beat(main, sub, { name, small, at = 1.4 } = {}) { api.off(); box.innerHTML = `<p>${who(name)}${esc(main)}</p>` + (sub ? `<p class="sub${small ? ' small' : ''}">${esc(sub)}</p>` : ''); beat = { age: 0, at, left: Infinity, sub: box.querySelector('.sub') }; show(true); return beat; },
    more() { if (beat) beat.at = 0; }, get full() { return !beat?.sub || beat.age >= beat.at; },
    aside(n, t) { if (!q) return; let d = box.querySelector('.asides'); if (!d) { d = document.createElement('div'); d.className = 'asides'; q.el.before(d); } const p = document.createElement('p'); p.innerHTML = who(n) + esc(t); d.replaceChildren(p); void p.offsetWidth; p.classList.add('on'); q.asides = []; },
    linger(s) { if (beat) beat.left = s; }, get left() { return beat && beat.left < 99 ? beat.left : 0; }, off() { beat = null; if (q) { const { done } = q; q = null; done(-1); } show(false); },
    // a question laid over another one: the one below waits, and comes back as it was
    push() { saved = { q, beat, nodes: [...box.childNodes], on: box.classList.contains('on') }; q = beat = null; }, pop() { if (!saved) return; const s = saved; saved = null; box.replaceChildren(...s.nodes); q = s.q; beat = s.beat; show(s.on); if (q) { G.input.lock = false; q.age = Math.min(q.age, q.wait); } },
    drop() { saved = null; },
    exit(on) { if (on !== out.classList.contains('on')) { out.classList.toggle('on', on); outAge = 0; } }, close() { api.off(); saved = null; api.exit(false); },
    // press: the names of this frame, stick: where it is pushed
    update(dt, press, stick) {
      quiet += dt; outAge += dt; const ok = press.has('ok') || press.has('act') || press.has('a') || press.has('x');
      if (beat) { beat.age += dt; if (beat.sub && beat.age >= beat.at) beat.sub.classList.add('on'); if ((beat.left -= dt) <= 0) { beat = null; show(false); } }
      if (q) { q.age += dt; q.idle = press.size || quiet < .1 ? 0 : q.idle + dt; q.asides.forEach((p, i) => p.classList.toggle('on', q.age > .8 + i * 1.3)); const open = q.age > q.wait; q.el.classList.toggle('on', open);
        const dir = (press.has('down') || press.has('right') ? 1 : 0) - (press.has('up') || press.has('left') ? 1 : 0); if (open && !dir && Math.hypot(stick.x, stick.y) < .3) nav = true;   // a stick still pushed from the fight doesn't choose
        if (open && nav && dir) { light(q.at < 0 ? (dir > 0 ? 0 : q.n - 1) : (q.at + dir + q.n) % q.n); q.moved = true; }
        if (open && ok && quiet <= .8 && ++q.noise === 5 && api.how) api.aside('', api.how());   // somebody is hammering: tell them how it works
        if (q.age > q.wait + QUIET) { for (let i = 0; i < q.n; i++) if (press.has('c' + (i + 1))) return end(i); if (ok && quiet > .8) { if (q.at < 0) light(0); else { quiet = 0; return end(q.at); } } } }
      if (ok) quiet = 0;
    },
    get idle() { return q?.idle ?? 0; }
  };
  out.onclick = e => { if (outAge > .5 && !(e.detail && before < .35)) { out.blur(); G.canvas.focus(); api.onOut?.(); } };
  return api;
}
