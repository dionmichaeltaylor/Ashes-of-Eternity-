import assert from 'node:assert/strict';
import {topo,cacheHit,median,compare,validateImport} from './core.mjs';
assert.deepEqual(topo([{id:'a',deps:['b']},{id:'b'}],['a']).map(t=>t.id),['b','a']);
assert.throws(()=>topo([{id:'a',deps:['a']}],['a']));assert.throws(()=>topo([],['x']));
assert(cacheHit({key:'k',outputs:[{path:'a',hash:'x'}]},'k',[{path:'a',hash:'x'}]));assert(!cacheHit({key:'k',outputs:[{path:'a',hash:'x'}]},'k',[{path:'a',hash:null}]));assert(!cacheHit({key:'k',outputs:[{path:'a',hash:'x'}]},'k',[{path:'a',hash:'y'}]));
assert.equal(compare([9,10,11],[4,5,6]).savingPercent,50);assert.equal(median([]),null);
const e={name:'T_Test',kind:'normal',source:'t.png',sha256:'a'.repeat(64)};assert(validateImport([e]));assert.throws(()=>validateImport([e,{...e,name:'t_test'}]));
console.log('Core tests passed');
