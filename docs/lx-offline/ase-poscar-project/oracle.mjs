// Independent exact binary-rational reference; no ASE, NumPy or VASP.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const h=v=>createHash('sha256').update(v).digest('hex');
const raw=readFileSync('POSCAR.txt');
const cell=[[5,0,0],[1.25,6.25,0],[.625,.3125,7.5]];
const fractional=[[.125,.25,.375],[.625,.5,.125],[.875,.75,.875]];
const positions=fractional.map(r=>[0,1,2].map(j=>r.reduce((s,v,i)=>s+v*cell[i][j],0)));
const volume=cell[0][0]*cell[1][1]*cell[2][2];
const flags=[['T','T','T'],['F','F','F'],['F','T','F']];
function close(x,y){
 if(Array.isArray(y)){assert.ok(Array.isArray(x)); assert.equal(x.length,y.length); y.forEach((v,i)=>close(x[i],v));}
 else assert.ok(Number.isFinite(x)&&Math.abs(x-y)<2e-12,JSON.stringify({x,y}));
}
function wire(text,mode,scale,coords){
 const l=text.trim().split(/\r?\n/).map(s=>s.trim().split(/\s+/));
 assert.equal(l.length,12);
 assert.deepEqual(l[5],['Si','O']);assert.deepEqual(l[6],['2','1']);
 assert.deepEqual(l[7].map(x=>x.toLowerCase()),['selective','dynamics']);
 assert.equal(l[8][0].toLowerCase(),mode);
 assert.equal(l[1].length,1); assert.equal(Number(l[1][0]),scale);
 close(l.slice(2,5).map(r=>r.map(v=>Number(v)*scale)),cell);
 const r=l.slice(9);assert.deepEqual(r.map(v=>v.slice(3)),flags);close(r.map(v=>v.slice(0,3).map(Number)),coords);
}
wire(raw.toString('ascii'),'direct',1.25,fractional);
function view(a){
 assert.deepEqual(a.numbers,[14,14,8]);assert.deepEqual(a.pbc,[true,true,true]);
 close(a.positions,positions);close(a.cell,cell);close(a.fractional,fractional);close(a.volume_A3,volume);
 const constraints=a.constraints.map(x=>[x.name,x.kwargs.indices??x.kwargs.a,x.kwargs.mask??[true,true,true]])
  .map(([n,i,m])=>[n,[i].flat(),m]).sort((x,y)=>x[1][0]-y[1][0]);
 assert.deepEqual(constraints,[['FixAtoms',[1],[true,true,true]],['FixScaled',[2],[true,false,true]]]);
}
if(process.argv[2]){
 const x=JSON.parse(readFileSync(process.argv[2],'utf8'));
 assert.equal(x.schema,'lx-ase-poscar-result-v1');assert.equal(x.ase,'3.25.0');assert.equal(x.input_sha256,h(raw));
 wire(x.cartesian,'cartesian',1,positions); wire(x.direct,'direct',1,fractional);
 for(const a of [x.original,x.cartesian_readback,x.direct_readback]) view(a);
}
console.log(JSON.stringify({input_sha256:h(raw),cell,positions,fractional,volume,flags}));
