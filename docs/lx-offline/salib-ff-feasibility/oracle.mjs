// Independent Walsh oracle for the exact eight-run 4-factor design.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const X=Array.from({length:8},(_,i)=>Array.from({length:4},(_,j)=>{
 const common=(i%4)&j;const parity=(common&1)^((common>>1)&1);
 return (i<4?1:-1)*(parity?-1:1);
}));
const dirs=["A","B","C","D"];
const model=JSON.parse(readFileSync("model.json","utf8"));
function validate(m){
 assert.ok(m&&typeof m==="object"&&!Array.isArray(m));
 assert.deepEqual(Object.keys(m).sort(),["factor_names","responses","schema"]);
 assert.equal(m.schema,"lx-salib-ff-v1");assert.deepEqual(m.factor_names,dirs);
 assert.ok(Array.isArray(m.responses)&&m.responses.length===8);
 assert.ok(m.responses.every(x=>typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=100));
}
validate(model);
const rejects=[
 {...model,schema:"other"},{...model,factor_names:["B","A","C","D"]},{...model,responses:model.responses.slice(1)},
 {...model,responses:[Infinity,...model.responses.slice(1)]},{...model,responses:["8.5",...model.responses.slice(1)]},
 {...model,responses:[101,...model.responses.slice(1)]},{...model,extra:1}
];
for(const bad of rejects)assert.throws(()=>validate(bad));
const orth=(a,b)=>a.reduce((s,x,k)=>s+x*b[k],0);
for(let i=0;i<4;i++)for(let j=0;j<4;j++)assert.equal(orth(X.map(r=>r[i]),X.map(r=>r[j])),i===j?8:0);
const evaluate=([A,B,C])=>5+2*A-3*B+.5*C+4*A*B;
assert.deepEqual(model.responses,X.map(evaluate));
const effects=X[0].map((_,i)=>orth(model.responses,X.map(r=>r[i]))/8);
const groups=[], inter=[];
for(let i=0;i<4;i++)for(let j=0;j<i;j++){
 groups.push([dirs[j],dirs[i]]);inter.push(orth(model.responses,X.map(r=>r[j]*r[i]))/8);
}
assert.deepEqual(effects,[2,-3,.5,0]);assert.deepEqual(inter,[4,0,0,0,0,4]);
assert.ok(X.every(r=>r[0]*r[1]===r[2]*r[3]));
if(process.argv[2]){
 const got=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(got.schema,"lx-salib-ff-result-v1");assert.equal(got.salib,"1.5.1");
 assert.deepEqual(got.x,X);assert.deepEqual(got.main,effects);
 assert.deepEqual(got.pairs,groups);assert.deepEqual(got.interactions,inter);
}
console.log(JSON.stringify({x:X,responses:model.responses,main:effects,pairs:groups,interactions:inter,aliased:["A:B","C:D"],fixture_refusals:rejects.length}));
