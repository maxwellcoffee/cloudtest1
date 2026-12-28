// What the two of them feel: six levels for each, moved by what they do, and slowly going back to where they rest.
//   G.feel.list                 [{ id, name, colour [r,g,b] 0..1, wave { n waves round the ring, amp, rate, sharp 0 soft .. 1 jagged }, up: is it good when it rises? }]   G.feel.by[id]
//        .level(id, who = G.me) 0..1           .levels(who)  { id: 0..1 }           .rest[id]  where it goes back to
//        .change({ id: +-x }, { who = G.me | 'both', why, key, quiet })  returns what really changed. 'both': the one who acts all of it, the other half
//        .mood(who = G.me)      { colour, wave, energy 0..1, top: id }  smoothed: what the third eye and the tint show
//        .demon[id]             which feelings a head stands for { id: share }     .heads(id)  the heads that belong to a feeling
// Event 'feel' ({ who, by: { id: change }, why, key, quiet })   after each change that is worth showing
// Saved as G.state.feel { him: {...}, her: {...} } with the day.
const { min, max, exp, abs } = Math, sat = x => min(1, max(0, x));
const LIST = [
  { id: 'anger', name: 'Anger', colour: [1, .27, .10], wave: { n: 11, amp: .16, rate: 2.6, sharp: 1 }, up: false },
  { id: 'sadness', name: 'Sadness', colour: [.24, .50, .86], wave: { n: 3, amp: .11, rate: .45, sharp: 0 }, up: false },
  { id: 'fear', name: 'Fear', colour: [.60, .42, .95], wave: { n: 17, amp: .08, rate: 5, sharp: .6 }, up: false },
  { id: 'embarrassment', name: 'Embarrassment', colour: [.98, .45, .56], wave: { n: 6, amp: .09, rate: 1.7, sharp: .1 }, up: false },
  { id: 'manifestation', name: 'Manifestation', colour: [1, .78, .28], wave: { n: 8, amp: .07, rate: .9, sharp: .25 }, up: true },
  { id: 'gratitude', name: 'Gratitude', colour: [.44, .84, .52], wave: { n: 5, amp: .05, rate: .6, sharp: 0 }, up: true }];
const REST = { anger: .22, sadness: .27, fear: .26, embarrassment: .23, manifestation: .30, gratitude: .34 }, BACK = 210;   // seconds until about two thirds of a change have gone
const DEMON = { rage: { anger: 1 }, grief: { sadness: 1 }, numb: { sadness: .8 }, fear: { fear: 1 }, control: { fear: .6, anger: .5 }, shame: { embarrassment: 1 }, unworthy: { embarrassment: .7, manifestation: -.5 }, jealousy: { anger: .6, fear: .5 }, abandon: { sadness: .6, fear: .6 } };
// 'room:thing=choice' or 'room:thing': a anger, s sadness, f fear, e embarrassment, m manifestation, g gratitude, in hundredths
const DEEDS = {
  'bathroom:bath=dark': 'f12 s-4', 'bathroom:bath=hand': 'g15 f-10', 'bathroom:bath=candle': 'g8 f-8 a-4', 'bathroom:bath=flower': 'g10 s-5', 'bathroom:bath': 'a-8 f-6', 'bathroom:curtain': 'e-6', 'bathroom:scent': 'a-7 g6', 'bathroom:tap': 'a-6 e-4', 'bathroom:towel=flick': 'e7 a-5 g4', 'bathroom:towel=straight': 'f-4 m3', 'bathroom:towel': 'e-3', 'bathroom:washlet': 'e14',
  'bedroom:bed=rest': 'a-10 f-9 s4', 'bedroom:bed': 'f-7 a-5', 'bedroom:blinds': 's-4 m4', 'bedroom:clock=snooze': 'e9 a-3', 'bedroom:clock=off': 'a-5', 'bedroom:closet': 's10 g6', 'bedroom:drawing=night': 's7 f5', 'bedroom:drawing=see': 'g10 s4', 'bedroom:drawing=straight': 'f-4', 'bedroom:drawing': 'g8', 'bedroom:mirror=both': 'g12 e-6', 'bedroom:mirror=hair': 'e10', 'bedroom:mirror=kiss': 'g14 e4 s-6',
  'dining:candle=love': 'g15 s-6', 'dining:candle=release': 's-10 a-8 m8', 'dining:candle=quiet': 'f-9 a-6', 'dining:candle=out': 's6', 'dining:drawing=us': 'g12 e6', 'dining:drawing=demon': 'f-8 m8', 'dining:drawing=tree': 'm8 g5', 'dining:fan': 'a-6', 'dining:flowers=gift': 'g14 e4', 'dining:flowers': 'g8 s-5', 'dining:light': 'f-4', 'dining:silk=us': 'g10', 'dining:silk': 'm6', 'dining:tea': 'a-5 g6', 'dining:tea-ask=really': 's8 f-8 g12', 'dining:tea-ask=quiet': 'f5 g4',
  'hall:bells=both': 'g8 s-4', 'hall:bells': 'g5 f-3', 'hall:laundry=fold': 'g5 m3', 'hall:laundry=search': 'a11 e4', 'hall:laundry=ignore': 'e8', 'hall:light=on': 'f-6', 'hall:light=off': 'f10', 'hall:robe': 'f-6 g4', 'hall:scroll': 'm10 g4', 'hall:shell=worry': 'f-12 s4', 'hall:shell=light': 'm8 f-5', 'hall:shell=flower': 'g8',
  'kitchen:cook': 'm7 g7', 'kitchen:eat': 'g9 a-6', 'kitchen:fridge': 'e8', 'kitchen:honey=share': 'g12', 'kitchen:honey': 'g5 e7', 'kitchen:lamp': 'f-3', 'kitchen:sink': 'a-6 g3', 'kitchen:sweep=me': 'a10 m3', 'kitchen:sweep=other': 'e7 g4', 'kitchen:sweep=dance': 'g12 e5 a-8', 'kitchen:tea': 'a-5 g5', 'kitchen:water': 'g4 a-3',
  'living:autoharp': 'g7 s-4', 'living:bowls': 'f-9 a-7 m5', 'living:craft=unfinished': 'e9 m-4', 'living:craft': 'm9 g4', 'living:feel=heavy': 's10 f-5 g4', 'living:feel=light': 'g10 m6', 'living:feel=unsure': 'f6 e-4', 'living:feel': 'g4', 'living:sloth': 'g5 a-4', 'living:stove=lit': 'g8 f-6', 'living:stove=sit': 'g10 s-6', 'living:stove=log': 'a-6 m4', 'living:stove=out': 's4', 'living:synth=wild': 'a-12 e5 m5', 'living:synth=tender': 's7 g7', 'living:synth': 'm6 a5', 'living:tree': 'g7 m4', 'living:uke': 'g8 s-5',
  'living:cabinet': 'g6 s4', 'living:cards=give': 'g11 e4', 'living:cards=keep': 's7 f7', 'living:cards': 'm5', 'living:couch=lean': 'g13 f-9 s-5', 'living:couch=good': 'g14 e4', 'living:couch': 'a-5 g4', 'living:lapharp': 'f-7 g6', 'living:pillow=throw': 'a-14 e5', 'living:pillow': 'a-4', 'living:recliner=call': 'g8 f4', 'living:recliner': 'a-7', 'living:sheepskin': 'f-6 g4', 'living:blind=down': 'f5 s4', 'living:blind': 's-6 m4', 'living:porchlight=on': 'f-9', 'living:porchlight': 'f10',
  'movement:books': 'm9', 'movement:dancer=ask': 'g8 e9', 'movement:dancer': 'e6 g9 a-7', 'movement:lamp': 'g4', 'movement:mat': 'a-9 f-9', 'movement:silk=push': 'g9 f4', 'movement:silk=rest': 's-6 f-7', 'movement:silk': 'm6 f-3', 'movement:trampoline=other': 'g10', 'movement:trampoline': 's-9 a-9 e4',
  'office:forest': 'f-7 g5', 'office:fort=inside': 'f-12 g6', 'office:fort': 'g5', 'office:futons': 'g6', 'office:globe=on': 'm12', 'office:globe': 'm5', 'office:letter_end=bird': 's-8 m6', 'office:letter_end=kept': 's8 f4', 'office:letter': 's8 g8 a-6', 'office:nap': 'a-9 f-6', 'office:spin': 'e7 g5', 'office:window': 'm8 s-4',
  'porch:bench=love': 'g14 e4', 'porch:bench=quiet': 'f-9 g6', 'porch:bench': 'g7 a-5', 'porch:chime': 'g5 f-4', 'porch:pots': 'g6 m5', 'outside:tree': 'g8 m6 f-5', 'dog:pet': 'g12 s-8 f-5', 'dog:water': 'g7', 'dog:play': 'g9 a-9 s-6', 'dog:advice': 'm7 f-4' };
const KEY = { a: 'anger', s: 'sadness', f: 'fear', e: 'embarrassment', m: 'manifestation', g: 'gratitude' };
const parse = t => Object.fromEntries((t ?? '').split(' ').filter(Boolean).map(q => [KEY[q[0]], +q.slice(1) / 100]));

export default function (G) {
  G.state ??= { did: {}, healed: [], swords: [], bond: 0, ...(G.saved ?? {}) }; G.save ??= () => G.state;
  const S = G.state.feel ??= {}, by = Object.fromEntries(LIST.map(e => [e.id, e])), IDS = LIST.map(e => e.id), all = () => ({ ...REST });
  for (const k of ['him', 'her']) { const o = S[k] = { ...all(), ...(S[k] ?? {}) }; for (const id of IDS) o[id] = Number.isFinite(o[id]) ? sat(o[id]) : REST[id]; }
  const idOf = w => w === 'him' || w === 'her' ? w : (w ?? G.me).id, soft = {}, last = {};
  // the colour and the wave belong to whatever stands furthest above its place of rest; at rest it is a calm warm light
  const CALM = { colour: [1, .86, .62], wave: { n: 4, amp: .025, rate: .4, sharp: 0 } };
  function aim(k) {
    const L = S[k], w = {}; let sum = .10, top = null, most = .03; for (const id of IDS) { const x = max(0, L[id] - REST[id] - .015); w[id] = x ** 1.3 * 3; sum += w[id]; if (x > most) { most = x; top = id; } }
    const o = { colour: CALM.colour.map(v => v * .10 / sum), amp: CALM.wave.amp * .10 / sum, rate: CALM.wave.rate * .10 / sum, sharp: 0, n: by[top]?.wave.n ?? CALM.wave.n, energy: sat(most * 2.6), top };
    for (const id of IDS) { const q = w[id] / sum, e = by[id]; for (let i = 0; i < 3; i++) o.colour[i] += e.colour[i] * q; o.amp += e.wave.amp * q; o.rate += e.wave.rate * q; o.sharp += e.wave.sharp * q; } return o;
  }
  const feel = G.feel = { list: LIST, by, rest: REST, demon: DEMON, deeds: DEEDS,
    heads: id => Object.keys(DEMON).filter(d => (DEMON[d][id] ?? 0) > .45),
    level: (id, who) => S[idOf(who)][id], levels: who => ({ ...S[idOf(who)] }),
    of(key, choice) { return parse(DEEDS[`${key}=${choice}`] ?? DEEDS[key]); },   // what a deed will move, before it is done
    change(d, { who, why = '', key = '', quiet = false } = {}) {
      const both = who === 'both', k = idOf(both ? undefined : who), done = {}; const put = (k, f, out) => { for (const id in d) { if (!by[id]) continue; const was = S[k][id], to = sat(was + d[id] * f); S[k][id] = to; if (out && abs(to - was) > .004) out[id] = to - was; } };
      put(k, 1, done); if (both) put(k === 'him' ? 'her' : 'him', .5); last[k] = G.time; if (Object.keys(done).length) G.emit('feel', { who: G[k], by: done, why, key, quiet }); return done; },
    mood(who) { const k = idOf(who); return soft[k] ??= aim(k); } };
  G.addUpdate(dt => { for (const k of ['him', 'her']) { const L = S[k]; for (const id of IDS) L[id] += (REST[id] - L[id]) * (1 - exp(-dt / BACK)); const a = aim(k), s = soft[k] ??= a, q = 1 - exp(-1.6 * dt); for (const n of ['amp', 'rate', 'sharp', 'energy']) s[n] += (a[n] - s[n]) * q; for (let i = 0; i < 3; i++) s.colour[i] += (a.colour[i] - s.colour[i]) * q; s.n = a.n; s.top = a.top; s.wave = s; } });

  // ==== what moves them
  const again = {}; G.on('did', (id, ch) => { id = String(id); const key = ch == null ? id : `${id}=${ch}`, t = again[key] ?? -1e9; again[key] = G.time; const d = parse(DEEDS[key] ?? DEEDS[id]); if (!Object.keys(d).length) return; const k = G.time - t < 40 ? .3 : 1; for (const q in d) d[q] *= k; feel.change(d, { who: 'both', key }); });   // the same thing over and over does less
  const head = (d, k) => { const o = {}; for (const [id, q] of Object.entries(DEMON[d?.id ?? d] ?? {})) o[id] = q * k; return o; };
  let foe = null, hurt = 0;
  G.on('demon', (s, d) => { if (s === 'appear') feel.change(head(d, .16), { who: 'both', key: 'demon:' + d.id }); else if (s === 'greet') feel.change({ gratitude: .10 }, { who: 'both', key: 'demon:friend' }); });
  G.on('fight', (s, i) => {
    if (s === 'start') { foe = i?.demon?.id ?? i?.id ?? G.demons?.current?.id; hurt = 0; }
    else if (s === 'choice') { const own = i.kind === 'feel' ? head(foe, -.12) : i.kind === 'avoid' ? head(foe, .07) : { ...head(foe, .05), anger: .10 }; if (i.kind === 'feel') { own.gratitude = .08; own.manifestation = (own.manifestation ?? 0) + .06; } feel.change(own, { who: 'both', key: 'fight:' + i.kind }); }
    else if (s === 'hurt') { if (++hurt <= 5) feel.change({ fear: .03 }, { who: i?.who, key: 'fight:hurt', quiet: true }); }
    else if (s === 'healed') feel.change({ ...head(foe, -.22), manifestation: .16, gratitude: .16 }, { who: 'both', key: 'fight:healed' }); });
}
