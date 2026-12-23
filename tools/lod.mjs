import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer'; import fs from 'fs';
await MeshoptDecoder.ready; await MeshoptSimplifier.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }); const D = new URL('../game/', import.meta.url).pathname, out = {}, parts = []; let off = 0;
for (const n of ['HuskMan', 'HuskWoman', 'HuskOld', 'Burst', 'Woman', 'Crusher', 'Stretch', 'Stag', 'Herd', 'Fiend', 'Sorcerer']) {
  const doc = await io.read(D + 'm/' + n + '.glb'); const prims = doc.getRoot().listMeshes().flatMap(m => m.listPrimitives()); if (prims.length !== 1) { console.log(n, 'prims', prims.length); continue; }
  const p = prims[0], P = p.getAttribute('POSITION'), c = P.getCount(), pos = new Float32Array(c * 3), e = []; for (let i = 0; i < c; i++) { P.getElement(i, e); pos.set(e, i * 3); } const idx = new Uint32Array(p.getIndices().getArray()), k = n === 'Sorcerer' ? .4 : n === 'Herd' ? .4 : .38;
  const [r, err] = MeshoptSimplifier.simplify(idx, pos, 3, Math.floor(idx.length * k / 3) * 3, .035, []); const a = new Uint16Array(r); parts.push(Buffer.from(a.buffer)); out[n] = [off, a.length]; off += a.length; console.log(n, c, idx.length / 3, '->', r.length / 3, err.toFixed(4));
}
fs.writeFileSync(D + 't/lod.bin', Buffer.concat(parts)); fs.writeFileSync(D + 't/lod.json', JSON.stringify(out)); console.log(off * 2);
