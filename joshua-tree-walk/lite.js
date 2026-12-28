// Asked once, before anything else loads: is this a phone (or a machine that fell over last time)? Then the game takes the light road: the small models in lite/, plain shading, a small picture.
// #lite and #full in the address force one or the other.
const h = typeof location === 'object' ? location.hash : '', mark = 'desert-running', box = f => { try { return f(localStorage); } catch { return null; } };   // storage may be closed: private windows, a frame without an origin
export const fell = !!box(s => s.getItem(mark));   // the page was closed by the system in the middle of the game
export const LITE = /lite/.test(h) || !/full/.test(h) && typeof matchMedia === 'function' && (matchMedia('(pointer: coarse)').matches || fell);
export const running = on => box(s => on ? s.setItem(mark, '1') : s.removeItem(mark));

// What each road may spend. Every module that makes pictures, grids or crowds asks here
export const ROAD = LITE ? {
  lite: true, gap: 1000 / 30,   // milliseconds between two pictures: a phone stays cool at thirty a second and does not choke later
  // sharpness in device pixels per CSS pixel. The first is only for a phone that shows it has time to spare (game.js); 2 would take 6 MB more, and there are 3
  steps: [{ dpr: 1.75 }, { dpr: 1.5 }, { dpr: 1.25, glass: 512 }, { dpr: 1, glass: 512 }].map(s => ({ sun: 1024, glass: 600, tufts: 1, lod: .37, far: 1, pace: 6, rest: 3, ...s })), sharp: 1, start: 1, slow: 41, quick: 36,
  env: 64, tile: 256, ground: 512, dunes: 96, prints: 60, touch: 0, plants: { from: 1, far: 78, share: 3 }, glassFar: 4, hair: 2,
} : {
  lite: false, gap: 0,
  steps: [{ dpr: 1, sun: 4096, glass: 1100, tufts: 1, lod: 1, far: 1, pace: 2, rest: 1 }, { dpr: .86, sun: 4096, glass: 900, tufts: 1, lod: .85, far: 1, pace: 2, rest: 1 }, { dpr: .78, sun: 2048, glass: 720, tufts: .8, lod: .56, far: 1, pace: 3, rest: 1 }, { dpr: .64, sun: 2048, glass: 560, tufts: .55, lod: .55, far: .85, pace: 3, rest: 1 }, { dpr: .5, sun: 1024, glass: 420, tufts: .35, lod: .45, far: .7, pace: 4, rest: 2 }], sharp: 0, start: 0, slow: 23, quick: 17.6,
  env: 128, tile: 768, ground: 1024, dunes: 176, prints: 220, touch: 80, plants: { from: 0, far: 210, share: 1 }, glassFar: 0, hair: 1,
};
