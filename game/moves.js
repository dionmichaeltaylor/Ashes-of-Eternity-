// Real human movement, recorded from actors and fitted to every body in the game.
// Each clip holds how far every bone has turned from a T pose, so one clip works on any skeleton.
// Motion data: mocap.cs.cmu.edu, created with funding from NSF EIA-0196217.
import * as THREE from 'three';
const Q = () => new THREE.Quaternion(), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), q0 = Q(), q1 = Q(), q2 = Q(), v0 = V();
const NEXT = { upperarm_l: 'lowerarm_l', lowerarm_l: 'hand_l', upperarm_r: 'lowerarm_r', lowerarm_r: 'hand_r', thigh_l: 'calf_l', calf_l: 'foot_l', thigh_r: 'calf_r', calf_r: 'foot_r' };
export const Moves = {
  init(j, bin) {
    this.bones = j.bones; const n = this.n = j.bones.length, I = new Int16Array(bin), ix = this.ix = {}; j.bones.forEach((b, i) => ix[b] = i); this.dirs = j.dirs; this.clips = {}; this.flip = j.bones.map(b => ix[b.replace(/_[lr]$/, m => m === '_l' ? '_r' : '_l')]);
    for (const c of j.clips) { const w = n * 4 + 3, q = new Float32Array(c.n * n * 4), p = new Float32Array(c.n * 3); for (let f = 0; f < c.n; f++) { const o = c.off + f * w; for (let i = 0; i < n * 4; i++) q[f * n * 4 + i] = I[o + i] / 32000; for (let i = 0; i < 3; i++) p[f * 3 + i] = I[o + n * 4 + i] / 8000; } this.clips[c.name] = { ...c, q, p }; }
    const up = j.bones.map(b => /thigh|calf|foot|pelvis/.test(b) ? 0 : b === 'spine_01' ? .35 : b === 'spine_02' ? .7 : 1); this.upper = up; this.full = up.map(() => 1); this.mostly = up.map(u => Math.max(u, .45));
  }
};
/** The pose of one body while it is being worked out. */
export class Pose {
  constructor() { const n = Moves.n; this.q = new Float32Array(n * 4); this.p = new Float32Array(3); this.s = new Float32Array(n * 4); this.sp = new Float32Array(3); this.fade = 0; this.len = 1; for (let i = 0; i < n; i++) this.q[i * 4 + 3] = 1; this.p[1] = 1; }
  /** Mixes a clip in. f is a frame, w how much of it, mask which parts of the body, mir swaps left and right. */
  mix(name, f, w = 1, mask = Moves.full, mir = false) {
    const c = Moves.clips[name]; if (!c || w <= .001) return; const n = Moves.n, N = c.n; let a, b, k; if (c.loop) { f = (f % N + N) % N; a = Math.floor(f); k = f - a; if (a >= N) a = 0; b = (a + 1) % N; } else { f = Math.min(N - 1.001, Math.max(0, f)); a = Math.floor(f); k = f - a; b = a + 1; }
    const A = c.q, D = this.q, x = a * n * 4, y = b * n * 4, h = 1 - k;
    for (let i = 0; i < n; i++) { const m = w * mask[i]; if (m < .001) continue; const s = (mir ? Moves.flip[i] : i) * 4, d = i * 4; let X = A[x + s] * h + A[y + s] * k, Y = A[x + s + 1] * h + A[y + s + 1] * k, Z = A[x + s + 2] * h + A[y + s + 2] * k, W = A[x + s + 3] * h + A[y + s + 3] * k; if (mir) { Y = -Y; Z = -Z; } const g = D[d] * X + D[d + 1] * Y + D[d + 2] * Z + D[d + 3] * W < 0 ? -m : m, r = 1 - m; X = D[d] * r + X * g; Y = D[d + 1] * r + Y * g; Z = D[d + 2] * r + Z * g; W = D[d + 3] * r + W * g; const l = 1 / (Math.hypot(X, Y, Z, W) || 1); D[d] = X * l; D[d + 1] = Y * l; D[d + 2] = Z * l; D[d + 3] = W * l; }
    const m = w * mask[0], P = this.p; P[0] += ((c.p[a * 3] * h + c.p[b * 3] * k) * (mir ? -1 : 1) - P[0]) * m; P[1] += (c.p[a * 3 + 1] * h + c.p[b * 3 + 1] * k - P[1]) * m; P[2] += (c.p[a * 3 + 2] * h + c.p[b * 3 + 2] * k - P[2]) * m;
  }
  /** Turns a bone, and everything that hangs from it, around an axis of the whole body. */
  swing(list, axis, angle) { q0.setFromAxisAngle(axis, angle); const D = this.q; for (const i of list) { const d = i * 4; q1.set(D[d], D[d + 1], D[d + 2], D[d + 3]).premultiply(q0); D[d] = q1.x; D[d + 1] = q1.y; D[d + 2] = q1.z; D[d + 3] = q1.w; } }
  /** Remembers how the body stands now, so whatever comes next flows out of it. */
  hold(t) { this.s.set(this.last || this.q); this.sp.set(this.lastP || this.p); this.fade = this.len = t; }
  settle(dt) {
    if (this.fade > 0) { this.fade -= dt; const t = Math.max(0, this.fade / this.len), k = t * t * (3 - 2 * t), D = this.q, S = this.s; if (k > 0) { for (let d = 0; d < D.length; d += 4) { const g = D[d] * S[d] + D[d + 1] * S[d + 1] + D[d + 2] * S[d + 2] + D[d + 3] * S[d + 3] < 0 ? -k : k, r = 1 - k, X = D[d] * r + S[d] * g, Y = D[d + 1] * r + S[d + 1] * g, Z = D[d + 2] * r + S[d + 2] * g, W = D[d + 3] * r + S[d + 3] * g, l = 1 / (Math.hypot(X, Y, Z, W) || 1); D[d] = X * l; D[d + 1] = Y * l; D[d + 2] = Z * l; D[d + 3] = W * l; } for (let i = 0; i < 3; i++) this.p[i] += (this.sp[i] - this.p[i]) * k; } }
    (this.last ||= new Float32Array(this.q.length)).set(this.q); (this.lastP ||= new Float32Array(3)).set(this.p);
  }
}
/** Works out, once per model, how its bones line up with the recorded ones. */
export function fit(scene, rest, parentQ) {
  const F = [], at = n => scene.getObjectByName(n), kids = {}; let ok = 0;
  Moves.bones.forEach((name, i) => { const b = at(name); if (!b) return; ok++; const G = parentQ[name].clone().multiply(rest[name]); if (NEXT[name] && at(NEXT[name])) { const a = b.getWorldPosition(V()), c = at(NEXT[name]).getWorldPosition(V()).sub(a).normalize(); G.premultiply(q0.setFromUnitVectors(c, v0.fromArray(Moves.dirs[name]).normalize())); } F.push({ i, name, base: G, par: -1, pq: parentQ[name].clone() }); });
  if (!at('spine_01') || !at('upperarm_l')) return null;
  for (const f of F) { let p = at(f.name).parent; while (p && !F.some(o => o.name === p.name)) p = p.parent; f.par = p ? F.findIndex(o => o.name === p.name) : -1; }
  F.forEach((f, k) => { const l = [f.i]; F.forEach((o, j) => { let p = o.par; while (p >= 0) { if (p === k) { l.push(o.i); break; } p = F[p].par; } }); kids[f.name] = l; });
  const pel = at('pelvis'), hip = pel.getWorldPosition(V()).y; return { F, kids, hip, pelvis: pel.position.clone(), inv: parentQ.pelvis.clone().invert(), legs: !!at('thigh_l'), ws: 1 / (pel.parent.getWorldScale(V()).x || 1) };
}
/** Writes a finished pose into the bones of one body. */
export function write(fitted, pose, bones, G) {
  const D = pose.q; fitted.F.forEach((f, k) => { const d = f.i * 4, g = G[k] ||= Q(); g.set(D[d], D[d + 1], D[d + 2], D[d + 3]).multiply(f.base); q2.copy(f.par >= 0 ? G[f.par] : f.pq).invert(); bones[f.name].quaternion.copy(q2.multiply(g)); });
}
