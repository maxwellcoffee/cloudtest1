// The little on-screen text there is: a spoken line, a few choices, a small mark on things you can touch, and the eyelids.
const css = `
#ui{position:fixed;inset:0;pointer-events:none;color:#fff6ea;font:500 clamp(16px,1.15vw + 10px,22px)/1.4 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #000a,0 0 18px #0008}
#ui .low{position:absolute;left:50%;bottom:max(7vh,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(680px,calc(100vw - 32px));display:grid;gap:14px;justify-items:center;text-align:center}
#ui .say{opacity:0;transition:opacity .35s;text-wrap:balance;padding:12px 40px;margin:-12px 0;background:radial-gradient(closest-side,#120a0699 30%,#120a0600)}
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
@media (prefers-reduced-motion:reduce){#ui *{transition:none}}`;
const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);

export function createUI(input) {
  document.head.append(Object.assign(document.createElement('style'), { textContent: css }));
  const ui = document.createElement('div'); ui.id = 'ui'; ui.innerHTML = '<div class="mark"><i></i><span></span></div><div class="low"><div class="say" role="status"></div><div class="pick" role="group"></div></div>';
  const lids = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); lids.id = 'lids'; lids.setAttribute('viewBox', '0 0 100 100'); lids.setAttribute('preserveAspectRatio', 'none'); lids.setAttribute('aria-hidden', 'true');
  lids.innerHTML = '<defs><filter id="lf" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter></defs><path fill="#120604" filter="url(#lf)"/><path fill="#120604" filter="url(#lf)"/>'; document.body.append(lids, ui);
  const say = ui.querySelector('.say'), pick = ui.querySelector('.pick'), mark = ui.querySelector('.mark'), label = mark.querySelector('span'), [top, bot] = lids.querySelectorAll('path');
  let left = 0, queue = [], choice = null;
  const show = q => { say.innerHTML = (q.who ? `<b>${esc(q.who)}</b> ` : '') + esc(q.text); say.classList.add('on'); left = q.ms / 1000; now = q; }; let now = null;
  const api = {
    // a line of speech or narration. Resolves when it has been read. { who, ms, keep }
    say(text, o = {}) { return new Promise(done => { const q = { text, who: o.who, ms: o.ms ?? 1500 + text.length * 55, keep: o.keep, done }; if (o.now) { queue.forEach(p => p.done()); queue = []; now?.done(); now = null; } if (now) queue.push(q); else show(q); }); },
    hush() { queue.forEach(p => p.done()); queue = []; now?.done(); now = null; left = 0; say.classList.remove('on'); },
    // choose([{ text }]) or choose(['a', 'b']): resolves with the index. Works with tap, click, 1-3, arrows + E, and the pad.
    choose(opts, prompt) {
      if (choice) choice.end(-1); if (prompt) api.say(prompt, { now: true, keep: true });
      return new Promise(done => { input.lock = false; input.release(); let at = 0; pick.replaceChildren(...opts.map((o, i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = o.text ?? o; b.onclick = () => choice?.end(i); b.onpointerenter = () => set(i); return b; }));
        const set = i => { at = (i + opts.length) % opts.length; [...pick.children].forEach((b, k) => b.classList.toggle('at', k === at)); }; set(0);
        choice = { set, at: () => at, n: opts.length, age: 0, end(i) { choice = null; pick.replaceChildren(); input.lock = true; if (prompt) api.hush(); done(i); } }; });
    },
    get choosing() { return !!choice; },
    // eyelids: 0 closed .. 1 fully open
    lids(k) { lids.style.display = k >= 1 ? 'none' : ''; if (k >= 1) return; const c = 50 + 4, a = k * 62, e = k * 30; top.setAttribute('d', `M-20,-30H120V${c - e}Q50,${c - a * 1.45} -20,${c - e}Z`); bot.setAttribute('d', `M-20,130H120V${c - 1 + e * .8}Q50,${c - 1 + a * 1.15} -20,${c - 1 + e * .8}Z`); },
    // the mark on whatever can be touched: screen px, or null to hide
    mark(x, y, text) { if (x == null) { mark.classList.remove('on'); return; } mark.classList.add('on'); mark.style.transform = `translate(${x}px,${y}px) translate(-50%,-5px)`; if (label.textContent !== text) label.textContent = text ?? ''; },
    update(dt, press) {
      if (now && !now.keep && (left -= dt) <= 0) { const q = now; now = null; q.done(); if (queue.length) show(queue.shift()); else if (!now) say.classList.remove('on'); }
      if (choice) { choice.age += dt; if (press.has('up') || press.has('left')) choice.set(choice.at() - 1); if (press.has('down') || press.has('right')) choice.set(choice.at() + 1); for (const [i, c] of ['c1', 'c2', 'c3'].entries()) if (press.has(c) && i < choice.n) return choice.end(i); if (press.has('ok') && choice.age > .35) choice.end(choice.at()); }
      else if (now && !now.keep && left > .3 && press.has('ok')) left = .05;   // skip ahead
    }
  };
  api.lids(1); return api;
}
