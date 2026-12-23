// Shared ground: a height map that can be torn open, in tiles so only what you see is drawn.
import * as THREE from 'three';
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const hash = (x, z) => { let h = Math.imul(x | 0, 374761393) + Math.imul(z | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
export function noise(x, z) { const xi = Math.floor(x), zi = Math.floor(z); let fx = x - xi, fz = z - zi; fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz); return (hash(xi, zi) * (1 - fx) + hash(xi + 1, zi) * fx) * (1 - fz) + (hash(xi, zi + 1) * (1 - fx) + hash(xi + 1, zi + 1) * fx) * fz; }
export const fbm = (x, z, o = 4) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * noise(x, z); x = x * 2.03 + 17; z = z * 2.03 + 9; a *= .5; } return s; };
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

/** Shared by every tall object: whatever stands between the camera and the player dissolves. */
export const cut = { value: new THREE.Vector4(0, 0, -20, 4) };
export function cutaway(m, extra) {
  m.onBeforeCompile = s => {
    s.uniforms.uCut = cut; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 uCut;').replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      {vec3 vp=-vViewPosition;float L=length(uCut.xyz);vec3 D=uCut.xyz/L;float al=dot(vp,D),rr=length(vp-D*al);float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
      float k=(1.-smoothstep(uCut.w*.5,uCut.w,rr))*(1.-smoothstep(L-2.2,L-.7,al));k=max(k*.96,1.-smoothstep(6.,10.,-vp.z));if(n<k)discard;}`); extra?.(s);
  }; return m;
}
const C = 64;  // cells along one tile

export class Area {
  constructor(name, size, N) {
    this.name = name; this.size = size; this.N = N; this.step = size / (N - 1); this.group = new THREE.Group(); this.group.visible = false; this.cells = new Map(); this.trees = []; this.lamps = []; this.items = [];
    this.H = new Float32Array(N * N); this.soil = new Float32Array(N * N); this.path = new Float32Array(N * N); this.rock = new Float32Array(N * N); this.wind = { value: 0 }; this.focus = { value: new THREE.Vector2() }; this.hole = { value: new THREE.Vector4(0, -99, 0, 0) }; this.press = { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, -99, 0, 0)) };
  }
  height(x, z) { const N = this.N, u = clamp((x + this.size / 2) / this.step, 0, N - 1.001), v = clamp((z + this.size / 2) / this.step, 0, N - 1.001), i = u | 0, j = v | 0, f = u - i, g = v - j, H = this.H, k = j * N + i; return (H[k] * (1 - f) + H[k + 1] * f) * (1 - g) + (H[k + N] * (1 - f) + H[k + N + 1] * f) * g; }
  sample(a, x, z) { const N = this.N, i = clamp(Math.round((x + this.size / 2) / this.step), 0, N - 1), j = clamp(Math.round((z + this.size / 2) / this.step), 0, N - 1); return a[j * N + i]; }
  normal(x, z, out) { const e = .5; return out.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }

  // ---- things you bump into, kept in a grid so a big mob stays cheap
  collide(o) { const r = o.r + 1.3, a = Math.floor((o.x - r) / 4), b = Math.floor((o.x + r) / 4), c = Math.floor((o.z - r) / 4), d = Math.floor((o.z + r) / 4); for (let i = a; i <= b; i++) for (let j = c; j <= d; j++) { const k = i * 4096 + j; let l = this.cells.get(k); if (!l) this.cells.set(k, l = []); l.push(o); } o.alive = true; return o; }
  near(x, z) { return this.cells.get(Math.floor(x / 4) * 4096 + Math.floor(z / 4)) || Area.none; }
  resolve(p, r, slide = 0) { for (const t of this.near(p.x, p.z)) if (t.alive) { const x = p.x - t.x, z = p.z - t.z, l = Math.hypot(x, z), m = t.r + r; if (l < m && l > .001) { p.x += x / l * (m - l) + z / l * slide; p.z += z / l * (m - l) - x / l * slide; } } this.bounds(p, r); }
  hits(x, z, r = 0) { for (const t of this.near(x, z)) if (t.alive && !t.low && Math.hypot(t.x - x, t.z - z) < t.r + r) return t; return this.solid(x, z) ? this : null; }
  solid() { return false; }
  bounds() { }

  // ---- tiles
  layers(files, sets, o = {}) {
    const T = files.tex, m = new THREE.MeshStandardMaterial({ map: T[sets[0]], normalMap: T[sets[0] + '_n'], roughness: 1, envMapIntensity: o.env ?? 1 }), w = this.wet = { value: o.wet ?? 1 };
    m.onBeforeCompile = s => {
      sets.slice(1).forEach((n, i) => { s.uniforms['m' + (i + 1)] = { value: T[n] }; s.uniforms['n' + (i + 1)] = { value: T[n + '_n'] }; }); s.uniforms.uWet = w; s.uniforms.uPath = { value: o.path ?? 1 }; const sc = o.scale || [.22, .17, .2, .13];
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 mixing;varying vec4 vMix;varying vec3 vW;').replace('#include <uv_vertex>', 'vMix=mixing;vW=position;vMapUv=position.xz;vNormalMapUv=vMapUv;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec4 vMix;varying vec3 vW;uniform sampler2D m1,m2,m3,n1,n2,n3;uniform float uWet,uPath;
        float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*43.7);}
        float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
        float wet,wA,wB,wC,wD;vec2 uA,uB,uC,uD;`)
        .replace('#include <map_fragment>', `
        vec2 P=vW.xz;float big=vn(P*.11)*.6+vn(P*.47)*.4,mid=vn(P*1.7)*.6+vn(P*4.1)*.4;
        uA=P*${sc[0].toFixed(3)};uB=mat2(.8,.6,-.6,.8)*P*${sc[1].toFixed(3)};uC=mat2(.6,-.8,.8,.6)*P*${sc[2].toFixed(3)};uD=P*${sc[3].toFixed(3)};
        vec3 tA=texture2D(map,uA).rgb,tB=texture2D(m1,uB).rgb,tC=texture2D(m2,uC).rgb,tD=texture2D(m3,uD).rgb;
        float lA=dot(tA,vec3(.33)),lB=dot(tB,vec3(.33)),lC=dot(tC,vec3(.33)),lD=dot(tD,vec3(.33));
        float bare=smoothstep(.12,.88,max(vMix.x*1.1,vMix.y*1.5)+(mid-.5)*.38*step(.02,vMix.x+vMix.y));
        wB=smoothstep(.30,.74,big+(mid-.5)*.35);wA=1.-wB;wC=bare;wA*=1.-bare;wB*=1.-bare;wD=smoothstep(.25,.75,vMix.z+(mid-.5)*.4)*(1.-vMix.y);wA*=1.-wD;wB*=1.-wD;wC*=1.-wD;
        wA*=.12+lA*2.4;wB*=.12+lB*2.4;wC*=.12+lC*2.4;wD*=.12+lD*2.4;float sm=1./(wA+wB+wC+wD);wA*=sm;wB*=sm;wC*=sm;wD*=sm;
        vec3 c=tA*wA+tB*wB+tC*uPath*wC+tD*wD;c=mix(c,c*vec3(.42,.32,.27),clamp(vMix.y*1.3,0.,1.));
        {float lu=dot(c,vec3(.33));c=mix(c,c*c*(1./(lu+.02)),.35);c*=.55+1.25*lu;c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,.80);}c*=(.74+.5*big)*(.86+.28*mid);wet=clamp(max(smoothstep(.60,.80,vMix.x*.55+(1.-mid)*.42)*vMix.x*.8,vMix.w)*uWet*(1.-vMix.y),0.,1.);c*=1.-.5*wet;
        diffuseColor.rgb*=c;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.97,.46,wet);')
        .replace('#include <normal_fragment_maps>', `
        vec3 q=(texture2D(normalMap,uA).xyz*wA+texture2D(n1,uB).xyz*wB+texture2D(n2,uC).xyz*wC+texture2D(n3,uD).xyz*wD)*2.-1.;q.xy*=mix(1.55,.15,wet);
        vec3 TT=normalize((viewMatrix*vec4(1,0,0,0)).xyz),BB=normalize((viewMatrix*vec4(0,0,-1,0)).xyz);normal=normalize(TT*q.x+BB*q.y+normal*max(q.z,.3));`); o.patch?.(s);
    }; return m;
  }
  tiles(mat, skip) {
    const n = (this.N - 1) / C, idx = new Uint16Array(C * C * 6); for (let j = 0, k = 0; j < C; j++) for (let i = 0; i < C; i++) { const a = j * (C + 1) + i; idx[k++] = a; idx[k++] = a + C + 1; idx[k++] = a + 1; idx[k++] = a + 1; idx[k++] = a + C + 1; idx[k++] = a + C + 2; } const ix = new THREE.BufferAttribute(idx, 1); this.tn = n; this.tile = [];
    for (let b = 0; b < n; b++) for (let a = 0; a < n; a++) { const V = (C + 1) ** 2, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(V * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(V * 3), 3)); g.setAttribute('mixing', new THREE.BufferAttribute(new Uint8Array(V * 4), 4, true)); g.setIndex(ix); const m = new THREE.Mesh(g, mat); m.receiveShadow = true; this.tile.push(m); this.fillTile(a, b); if (!skip?.(a, b)) this.group.add(m); }
  }
  fillTile(a, b, r0 = 0, r1 = C, c0 = 0, c1 = C) {
    const part = r0 > 0 || r1 < C || c0 > 0 || c1 < C; if (part && (r1 < r0 || c1 < c0)) return;
    const m = this.tile[b * this.tn + a], g = m.geometry, p = g.attributes.position.array, q = g.attributes.normal.array, w = g.attributes.mixing.array, N = this.N, H = this.H, s = this.step, h2 = this.size / 2; let lo = 1e9, hi = -1e9;
    for (let j = r0; j <= r1; j++) for (let i = c0; i <= c1; i++) { const n = j * (C + 1) + i, I = a * C + i, J = b * C + j, k = J * N + I, y = H[k]; p[n * 3] = I * s - h2; p[n * 3 + 1] = y; p[n * 3 + 2] = J * s - h2; if (y < lo) lo = y; if (y > hi) hi = y; const x = H[J * N + Math.max(0, I - 1)] - H[J * N + Math.min(N - 1, I + 1)], z = H[Math.max(0, J - 1) * N + I] - H[Math.min(N - 1, J + 1) * N + I], l = 1 / Math.hypot(x, 2 * s, z); q[n * 3] = x * l; q[n * 3 + 1] = 2 * s * l; q[n * 3 + 2] = z * l; w[n * 4] = this.path[k] * 255; w[n * 4 + 1] = this.soil[k] * 255; w[n * 4 + 2] = this.rock[k] * 255; w[n * 4 + 3] = this.damp ? this.damp[k] * 255 : 0; }
    if (part) { const f = r0 * (C + 1), w2 = (r1 - r0 + 1) * (C + 1); for (const [q2, sz] of [['position', 3], ['normal', 3], ['mixing', 4]]) g.attributes[q2].addUpdateRange(f * sz, w2 * sz); const B = g.boundingSphere; if (B) B.radius = Math.max(B.radius, Math.hypot(C * s * .71, Math.max(Math.abs(hi - B.center.y), Math.abs(lo - B.center.y)) + 1)); }
    g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = g.attributes.mixing.needsUpdate = true; if (part) return; const c = C * s; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((a + .5) * c - h2, (lo + hi) / 2, (b + .5) * c - h2), Math.hypot(c * .71, (hi - lo) / 2 + 1));
  }
  /** Digs into the land, or raises it when the depth is negative. The change stays. */
  carve(cx, cz, radius, depth, rim = .2, cracks = 0) {
    const N = this.N, S = this.step, h2 = this.size / 2, reach = radius * (cracks ? 2.1 : 1.45), i0 = Math.max(1, Math.floor((cx - reach + h2) / S)), i1 = Math.min(N - 2, Math.ceil((cx + reach + h2) / S)), j0 = Math.max(1, Math.floor((cz - reach + h2) / S)), j1 = Math.min(N - 2, Math.ceil((cz + reach + h2) / S)); if (i1 <= i0 || j1 <= j0) return;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = i * S - h2, z = j * S - h2, dx = x - cx, dz = z - cz, d = Math.hypot(dx, dz), a = Math.atan2(dz, dx), k = j * N + i, e = d / (radius * (1 + .7 * (fbm(Math.cos(a) * 1.9 + 9, Math.sin(a) * 1.9 + 9, 3) - .47))); let y = this.H[k];
      if (e < 1) { const b = 1 - e; y -= depth * (.55 * Math.sqrt(b) + .45 * Math.floor(b * 4 + 1) / 4) * (.8 + .5 * noise(x * 1.7, z * 1.7)); } y += Math.abs(depth) * rim * Math.exp(-(((e - 1.13) / .17) ** 2)) * (.4 + noise(x * 1.3, z * 1.3)); let s = clamp((1.32 - e) * 2.4);
      if (cracks) for (let c = 0; c < 9; c++) { let da = a - c * .698 - Math.sin(c * 7.1) * .3 + .14 * Math.sin(d * 1.3 + c); da = Math.atan2(Math.sin(da), Math.cos(da)); if (e > .9 && Math.abs(da * d) < .42 && d < radius * (1.5 + .5 * Math.sin(c * 3.7))) { y -= cracks; s = Math.max(s, .8); } }
      const h0 = this.H0 ? this.H0[k] : 0; this.H[k] = Math.min(h0 + 2.6, Math.max(h0 - (this.deep ?? 3.2), y)); this.soil[k] = Math.max(this.soil[k], s);
    }
    this.touch(i0, j0, i1, j1);
  }
  /** A crack that can be opened and closed again. Returns a function that sets how far open it is. */
  trench(cx, cz, yaw, len, wid, depth) {
    const N = this.N, S = this.step, h2 = this.size / 2, R = len / 2 + 2, i0 = Math.max(1, Math.floor((cx - R + h2) / S)), i1 = Math.min(N - 2, Math.ceil((cx + R + h2) / S)), j0 = Math.max(1, Math.floor((cz - R + h2) / S)), j1 = Math.min(N - 2, Math.ceil((cz + R + h2) / S)), w = i1 - i0 + 1, h = j1 - j0 + 1, B = new Float32Array(w * h), K = new Float32Array(w * h), c = Math.sin(yaw), s = Math.cos(yaw);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const k = (j + j0) * N + i + i0, x = (i + i0) * S - h2 - cx, z = (j + j0) * S - h2 - cz, u = (x * c + z * s) / (len / 2), v = x * s - z * c + (noise(u * 3.1 + cx, 3) - .5) * 1.3, half = wid / 2 * Math.sqrt(Math.max(0, 1 - u * u)) * (.75 + .5 * noise(u * 5 + cz, 9)); B[j * w + i] = this.H[k]; K[j * w + i] = Math.abs(u) < 1 ? 1 - smooth(half * .72, half * 1.12 + .12, Math.abs(v)) : 0; }
    return (o, last) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const q = K[j * w + i]; if (q < .01) continue; const k = (j + j0) * N + i + i0; this.H[k] = B[j * w + i] - depth * q * o - (last ? .22 * q * noise(i, j) : 0); this.soil[k] = Math.max(this.soil[k], Math.min(1, q * 1.4)); } this.touch(i0, j0, i1, j1); };
  }
  scorch(cx, cz, r, k = 1) { const N = this.N, S = this.step, h2 = this.size / 2, i0 = Math.max(1, Math.floor((cx - r + h2) / S)), i1 = Math.min(N - 2, Math.ceil((cx + r + h2) / S)), j0 = Math.max(1, Math.floor((cz - r + h2) / S)), j1 = Math.min(N - 2, Math.ceil((cz + r + h2) / S)); if (i1 <= i0 || j1 <= j0) return; for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const d = Math.hypot(i * S - h2 - cx, j * S - h2 - cz) / r; if (d < 1) { const n = j * N + i; this.soil[n] = Math.max(this.soil[n], k * (1 - d * d)); } } this.touch(i0, j0, i1, j1); }
  patchMap() { }
  /** Notes which ground moved. The work is done once per frame, however many spells hit the same spot. */
  touch(i0, j0, i1, j1) { const D = this.dirt ||= []; for (const d of D) if (i0 <= d[2] + 6 && i1 >= d[0] - 6 && j0 <= d[3] + 6 && j1 >= d[1] - 6) { d[0] = Math.min(d[0], i0); d[1] = Math.min(d[1], j0); d[2] = Math.max(d[2], i1); d[3] = Math.max(d[3], j1); return; } D.push([i0, j0, i1, j1]); }
  flush(max = 2) {
    const D = this.dirt; if (!D || !this.tile) return; for (let n = 0; n < max && D.length; n++) { const [i0, j0, i1, j1] = D.shift(), t = v => clamp(Math.floor(v / C), 0, this.tn - 1); for (let b = t(j0 - 2); b <= t(j1 + 1); b++) for (let a = t(i0 - 2); a <= t(i1 + 1); a++) this.fillTile(a, b, Math.max(0, j0 - 1 - b * C), Math.min(C, j1 + 1 - b * C), Math.max(0, i0 - 1 - a * C), Math.min(C, i1 + 1 - a * C)); this.patchMap(i0, j0, i1, j1); }
  }
  update(dt, x, z) { this.flush(); this.wind.value += dt; this.focus.value.set(x, z); }
}
Area.none = [];

/** Collects simple shapes into one mesh, with texture coordinates taken from where each face points. */
export class Builder {
  constructor() { this.P = []; this.N = []; this.U = []; this.C = []; this.I = []; }
  add(geo, M, uv = .5, shade = 1) {
    const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position, a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), e = new THREE.Vector3(), V = [a, b, c], base = this.P.length / 3;
    for (let i = 0; i < p.count; i += 3) { V.forEach((v, k) => v.fromBufferAttribute(p, i + k).applyMatrix4(M)); n.copy(b).sub(a).cross(e.copy(c).sub(a)).normalize(); const x = Math.abs(n.x), y = Math.abs(n.y), z = Math.abs(n.z); for (const v of V) { this.P.push(v.x, v.y, v.z); this.N.push(n.x, n.y, n.z); y > x && y > z ? this.U.push(v.x * uv, v.z * uv) : x > z ? this.U.push(v.z * uv, v.y * uv) : this.U.push(v.x * uv, v.y * uv); this.C.push(shade, shade, shade); } } return this;
  }
  box(w, h, d, M, uv, shade, rough = 0, seed = 0, broken = 0) { const g = new THREE.BoxGeometry(w, h, d, Math.max(1, Math.round(w / .5)), Math.max(1, Math.round(h / .5)), Math.max(1, Math.round(d / .5))), p = g.attributes.position; if (rough || broken) for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const t = y / h + .5; if (broken) y = -h / 2 + (y + h / 2) * (1 - broken * t * noise((x + seed * 3.7) * .9 + 50, z * .9 + seed)); const k = seed * 9.1; x += (noise(y * 2.1 + k, z * 2.1 + x) - .5) * rough; z += (noise(x * 2.1 + k, y * 2.1 + z) - .5) * rough; y += t > .05 ? (noise(x * 2.3 + k, z * 2.3) - .5) * rough : 0; p.setXYZ(i, x, y, z); } return this.add(g, M, uv, shade); }
  /** The same shapes cut into squares of land, so only the ones you can see are drawn. */
  meshes(mat, size) { const G = new Map(); for (let t = 0; t < this.P.length; t += 9) { const k = Math.floor(this.P[t] / size) * 1000 + Math.floor(this.P[t + 2] / size); let b = G.get(k); if (!b) G.set(k, b = new Builder()); for (let i = 0; i < 9; i++) { b.P.push(this.P[t + i]); b.N.push(this.N[t + i]); b.C.push(this.C[t + i]); } const u = t / 3 * 2; for (let i = 0; i < 6; i++) b.U.push(this.U[u + i]); } return [...G.values()].map(b => b.mesh(mat)); }
  mesh(mat) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3)); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; return m; }
}
const _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
export const mat4 = (x, y, z, rx = 0, ry = 0, rz = 0, s = 1) => new THREE.Matrix4().compose(_p.set(x, y, z), _q.setFromEuler(_e.set(rx, ry, rz, 'YXZ')), _s.setScalar(s));
export const rockGeo = (k, d = 2) => { const g = new THREE.IcosahedronGeometry(1, d), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const n = (noise(v.x * 1.4 + k * 5 + 9, v.y * 1.4 + v.z * 1.9 + 9) - .5) * .95 + (noise(v.x * 3.7 + k + 30, v.z * 3.7 + v.y * 3 + 30) - .5) * .34; v.multiplyScalar(1 + n); p.setXYZ(i, v.x * 1.25, Math.max(v.y * .82, -.45), v.z); } g.computeVertexNormals(); return g; };
export function propMats(files) { const T = files.tex, mk = (n, c, o = {}) => cutaway(new THREE.MeshStandardMaterial({ map: T[n], normalMap: T[n + '_n'], color: c, roughness: .92, vertexColors: true, ...o })); return { brick: mk('brick', 0xb9b2a8), wood: mk('bark', 0x8d7a68), rock: mk('rock', 0xc4beb6), dark: mk('rock', 0x6a6468), thatch: mk('grass', 0xa08c66), stone: mk('crack', 0xa39d96) }; }
