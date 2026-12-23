// Blood, fire, lightning, loose body parts and the Hollow Sun. Every pool has a fixed size, so a big fight never adds unlimited work.
import * as THREE from 'three';
const R = (a = 1, b) => b === undefined ? Math.random() * a : a + Math.random() * (b - a);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const _a = V(), _b = V(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), _s = V();

export class Effects {
  constructor(scene, world, files, q) {
    this.scene = scene; this.world = world; this.gore = 2; this.q = q; this.tex = files.tex;
    this.initSprites([480, 900, 1300][q]); this.initDrops([260, 520, 700][q]); this.initStains(files.tex.blood, 340); this.gibs = []; this.maxGibs = [40, 80, 120][q]; this.pumps = []; this.bolts = []; this.rocks = [];
    this.pieces = files.gore; this.soilMat = new THREE.MeshStandardMaterial({ map: files.tex.dirt, normalMap: files.tex.dirt_n, roughness: 1, color: 0xb59a86 });
    this.lights = (q ? [0, 1] : [0]).map(() => { const l = new THREE.PointLight(0xffffff, 0, 18, 1.8); scene.add(l); return { l, t: 0, d: 1, p: 0 }; });
    this.rockGeo = [0, 1, 2].map(k => { const g = new THREE.IcosahedronGeometry(1, 3), p = g.attributes.position; for (let i = 0; i < p.count; i++) { _a.fromBufferAttribute(p, i); const n = Math.sin(_a.x * 3.1 + k * 5) * Math.sin(_a.y * 2.7 + k) * Math.sin(_a.z * 3.3 - k) * .34 + Math.sin(_a.x * 7 + _a.z * 6 + k) * .07; _a.multiplyScalar(1 + n); p.setXYZ(i, _a.x * 1.2, _a.y * .85, _a.z); } g.computeVertexNormals(); return g; });
    this.stoneMat = new THREE.MeshStandardMaterial({ map: files.tex.rock, normalMap: files.tex.rock_n, roughness: .95, color: 0x9a948c });
  }

  // ---- soft sprites: fire, smoke, dust, embers
  initSprites(n) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.sA = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.sB = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.sC = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.sE = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); [this.sA, this.sB, this.sC, this.sE].forEach(a => a.setUsage(THREE.DynamicDrawUsage)); g.setAttribute('e', this.sE); g.setAttribute('a', this.sA); g.setAttribute('b', this.sB); g.setAttribute('c', this.sC);
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { fogC: { value: this.scene.fog.color }, smoke: { value: this.tex.smoke }, fire: { value: this.tex.explosion } },
      vertexShader: 'attribute vec4 a,b,c;attribute vec3 e;varying vec2 u;varying vec4 vb;varying vec4 vc;varying float d,z0;void main(){z0=mix(19.,3.,smoothstep(.3,.8,a.w));vec4 p=viewMatrix*vec4(a.xyz,1.);if(c.x<.5&&a.w<.7)p.y+=position.y*a.w*.45;if(c.x>1.5){vec2 w=(viewMatrix*vec4(e,0.)).xy;float s=length(w);vec2 q=s>.01?w/s:vec2(0.,1.);float L=1.+min(s*.75,9.);p.xy+=q*position.y*a.w*L+vec2(-q.y,q.x)*position.x*a.w*mix(1.,.5,min(s*.3,1.));}else{float r=c.w*6.283+b.w*c.y;mat2 m=mat2(cos(r),sin(r),-sin(r),cos(r));p.xy+=m*position.xy*a.w;}d=-p.z;u=position.xy;vb=b;vc=c;gl_Position=projectionMatrix*p;}',
      fragmentShader: `varying vec2 u;varying vec4 vb,vc;varying float d,z0;uniform vec3 fogC;uniform sampler2D smoke,fire;
      vec4 fr(sampler2D t,float f){f=clamp(f,0.,62.9);float a=floor(f),k=f-a;vec2 p=u*.47+.5;vec2 c0=vec2(mod(a,8.),floor(a/8.)),c1=vec2(mod(a+1.,8.),floor((a+1.)/8.));vec4 x=texture2D(t,vec2((c0.x+p.x)/8.,1.-(c0.y+1.-p.y)/8.)),y=texture2D(t,vec2((c1.x+p.x)/8.,1.-(c1.y+1.-p.y)/8.));return mix(x,y,k);}
      void main(){float r=length(u);if(r>1.)discard;float life=vb.w;vec3 col;float al;
      if(vc.x<.5){vec4 x=fr(fire,z0+life*(51.-z0));float a=x.a*smoothstep(1.,.62,life)*smoothstep(0.,.1,life+step(z0,4.))*smoothstep(1.,.72,r);vec3 c=pow(x.rgb,vec3(2.1));float h=1.-smoothstep(.45,.95,life);float lm=dot(c,vec3(.5,.35,.15));vec3 f3=mix(vec3(.55,.045,.004),vec3(1.5,.36,.035),smoothstep(.10,.55,lm));f3=mix(f3,vec3(2.3,1.15,.30),smoothstep(.55,1.,lm));if(vb.b>1.2)f3=f3.bgr*vec3(1.6,.9,.75);col=mix(vec3(.02),f3*vb.rgb,h)*a;al=a*(.86-.16*h);}
      else if(vc.x<1.5){vec4 x=fr(smoke,vc.w*18.+life*42.);float a=x.a*vc.z*smoothstep(0.,.12,life)*smoothstep(1.,.4,life);float l=dot(x.rgb,vec3(.33));col=mix(vb.rgb*(.35+1.5*l*l),fogC,1.-exp(-d*d*.00012))*a;al=a;}
      else{float g=exp(-r*r*6.)+exp(-r*r*40.)*1.6;vec3 h=vb.r>vb.b?mix(vec3(1.25,1.15,1.05),vec3(.95,.38,.16),smoothstep(0.,.8,life)):vec3(1.);float fl=.72+.28*sin(life*46.+vc.w*60.);col=vb.rgb*h*g*fl*smoothstep(1.,.5,life)*6.;al=0.;}
      gl_FragColor=vec4(col,al);}` });
    this.sprites = Array.from({ length: n }, () => ({ on: false, p: V(), v: V() })); this.sn = 0; const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 5; this.scene.add(mesh);
  }
  /** kind 0 fire, 1 smoke or dust, 2 glow */
  sprite(kind, p, v, size, grow, life, col, o = {}) {
    const s = this.sprites[this.sn = (this.sn + 1) % this.sprites.length]; s.on = true; s.kind = kind; s.p.copy(p); s.v.copy(v); s.size = size; s.grow = grow; s.life = life; s.t = 0; s.c = col; s.spin = o.spin ?? R(-.8, .8); s.al = o.alpha ?? .5; s.r = Math.random(); s.g = o.gravity ?? 0; s.drag = o.drag ?? 1; s.pull = o.pull ?? 0;
  }
  burstFire(p, r, n = 26) { for (let i = 0; i < n; i++) { _a.set(R(-1, 1), R(-.2, 1), R(-1, 1)).normalize(); this.sprite(0, _b.copy(p).addScaledVector(_a, r * .2), _a.clone().multiplyScalar(R(1, 5.5) * r * .5), r * R(.22, .5), r * .7, R(.35, .8), [1, 1, 1], { drag: 3 }); } for (let i = 0; i < n * .6; i++) { _a.set(R(-1, 1), R(.2, 1), R(-1, 1)); this.sprite(1, p, _a.clone().multiplyScalar(r * .8), r * .5, r * .9, R(1.2, 2.6), [.06, .052, .05], { alpha: .42, drag: 1.4, gravity: -.5 }); } this.embers(p, n, r * 3, [1, .42, .09]); }
  embers(p, n, sp, c, up = .6) { for (let i = 0; i < n; i++) { _a.set(R(-1, 1), R(0, 1) + up, R(-1, 1)).normalize().multiplyScalar(R(.3, 1) * sp); this.sprite(2, p, _a, R(.025, .07), 0, R(.5, 1.5), c, { gravity: 5, drag: .8 }); } }
  dust(p, n, r, c = [.13, .105, .085], a = .24) { for (let i = 0; i < n; i++) { _a.set(R(-1, 1), R(.1, .7), R(-1, 1)).multiplyScalar(r * 1.2); this.sprite(1, p, _a, r * R(.3, .6), r * .8, R(.8, 2), c, { alpha: a, drag: 2 }); } }

  // ---- blood
  initDrops(n) {
    const g = new THREE.SphereGeometry(1, 6, 5), m = new THREE.MeshStandardMaterial({ color: 0x5a0206, roughness: .16, metalness: 0 }); this.dropMesh = new THREE.InstancedMesh(g, m, n); this.dropMesh.frustumCulled = false; this.dropMesh.castShadow = false; this.dropMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.scene.add(this.dropMesh); this.drops = []; this.maxDrops = n;
  }
  spray(p, dir, n, speed, cone = .6) {
    if (!this.gore) return; if (this.gore === 1) n = Math.ceil(n / 3);
    for (let i = 0; i < n && this.drops.length < this.maxDrops; i++) { const v = _a.set(R(-1, 1), R(-1, 1), R(-1, 1)).normalize().multiplyScalar(cone).add(dir).normalize().multiplyScalar(speed * R(.25, 1)); this.drops.push({ p: p.clone().add(_b.set(R(-.04, .04), R(-.04, .04), R(-.04, .04))), v: v.clone(), s: .006 + .024 * Math.random() ** 2.4, t: 0 }); }
    for (let i = 0; i < Math.min(5, n / 9); i++) this.sprite(1, p, _b.copy(dir).multiplyScalar(speed * .22), .10, .55, R(.25, .5), [.085, .004, .005], { alpha: .15, drag: 3 });
  }
  /** Blood pumping from a wound in weakening beats. */
  pump(obj, dir, secs) { if (this.gore) { if (this.pumps.length > 14) this.pumps.shift(); this.pumps.push({ obj, dir, d: secs, t: 0, n: 0 }); } }
  initStains(tex, n) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 2, 1, 0, 3, 2]);
    this.iM = [0, 1, 2, 3].map(() => new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); this.iM.forEach((a, i) => g.setAttribute('i' + i, a));
    const m = new THREE.MeshStandardMaterial({ map: tex, transparent: true, depthWrite: false, roughness: .22, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 });
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 i0,i1,i2,i3;varying float vk;').replace('#include <uv_vertex>', 'vMapUv=(uv*.96+.02+i3.xy)/vec2(3.,2.);vk=i3.z;').replace('#include <beginnormal_vertex>', 'vec3 objectNormal=normalize(i1.xyz);').replace('#include <begin_vertex>', 'vec3 transformed=i0.xyz+i2.xyz*position.x*i0.w+cross(i1.xyz,i2.xyz)*position.z*i0.w*i1.w;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vk;').replace('#include <map_fragment>', 'vec4 tx=texture2D(map,vMapUv);if(vk>1.5){diffuseColor=vec4(vec3(.012),tx.a*.8);}else diffuseColor=vec4(tx.rgb*vec3(1.5,.7,.7),min(1.,tx.a*1.25)*vk);').replace('#include <roughnessmap_fragment>', 'float roughnessFactor=vk>1.5?1.:roughness;'); };
    this.stains = new THREE.Mesh(g, m); this.stains.frustumCulled = false; this.stains.receiveShadow = true; this.stains.renderOrder = 1; this.scene.add(this.stains); this.st = Array.from({ length: n }, () => ({ on: false, g: 1, size: 0 })); this.sti = 0; this.stainBudget = 0;
  }
  stain(x, z, size, burnt = false) {
    if (!burnt && !this.gore) return; const i = this.sti = (this.sti + 1) % this.st.length, y = this.world.height(x, z), n = this.world.normal(x, z, _a), t = _b.set(R(-1, 1), 0, R(-1, 1)); t.addScaledVector(n, -t.dot(n)).normalize();
    const k = Math.random() * 6 | 0; this.iM[0].setXYZW(i, x, y + .012 + Math.random() * .008, z, .01); this.iM[1].setXYZW(i, n.x, n.y, n.z, R(.7, 1.3)); this.iM[2].setXYZW(i, t.x, t.y, t.z, 0); this.iM[3].setXYZW(i, k % 3, k / 3 | 0, burnt ? 2 : .95, 0); this.iM.forEach(a => a.needsUpdate = true); return this.st[i] = { on: true, g: 0, size, i, x, z, id: this.sid = (this.sid || 0) + 1 };
  }

  /** Soaks a stain back into the ground. */
  unstain(s) { if (this.st[s.i] !== s || !s.on) return; s.on = false; this.iM[0].array[s.i * 4 + 3] = 0; this.iM[0].needsUpdate = true; }
  clear() { this.gibs.forEach(g => this.scene.remove(g.m)); this.gibs.length = 0; this.drops.length = 0; this.pumps.length = 0; this.bolts.forEach(b => this.scene.remove(b.m)); this.bolts.length = 0; this.st.forEach((s, i) => { s.on = false; this.iM[0].array[i * 4 + 3] = 0; }); this.iM[0].needsUpdate = true; this.sprites.forEach(s => s.on = false); }
  // ---- loose body parts, stones and trees share one simple physics
  piece(name) { return this.pieces[name]; }
  throwPiece(mesh, p, v, r, o = {}) {
    if (this.gibs.length >= this.maxGibs) this.dropGib(this.gibs.findIndex(g => !g.keep));
    mesh.position.copy(p); mesh.castShadow = true; this.scene.add(mesh); const g = { m: mesh, v: v.clone(), w: V(R(-1, 1), R(-1, 1), R(-1, 1)).multiplyScalar(o.spin ?? 9), r, t: 0, life: o.life ?? 26, bleed: o.bleed ?? 0, keep: o.keep, mass: o.mass ?? 1, flesh: o.flesh ?? true }; this.gibs.push(g); return g;
  }
  dropGib(i) { const g = this.gibs[i]; if (!g) return; this.scene.remove(g.m); if (g.m.userData.own) g.m.traverse(o => o.userData.own && o.geometry && o.geometry.dispose()); this.gibs.splice(i, 1); }
  chunks(p, dir, n, speed) {
    if (!this.gore) return; if (this.gore === 1) n = Math.ceil(n / 3); const names = ['SM_Chunk_Meat_A', 'SM_Chunk_Meat_B', 'SM_Chunk_Meat_C', 'SM_Chunk_Meat_D', 'SM_Bone_Shard_A', 'SM_Bone_Shard_B', 'SM_Chunk_Ribs', 'SM_Chunk_Entrails'];
    for (let i = 0; i < n; i++) { const m = this.piece(names[Math.random() * names.length | 0]).clone(); m.scale.setScalar(R(.7, 1.35)); m.quaternion.random(); _a.set(R(-1, 1), R(-.1, 1.2), R(-1, 1)).normalize().multiplyScalar(.9).add(dir).normalize().multiplyScalar(speed * R(.4, 1)); this.throwPiece(m, _b.copy(p).add(_s.set(R(-.1, .1), R(-.1, .1), R(-.1, .1))), _a, .05, { bleed: .5, spin: 14 }); }
  }
  rock(p, v, size, soil = false, life = 14) { const m = new THREE.Mesh(this.rockGeo[Math.random() * 3 | 0], soil ? this.soilMat : this.stoneMat); m.scale.setScalar(size); m.quaternion.random(); m.receiveShadow = true; return this.throwPiece(m, p, v, size * .75, { life, flesh: false, mass: 3 }); }

  // ---- lightning
  bolt(a, b, w = .05, life = .32) {
    const n = 18, g = new THREE.BufferGeometry(), pts = []; const L = a.distanceTo(b); for (let i = 0; i <= n; i++) { const t = i / n, s = Math.sin(t * 3.14159) * L * .07; pts.push(a.clone().lerp(b, t).add(_a.set(R(-s, s), R(-s, s), R(-s, s)))); }
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array((n + 1) * 6), 3)); const I = []; for (let i = 0; i < n; i++) { const k = i * 2; I.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } g.setIndex(I);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(3.4, 5.2, 9), transparent: true, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); m.frustumCulled = false; this.scene.add(m); this.bolts.push({ m, pts, w, t: 0, life });
  }
  flash(p, col, power, dist, secs) { const s = this.lights.reduce((x, y) => (y.p * (1 - y.t / y.d) < x.p * (1 - x.t / x.d) ? y : x)); s.l.position.copy(p); s.l.color.set(col); s.l.distance = dist; s.p = power; s.t = 0; s.d = secs; return s; }

  update(dt, cam, hole) {
    // sprites
    for (let i = 0; i < this.sprites.length; i++) { const s = this.sprites[i]; if (!s.on) { this.sA.array[i * 4 + 3] = 0; continue; } s.t += dt; if (s.t >= s.life) { s.on = false; this.sA.array[i * 4 + 3] = 0; continue; } const d = Math.exp(-s.drag * dt); s.v.multiplyScalar(d); s.v.y -= s.g * dt; if (s.kind === 2 && s.life > .45) { const w = dt * 7 * s.t; s.v.x += Math.sin(s.p.y * 3.1 + s.r * 40 + s.t * 7) * w; s.v.z += Math.cos(s.p.x * 2.7 + s.r * 70 + s.t * 6) * w; } if (hole && hole.w > 0) { _a.copy(hole.p).sub(s.p); const l = _a.length(); if (l < 16) s.v.addScaledVector(_a.normalize(), hole.w * dt * 34 / (1 + l * .35)); if (l < hole.r) s.on = false; } s.p.addScaledVector(s.v, dt); this.sA.setXYZW(i, s.p.x, s.p.y, s.p.z, s.size + s.grow * Math.sqrt(s.t / s.life)); this.sB.setXYZW(i, s.c[0], s.c[1], s.c[2], s.t / s.life); this.sC.setXYZW(i, s.kind, s.spin, s.al, s.r); this.sE.setXYZ(i, s.v.x, s.v.y, s.v.z); }
    this.sE.needsUpdate = this.sA.needsUpdate = this.sB.needsUpdate = this.sC.needsUpdate = true;
    // drops
    this.stainBudget = Math.min(6, this.stainBudget + dt * 26); let c = 0; const F = _s;
    for (let i = this.drops.length - 1; i >= 0; i--) { const d = this.drops[i]; d.t += dt; d.v.y -= 9.8 * dt; if (hole && hole.w > 0) { _a.copy(hole.p).sub(d.p); const l = _a.length(); if (l < 14) d.v.addScaledVector(_a.normalize(), hole.w * dt * 40 / (1 + l * .3)); if (l < hole.r) d.t = 9; } d.p.addScaledVector(d.v, dt); const y = this.world.height(d.p.x, d.p.z); if (d.p.y < y) { if (this.stainBudget > 1 && d.s > .010) { this.stainBudget--; this.stain(d.p.x, d.p.z, .10 + d.s * 13); } d.t = 9; } if (d.t > 3) { this.drops[i] = this.drops[this.drops.length - 1]; this.drops.pop(); } }
    for (const d of this.drops) { const l = d.v.length(); _q.setFromUnitVectors(_b.set(0, 1, 0), _a.copy(d.v).multiplyScalar(1 / (l + 1e-5))); _m.compose(d.p, _q, F.set(d.s * .82, d.s * (1 + l * .72), d.s * .82)); this.dropMesh.setMatrixAt(c++, _m); } this.dropMesh.count = c; this.dropMesh.instanceMatrix.needsUpdate = true;
    // stains spread out
    let ch = false; for (let i = 0; i < this.st.length; i++) { const s = this.st[i]; if (s.on && s.g < 1) { s.g = Math.min(1, s.g + dt * 2.2); this.iM[0].array[i * 4 + 3] = s.size * (1 - (1 - s.g) ** 2); ch = true; } } if (ch) this.iM[0].needsUpdate = true;
    for (let i = this.pumps.length - 1; i >= 0; i--) { const p = this.pumps[i]; p.t += dt; if (p.t > p.d || !p.obj.parent) { this.pumps.splice(i, 1); continue; } if (p.t > p.n) { const k = 1 - p.t / p.d; p.n = p.t + .28 + .3 * (1 - k); p.obj.getWorldPosition(_a); p.obj.getWorldQuaternion(_q); const v = p.dir.clone().applyQuaternion(_q); this.spray(_a.clone(), v, 5 + 16 * k, 1 + 3.4 * k, .22); } }
    // pieces
    for (let i = this.gibs.length - 1; i >= 0; i--) {
      const g = this.gibs[i], p = g.m.position; g.t += dt; let held = false;
      if (hole && hole.w > 0) { _a.copy(hole.p).sub(p); const l = _a.length(); if (l < hole.reach) { held = l < hole.reach * .75; _a.normalize(); g.v.addScaledVector(_a, hole.w * dt * (52 / (1 + l * .16)) / Math.sqrt(g.mass)); _b.set(-_a.z, .05, _a.x); g.v.addScaledVector(_b, hole.w * dt * 13); g.v.multiplyScalar(Math.exp(-dt * .9)); g.rest = false; } if (l < hole.r * 1.05 && !g.keep) { hole.eaten = (hole.eaten || 0) + 1; this.dropGib(i); continue; } }
      if (g.rest) { if (g.t > g.life) { p.y -= dt * .12; if (g.t > g.life + 3) this.dropGib(i); } continue; }
      g.v.y -= 9.8 * dt * (held ? .25 : 1); p.addScaledVector(g.v, dt); const w = g.w.length(); if (w > .01) g.m.quaternion.premultiply(_q.setFromAxisAngle(_a.copy(g.w).multiplyScalar(1 / w), w * dt));
      if (g.bleed > 0) { g.bleed -= dt; if (Math.random() < dt * 40) this.spray(p, _a.set(0, .3, 0), 2, 1.2, 1); }
      if (g.v.lengthSq() > 1 && this.world.solid(p.x, p.z) && p.y < 3) { p.x -= g.v.x * dt * 1.5; p.z -= g.v.z * dt * 1.5; g.v.x *= -.3; g.v.z *= -.3; } const y = this.world.height(p.x, p.z) + g.r * .6; if (p.y < y) { p.y = y; const hit = -g.v.y; if (hit > 0) { if (hit > 1.4 && g.flesh) { this.stain(p.x, p.z, .16 + g.r * R(1, 3)); this.onThud?.(p, hit, g); } else if (hit > 2) this.onThud?.(p, hit, g); g.v.y = hit > 1 ? hit * .28 : 0; g.v.x *= .62; g.v.z *= .62; g.w.multiplyScalar(.55); } if (g.v.lengthSq() < .06) { g.rest = true; g.t = Math.max(g.t, g.life - 14); } }
    }
    for (let i = this.bolts.length - 1; i >= 0; i--) { const b = this.bolts[i]; b.t += dt; if (b.t > b.life) { this.scene.remove(b.m); b.m.geometry.dispose(); b.m.material.dispose(); this.bolts.splice(i, 1); continue; } const k = (1 - b.t / b.life) * (Math.random() < .25 ? .3 : 1), p = b.m.geometry.attributes.position; b.pts.forEach((q, j) => { const n = b.pts[Math.min(j + 1, b.pts.length - 1)], o = b.pts[Math.max(j - 1, 0)]; _a.copy(n).sub(o).cross(_b.copy(cam.position).sub(q)).normalize().multiplyScalar(b.w * k); p.setXYZ(j * 2, q.x + _a.x, q.y + _a.y, q.z + _a.z); p.setXYZ(j * 2 + 1, q.x - _a.x, q.y - _a.y, q.z - _a.z); }); p.needsUpdate = true; }
    for (const s of this.lights) { s.t += dt; s.l.intensity = s.t < s.d ? s.p * (1 - s.t / s.d) ** 1.5 : 0; }
  }
}


const VN = 'float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*43.7);}float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}';

/** Curved spikes of stone, blood or nothing at all. Hundreds share one draw call per kind. */
export class Spikes {
  constructor(scene, tex, cap = 260) {
    const g = new THREE.CylinderGeometry(.012, .17, 1, 7, 7), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) + .5, k = 1 + .22 * Math.sin(y * 9 + i * 2.1); p.setXYZ(i, p.getX(i) * k + y * y * .30, y, p.getZ(i) * k); } g.computeVertexNormals();
    const M = { stone: new THREE.MeshStandardMaterial({ map: tex.rock, normalMap: tex.rock_n, color: 0xb8b0a6, roughness: .9 }), blood: new THREE.MeshStandardMaterial({ color: 0x4a0206, roughness: .09, emissive: 0x2a0002, emissiveIntensity: .5, envMapIntensity: 2.6 }), void: new THREE.MeshStandardMaterial({ color: 0x07040c, roughness: .22, envMapIntensity: 1.2 }) };
    M.void.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=vec3(.42,.12,1.)*1.15*pow(1.-abs(dot(normalize(vNormal),normalize(vViewPosition))),2.6);'); };
    this.k = {}; for (const n in M) { const m = new THREE.InstancedMesh(g, M[n], cap); m.count = 0; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); scene.add(m); this.k[n] = { m, l: [] }; } this.cap = cap; this.e = new THREE.Euler(0, 0, 0, 'YXZ');
  }
  /** lean is how far it tips along its own yaw: from the first value to the second over close seconds */
  add(kind, x, y, z, yaw, h, o = {}) { const l = this.k[kind].l; if (l.length >= this.cap) l.shift(); l.push({ x, y, z, yaw, h, w: o.w ?? 1, t: -(o.delay || 0), up: o.up ?? .09, hold: o.hold ?? 1.2, down: o.down ?? .5, a: o.lean ?? .25, b: o.lean2 ?? o.lean ?? .25, c0: o.at ?? .2, c1: o.close ?? .15 }); }
  update(dt) { for (const n in this.k) { const { m, l } = this.k[n]; let c = 0; for (let i = l.length - 1; i >= 0; i--) { const s = l[i]; s.t += dt; if (s.t < 0) continue; const e = s.up + s.hold; if (s.t > e + s.down) { l.splice(i, 1); continue; } const u = s.t < s.up ? 1 - (1 - s.t / s.up) ** 3 : s.t > e ? 1 - ((s.t - e) / s.down) ** 2 : 1, q = Math.min(1, Math.max(0, (s.t - s.c0) / s.c1)), a = s.a + (s.b - s.a) * q * q; this.e.set(0, s.yaw, -a); _q.setFromEuler(this.e); _m.compose(_a.set(s.x, s.y - s.h * (1 - u) - .08, s.z), _q, _s.set(s.h * s.w, s.h, s.h * s.w)); m.setMatrixAt(c++, _m); } m.count = c; m.instanceMatrix.needsUpdate = true; } }
  clear() { for (const n in this.k) this.k[n].l.length = 0; }
}

/** Flowing beams between two points: life being drained, void tethers. */
export class Beams {
  constructor(scene, n = 14) { this.l = []; for (let i = 0; i < n; i++) { const g = new THREE.BufferGeometry(), S = 18; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array((S + 1) * 6), 3)); const u = [], I = []; for (let k = 0; k <= S; k++) { u.push(k / S, -1, k / S, 1); if (k < S) I.push(k * 2, k * 2 + 1, k * 2 + 2, k * 2 + 2, k * 2 + 1, k * 2 + 3); } g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(I); const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { t: { value: 0 }, c: { value: new THREE.Color() } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}', fragmentShader: `varying vec2 u;uniform float t;uniform vec3 c;${VN}void main(){float e=1.-abs(u.y),n=vn(vec2(u.x*14.+t*7.,u.y*1.5+t))*.7+vn(vec2(u.x*40.+t*15.,u.y*3.))*.3;float a=smoothstep(.15,.7,e*(.55+n));float p=smoothstep(.55,.95,n)*e;gl_FragColor=vec4(c*(.20+p*3.2)*a,a*.8);}` })); m.frustumCulled = false; m.visible = false; m.renderOrder = 6; scene.add(m); this.l.push(m); } this.n = 0; this.T = 0; }
  draw(a, b, w, col, sag = .5) { const m = this.l[this.n++]; if (!m) return; m.visible = true; m.material.uniforms.t.value = this.T + this.n * 3.7; m.material.uniforms.c.value.setRGB(...col); const p = m.geometry.attributes.position, S = 18; _s.copy(b).sub(a); const px = -_s.z, pz = _s.x, l = Math.hypot(px, pz) || 1; for (let i = 0; i <= S; i++) { const t = i / S, q = Math.sin(t * 3.1416), o = q * Math.sin(t * 9 - this.T * 6 + this.n) * .14, x = a.x + _s.x * t + px / l * o, y = a.y + _s.y * t + q * sag, z = a.z + _s.z * t + pz / l * o, k = w * (.6 + .6 * q + .3 * Math.sin(t * 20 - this.T * 14)); p.setXYZ(i * 2, x - px / l * k, y, z - pz / l * k); p.setXYZ(i * 2 + 1, x + px / l * k, y, z + pz / l * k); } p.needsUpdate = true; }
  begin(dt) { this.T += dt; this.n = 0; for (const m of this.l) m.visible = false; }
}

/** A cut through reality, seen from above. */
export class Rift {
  constructor(scene, x, y, z, yaw, len, life) { this.u = { t: { value: 0 }, k: { value: 0 }, l: { value: len } }; const g = new THREE.PlaneGeometry(1, 1, 1, 1); g.rotateX(-Math.PI / 2); this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: this.u, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec2 u;uniform float t,k,l;${VN}void main(){float x=u.x*l*.5;float w=(1.-pow(abs(u.x),3.))*k*(.30+.22*vn(vec2(x*1.7,t*3.))+.12*vn(vec2(x*6.,t*5.)));float d=abs(u.y+(vn(vec2(x*.9,7.))-.5)*.35);float core=smoothstep(w,w*.72,d),rim=exp(-abs(d-w)*13.)*step(.01,k),glow=exp(-max(d-w,0.)*4.2)*k;vec3 c=vec3(.55,.20,1.)*rim*1.7+vec3(.22,.05,.60)*glow*.45;float s=step(.985,h1(floor(vec2(x*9.,u.y*22.+t*2.))));c=mix(c,vec3(.0,.0,.004)+vec3(.8,.6,1.)*s*1.5,core);float f=smoothstep(1.,.8,abs(u.y))*smoothstep(1.,.93,abs(u.x));gl_FragColor=vec4(c*f,max(core,glow*.35)*f);}` })); this.m.position.set(x, y, z); this.m.rotation.y = yaw; this.m.scale.set(len, 1, 3); this.m.renderOrder = 7; this.m.frustumCulled = false; scene.add(this.m); this.scene = scene; this.life = life; this.t = 0; }
  update(dt) { this.t += dt; this.u.t.value += dt; const a = Math.min(1, this.t / .10), b = Math.min(1, Math.max(0, (this.life - this.t) / .3)); this.u.k.value = a * b; if (this.t > this.life) { this.dispose(); return false; } return true; }
  dispose() { this.scene.remove(this.m); this.m.geometry.dispose(); this.m.material.dispose(); }
}

/** Lava that runs along the ground, then cools into black crust. */
export class Lava {
  constructor(scene, area, tex, pts, width) {
    this.scene = scene; const P = [], U = [], I = [], X = 6; let d = 0; this.pts = pts; this.d = [0]; this.width = width; pts.forEach((p, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, nz = (b[0] - a[0]) / l; if (i) { d += Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]); this.d.push(d); } for (let k = 0; k <= X; k++) { const v = k / X * 2 - 1, w = width * (1.1 + .25 * Math.sin(i * 1.7)), x = p[0] + nx * v * w, z = p[1] + nz * v * w; P.push(x, area.height(x, z) + .07 + .10 * (1 - v * v), z); U.push(v, d); } if (i) for (let k = 0; k < X; k++) { const a0 = (i - 1) * (X + 1) + k, b0 = i * (X + 1) + k; I.push(a0, b0, a0 + 1, a0 + 1, b0, b0 + 1); } }); this.len = d;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); this.u = { t: { value: 0 }, f: { value: 0 }, c: { value: 0 }, a: { value: 1 }, tx: { value: tex.crack } };
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: this.u, vertexShader: 'varying vec2 u;varying vec3 w;void main(){u=uv;w=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}', fragmentShader: `varying vec2 u;varying vec3 w;uniform float t,f,c,a;uniform sampler2D tx;${VN}void main(){float e=abs(u.x)+(vn(w.xz*1.7)-.5)*.55+(vn(w.xz*5.)-.5)*.2;float tip=(f-u.y)-(vn(vec2(u.x*2.,f*.5))-.5)*1.6-u.x*u.x*1.2;if(e>.86||tip<0.)discard;vec2 q=vec2(u.x*1.3,u.y*.5-t*.42);float n=vn(q*3.+vn(q*2.+t*.15)*1.6)*.6+vn(q*8.+3.)*.4;float k=dot(texture2D(tx,vec2(u.x*.5,u.y*.22-t*.09)).rgb,vec3(.33));float crust=smoothstep(.36,.56,n+c*.75+smoothstep(.45,.86,e)*.35-.10)*smoothstep(.10,.34,k+.05);vec3 hot=mix(vec3(1.7,.16,.01),vec3(4.2,1.35,.16),smoothstep(.55,.12,n));hot*=(1.-c)*(.75+.5*exp(-tip*.9));vec3 col=mix(hot,vec3(.018,.014,.013)*(.4+k*2.)+vec3(.9,.10,.01)*(1.-c)*.10,crust);col=mix(col,vec3(.012,.010,.010)*(.5+k*2.),smoothstep(.6,1.,c));gl_FragColor=vec4(col,a*smoothstep(.86,.74,e));}` })); this.m.frustumCulled = false; this.m.renderOrder = 2; scene.add(this.m);
  }
  hot(x, z) { let best = 9; for (let i = 0; i < this.pts.length; i++) { if (this.d[i] > this.u.f.value) break; const l = Math.hypot(this.pts[i][0] - x, this.pts[i][1] - z); if (l < best) best = l; } return best < this.width * .95; }
  dispose() { this.scene.remove(this.m); this.m.geometry.dispose(); this.m.material.dispose(); }
}

/** The mountain itself. */
export function volcanoMesh(tex) {
  const g = new THREE.CylinderGeometry(.62, 3.3, 3.1, 40, 14, true), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), r = Math.hypot(x, z), t = y / 3.1 + .5, k = 1 + .16 * Math.sin(a * 5 + t * 2) + .10 * Math.sin(a * 11 - t * 6) + .05 * Math.sin(a * 23 + t * 15), c = r * k * (1 - .22 * Math.sin(t * 3.14)); p.setXYZ(i, Math.cos(a) * c, y + 1.55 + (t > .97 ? .22 * Math.sin(a * 4) : 0) - .3, Math.sin(a) * c); } g.computeVertexNormals(); const u = { value: 0 }, h = { value: 1 };
  const m = new THREE.MeshStandardMaterial({ map: tex.rock, normalMap: tex.rock_n, color: 0x4a4240, roughness: .95, side: THREE.DoubleSide }); m.onBeforeCompile = s => { s.uniforms.uT = u; s.uniforms.uHot = h; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;uniform float uT,uHot;' + VN).replace('#include <emissivemap_fragment>', 'float an=atan(vO.z,vO.x),yy=vO.y/3.;float nn=vn(vec2(an*2.2+8.,yy*2.6+uT*.8))*.6+vn(vec2(an*6.+3.,yy*6.+uT*2.))*.4;float hot=smoothstep(.60-.20*yy,.76-.16*yy,nn)+smoothstep(.93,1.,yy);totalEmissiveRadiance+=mix(vec3(1.6,.14,.01),vec3(3.6,1.2,.15),smoothstep(.6,1.4,hot))*min(hot,1.5)*uHot;'); };
  const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.userData = { u, h }; return o;
}
/** A rock with fire showing through the cracks. */
export function magmaMat(tex) { const m = new THREE.MeshStandardMaterial({ map: tex.crack, normalMap: tex.crack_n, color: 0x3a302c, roughness: .9 }); m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'float cr=dot(texture2D(map,vMapUv*1.6).rgb,vec3(.33));totalEmissiveRadiance+=mix(vec3(1.4,.16,.01),vec3(6.,2.3,.35),smoothstep(.30,.12,cr))*smoothstep(.42,.16,cr)*1.6+vec3(.30,.05,.01);'); }; return m; }

/** Ash and dust hanging in the air. It lives on the graphics chip, so it costs next to nothing. */
export class Air {
  constructor(scene, n) {
    const S = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) S[i] = Math.random(); const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('s', new THREE.InstancedBufferAttribute(S, 4)); this.u = { t: { value: 0 }, f: { value: V() }, c: { value: new THREE.Color(.34, .33, .32) }, glow: { value: 0 } };
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u, vertexShader: `attribute vec4 s;uniform float t;uniform vec3 f;varying vec2 u;varying float a,k;void main(){vec3 b=vec3(s.x*34.+t*(.35+.3*s.w)+sin(t*.7+s.y*30.)*.5,s.z*9.-t*(.16+.22*s.w),s.y*30.+cos(t*.6+s.x*40.)*.5);b=mod(b-vec3(f.x,0.,f.z)+vec3(17.,0.,15.),vec3(34.,9.,30.));vec3 p=vec3(f.x-17.+b.x,f.y-.5+b.y,f.z-15.+b.z);float r=t*(1.+2.*s.w)+s.x*20.;vec2 q=vec2(position.x*(.25+.75*abs(cos(r*1.3))),position.y);q=mat2(cos(r),sin(r),-sin(r),cos(r))*q;vec4 v=viewMatrix*vec4(p,1.);v.xy+=q*(.010+.022*s.w*s.w);u=position.xy;k=s.w;a=smoothstep(0.,1.2,b.y)*smoothstep(9.,6.,b.y)*(.35+.65*s.y);gl_Position=projectionMatrix*v;}`, fragmentShader: 'varying vec2 u;varying float a,k;uniform vec3 c;uniform float glow;void main(){float r=dot(u,u);if(r>1.)discard;float e=a*(1.-r*.6);vec3 o=mix(c,vec3(2.6,.75,.16),step(1.-glow,k));gl_FragColor=vec4(o,e*.75);}' })); this.m.frustumCulled = false; this.m.renderOrder = 6; scene.add(this.m);
  }
  update(dt, p) { this.u.t.value += dt; this.u.f.value.copy(p); }
}

/** Blood falling from the sky. */
export class Rain {
  constructor(scene) { const n = 900, S = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) S[i] = Math.random(); const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('s', new THREE.InstancedBufferAttribute(S, 3)); this.u = { t: { value: 0 }, k: { value: 0 }, f: { value: V() } }; this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u, vertexShader: 'attribute vec3 s;uniform float t,k;uniform vec3 f;varying float a;void main(){vec3 p=vec3(f.x+(s.x-.5)*40.,0.,f.z+(s.y-.5)*34.);float y=mod(s.z*15.-t*(17.+6.*s.x),15.);p.y=f.y-1.+y+position.y*(.9+.7*s.y);p.x+=position.y*.10;vec4 q=viewMatrix*vec4(p,1.);q.x+=position.x*.013;a=k*step(s.z,k)*(1.-position.y*.8);gl_Position=projectionMatrix*q;}', fragmentShader: 'varying float a;void main(){gl_FragColor=vec4(.30,.008,.012,a*.8);}' })); this.m.frustumCulled = false; this.m.visible = false; this.m.renderOrder = 9; scene.add(this.m); }
  set(k, p, dt) { this.u.t.value += dt; this.u.k.value = k; this.u.f.value.copy(p); this.m.visible = k > .01; }
}

/** A stone hand as big as a house. curl 0 is open, 1 is a fist. */
export class TitanHand {
  constructor(scene, tex) {
    const mat = new THREE.MeshStandardMaterial({ map: tex.rock, normalMap: tex.rock_n, color: 0xb0a698, roughness: .95 }), seed = { v: 1 }, part = (w, h, d, seg = 5) => { const g = new THREE.BoxGeometry(w, h, d, seg, seg, seg), p = g.attributes.position, k = seed.v++; for (let i = 0; i < p.count; i++) { _a.fromBufferAttribute(p, i); const x = _a.x / w * 2, y = _a.y / h * 2, z = _a.z / d * 2, l = Math.pow(Math.abs(x) ** 4 + Math.abs(y) ** 4 + Math.abs(z) ** 4, .25) || 1, e = 1 / l * Math.max(Math.abs(x), Math.abs(y), Math.abs(z)), n = 1 + .10 * Math.sin(x * 3 + k + z * 2) + .09 * Math.sin(y * 5 + k * 2 + x * 3) + .05 * Math.sin(z * 9 + y * 7 + k); p.setXYZ(i, _a.x * e * n, _a.y * (e * .5 + .5) * (1 + (n - 1) * .4), _a.z * e * n); } const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * Math.max(w, d) * .3, uv.getY(i) * h * .3); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.position.y = h / 2; const j = new THREE.Group(); j.add(m); return j; };
    this.root = new THREE.Group(); this.arm = new THREE.Group(); const fore = part(1.9, 5.2, 1.7, 9); this.arm.add(fore); const palm = part(2.9, 2.5, 1.25, 7); palm.position.y = 4.9; this.arm.add(palm); this.f = []; for (let i = 0; i < 4; i++) { const L = [1.15, 1.32, 1.25, .98][i], a = part(.66, L, .70), b = part(.60, L * .85, .62), c = part(.52, L * .7, .54); a.position.set(-1.08 + i * .72, 2.35, 0); b.position.y = L * .94; c.position.y = L * .8; b.add(c); a.add(b); palm.add(a); this.f.push([a, b, c]); } const t = part(.76, 1.15, .8), t2 = part(.62, 1.0, .66); t.position.set(1.35, .7, .2); t2.position.y = 1.05; t.add(t2); palm.add(t); this.t = [t, t2]; this.root.add(this.arm); this.root.visible = false; scene.add(this.root); this.palm = palm;
  }
  pose(curl, wrist = 0) { this.f.forEach(([a, b, c], i) => { const s = Math.sin(i * 2.1) * .06; a.rotation.x = .12 + s + curl * 1.45; b.rotation.x = .20 + curl * 1.62; c.rotation.x = .16 + curl * 1.25; a.rotation.z = (1.5 - i) * .09 * (1 - curl); }); this.t[0].rotation.set(.3 + curl * .9, 0, -1.0 + curl * .75); this.t[1].rotation.x = .2 + curl * .9; this.palm.rotation.x = wrist; }
}
/** The black hole itself: a perfectly dark core with a tilted disc of burning gas. The bending of light happens in the final picture. */
export class HollowSun {
  constructor(scene) {
    this.group = new THREE.Group(); this.core = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.MeshBasicMaterial({ color: 0, fog: false })); this.u = { t: { value: 0 }, k: { value: 0 } };
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: this.u, vertexShader: 'varying vec2 u;void main(){u=position.xy;vec4 p=modelViewMatrix*vec4(0.,0.,0.,1.);float s=length(vec3(modelMatrix[0]));p.xy+=position.xy*s;p.z+=s*1.02;gl_Position=projectionMatrix*p;}',
      fragmentShader: `varying vec2 u;uniform float t,k;float h(float n){return fract(sin(n*127.1)*43758.5453);}float n1(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h(i),h(i+1.),f);}
      float gas(float r,float a,float i,float o){float q=clamp((r-i)/(o-i),0.,1.);float x=r+.05*sin(a*2.+r*3.-t*2.)+.03*sin(a*5.-r*7.+t*3.);float b=n1(x*34.)*.4+n1(x*11.)*.45+n1(x*90.)*.25;b*=.72+.5*n1(a*2.5+r*2.-t*2.4);return clamp(b*1.5-.2,0.,1.5)*exp(-q*3.4)*clamp((r-i)*9.,0.,1.)*clamp((1.-q)*4.,0.,1.);}
      vec3 tint(float r){float q=clamp((r-1.12)/2.4,0.,1.);vec3 c=mix(vec3(1.35,.15,.08),vec3(2.8,1.6,.95),clamp(1.-q*5.5,0.,1.));return mix(c,vec3(.32,.025,.07),clamp((q-.22)*1.8,0.,1.));}
      void main(){vec2 p=mat2(.985,-.17,.17,.985)*u;float r=length(p);float ro=length(vec2(p.x,p.y/.17)),a=atan(p.y/.17,p.x);float d=gas(ro,a,1.12,3.5);if(p.y>0.&&r<1.)d=0.;d*=1.+.55*clamp(-p.x/max(ro,.1),-1.,1.);float r2=1.12+(r-1.)*3.4;float e=r<1.?0.:gas(r2,a,1.12,3.1)*clamp(.5+p.y/max(r,.1)*.62,.12,1.)*(1.-.35*p.x/max(r,.1));float ring=exp(-pow((r-1.015)/.02,2.))*(.6-.35*p.x/max(r,.1));vec3 c=tint(ro)*d*1.5+tint(r2)*e*1.4+vec3(1.7,.85,.55)*ring;c+=vec3(.30,.03,.025)*exp(-max(r-1.,0.)*1.7)*step(1.,r)*.6;gl_FragColor=vec4(c*k,smoothstep(1.02,.985,r));}` });
    this.disc = new THREE.Mesh(new THREE.PlaneGeometry(8, 8), m); this.disc.renderOrder = 8; this.disc.frustumCulled = false; this.group.add(this.core, this.disc); this.group.visible = false; scene.add(this.group); this.light = new THREE.PointLight(0xff4a35, 0, 34, 1.4); scene.add(this.light);
  }
  set(p, r, k, dt) { this.u.t.value += dt; this.u.k.value = k; this.group.visible = r > .02; this.group.position.copy(p); this.group.scale.setScalar(Math.max(r, .001)); this.light.position.copy(p); this.light.position.y -= r * .6; this.light.intensity = k * 44; }
}
