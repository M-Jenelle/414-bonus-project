// This shared setup runs before either game version loads.
// Store progress in this tab only, with a fresh store for every study launch.
const studyProgress = new Map();
const studyStorage = {
  get length() { return studyProgress.size; },
  key(index) { return [...studyProgress.keys()][index] ?? null; },
  getItem(key) { return studyProgress.get(String(key)) ?? null; },
  setItem(key, value) { studyProgress.set(String(key), String(value)); },
  removeItem(key) { studyProgress.delete(String(key)); },
  clear() { studyProgress.clear(); },
};
Object.defineProperty(window, "localStorage", { value: studyStorage });

// Preserve the games' random board generation, using a recorded starting seed.
const studySeed = new URLSearchParams(location.search).get("seed");
if (studySeed !== null && /^\d+$/.test(studySeed)) {
  let state = Number(studySeed) >>> 0;
  Math.random = () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let mixed = Math.imul(state ^ (state >>> 15), state | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}
