// Makes the raw material of both Rescue Rangers ports from the two NES ROMs and the recipe.
const KEEP = [];
for (let a = 0; a < 4; a++) for (let b = 4; b < 8; b++) KEEP.push([0, 1, 2, 3, 4, 5, 6, 7].filter((i) => i !== a && i !== b));

// a pattern table of the NES as 256 tiles of 64 colors
function tilesOf(chr, bank) {
  const out = new Uint8Array(256 * 64);
  for (let t = 0; t < 256; t++) for (let y = 0; y < 8; y++) {
    const at = bank * 4096 + t * 16 + y, low = chr[at], high = chr[at + 8];
    for (let x = 0; x < 8; x++) out[t * 64 + y * 8 + x] = (low >> (7 - x) & 1) | (high >> (7 - x) & 1) << 1;
  }
  return out;
}
class Bytes {
  constructor(size) { this.data = new Uint8Array(size); this.size = 0; }
  push(...values) { for (const v of values) this.data[this.size++] = v; }
  add(bytes) { this.data.set(bytes, this.size); this.size += bytes.length; }
  get all() { return this.data.subarray(0, this.size); }
}
function toGameBoy(chr, out) {
  for (let i = 0; i < chr.length; i += 16) for (let y = 0; y < 8; y++) out.push(chr[i + y], chr[i + y + 8]);
}
// scenery: every tile loses two rows and two columns, and is stored in the pieces that its places on the 8-dot grid need
function parts(chr, recipe, out, arts) {
  for (const { bank, cut, own } of recipe) {
    const tiles = tilesOf(chr, bank), art = new Uint8Array(256 * 36);
    for (let t = 0; t < 256; t++) {
      const rows = KEEP[parseInt(cut[t * 2], 16)], columns = KEEP[parseInt(cut[t * 2 + 1], 16)], drawn = own[t];
      for (let y = 0; y < 6; y++) for (let x = 0; x < 6; x++)
        art[t * 36 + y * 6 + x] = drawn ? +drawn[y * 6 + x] : tiles[t * 64 + rows[y] * 8 + columns[x]];
    }
    arts.set(bank, art);
    for (const [from, count, at] of [[0, 6, 0], [0, 2, 6], [2, 4, 0], [0, 4, 4], [4, 2, 0], [0, 6, 2]])
      for (let t = 0; t < 256; t++) {
        for (let y = 0; y < 6; y++) {
          let low = 0, high = 0;
          for (let x = 0; x < count; x++) {
            const c = art[t * 36 + y * 6 + from + x], bit = 7 - at - x;
            low |= (c & 1) << bit; high |= (c >> 1) << bit;
          }
          out.push(low, high);
        }
        out.push(0, 0, 0, 0);
      }
  }
}
// ---- figures ----
const O = 128, SIDE = 256, signed = (v) => v - (v > 127 ? 256 : 0);
// pieces of a picture: [y, x, tile, attributes]
function pictures1(prg) {
  const at = (a) => prg[5 * 16384 + a - 0x8000];
  return (f) => {
    const a = f < 256 ? at(0x9b82 + f) | at(0x9cae + f) << 8 : at(0x9c82 + f - 256) | at(0x9dae + f - 256) << 8;
    if (a < 0x8000 || a >= 0xbf00) return null;
    const n = at(a) + 1;
    if (n > 64) return null;
    return [0, 1].map((flip) => {
      const k = at(a + 1) + flip, o = at(0xb08e + k) | at(0xb145 + k) << 8, list = [];
      if (o >= 0x8000 && o < 0xbf00) for (let i = 0; i < n; i++) list.push([signed(at(o + i * 2)), signed(at(o + i * 2 + 1)), at(a + 2 + i * 2), at(a + 3 + i * 2)]);
      return list;
    });
  };
}
function pictures2(prg) {
  const at = (a) => prg[5 * 16384 + a - 0x8000], word = (a) => at(a) | at(a + 1) << 8;
  return (type, number) => {
    let a = word(word(0x8000 + 2 * type) + 2 * number);
    const list = [];
    for (;;) {
      let n = at(a++);
      if (!n) return list;
      const x = signed(at(a++)), y = signed(at(a++)), down = n & 128;
      n &= 127;
      for (let i = 0; i < n; i++) { list.push([y + (down ? 8 * i : 0), x + (down ? 0 : 8 * i), at(a), at(a + 1)]); a += 2; }
    }
  };
}
function canvas(list, tiles, lower = 0) {
  const out = new Uint8Array(SIDE * SIDE);
  for (const [y, x, t, a] of list.toReversed()) {
    const top = y + O + lower, left = x + O;
    if (top < 0 || left < 0 || top > SIDE - 8 || left > SIDE - 8) continue;
    for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
      const c = tiles[t * 64 + (a & 128 ? 7 - i : i) * 8 + (a & 64 ? 7 - j : j)];
      if (c) out[(top + i) * SIDE + left + j] = (a & 3) * 4 + c;
    }
  }
  return out;
}
// the picture without the lines that go
function shrink(picture, [rows, columns]) {
  const keep = (gone) => { const g = new Set(gone); return Array.from({ length: SIDE }, (_, i) => i).filter((i) => !g.has(i)); };
  const ys = keep(rows), xs = keep(columns), data = new Uint8Array(ys.length * xs.length);
  ys.forEach((y, i) => xs.forEach((x, j) => { data[i * xs.length + j] = picture[y * SIDE + x]; }));
  return { data, height: ys.length, width: xs.length };
}
// few squares of 8x8 over the dots of one palette: bands of 8 lines, in each band from the left
function cover({ data, height, width }, palette) {
  const dot = (y, x) => { const c = data[y * width + x]; return c && c >> 2 === palette; };
  let first = -1, last = -1, best = null;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) if (dot(y, x)) { if (first < 0) first = y; last = y; break; }
  if (first < 0) return [];
  for (let up = 0; up < 8; up++) {
    const found = [];
    for (let y = first - up; y <= last; y += 8) {
      let next = 0;
      for (let x = 0; x < width; x++) {
        if (x < next) continue;
        for (let i = Math.max(y, 0); i < Math.min(y + 8, height); i++) if (dot(i, x)) { found.push([y, x]); next = x + 8; break; }
      }
    }
    if (!best || found.length < best.length) best = found;
  }
  return best;
}
const flips = [0, 32, 64, 96];
function pack(tile, flip) {
  const out = new Uint8Array(16);
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    const c = tile[(flip & 64 ? 7 - y : y) * 8 + (flip & 32 ? 7 - x : x)];
    out[y * 2] |= (c & 1) << (7 - x); out[y * 2 + 1] |= (c >> 1) << (7 - x);
  }
  return out;
}
class Figure {
  constructor() { this.tiles = []; this.known = new Map(); }
  pieces(picture, [top, left]) {
    const list = [], { data, height, width } = picture;
    for (let p = 0; p < 4; p++) for (const [y, x] of cover(picture, p)) {
      const tile = new Uint8Array(64);
      for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) if (y + i >= 0 && y + i < height && x + j < width) {
        const c = data[(y + i) * width + x + j];
        if (c >> 2 === p) tile[i * 8 + j] = c & 3;
      }
      let number, flip;
      for (flip of flips) { number = this.known.get(pack(tile, flip).join()); if (number !== undefined) break; }
      if (number === undefined) { flip = 0; number = this.tiles.length; const t = pack(tile, 0); this.known.set(t.join(), number); this.tiles.push(t); }
      list.push([y - top, x - left, number, flip | p]);
    }
    return list;
  }
}
const mirror = (list) => list.map(([y, x, t, a]) => [y, -x - 8, t, a ^ 32]);
// a list of pieces: how many, where all of it is on the screen, the pieces
function writeList(out, list, [top, bottom]) {
  const ys = list.map((p) => signed(p[0] & 255)), xs = list.map((p) => signed(p[1] & 255));
  const low = Math.min(...ys), high = Math.max(...ys), left = Math.min(...xs), right = Math.max(...xs);
  out.push(list.length, ...(list.length ? [top + low, Math.max(0, bottom - high + low), 7 + left, Math.max(0, 167 - right + left)] : [0, 0, 0, 0]));
  for (const piece of list) out.push(...piece);
}
const ones = (v) => { let n = 0; for (; v; v &= v - 1) n++; return n; };
const weight = (tile) => { let n = 4; for (let y = 0; y < 16; y += 2) n += ones(tile[y] | tile[y + 1]); return n >> 3; };
function figures(chr, make, recipe, out) {
  const banks = new Map(), tilesAt = (b) => banks.get(b) ?? banks.set(b, tilesOf(chr, b)).get(b);
  const cuts = recipe.cuts;
  for (const entry of recipe.list) {
    const figure = new Figure();
    const [picture, bank, cut, other] = make(entry);
    const one = figure.pieces(shrink(canvas(picture[0], tilesAt(bank), picture.lower), cuts[cut]), cuts[cut][2]);
    const two = other < 0 ? mirror(one) : figure.pieces(shrink(canvas(picture[1].map(([y, x, t, a]) => [y, x, t, a ^ 64]), tilesAt(bank)), cuts[other]), cuts[other][2]);
    for (const t of figure.tiles) out.add(t);
    const limits = picture.lower ? [15, 158] : [16, 159];
    writeList(out, one, limits); writeList(out, two, limits);
    for (const t of figure.tiles) out.push(weight(t));
  }
}
// the console's own pictures at full size, with Game Boy Color attributes
function fullSize(prg, out) {
  const pictures = pictures1(prg), attributes = (a) => a & 3 | (a & 32 ? 128 : 0) | (a & 64 ? 32 : 0) | (a & 128 ? 64 : 0);
  for (const flip of [0, 1]) for (let f = 0; f < 300; f++) {
    const p = pictures(f);
    if (p) { out.push(p[flip].length); out.size += 2; for (const [y, x, t, a] of p[flip]) out.push(y, x, t, attributes(a ^ 64 * flip)); }
  }
}
// ---- program ----
// the length of each NES instruction, by its opcode
const LENGTH = (op) => (op & 31) === 0 && op !== 0x20 && op < 0x80 || (op & 15) === 8 || (op & 15) === 10 ? 1
  : op === 0x20 || (op & 15) >= 12 || (op & 31) === 25 ? 3 : 2;
// Every NES instruction becomes one of the Game Boy sequences listed for its opcode. L and H are its operand, X is an address in the finished ROM.
function program(prg, sequences, runs, out) {
  for (const [start, choices, addresses] of runs) {
    let at = start, x = 0;
    for (const choice of choices) {
      const op = prg[at], sequence = sequences[op.toString(16).padStart(2, "0")][parseInt(choice, 36)];
      for (let i = 0; i < sequence.length;) {
        const c = sequence[i];
        if (c === "L") { out.push(prg[at + 1]); i++; }
        else if (c === "H") { out.push(prg[at + 2] ^ 0xc0); i++; }
        else if (c === "X") { out.push(parseInt(addresses.substr(x, 2), 16)); x += 2; i++; }
        else { out.push(parseInt(sequence.substr(i, 2), 16)); i += 2; }
      }
      at += LENGTH(op);
    }
  }
}
export function material(roms, { art, sequences, code }) {
  const out = new Bytes(4 << 20);
  roms.forEach((rom, n) => {
    const prg = rom.subarray(16, 16 + 131072), chr = rom.subarray(16 + 131072), r = art[n];
    out.add(prg); toGameBoy(chr, out);
    program(prg, sequences, code[n], out);
    const arts = new Map();
    parts(chr, r.parts, out, arts);
    if (n === 0) { const p = pictures1(prg); figures(chr, ([f, b, c, o]) => [p(f), b, c, o], r.figures, out); fullSize(prg, out); }
    else {
      const p = pictures2(prg);
      figures(chr, ([type, number, b, c]) => [Object.assign([p(type, number)], { lower: 1 }), b, c, -1], r.figures, out);
      for (let t = 0; t < 8192; t++) { let w = 0; for (let y = 0; y < 8; y++) w += ones(chr[t * 16 + y] | chr[t * 16 + y + 8]); out.push(w >> 3); }
    }
  });
  return out.all;
}

// What the patch reads after the Game Boy games: roms holds the bytes of every ROM by its id
export async function prepare(roms) {
  const reply = await fetch(new URL("rangers.json", import.meta.url));
  if (!reply.ok) throw new Error("The converter did not download. Reload the page and try again.");
  return material([roms.rangers, roms.rangers2], await reply.json());
}
