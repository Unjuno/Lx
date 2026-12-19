// Independent FCC lattice sum from the existing pure-Node EMT oracle.
import assert from 'node:assert/strict';

// Monatomic Cu EMT coefficients; this oracle imports no ASE/NumPy/SciPy.
const BOHR=0.5291772105638411, BETA=1.809;
const [e0,s0,v0,eta,kappa,lambda]=[-3.51,2.67*BOHR,2.476,1.652/BOHR,2.740/BOHR,1.906/BOHR];
const first=BETA*3.01*BOHR, cutoff=first*(Math.sqrt(3)+2)/2, radius=cutoff+0.5;
const smooth=r=>1/(1+Math.exp(Math.log(9999)/(2*first-cutoff)*(r-cutoff)));
const moments=(r,n)=>[n*smooth(r)*Math.exp(-eta*(r-BETA*s0)),n*smooth(r)*Math.exp(-kappa*(r/BETA-s0))];
const a=3.6;

export function reference() {
 const [norm1,norm2]=[12,6,24]
  .map((n,i)=>moments(BETA*s0*Math.sqrt(i+1),n))
  .reduce(([x,y],[u,v])=>[x+u,y+v],[0,0]);
 let s1=0,s2=0,neighbors=0,gap=Infinity;
 // Half-cell coordinates with even parity are the FCC lattice.
 for(let i=-4;i<=4;i++)for(let j=-4;j<=4;j++)for(let k=-4;k<=4;k++) {
  if((i+j+k)%2 || !(i||j||k))continue;
  const r=a/2*Math.hypot(i,j,k);
  gap=Math.min(gap,Math.abs(r-radius));
  if(r>=radius)continue;
  const [x,y]=moments(r,1);s1+=x;s2+=y;neighbors++;
 }
 assert(gap>.005 && neighbors>=42);
 const ds=-Math.log(s1/norm1)/(BETA*eta);
 const perAtom=e0*((1+lambda*ds)*Math.exp(-lambda*ds)-1)
  +6*v0*(Math.exp(-kappa*ds)-s2/norm2);
 return {atoms:4,energy_ev:4*perAtom,max_force_ev_a:0,
  mic_a:a/Math.sqrt(2),pbc:[true,true,true],volume_a3:a**3,neighbors_per_atom:neighbors};
}

export function verifyAseCu(raw) {
 assert(typeof raw==='string' && Buffer.byteLength(raw)<4000);
 // The old fixture emits compact ordered JSON, no newline. Do not accept
 // repeated keys, extra keys, altered input, or non-finite tokens.
 const n='-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][+-]?[0-9]+)?';
 const expected=new RegExp('^\\{"atoms":4,"energy_ev":'+n+',"max_force_ev_a":'+n+
  ',"mic_a":'+n+',"pbc":\\[true,true,true\\],"volume_a3":'+n+'\\}$');
 assert(expected.exec(raw)?.[0]===raw,'unexpected fixed ASE output');
 const result=JSON.parse(raw), ref=reference();
 assert.deepEqual(result.pbc,ref.pbc);
 assert.equal(result.atoms,ref.atoms);
 const difference={};
 for(const key of ['energy_ev','max_force_ev_a','mic_a','volume_a3']) {
  difference[key]=Math.abs(result[key]-ref[key]);
  assert(Number.isFinite(result[key])&&difference[key]<=5.01e-9,key);
 }
 assert(result.max_force_ev_a>=0,'negative force norm');
 return {atoms:ref.atoms,pbc:ref.pbc,neighbors_per_atom:ref.neighbors_per_atom,
  energy_ev:result.energy_ev,volume_a3:result.volume_a3,mic_a:result.mic_a,
  max_force_ev_a:result.max_force_ev_a,absolute_difference:difference};
}
