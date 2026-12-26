// The light road: play/lite/<same path>.glb for every model of the game, small enough for a phone. The full files are the source and stay as they are.
//   npm install, then  node pack.mjs            everything
//                      node pack.mjs trim him   the full file itself, without the points nobody can see (done once)
//                      node pack.mjs shell him  only these          PLAY=<folder> reads and writes another copy of play/
import { fileURLToPath } from 'node:url';
import { room, air } from './rooms.mjs';
import { sharp, fs } from './glb.mjs';
import { person, trim } from './people.mjs';
import { dog, demon, demons } from './beasts.mjs';
const play = process.env.PLAY ?? fileURLToPath(new URL('../play', import.meta.url)), out = play + '/lite', want = process.argv.slice(2), log = (...a) => console.log(...a);
const ROOMS = ['shell', 'living_n', 'living_s', 'movement', 'dining', 'kitchen', 'hall', 'bathroom', 'office', 'bedroom'], is = k => !want.length || want.includes(k);
if (want[0] === 'trim') { for (const id of want.slice(1)) await trim(id, play, log); process.exit(0); }   // rewrites the full file itself: only for a new one from the workshop
if (is('air')) air(play, out);
if (is('pictures')) { let n = 0, b = 0; const small = async (f, size, quality) => { fs.mkdirSync(`${out}/${f}`.replace(/\/[^/]*$/, ''), { recursive: true }); const i = await sharp(`${play}/${f}`).resize(size, size, { fit: 'inside', withoutEnlargement: true }).webp({ quality, alphaQuality: 90, smartSubsample: true, effort: 6 }).toFile(`${out}/${f}`); n++; b += i.size; };
  for (const f of fs.readdirSync(`${play}/house/art`)) if (f.endsWith('.webp')) await small('house/art/' + f, 416, 88); await small('house/planks.webp', 512, 84); log(`${n} pictures, ${b >> 10} KB`); }   // the real ones, only smaller
for (const id of ROOMS) if (is(id) || want.includes('rooms')) await room(id, play, out, log);
for (const id of ['him', 'her']) if (is(id)) await person(id, play, out, log);
if (is('dog')) await dog(play, out, log);
for (const id of demons(play)) if (is(id)) await demon(id, play, out, log);
