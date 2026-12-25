// Pure unsigned 64-bit capability-mask calculation. No host or filesystem dependency.
const MAX=(1n<<64n)-1n;
const valid=(x)=>typeof x==='bigint'&&x>=0n&&x<=MAX;
const subset=(a,b)=>(a&b)===a;
export function deriveRightsGrant({supported,parentInheriting,allowedBase,allowedInheriting,requestedBase,requestedInheriting,mode='strict'}){
 const masks=[supported,parentInheriting,allowedBase,allowedInheriting,requestedBase,requestedInheriting];
 if(!masks.every(valid))throw new RangeError('unsigned 64-bit BigInt masks required');
 if(mode!=='strict'&&mode!=='attenuate')throw new RangeError('unknown grant mode');
 if(![parentInheriting,allowedBase,allowedInheriting].every(x=>subset(x,supported)))throw new RangeError('capability outside supported rights');
 const base=requestedBase&parentInheriting&allowedBase;
 const inherit=requestedInheriting&parentInheriting&allowedInheriting;
 const discardedBase=requestedBase^base,discardedInheriting=requestedInheriting^inherit;
 if(mode==='strict'&&(discardedBase!==0n||discardedInheriting!==0n))return Object.freeze({ok:false,base:0n,inherit:0n,discardedBase,discardedInheriting,reason:'overspecified'});
 return Object.freeze({ok:true,base,inherit,discardedBase,discardedInheriting,reason:null});
}
