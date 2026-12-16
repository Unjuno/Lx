// Explicit integer periodic pair distances and spherical shell integrals.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"),m=JSON.parse(raw),L=m.cell_milli_A,P=m.positions_milli_A,Z=m.atomic_numbers;
const N=Z.length,V=(L/1000)**3, n=m.bins,dr=m.rmax_milli_A/n;
assert.equal(dr,500);assert.equal(L,8000);
const shell=Array.from({length:n},(_,i)=>4*Math.PI/3*(((i+1)*dr/1000)**3-(i*dr/1000)**3));
const centers=Array.from({length:n},(_,i)=>(i+.5)*dr/1000);
let excluded=0,wrap=0,boundary=0;
const counts=Array.from({length:N},()=>Array(N).fill(-1));
for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
 const dv=P[i].map((x,k)=>x-P[j][k]);
 const wrapped=dv.map(x=>[x-L,x,x+L].sort((a,b)=>Math.abs(a)-Math.abs(b))[0]);
 if(wrapped.some((v,k)=>v!==dv[k])) wrap++;
 const sq=wrapped.reduce((a,c)=>a+c*c,0);
 const bin=shell.findIndex((_,k)=>sq<=((k+1)*dr)**2);
 if(bin<0)excluded++;else if(sq===((bin+1)*dr)**2) boundary++;
 counts[i][j]=counts[j][i]=bin;
}
assert.ok(wrap>0&&excluded>0&&boundary>0);
assert.equal(counts[0][1],0);
const rows=[["all",null],["Si-O",[14,8]],["O-Si",[8,14]],["Si-Si",[14,14]],["O-O",[8,8]]].map(([type,match])=>{
 const central=match?Z.filter(v=>v===match[0]).length:N;
 const directed=Array(n).fill(0);
 for(let i=0;i<N;i++)for(let j=0;j<N;j++)if(i!==j&&counts[i][j]>=0&&(!match||(Z[i]===match[0]&&Z[j]===match[1]))) directed[counts[i][j]]++;
 // ASE 3.25 partial convention: selected central species count times
 // total density. Per-central coordination integrates against total density.
 return {type,central,directed,centers_A:centers,rdf:directed.map((x,k)=>x/(central*(N/V)*shell[k])),
         coordination:directed.map((_,k)=>directed.slice(0,k+1).reduce((a,b)=>a+b,0)/central)};
});
assert.deepEqual(rows[1].directed,rows[2].directed);
assert.notDeepEqual(rows[1].rdf,rows[2].rdf);
assert.equal(rows[0].directed.reduce((a,b)=>a+b,0),N*(N-1)-2*excluded);
if(process.argv[2]){
 const x=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(x.schema,"lx-ase-rdf-result-v1");assert.equal(x.ase,"3.25.0");
 assert.equal(x.model_sha256,createHash("sha256").update(raw).digest("hex")); assert.equal(x.rows.length,rows.length);
 assert.ok(Math.abs(x.volume_A3-V)<2e-12);
 for(let i=0;i<rows.length;i++){
   const a=x.rows[i],b=rows[i];assert.equal(a.type,b.type);
   for(let k of ['centers_A','rdf','coordination']){
    assert.equal(a[k].length,n);a[k].forEach((v,j)=>assert.ok(Number.isFinite(v)&&Math.abs(v-b[k][j])<2e-12));
   }
   a.rdf.forEach((v,j)=>assert.ok(Math.abs(v*b.central*(N/V)*shell[j]-b.directed[j])<2e-12));
 }
}
console.log(JSON.stringify({volume_A3:V,shell_volumes_A3:shell,counts,excluded,wrap,boundary,rows}));
