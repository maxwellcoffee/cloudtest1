// Saying something in one's own words, by voice (the browser turns it into text) or by typing.
//   await G.talk({ id, prompt, who, note, host, colour, min, keep })   -> { text, how: 'voice' | 'typed', heavy? } or null (never mind, a fight, the page it lived in went away)
//        id      a feeling (G.feel.list) or any other word: the kept words are filed under it          who    'him' | 'her' | the person; without: G.me
//        prompt  the question, note: a smaller line under it                                            min    fewest signs that can be kept (1)
//        host    an element to live in: it takes its width and stays transparent. Without one it stands at the bottom, over the game, and holds the game still
//        keep    false: only hand it over; nothing is kept and no feeling moves
//        colour  [r, g, b] 0..1 or '#rrggbb'; without: that of the feeling
//        While a finger types, it leaves the host and lies above the keyboard. A new call sends the older one home with null
//   G.talk.answer(id, text, who) -> what the feeling says back (words in talk_words.js)      .open  is it on the screen       .close()  away with it, resolves null       .can  can this browser listen at all
//   G.talk.guard()  before something closes the panel: true if words would be lost. Then it stops listening, shows them and says so; asked a second time it lets them go (false)
//   G.talk.about(host)  the page “What happens with my words?”, with “Let all of it go”
//   G.words.list(id) [{ t, who, text, id }] oldest first (without id: all)   .add(id, text, who)   .remove(id, t)   .clear()      kept on this device only, under their own key, never in the saved day
// Events: 'talk' ('open' | 'listen' | 'still' | 'close'), 'words' (something was kept or deleted). Keeping words moves the feeling: G.feel.change(..., { key: 'talk:' + id }).
import { answer as reply, grave, HELP } from './talk_words.js';
import { relief } from './relief.js';
const { min, max, sin, cos, PI, exp } = Math, KEY = 'two-in-the-desert-words', MOST = 200, LONG = 1000, QUIET = 60000, HARD = ['anger', 'sadness', 'fear', 'embarrassment'];
const css = `
#talk,#talkhelp,#talkback{font:500 clamp(16px,1.15vw + 10px,22px)/1.4 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;color:#fff6ea;-webkit-text-size-adjust:100%;text-size-adjust:100%}
#talk{--c:#ffb35c;--deep:#6b3216;box-sizing:border-box;pointer-events:auto;width:100%;text-align:center;text-shadow:0 1px 2px #000a;touch-action:manipulation}
#talk.alone{position:fixed;z-index:4;left:0;right:0;bottom:0;padding:64px max(16px,env(safe-area-inset-right)) max(12px,env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));background:linear-gradient(#12060400,#120604b8 64px,#120604eb 55%,#120604f5)}
#talk .tk-in{display:grid;gap:8px;justify-items:center;max-width:620px;margin:0 auto;animation:talkin .35s ease-out}
@keyframes talkin{from{opacity:0}}
#talk p{margin:0;text-wrap:pretty}
#talk .tk-ask{font-size:1.22em;line-height:1.28;text-wrap:balance}
#talk .tk-note{color:#ffe9c8;opacity:.8}
#talk .tk-cap{color:#ffd9a0;font-size:max(15px,.88em);min-height:1.4em;text-wrap:balance}
#talk .tk-said{display:flex;flex-direction:column-reverse;overflow:hidden;width:100%;max-height:min(26vh,8.4em);-webkit-mask:linear-gradient(#0000,#000 1.1em);mask:linear-gradient(#0000,#000 1.1em);font-size:1.12em;padding-top:.9em}
#talk .tk-said:empty,#talk .tk-said.tk-no{display:none}
#talk .tk-said i{font-style:normal;opacity:.5}
#talk button{font:inherit;color:inherit;text-shadow:inherit;border:0;cursor:pointer;touch-action:manipulation}
#talk [data-do]:focus-visible,#talkhelp :focus-visible{outline:2px solid #ffd9a0;outline-offset:2px}
#talk .tk-mic{position:relative;width:84px;height:84px;margin:30px 34px;padding:0;border-radius:50%;background:var(--deep);transition:background .4s}
#talk .tk-mic:active{background:var(--c)}
#talk .tk-mic .tk-ring{position:absolute;left:-34px;top:-34px;width:152px;height:152px;pointer-events:none;fill:none;stroke:var(--c);stroke-linejoin:round;overflow:visible}
#talk .tk-mic .tk-ic{position:absolute;inset:24px;width:36px;height:36px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;transition:opacity .25s,transform .25s}
#talk .tk-mic .tk-halt{opacity:0;transform:scale(.6)}
#talk.on .tk-mic .tk-halt{opacity:1;transform:none}#talk.on .tk-mic .tk-voice{opacity:0;transform:scale(.6)}
#talk .tk-row{display:flex;flex-wrap:wrap;justify-content:center;gap:4px 10px;width:100%}
#talk .tk-big{min-height:48px;padding:8px 22px;border-radius:4px;background:#3a1d10c9;transition:background .15s}
#talk .tk-big.tk-first{background:#b4541e}
#talk .tk-big[disabled]{opacity:.4;cursor:default}
@media (hover:hover){#talk .tk-big:not([disabled]):hover{background:#c9672b}}
#talk .tk-big:not([disabled]):active{background:#c9672b}
#talk .tk-row.tk-why{margin-top:-8px}#talk:not(.alone) .tk-row.tk-why{margin-top:-5px}
#talk .tk-big.tk-hot{background:#6e2417}
#talk .tk-link{min-height:44px;min-width:44px;padding:0 10px;background:none;font-size:max(15px,.86em);color:#ffe9c8;opacity:.82}
#talk .tk-link u{text-decoration:underline;text-decoration-color:#ffe9c859;text-decoration-thickness:1px;text-underline-offset:4px}
#talk .tk-link:hover,#talk .tk-link:active{opacity:1}
#talk .tk-text{box-sizing:border-box;cursor:pointer;width:100%;padding:6px 10px;background:none;text-align:center;font-size:1.12em!important;line-height:1.4;max-height:min(34vh,11em);overflow-y:auto;overscroll-behavior:contain;overflow-wrap:anywhere;touch-action:pan-y}
#talk .tk-text.tk-long{-webkit-mask:linear-gradient(#000 82%,#0004);mask:linear-gradient(#000 82%,#0004);padding-bottom:1.2em}#talk .tk-text span{white-space:nowrap}#talk .tk-text svg{width:17px;height:17px;margin-left:7px;vertical-align:-1px;fill:none;stroke:#ffd9a0;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;opacity:.8}
#talk textarea{display:block;box-sizing:border-box;width:100%;height:5.6em;margin:0;padding:10px 12px;resize:none;border:0;border-radius:4px;outline:0;background:#2a170dd9;box-shadow:inset 0 -2px var(--c);color:#fff6ea;caret-color:var(--c);font:inherit;font-size:max(17px,1.06em);line-height:1.4;text-align:left;overscroll-behavior:contain;-webkit-appearance:none;appearance:none;-webkit-user-select:text!important;user-select:text!important;-webkit-touch-callout:default!important;touch-action:pan-y;cursor:text}
#talk textarea::placeholder{color:#ffe9c880}
#talk textarea::selection{background:#b4541e;color:#fff6ea}
#talk .tk-tell{text-align:left;max-width:34em;display:grid;gap:.6em;max-height:min(46vh,16em);overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y}
#talk .tk-tell+.tk-row{margin-top:8px}#talk .tk-tell p:first-child{color:#ffd9a0}
#talk:not(.alone) .tk-in{gap:5px}#talk:not(.alone) .tk-said{max-height:4.5em}#talk:not(.alone) .tk-text{max-height:7.2em}#talk:not(.alone) .tk-mic{margin:27px 34px}
#talk.flat .tk-in{max-width:760px}
#talk.flat.alone{padding-top:40px;background:linear-gradient(#12060400,#120604c7 40px,#120604f5)}
#talk.flat .tk-in.tk-live{grid-template-columns:1fr 152px;gap:0 14px;align-items:center}
#talk.flat .tk-in.tk-live>*{grid-column:1}#talk.flat .tk-in.tk-live .tk-mic{margin:30px 34px;grid-column:2;grid-row:1/span 6}
#talk.flat .tk-live .tk-why{margin-top:0}#talk.flat .tk-said{max-height:5.6em}#talk.flat .tk-text{max-height:6em}#talk.flat textarea{height:4.4em}#talk.flat .tk-tell{max-height:44vh;font-size:.94em;max-width:44em}
#talk.nook .tk-in.tk-live{grid-template-columns:112px 1fr;gap:2px 6px;align-items:center}#talk.nook .tk-in.tk-live>*{grid-column:2}#talk.nook .tk-in.tk-live>:is(.tk-ask,.tk-note,.tk-said){grid-column:1/-1}
#talk.nook .tk-in.tk-live .tk-mic{grid-column:1;grid-row:4/span 3;width:72px;height:72px;margin:20px}#talk.nook .tk-ring{left:-29px;top:-29px;width:130px;height:130px}#talk.nook .tk-mic .tk-ic{inset:19px;width:34px;height:34px}
#talk.nook .tk-live .tk-ask{grid-row:1}#talk.nook .tk-live .tk-note{grid-row:2}#talk.nook .tk-live .tk-said{grid-row:3}#talk.nook .tk-live .tk-cap{grid-row:4}#talk.nook .tk-live .tk-row{grid-row:5}#talk.nook .tk-live .tk-why{grid-row:6}
#talk.nook .tk-ask{font-size:1.12em}#talk.nook .tk-said{max-height:3.8em}#talk.nook .tk-text{max-height:6.8em}#talk.nook .tk-link{padding:0 5px}#talk.nook .tk-big{padding:8px 15px}#talk.nook .tk-row{gap:4px 8px}#talk.nook .tk-tell{max-height:54vh;font-size:.94em}#talk.nook .tk-row.tk-why{margin-top:0}
#talk.sheet.alone{padding-top:14px;background:#120604f2;z-index:5}
#talk.kb.alone{padding-bottom:10px}
#talk.tight .tk-ask,#talk.tight .tk-note,#talk.tight .tk-cap,#talk.tight .tk-why{display:none}
#talk.tight .tk-in.tk-type{grid-template-columns:1fr auto;gap:6px 10px;max-width:none;align-items:stretch}#talk.tight textarea{height:100%;min-height:3.4em}#talk.tight .tk-row{flex-direction:column;flex-wrap:nowrap;width:auto}#talk.tight.alone{padding-top:8px}#talk.tight .tk-big{min-height:44px;padding:4px 16px}#talk.tight .tk-row .tk-link+.tk-link{display:none}
#talk.slim .tk-row .tk-link{display:none}#talk.tight.slim textarea{height:3.6em;min-height:0}
#talkback{position:fixed;inset:0;z-index:4;background:#12060480;touch-action:none}
#talkhelp{position:fixed;inset:0;z-index:9;box-sizing:border-box;display:grid;align-content:safe center;justify-items:center;gap:14px;overflow-y:auto;overscroll-behavior:contain;padding:max(20px,env(safe-area-inset-top)) max(22px,env(safe-area-inset-right)) max(20px,env(safe-area-inset-bottom)) max(22px,env(safe-area-inset-left));background:#120604;text-align:left;touch-action:pan-y}
#talkhelp section{display:grid;gap:14px;width:min(100%,33em)}#talkhelp p{margin:0}#talkhelp p:first-child{font-size:1.18em;color:#ffd9a0}#talkhelp strong{font-weight:600;color:#ffd9a0;white-space:nowrap}
#talkhelp div{display:flex;flex-wrap:wrap;gap:10px}
#talkhelp a,#talkhelp button{display:grid;place-items:center;box-sizing:border-box;min-height:48px;padding:8px 20px;border:0;border-radius:4px;background:#b4541e;color:#fff6ea;font:inherit;text-decoration:none;cursor:pointer;-webkit-user-drag:none}#talkhelp button{background:#3a1d10}
@media (max-height:450px){#talkhelp{font-size:16px}#talkhelp section{gap:9px}}
@media (prefers-reduced-motion:reduce){#talk *,#talk{animation:none!important;transition:none!important}}`;
const MIC = '<svg class="tk-ic tk-voice" viewBox="0 0 24 24" aria-hidden="true"><rect x="8.6" y="2.6" width="6.8" height="11.6" rx="3.4"/><path d="M5.2 11.2a6.8 6.8 0 0 0 13.6 0M12 18v3.4"/></svg><svg class="tk-ic tk-halt" viewBox="0 0 24 24" aria-hidden="true"><rect x="6.6" y="6.6" width="10.8" height="10.8" rx="2.4" fill="currentColor"/></svg>', PEN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1-4.6L16.4 4a2.1 2.1 0 0 1 3 0l.6.6a2.1 2.1 0 0 1 0 3L8.6 19z"/></svg>';
const ASK = { anger: 'What are you angry about?', sadness: 'What’s the sad thing?', fear: 'What are you afraid of?', embarrassment: 'What would you rather nobody had seen?', manifestation: 'What would you love to have happen?', gratitude: 'What are you glad about?' };
const TOLD = ['Your browser turns your voice into words. To do that it may send the sound to the company that makes it, such as Apple or Google.', 'The words themselves stay on this device. The game sends them nowhere, and you can delete them at any time.', 'Nothing listens unless the round button is on.'];
const CAP = {
  ready: 'Tap, and say it', asking: 'Your browser may ask you first', slow: 'If nothing happens, you can write it instead', on: 'Listening. Tap when you’re done', off: 'One moment',
  refused: 'This browser isn’t letting the game listen. Writing works just as well.', nomic: 'There’s no microphone to be found here. Writing works just as well.', network: 'Listening needs a connection, and there isn’t one just now. Writing works without.', cannot: 'This browser can’t listen. Writing works just as well.',
  nothing: 'No words arrived. Try once more, or write it.', silence: 'It was quiet for a while, so nothing is listening now. No hurry.', away: 'You were away, so the listening stopped.', full: 'That’s a whole page. Keep it, and there’s room for another.', cut: 'The listening stopped by itself. This is what arrived.', stay: 'This isn’t kept yet. Leave once more, and it’s gone.'
};
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// ==== the ear: one long listening made of as many recognisers as it takes
const Ear = () => { try { return self.SpeechRecognition ?? self.webkitSpeechRecognition ?? null; } catch { return null; } };
const mayListen = () => { if (!Ear()) return false; try { const P = document.permissionsPolicy ?? document.featurePolicy; if (P?.allowsFeature && !P.allowsFeature('microphone')) return false; } catch { } return true; };
const norm = t => t.toLowerCase().replace(/[^\p{L}\p{N}' ]+/gu, '').replace(/\s+/g, ' ').trim(), count = n => n ? n.split(' ').length : 0, CJK = /[\u3040-\u30ff\u3400-\u9fff]/;
const join = (a, b) => !a ? b : !b ? a : CJK.test(a.at(-1)) && CJK.test(b[0]) ? a + b : a + ' ' + b;
const large = t => t && t[0].toUpperCase() + t.slice(1), onto = (a, b, broken) => !b ? a : !a || /[.!?…。！？]$/.test(a) ? join(a, large(b)) : broken || CJK.test(b[0]) || /[,;:，]$/.test(a) ? join(a, b) : a + '. ' + large(b);   // more words after a look at what is there; broken: it stopped in the middle of a sentence
// Phones tell the same words twice: the last piece again, or everything so far with one more word. pieces: [{ text, sure, t, doubt }] -> { sure, rest }
export function glue(pieces) {
  const out = []; let all = '';
  for (const p of pieces) {
    const text = p.text.replace(/\s+/g, ' ').trim(), n = norm(text); if (!n) continue; const last = out.at(-1), near = last && (p.doubt || p.t - last.t < 1300), cjk = CJK.test(n);
    if (last && (n === last.n && (near || count(n) > 2) || n === all && count(n) > 2)) { last.sure ||= p.sure; continue; }   // said again word for word
    const more = (n0, w) => cjk ? n.startsWith(n0) && n.length > n0.length : n.startsWith(n0 + ' ') && (w > 1 || near); let cut = 0;
    if (last && more(last.n, count(last.n))) cut = cjk ? last.n.length : count(last.n); if (out.length > 1 && more(all, count(all))) cut = cjk ? all.length : count(all);
    const rest = cut ? (cjk ? text.slice(cut) : text.split(' ').slice(cut).join(' ')) : text; out.push({ text: rest, n: cut && last && !cjk && n.startsWith(last.n + ' ') ? n : norm(rest) || n, sure: p.sure, t: p.t }); all = norm(join(all, rest)).trim();
  }
  let sure = '', rest = ''; for (const p of out) if (p.sure && !rest) sure = join(sure, p.text); else rest = join(rest, p.text);
  return { sure, rest };
}
// on: { live() it hears, text({ sure, rest }), stir(k) somebody speaks, end(why) }. why: stopped refused nomic network cannot silence away full cut
function listen(on) {
  const slots = []; let rec = null, want = true, over = false, proven = false, quick = 0, thrown = 0, timer = 0, guard = 0, heard = performance.now(), lang = navigator.language || 'en-US';
  const now = () => performance.now(), all = () => glue(slots.flat()), any = () => slots.some(s => s.some(p => p.text.trim())), away = () => { if (document.hidden) finish('away'); }, gone = () => finish('away');
  function finish(why) {
    if (over) return; over = true; want = false; clearTimeout(timer); clearTimeout(guard); clearInterval(watch); document.removeEventListener('visibilitychange', away); removeEventListener('pagehide', gone);
    const r = rec; rec = null; if (r) { r.onstart = r.onaudiostart = r.onspeechstart = r.onsoundstart = r.onresult = r.onerror = r.onend = null; try { r.abort(); } catch { } } for (const s of slots) for (const p of s) p.sure = true; on.end(why, all().sure); }
  function next() {
    if (over || !want) return; const C = Ear(); if (!C) return finish('cannot'); const slot = [], born = now(); let r, trouble = null, done = false, live = false; slots.push(slot);
    const ended = () => {   // this recogniser is through: is that the end, or does another one go on?
      if (done || over) return; done = true; for (const p of slot) p.sure = true; if (rec === r) rec = null; if (!want) return finish('stopped');
      if (/not-allowed/.test(trouble)) return finish(any() || proven ? 'cut' : 'refused'); if (trouble === 'audio-capture') return finish(any() ? 'cut' : 'nomic'); if (trouble === 'network') return finish(any() ? 'cut' : 'network');
      if (trouble === 'language-not-supported') { if (/^en-US$/i.test(lang)) return finish('cannot'); lang = 'en-US'; } else if (live && !trouble) proven = true;
      quick = now() - born < 500 && !slot.length ? quick + 1 : 0; if (quick > 4) return finish(any() ? 'cut' : proven ? 'nothing' : 'cannot');   // it falls asleep the moment it wakes
      if (now() - heard > QUIET) return finish('silence'); on.text(all()); timer = setTimeout(next, 120 + 160 * quick); };
    try {
      r = rec = new C(); r.lang = lang; r.continuous = true; r.interimResults = true; try { r.maxAlternatives = 1; } catch { }
      r.onstart = r.onaudiostart = () => { if (over) return; live = true; on.live(); }; r.onspeechstart = r.onsoundstart = () => on.stir(.5);
      r.onresult = e => { if (over) return; live = true; const old = slot.slice(); slot.length = 0;   // the whole list is read again each time, so what the browser corrects or repeats never piles up
        for (let i = 0; i < e.results.length; i++) { const q = e.results[i], a = q?.[0]; if (!a) continue; slot.push({ text: String(a.transcript ?? ''), sure: !!q.isFinal, doubt: q.isFinal && a.confidence === 0, t: old[i]?.sure === !!q.isFinal ? old[i].t : now() }); }
        if (done) for (const p of slot) p.sure = true; heard = now(); proven = true; on.live(); on.stir(1); const g = all(); on.text(g); if (g.sure.length + g.rest.length >= LONG) finish('full'); };
      r.onerror = e => { trouble = e?.error || 'unknown'; setTimeout(ended, 700); };   // some never say that they have ended
      r.onend = ended; r.start(); thrown = 0;
    } catch (e) { rec = null; done = true; slots.pop(); if (/NotAllowed|Security/.test(e?.name)) return finish(any() ? 'cut' : 'refused'); if (++thrown > 3) return finish(any() ? 'cut' : 'cannot'); timer = setTimeout(next, 200 * thrown); }
  }
  const watch = setInterval(() => { if (now() - heard > QUIET * 1.5) finish('silence'); }, 5000); document.addEventListener('visibilitychange', away); addEventListener('pagehide', gone); next();
  return { get over() { return over; }, stop() { if (over || !want) return; want = false; if (!rec) return finish('stopped'); try { rec.stop(); } catch { return finish('stopped'); } guard = setTimeout(() => finish('stopped'), proven || any() ? 1500 : 500); },   // the last words may still be on their way
    drop() { on.end = () => { }; finish('dropped'); } };
}

export default function (G) {
  document.head.append(Object.assign(document.createElement('style'), { textContent: css }));
  const idOf = w => w === 'him' || w === 'her' ? w : (w?.id ?? G.me?.id ?? 'her'), touchy = () => { try { return matchMedia('(pointer: coarse)').matches; } catch { return false; } };

  // ==== the kept words
  const box = f => { try { return f(localStorage); } catch { return undefined; } }; let mem = { told: false, list: [] }, lasting = true;
  const read = () => { if (!lasting) return mem; const s = box(s => s.getItem(KEY) ?? ''); if (s === undefined) { lasting = false; return mem; } try { const o = s ? JSON.parse(s) : {}; mem = { told: !!o.told, list: Array.isArray(o.list) ? o.list.filter(e => e && typeof e.text === 'string' && Number.isFinite(e.t)) : [] }; } catch { mem = { told: false, list: [] }; } return mem; };
  const write = () => { lasting = box(s => (s.setItem(KEY, JSON.stringify(mem)), true)) === true; };   // a full or closed storage: from now on only as long as the page is open
  G.words = {
    list: id => read().list.filter(e => id == null || e.id === id).map(e => ({ ...e })),
    add(id, text, who) { text = String(text ?? '').trim().slice(0, LONG).trim(); if (!text) return null; const L = read().list, e = { t: max(Date.now(), (L.at(-1)?.t ?? 0) + 1), who: idOf(who), text, id: String(id ?? 'other') }; L.push(e); if (L.length > MOST) L.splice(0, L.length - MOST); write(); G.emit('words'); return { ...e }; },
    remove(id, t) { const m = read(), n = m.list.length; m.list = m.list.filter(e => !(e.t === t && (id == null || e.id === id))); if (m.list.length !== n) { write(); G.emit('words'); } return m.list.length !== n; },
    clear() { mem = { told: false, list: [] }; lasting = box(s => (s.removeItem(KEY), true)) === true; G.emit('words'); }
  };

  // ==== the game's own sound steps back while somebody speaks
  let loud = 0, lowered = false;
  const low = on => { if (on === lowered) return; lowered = on; try { const K = G.audio?.desk; if (!K?.main) return; const g = K.main.gain; if (on) loud ||= g.value; if (!loud) return; g.cancelScheduledValues(K.ctx.currentTime); g.setTargetAtTime(on ? loud * .1 : loud, K.ctx.currentTime, on ? .12 : .5); if (!on && K.ctx.state === 'interrupted' && !document.hidden) K.ctx.resume()?.catch?.(() => { }); } catch { } };

  // ==== the panel
  let keyed = false; addEventListener('keydown', () => { keyed = true; }, true); addEventListener('pointerdown', () => { keyed = false; }, true);   // only who works with the keys is shown where they are
  let now = null, barred = null;   // barred: why listening did not work earlier in this visit
  const home = () => { try { getSelection()?.removeAllRanges(); const a = document.activeElement; if (a && a !== document.body && a !== G.canvas) a.blur(); G.canvas.focus({ preventScroll: true }); if (scrollX || scrollY) scrollTo(0, 0); const d = document.scrollingElement; if (d?.scrollTop) d.scrollTop = 0; if (document.body.scrollTop) document.body.scrollTop = 0; } catch { } };
  const rgb = c => { if (Array.isArray(c)) return c.map(v => Math.round(min(1, max(0, v)) * 255)); const m = /^#?([\da-f]{6})/i.exec(c ?? ''); return m ? [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16)) : null; }, mix = (c, d, k) => `rgb(${c.map((v, i) => Math.round(v * k + d[i] * (1 - k)))})`;

  function panel(o) {
    const id = o.id ?? null, who = idOf(o.who), feel = G.feel?.by?.[id], C = rgb(o.colour) ?? rgb(feel?.colour) ?? [255, 179, 92], wave = feel?.wave ?? { n: 6, amp: .07, rate: 1.1, sharp: 0 }, least = max(1, o.min | 0), still = !!G.still, loose = o.keep === false, KEEP = loose ? 'That’s it' : 'Keep it';
    const el = document.createElement('div'), back = document.createElement('div'); el.id = 'talk'; el.dataset.scroll = ''; /* its long texts scroll by themselves: no flick begins here (input.js, mind.js) */ back.id = 'talkback'; el.setAttribute('role', 'group'); el.setAttribute('aria-label', 'Say it in your own words'); el.style.setProperty('--c', mix(C, [255, 240, 220], .86)); el.style.setProperty('--deep', mix(C, [18, 6, 4], .42));
    let view = '', text = '', how = 'voice', cap = '', ear = null, base = '', fresh = 0, energy = 0, t = 0, live = false, from = 'talk', heavy = null, finished = false, slowT = 0, ending = false, heavySaid = false, broken = false, warned = 0, resolve; const done = new Promise(r => resolve = r), $ = s => el.querySelector(s);

    // ---- where it stands
    const lay = () => { const w = el.clientWidth; const short = innerHeight < 480; el.classList.toggle('flat', w >= 540 && short); el.classList.toggle('nook', w < 540 && short && !el.classList.contains('sheet')); };
    const place = sheet => { const to = sheet ? document.body : o.host ?? document.body; el.classList.toggle('alone', to === document.body); el.classList.toggle('sheet', sheet); el.classList.remove('kb', 'tight', 'slim'); el.style.transform = el.style.maxHeight = ''; shift = 0; if (sheet) { if (!back.isConnected) document.body.append(back); } else back.remove(); if (el.parentNode !== to) to.append(el); lay(); };
    // The keyboard of a phone lies over the page without telling the layout: the sheet stands on its upper edge. Just before it comes up the field is lifted by a guess, or the phone would push the whole page up
    let shift = 0; const vv = self.visualViewport;
    let finger = -1e9;   // while a finger is on a button the panel stands still, or the tap would miss it
    const fit = () => { if (!vv || !el.classList.contains('sheet')) return; if (performance.now() - finger < 900) { clearTimeout(fitT); fitT = setTimeout(fit, 200); return; } const low_ = el.getBoundingClientRect().bottom + shift, up = max(0, Math.round(low_ - (vv.offsetTop + vv.height))); shift = up; el.style.transform = up ? `translateY(${-up}px)` : ''; el.style.maxHeight = vv.height + 'px'; el.classList.toggle('kb', up > 60); el.classList.toggle('tight', vv.height < 250); el.classList.toggle('slim', vv.height < 128); }; let fitT = 0;
    const lift = () => { if (!vv || shift) return; shift = Math.round(innerHeight * (innerWidth > innerHeight ? .56 : .46)); el.style.transform = `translateY(${-shift}px)`; el.classList.add('kb'); if (innerHeight - shift < 250) el.classList.add('tight'); clearTimeout(fitT); fitT = setTimeout(fit, 700); };

    // ---- what it shows
    const btn = (d, label, cls = 'tk-link') => `<button type="button" class="${cls}" data-do="${d}"${d === 'keep' && text.trim().length < least ? ' disabled' : ''}>${cls === 'tk-link' ? `<u>${label}</u>` : label}</button>`, WHY = '<div class="tk-row tk-why">' + btn('about', 'What happens with my words?') + '</div>';
    const head = () => `<p class="tk-ask">${esc(o.prompt ?? ASK[id] ?? 'Say it the way it comes')}</p>${o.note ? `<p class="tk-note">${esc(o.note)}</p>` : ''}`;
    const VIEWS = {
      talk: () => ['tk-live', head() + `<p class="tk-said tk-no"><span><b style="font-weight:inherit"></b> <i></i></span></p><button type="button" class="tk-mic" data-do="mic"><svg class="tk-ring" viewBox="-76 -76 152 152" aria-hidden="true"><path stroke-width="2.2"/><path stroke-width="1.2" opacity=".35"/></svg>${MIC}</button><p class="tk-cap" role="status"></p><div class="tk-row">${btn('write', 'Write instead')}${btn('no', 'Never mind')}</div>${WHY}`],
      review: () => ['', head() + `<div role="button" tabindex="0" class="tk-text${text.length > 240 ? ' tk-long' : ''}" data-do="write" aria-label="Correct it: ${esc(text)}">${esc(text).replace(/(\S{0,24})$/, `<span>$1${PEN}</span>`)}</div>${cap ? `<p class="tk-cap" role="status">${esc(CAP[cap])}</p>` : ''}<div class="tk-row">${btn('keep', KEEP, 'tk-big tk-first')}${btn('again', 'Again', 'tk-big')}${btn('no', 'Never mind', 'tk-big')}</div><div class="tk-row tk-why">${mayListen() && text.length < LONG - 40 ? btn('more', 'Say more') : ''}${btn('about', 'What happens with my words?')}</div>`],
      type: () => ['tk-type', head() + (cap ? `<p class="tk-cap" role="status">${esc(CAP[cap])}</p>` : '') + `<textarea maxlength="${LONG}" rows="3" autocomplete="off" autocapitalize="sentences" spellcheck="false" aria-label="${esc(o.prompt ?? ASK[id] ?? 'Your words')}" placeholder="In your own words"></textarea><div class="tk-row">${btn('keep', KEEP, 'tk-big tk-first')}${btn('no', 'Never mind')}${mayListen() ? btn('speak', barred ? 'Try speaking' : 'Speak instead') : ''}</div>${WHY}`],
      first: () => ['', `<div class="tk-tell"><p>One thing before the first time</p>${TOLD.map(p => `<p>${p}</p>`).join('')}</div><div class="tk-row">${btn('told', 'All right, listen', 'tk-big tk-first')}${btn('write', 'I’d rather write', 'tk-big')}</div><div class="tk-row">${btn('no', 'Never mind')}</div>`],
      about: () => { const n = G.words.list().length; return ['', `<div class="tk-tell"><p>What happens with my words?</p>${TOLD.map(p => `<p>${p}</p>`).join('')}${lasting ? '' : '<p>This browser doesn’t let the game keep anything, so they’re gone when the page closes.</p>'}</div><div class="tk-row">${btn('back', 'Back', 'tk-big tk-first')}${n ? btn('letgo', `Let all of it go (${n})`, 'tk-big') : ''}</div>`]; },
      sure: () => ['', `<p class="tk-ask">Everything the two of you have kept here, gone for good?</p><div class="tk-row">${btn('gone', 'Yes, let it go', 'tk-big tk-hot')}${btn('about2', 'No, keep it', 'tk-big')}</div>`],
      empty: () => ['', `<p class="tk-ask">It’s gone. Nothing is kept here any more.</p><div class="tk-row">${btn('back', 'Back', 'tk-big tk-first')}</div>`]
    };
    const cap_ = k => { const c = $('.tk-cap'); if (c && c.textContent !== CAP[k]) c.textContent = CAP[k]; };
    const write_ = g => { const p = $('.tk-said'); if (!p) return; const a = onto(base, g.sure, broken), s = p.querySelector('b'), r = p.querySelector('i'); if (!a) g.rest = large(g.rest); if (s.textContent !== a) s.textContent = a; if (r.textContent !== g.rest) r.textContent = g.rest; p.classList.toggle('tk-no', !a && !g.rest); };
    function show(v, k = '') {
      if (finished) return; const f = $('textarea'); if (f) text = f.value; view = v; cap = k; fresh = performance.now(); live = false; const [cls, html] = VIEWS[v](), had = el.contains(document.activeElement); if (had && v !== 'type') try { document.activeElement.blur(); } catch { }
      place(v === 'type' && touchy()); el.classList.remove('on'); el.innerHTML = `<div class="tk-in ${cls}">${html}</div>`; paths = null; ringed = '';
      if (v === 'talk') { base = text; cap_(k || 'ready'); $('.tk-mic').setAttribute('aria-label', 'Speak'); if (base) write_({ sure: '', rest: '' }); ring(0, true); }
      if (v === 'type') { const a = $('textarea'); a.value = text; if (!touchy() || /click|pointer|touch|key/.test(self.event?.type)) { if (touchy()) lift(); a.focus({ preventScroll: true }); a.setSelectionRange(text.length, text.length); a.scrollTop = 1e5; } } else if (!touchy()) { const b = $('.tk-mic,.tk-first') ?? $('button'); b?.focus({ preventScroll: true, focusVisible: keyed || G.raw?.device === 'pad' }); }
    }

    // ---- the living ring: the wave of the feeling itself, small while nobody speaks
    let paths = null, ringed = ''; const N = 176, dir = Array.from({ length: N }, (_, i) => [cos(i / N * 2 * PI), sin(i / N * 2 * PI), i / N * 2 * PI]);
    const curve = (R, k, p) => { let d = ''; for (const [x, y, a] of dir) { const w = wave.n * a + p, soft = sin(w), point = 1.27 - 2 * Math.abs(sin(w / 2 + .785)) ** .8, r = R + k * (soft + (point - soft) * wave.sharp * .85) * (.72 + .28 * sin(2 * a - p * .6)); d += `${d ? 'L' : 'M'}${(x * r).toFixed(1)} ${(y * r).toFixed(1)}`; } return d + 'Z'; };   // soft petals, or little flames with points
    function ring(dt, force) {
      if (view !== 'talk') return; paths ??= [...el.querySelectorAll('.tk-ring path')]; const on = live ? 1 : ear ? .35 : 0; energy += ((on ? .30 * on : 0) - energy) * (1 - exp(-1.5 * dt)); t += dt * (.8 + wave.rate * .9) * (.5 + energy); if (still) { const k = on ? 1 : 0; if (ringed === k && !force) return; ringed = k; paths[0].setAttribute('d', curve(k ? 55 : 50, k ? 4 : 0, 0)); paths[0].setAttribute('opacity', k ? 1 : .55); paths[1].setAttribute('d', curve(k ? 63 : 50, k ? 4 : 0, 2)); return; }
      if (!on && energy < .004 && !force) { if (ringed === 'rest') return; ringed = 'rest'; } else ringed = ''; const A = (4 + wave.amp * 70) * energy; paths[0].setAttribute('d', curve(50 + 7 * energy, A, t)); paths[0].setAttribute('opacity', (.5 + .5 * min(1, energy * 3)).toFixed(2)); paths[1].setAttribute('d', curve(50 + 16 * energy, A * 1.15, 2 - t * .8)); }

    // ---- listening
    function begin() {
      if (finished) return; warned = 0; if (ear) { ear.drop(); ear = null; } if (!mayListen()) { barred = 'cannot'; return show('type', 'cannot'); } if (view !== 'talk') show('talk'); base = text; how = 'voice'; clearTimeout(slowT); slowT = setTimeout(() => { if (ear && !live) cap_('slow'); }, 7000);
      cap_('asking'); el.classList.add('on'); $('.tk-mic').setAttribute('aria-label', 'Stop listening'); low(true); G.emit('talk', 'listen');
      let e = null, early = null; ending = false; e = listen({ live() { if (live) return; live = true; barred = null; energy = max(energy, .2); if (!ending) cap_('on'); }, stir(k) { energy = min(1, energy + .34 * k); }, text(g) { if (view === 'talk') write_(g); }, end(why, said) { if (e && ear === e) after(why, said); else early = [why, said]; } }); ear = e; if (early) after(...early); }
    function after(why, said) {
      ear = null; clearTimeout(slowT); low(false); G.emit('talk', 'still'); if (finished) return; text = onto(base, said, broken).slice(0, LONG); broken = !!text && why !== 'stopped'; const got = !!said;
      if (['refused', 'nomic', 'network', 'cannot'].includes(why)) { barred = why; return show('type', why); }
      if (text.trim()) show('review', why === 'stopped' ? got ? '' : 'nothing' : why === 'nothing' ? 'cut' : why); else show('talk', why === 'stopped' || why === 'cut' ? 'nothing' : why); }
    const halt = () => { if (!ear) return; ending = true; cap_('off'); live = false; ear.stop(); }, quit = () => { if (!ear) return; const e = ear; let said = ''; ear = null; clearTimeout(slowT); const w = $('.tk-said b')?.textContent ?? '', r = $('.tk-said i')?.textContent ?? ''; said = join(w, r); e.drop(); low(false); G.emit('talk', 'still'); text = said.trim().slice(0, LONG); };

    // ---- the end of it
    function end(out) {
      if (finished) return; finished = true; now = now === me ? null : now; clearTimeout(slowT); clearTimeout(fitT); if (ear) { ear.drop(); ear = null; G.emit('talk', 'still'); } low(false); for (const f of off) try { f(); } catch { } $('textarea')?.blur(); el.remove(); back.remove(); home(); G.emit('talk', 'close'); resolve(out); }
    async function leave(out) { const g = heavy ?? grave(text, id); if (g) { heavy = g; if (ear) quit(); el.style.visibility = 'hidden'; back.remove(); $('textarea')?.blur(); await help(g); } end(out); }
    function keep() {
      const f = $('textarea'); if (f) text = f.value; const said = text.trim().slice(0, LONG).trim(); if (said.length < least || finished || heavy) return; text = said; const g = heavy = grave(said, id); if (!loose) G.words.add(id, said, who); if (g) last = norm(said);
      const L = said.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [], real = CJK.test(said) ? said.length > 3 : new Set(L).size > 1 && said.length > 7, again_ = !loose && G.words.list(id).slice(0, -1).some(w => w.who === who && norm(w.text) === norm(said));   // a word or two, or the same once more: kept, but no relief
      if (!g && !loose && real && !again_ && G.feel?.by?.[id]) { const good = !HARD.includes(id), d = { [id]: good ? .10 : -.10 }; d[id === 'gratitude' || id === 'anger' || id === 'fear' ? 'manifestation' : 'gratitude'] = good ? .03 : .04; try { G.feel.change(relief(G.feel, d, who), { who, key: 'talk:' + id, why: how === 'voice' ? 'said out loud' : 'put into words' }); } catch (e) { console.error(e); } }
      leave(g ? { text: said, how, heavy: g } : { text: said, how }); }
    const guard = () => { if (finished || heavy || o.only) return false; const f = $('textarea'); if (f) text = f.value; if (!text.trim() && !$('.tk-said b')?.textContent && !$('.tk-said i')?.textContent) return false; if (warned) return performance.now() - warned < 600; warned = performance.now(); quit(); if (text.trim()) show('review', 'stay'); return !!text.trim(); };
    const DO = {
      mic() { if (ear) return halt(); if (!read().told) return show('first'); begin(); }, told() { read().told = true; write(); begin(); },
      write() { const typed = view !== 'review' && !text && !ear; quit(); if (typed || !text) how = 'typed'; show('type'); }, speak() { const f = $('textarea'); if (f) text = f.value.trim(); if (!read().told) return show('first'); show('talk'); begin(); },
      more() { if (!read().told) return show('first'); show('talk'); begin(); }, again() { if (grave(text, id)) heavySaid = true; text = ''; broken = false; if (how === 'typed' || !mayListen()) return show('type'); show('talk'); begin(); },
      keep, no() { const f = $('textarea'); if (f) text = f.value; if (ear) quit(); if (heavySaid) heavy ??= 'self'; leave(null); },
      about() { const f = $('textarea'); if (f) text = f.value; if (ear) quit(); from = view === 'type' ? 'type' : text.trim() ? 'review' : 'talk'; show('about'); }, back() { if (o.only) return end(null); show(from); }, letgo() { show('sure'); }, gone() { G.words.clear(); show('empty'); }, about2() { show('about'); }
    };
    const out = () => { if (view === 'about' || view === 'empty') DO.back(); else if (view === 'sure') DO.about2(); else if (view === 'type' && $('textarea').value.trim()) show('review'); else if (view === 'talk' && !text && !$('.tk-said b')?.textContent || view === 'first' || view === 'type') DO.no(); else if (ear) halt(); };
    el.addEventListener('click', e => { const b = e.target.closest?.('[data-do]'); if (!b || b.disabled || performance.now() - fresh < 260) return; DO[b.dataset.do]?.(); });
    el.addEventListener('input', () => { const f = $('textarea'), k = $('[data-do=keep]'); if (f && k) k.disabled = f.value.trim().length < least; if (f && !f.value) how = 'typed'; });
    // what is typed here is not for the game. Letting go of a key passes, or a walk that began before would never end
    el.addEventListener('keydown', e => { e.stopPropagation(); if (e.isComposing || e.keyCode === 229) return; if (e.key === 'Escape') { e.preventDefault(); if (!e.repeat) out(); } else if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && view === 'type') { e.preventDefault(); keep(); } else if (e.target.classList.contains('tk-text') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); if (!e.repeat) e.target.click(); } else if (e.repeat && (e.key === 'Enter' || e.key === ' ') && !e.target.closest('textarea')) e.preventDefault(); });
    for (const n of ['selectstart', 'contextmenu', 'dragstart']) el.addEventListener(n, e => { if (e.target.nodeName === 'TEXTAREA' || e.target.parentNode?.nodeName === 'TEXTAREA') e.stopPropagation(); });   // input.js forbids these on the whole page: here the caret, the magnifier and “Paste” have to work
    el.addEventListener('touchmove', e => { const s = e.target.closest?.('textarea,.tk-tell,.tk-text'); if (!s || s.scrollHeight <= s.clientHeight + 1) if (e.cancelable && s?.nodeName !== 'TEXTAREA') e.preventDefault(); }, { passive: false });
    el.addEventListener('pointerdown', () => { finger = performance.now(); }, true); for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, () => { finger = -1e9; }, true); el.addEventListener('focusin', e => { if (e.target.nodeName === 'TEXTAREA' && el.classList.contains('sheet')) { lift(); } }); el.addEventListener('focusout', () => { clearTimeout(fitT); fitT = setTimeout(fit, 350); });
    back.addEventListener('pointerdown', e => { e.preventDefault(); $('textarea')?.blur(); }); back.addEventListener('touchmove', e => e.preventDefault(), { passive: false });

    const off = []; let look = 0, up = 0, first = true; const hear = (s, ev, f) => { s.addEventListener(ev, f); off.push(() => s.removeEventListener(ev, f)); }; if (vv) for (const n of ['resize', 'scroll']) hear(vv, n, () => { clearTimeout(fitT); fit(); lay(); }); hear(self, 'resize', lay);
    if (self.ResizeObserver) { const ro = new ResizeObserver(lay); ro.observe(el); off.push(() => ro.disconnect()); }
    off.push(G.on('fight', s => { if (s === 'start') end(null); }), G.on('mind', (s, at) => { if (o.host && (s === 'open' || s === 'at' && id && at !== id)) end(null); }), G.addUpdate((dt, i) => {
      ring(min(.1, dt)); up += dt; if ((look += dt) > .25) { look = 0; if (!el.isConnected || o.host && !o.host.isConnected || G.mode === 'fight') return end(null); }
      const P = i?.press; if (!P?.size || up < .3 || document.getElementById('talkhelp') || performance.now() - fresh < 260) return; if (P.has('back')) return out();   // pad, or keys while the picture has the focus
      const B = [...el.querySelectorAll('[data-do]:not([disabled])')], a = B.indexOf(document.activeElement); if (P.has('up') || P.has('left')) B[(a < 0 ? 0 : a + B.length - 1) % B.length]?.focus({ preventScroll: true, focusVisible: true }); else if (P.has('down') || P.has('right')) B[(a + 1) % B.length]?.focus({ preventScroll: true, focusVisible: true }); else if (P.has('ok')) (B[a] ?? $('.tk-mic,.tk-first'))?.click(); }));
    const me = { end, done, guard }; if (o.only) show('about'); else { how = mayListen() && !barred ? 'voice' : 'typed'; show(how === 'voice' ? 'talk' : 'type', how === 'voice' ? '' : barred ?? 'cannot'); } return me;
  }

  // ==== when it is serious: plain words, no game, until somebody taps it away
  let last = '', asked = null;
  const help = kind => asked ??= new Promise(r => {
    const h = document.createElement('div'); h.id = 'talkhelp'; h.setAttribute('role', 'alertdialog'); h.setAttribute('aria-label', 'Please talk to somebody'); h.innerHTML = `<section><p>${kind === 'other' ? 'Nobody may hurt you. That’s more than a game can carry.' : 'That matters more than this game.'}</p><p>This is only a game, and it can’t help enough with ${kind === 'other' ? 'this' : 'that'}. Please talk to somebody now, a real person.</p><p>In the US, call or text <strong>988</strong>, at any hour. Anywhere else, <strong>findahelpline.com</strong> shows who is there for you.</p><p>If you’re in danger right now: <strong>911</strong>, or your local emergency number.</p><div><a href="tel:988">Call 988</a><a href="sms:988">Text 988</a><a href="https://findahelpline.com" target="_blank" rel="noopener noreferrer">findahelpline.com</a></div><div><button type="button">Close this</button></div></section>`;
    const t0 = performance.now(), shut = () => { if (performance.now() - t0 < 700) return; off(); h.remove(); asked = null; if (!now) home(); r(); }, off = G.addUpdate((dt, i) => { if (i?.press?.has('ok')) shut(); });
    h.querySelector('button').onclick = shut; h.addEventListener('keydown', e => { e.stopPropagation(); if (e.repeat) e.preventDefault(); }); h.addEventListener('dragstart', e => e.preventDefault()); document.body.append(h); if (!touchy()) h.querySelector('button').focus({ preventScroll: true });
  });

  // while it is open the game stands still: no demon, no story line, no steps. If somebody else (the mind, the exercise) holds the game already, that is enough
  const hold = async (use, alone) => { const lock = G.input?.lock; if (G.input) { G.input.lock = false; G.input.release?.(); } try { if (alone) G.ui?.hush?.(); if (G.interact && !G.interact.busy) { let out = null; await G.interact.run({ id: 'talk', use: async () => { out = await use(); } }); return out; } return await use(); } finally { if (G.input) G.input.lock = lock ?? true; } };
  let tail = null, held = 0; const open = o => tail = (async before => { if (G.mode === 'fight') return null; now?.end(null); if (held) await before; held++; let p = null; try { return await hold(() => { p = now = panel(o); G.emit('talk', 'open'); return p.done; }, !o.host); } catch (e) { console.error('talk', e); return null; } finally { held--; p?.end(null); low(false); } })(tail);

  const used = {}; const talk = (o = {}) => open(o);
  talk.answer = (id, text, who) => { const g = grave(text, id); if (g) { if (last !== norm(String(text)) && G.mode !== 'fight') hold(() => help(g)).catch(() => { }); last = ''; return HELP; } const k = id in ASK ? id : 'other'; try { return reply(k, text, idOf(who), used[k] ??= new Set(), max(0, G.words.list(k).length - 1)); } catch (e) { console.error(e); return 'Go on, if there’s more.'; } };
  talk.about = host => open({ host, only: true }); talk.close = () => now?.end(null); talk.guard = () => !!now?.guard();
  Object.defineProperties(talk, { open: { get: () => !!now || !!asked }, can: { get: mayListen } }); G.talk = talk;
}
