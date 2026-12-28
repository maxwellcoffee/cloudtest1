// The little on-screen text there is: a spoken line, a few choices, a small mark on things you can touch, and the eyelids.
const css = `
#ui{position:fixed;inset:0;pointer-events:none;color:#fff6ea;font:500 clamp(16px,1.15vw + 10px,22px)/1.4 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #000a,0 0 18px #0008}
#ui .low{position:absolute;left:50%;bottom:max(7vh,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(680px,calc(100vw - 32px));display:grid;gap:14px;justify-items:center;text-align:center}
#ui .say{opacity:0;transition:opacity .35s;text-wrap:balance;padding:12px 40px;margin:-12px 0;background:radial-gradient(closest-side,#120a0699 30%,#120a0600)}
@media (max-height:480px){#ui .say{max-width:min(520px,70vw);background:radial-gradient(closest-side,#120a0699 60%,#120a0600)}}
#ui .say.on{opacity:1}
#ui .say b{font-weight:600;color:#ffd9a0}
#ui .pick{display:grid;gap:8px;width:min(460px,100%)}
#ui .pick:empty{display:none}
#ui button{pointer-events:auto;font:inherit;color:inherit;text-shadow:inherit;min-height:44px;padding:8px 18px;border:0;border-radius:4px;background:#1a100a8c;cursor:pointer;transition:background .15s}
#ui button:hover,#ui button.at{background:#b4541ed9}
#ui button:focus-visible{outline:2px solid #ffd9a0;outline-offset:2px}
#ui .mark{position:absolute;left:0;top:0;display:grid;justify-items:center;gap:6px;opacity:0;transition:opacity .25s;font-size:.85em;white-space:nowrap}
#ui .mark.on{opacity:1}
#ui .mark span:not(:empty){padding:1px 10px 2px;border-radius:4px;background:#1a100a80}
#ui .mark i{width:10px;height:10px;border-radius:50%;background:#ffe9c8;box-shadow:0 0 12px 3px #ffb35c}
#lids{position:fixed;inset:0;width:100%;height:100%;pointer-events:none}
#eye{position:fixed;z-index:2;left:max(8px,env(safe-area-inset-left));top:calc(max(8px,env(safe-area-inset-top)) + 52px);width:44px;height:44px;padding:10px;border:0;border-radius:50%;background:#1a100a55;color:#fff6ea;opacity:0;visibility:hidden;transition:opacity .4s,visibility .4s;cursor:pointer;touch-action:manipulation}
#eye.on{opacity:.6;visibility:visible}#eye.on:active,#eye.on:focus-visible{opacity:1}
#eye svg{display:block;width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}#eye .e,#eye.out .p{display:none}#eye.out .e{display:inline}
@media (prefers-reduced-motion:reduce){#ui *,#eye{transition:none}}`;
const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);

export function createUI(input) {
  document.head.append(Object.assign(document.createElement('style'), { textContent: css }));
  const ui = document.createElement('div'); ui.id = 'ui'; ui.innerHTML = '<div class="mark"><i></i><span></span></div><div class="low"><div class="say" role="status"></div><div class="pick" role="group"></div></div>';
  const lids = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); lids.id = 'lids'; lids.setAttribute('viewBox', '0 0 100 100'); lids.setAttribute('preserveAspectRatio', 'none'); lids.setAttribute('aria-hidden', 'true');
  lids.innerHTML = '<defs><filter id="lf" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter></defs><path fill="#120604" filter="url(#lf)"/><path fill="#120604" filter="url(#lf)"/>'; document.body.append(lids, ui);
  const say = ui.querySelector('.say'), pick = ui.querySelector('.pick'), mark = ui.querySelector('.mark'), label = mark.querySelector('span'), [top, bot] = lids.querySelectorAll('path');
  // for thumbs: change between one's own eyes and the view from behind. It shows what a tap leads to
  const eye = Object.assign(document.createElement('button'), { id: 'eye', type: 'button', innerHTML: '<svg viewBox="0 0 24 24" aria-hidden="true"><g class="e"><path d="M2.5 12S6 5.8 12 5.8 21.5 12 21.5 12 18 18.2 12 18.2 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/></g><g class="p"><circle cx="12" cy="6.2" r="3.2"/><path d="M5.5 20.5v-2.7a5.3 5.3 0 0 1 5.3-5.3h2.4a5.3 5.3 0 0 1 5.3 5.3v2.7"/></g></svg>' }); document.body.append(eye); let turn = false, seen = '';
  eye.onclick = () => { turn = true; eye.blur(); };
  let left = 0, queue = [], choice = null;
  const show = q => { say.innerHTML = (q.who ? `<b>${esc(q.who)}</b> ` : '') + esc(q.text); say.classList.add('on'); left = q.ms / 1000; now = q; }; let now = null;
  const asks = []; let held = false; const shut = () => { const p = choice.q[1]; choice = null; pick.replaceChildren(); input.lock = true; if (p) api.hush(); };
  function ask() {
    if (choice || held || !asks.length) return; const q = asks.shift(), [opts, prompt, done] = q; if (prompt) api.say(prompt.text ?? prompt, { who: prompt.who, now: true, keep: true }); input.lock = false; input.release(); let at = 0;
    pick.replaceChildren(...opts.map((o, i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = o.text ?? o; b.onclick = () => choice?.end(i); b.onpointerenter = () => set(i); return b; }));
    const set = i => { at = (i + opts.length) % opts.length; [...pick.children].forEach((b, k) => b.classList.toggle('at', k === at)); }; set(0); choice = { q, set, at: () => at, n: opts.length, age: 0, end(i) { shut(); done(i); ask(); } };
  }
  const api = {
    // a line of speech or narration. Resolves when it has been read. { who, ms, keep }
    say(text, o = {}) { return new Promise(done => { const q = { text, who: o.who, ms: o.ms ?? 1500 + text.length * 55, keep: o.keep, done }; if (o.now) { queue.forEach(p => p.done()); queue = []; now?.done(); now = null; } if (now) queue.push(q); else show(q); }); },
    hush() { queue.forEach(p => p.done()); queue = []; now?.done(); now = null; left = 0; say.classList.remove('on'); },
    // choose([{ text }]) or choose(['a', 'b'], 'the question' or { text, who }): resolves with the index. One question at a time, and none while `held` is on (a fight): it waits, and one that is open comes back afterwards
    choose(opts, prompt) { return new Promise(done => { asks.push([opts, prompt, done]); ask(); }); },
    set held(on) { held = on; if (on && choice) { asks.unshift(choice.q); shut(); } ask(); },
    get choosing() { return !!choice; },
    // eyelids: 0 closed .. 1 fully open
    lids(k) { lids.style.display = k >= 1 ? 'none' : ''; if (k >= 1) return; const c = 50 + 4, a = k * 62, e = k * 30; top.setAttribute('d', `M-20,-30H120V${c - e}Q50,${c - a * 1.45} -20,${c - e}Z`); bot.setAttribute('d', `M-20,130H120V${c - 1 + e * .8}Q50,${c - 1 + a * 1.15} -20,${c - 1 + e * .8}Z`); },
    // the mark on whatever can be touched: screen px, or null to hide
    mark(x, y, text) { if (x == null) { mark.classList.remove('on'); return; } mark.classList.add('on'); mark.style.transform = `translate(${x}px,${y}px) translate(-50%,-5px)`; if (label.textContent !== text) label.textContent = text ?? ''; },
    eye(on, first) { const k = (on ? 'on' : '') + (first ? '' : ' out'); if (k === seen) return; seen = k; eye.className = k; eye.setAttribute('aria-label', first ? 'See them from behind' : 'See through your own eyes'); },
    update(dt, press) {
      if (turn) { turn = false; press.add('view'); }
      if (now && !now.keep && (left -= dt) <= 0) { const q = now; now = null; q.done(); if (queue.length) show(queue.shift()); else if (!now) say.classList.remove('on'); }
      if (choice) { choice.age += dt; if (press.has('up') || press.has('left')) choice.set(choice.at() - 1); if (press.has('down') || press.has('right')) choice.set(choice.at() + 1); for (const [i, c] of ['c1', 'c2', 'c3'].entries()) if (press.has(c) && i < choice.n) return choice.end(i); if (press.has('ok') && choice.age > .35) choice.end(choice.at()); }
      else if (now && !now.keep && left > .3 && press.has('ok')) left = .05;   // skip ahead
    }
  };
  api.lids(1); return api;
}
