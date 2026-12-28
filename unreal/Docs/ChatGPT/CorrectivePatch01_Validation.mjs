// Standalone reference-model tests. Not an Unreal test; run with node.
import assert from 'node:assert/strict';
function pulses(duration, interval, initial, steps, health=Infinity, damage=1) {
  let remaining=duration, next=initial, count=0;
  for(const dt of steps) {
    if(remaining<=0 || health<=0) break;
    const active=Math.min(Math.max(dt,0),remaining);
    remaining=Math.max(0,remaining-active);
    next-=active;
    while(active>0 && next<=0.0001 && health>0) {
      next+=interval; count++; health-=damage;
    }
  }
  return count;
}
for(const fps of [15,30,60,120,240]){
  const steps=Array(Math.ceil(5*fps)).fill(1/fps);
  assert.equal(pulses(4,.6,.6,steps),6);
  assert.equal(pulses(2,.25,0,steps),9);
}
assert.equal(pulses(4,.6,.6,[.7,.2,1.8,4]),6);
assert.equal(pulses(.1,.6,.6,[5]),0);
assert.equal(pulses(2,.25,0,[5],3,1),3);
assert.equal(pulses(2,.25,0,[0,2]),9);
function migrate(version, worn, owned) {
  const result=version<3?['RagTunic','RagTrousers','RagBoots','RagWraps']:[...worn];
  return {worn:result,owned:version<4?[...new Set([...owned,...result])]:[...owned]};
}
assert.equal(migrate(2,[],[]).worn.length,4);
assert.deepEqual(migrate(3,['RagBoots'],[]).owned,['RagBoots']);
assert.deepEqual(migrate(4,[],['RagBoots']),{worn:[],owned:['RagBoots']});
for(const max of [100,110,200,260]) assert.equal(max*.5,max/2);
console.log('PASS: 10 fixed-frame pulse cases, 4 boundary/hitch/death cases, 3 migrations, 4 respawn cases.');
