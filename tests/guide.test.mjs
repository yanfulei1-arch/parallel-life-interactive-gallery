import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Guide, START, movePlayer, doorAction} from '../guide.mjs';
import {createServer} from '../server.mjs';
const real = JSON.parse(await readFile(new URL('../data/exhibits.json',import.meta.url)));
const mock = JSON.parse(await readFile(new URL('../data/mock.json',import.meta.url)));

for(const [name,data] of [['real',real],['mock',mock]]){
  test(`${name}: visit, inspect, leave and complete the whole route`,()=>{
    const guide=new Guide(data);
    data.exhibits.forEach(ex=>{
      guide.step(...ex.trigger_xy,.1);
      assert.equal(guide.current.exhibit_id,ex.exhibit_id);
      assert.equal(guide.inspect(ex.exhibit_id,...ex.trigger_xy).ok,true);
    });
    assert.equal(guide.progress.length,data.exhibits.length);
    assert.equal(guide.next,null);
    guide.step(9999,9999,.1);assert.equal(guide.current,null);
  });
}
test('arriving does not stamp a calendar day; remote inspection refuses with a fallback',()=>{
  const g=new Guide(real),ex=real.exhibits[0];
  g.step(...ex.trigger_xy,0);assert.equal(g.read.size,0);
  const result=g.inspect(ex.exhibit_id,9999,9999);assert.equal(result.ok,false);assert.match(result.reason,/走近/);
  assert.equal(g.read.size,0);
});
test('broadcasts queue instead of interrupting; reentry does not spam',()=>{
  const g=new Guide(real);g.step(...real.exhibits[0].trigger_xy,.01);
  assert.equal(g.broadcast.exhibit.exhibit_id,real.exhibits[0].exhibit_id);
  g.step(...real.exhibits[1].trigger_xy,.01);assert.equal(g.queue.length,1);
  g.step(...real.exhibits[0].trigger_xy,.01);assert.equal(g.queue.length,1);
  g.step(9999,9999,20);assert.equal(g.broadcast.exhibit.exhibit_id,real.exhibits[1].exhibit_id);
  assert.equal(g.replay('missing'),false);
});
test('progress restoration filters unknown IDs and malformed storage',()=>{
  assert.deepEqual(new Guide(real,[real.exhibits[0].exhibit_id,'foreign',real.exhibits[0].exhibit_id]).progress,[real.exhibits[0].exhibit_id]);
  assert.equal(new Guide(mock,[real.exhibits[0].exhibit_id]).read.size,0);
  assert.equal(new Guide(real,{bad:true}).read.size,0);
});
test('bad manifests and non-finite input fail before changing progress',()=>{
  const data=structuredClone(real);data.exhibits[1].exhibit_id=data.exhibits[0].exhibit_id;
  assert.throws(()=>new Guide(data),/ID/);
  for(const bad of [NaN,Infinity,-1,0]){const d=structuredClone(real);d.exhibits[0].trigger_radius_cm=bad;assert.throws(()=>new Guide(d));}
  const g=new Guide(real);assert.throws(()=>g.step(NaN,0,1));assert.equal(g.arrived.size,0);
});
test('closed door blocks large steps; wall has only one opening',()=>{
  const blocked=movePlayer({x:310,y:0},500,0,false);assert.ok(blocked.x<=324);
  assert.ok(movePlayer({x:310,y:0},100,0,true).x>376);
  assert.ok(movePlayer({x:310,y:120},100,0,true).x<=324);
});
test('door has distance and occupancy preconditions',()=>{
  assert.equal(doorAction(START,false).ok,false);
  assert.equal(doorAction({x:310,y:0},false).open,true);
  assert.equal(doorAction({x:350,y:0},true).ok,false);
  assert.equal(doorAction({x:430,y:0},true).open,false);
});
test('same route accepts unrelated content with no router changes',()=>{
  const a=new Guide(real),b=new Guide(mock);
  for(const ex of real.exhibits){a.step(...ex.trigger_xy,1);b.step(...ex.trigger_xy,1);}
  assert.equal(a.arrived.size,b.arrived.size);
  assert.notEqual(a.broadcast.exhibit.title_zh,b.broadcast.exhibit.title_zh);
});
test('static server serves public entry and denies source, hidden and traversal paths',async()=>{
  const server=createServer();await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try{
    const base=`http://127.0.0.1:${server.address().port}`;
    for(const file of ['/','/guide.mjs','/data/mock.json','/assets/chime.wav'])assert.equal((await fetch(base+file)).status,200,file);
    for(const file of ['/.git/config','/server.mjs','/tools/portfolio_exhibit_system.py','/assets/%2e%2e/package.json'])assert.equal((await fetch(base+file)).status,404,file);
  }finally{await new Promise(resolve=>server.close(resolve));}
});
