// Relief for a hard feeling, made for G.feel.change: relief(G.feel, { anger: -.1, gratitude: .04 }, who) -> what of it should really happen.
// Far up it works as given, near the place of rest less and less, and below .06 nothing goes: nobody talks a feeling out of themselves. What rises stays as it is.
const { min, max } = Math, LOW = .06;
export const relief = (F, d, who) => {
  const out = { ...d }; if (!F) return out; for (const id in d) { if (!(d[id] < 0) || F.by[id]?.up !== false) continue; const l = F.level(id, who); out[id] = -min(max(0, l - LOW), -d[id] * min(1, max(0, (l - .05) / .2))); } return out; };
