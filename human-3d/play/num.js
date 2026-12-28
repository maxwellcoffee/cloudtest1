// The small sums everybody needs, and chance that comes out the same every time.
const { min, max, sin, cos, exp, atan2, imul } = Math;
export const mix = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => min(b, max(a, x)), sat = x => min(1, max(0, x)), wrap = a => atan2(sin(a), cos(a)), damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt));
export const soft = t => t * t * (3 - 2 * t), ease = t => soft(sat(t)), smooth = (a, b, x) => ease((x - a) / (b - a));
export const rng = s => () => { s = s + 0x6D2B79F5 | 0; let t = imul(s ^ s >>> 15, 1 | s); t = t + imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
