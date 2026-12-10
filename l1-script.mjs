// Owner-only numerical job scripts. This interpreter never invokes host code from user input.
const lsName=/^[A-Za-z_][A-Za-z0-9_-]{0,31}$/;
const lsNumber=/^-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/;
const lsFail=code=>{throw new Error('script_'+code);};
const lsReserved=new Set(['return','set','for','if','fn','array','at','len','true','false',
 'sqrt','abs','min','max','floor','ceil','not','and','or','print','assert']);
export function runL1Script(src,inputs={}){
 if(typeof src!=='string'||!src.trim()||src.length>1024)lsFail('source');
 const tokens=src.match(/[^\s()]+|[()]/g)??[];
 if(tokens.length>512)lsFail('syntax_limit');
 let p=0,remaining=12000,outputBudget=1024;
 const functions=new Map(), top=new Map(), stdout=[];
 function use(){if(--remaining<0)lsFail('budget');}
 function name(n){if(typeof n!=='string'||!lsName.test(n)||lsReserved.has(n))lsFail('identifier');return n;}
 function parse(d=0){
  use();if(d>=24)lsFail('depth');
  const t=tokens[p++];if(t===undefined||t===')')lsFail('syntax');
  if(t!=='(')return t;
  const xs=[];
  while(tokens[p]!==')'){if(xs.length>=128)lsFail('list_limit');xs.push(parse(d+1));}
  p++;return xs;
 }
 function scalar(n){if(typeof n!=='number'||!Number.isFinite(n))lsFail('number');return n;}
 function truth(n){if(typeof n==='boolean')return n;return scalar(n)!==0;}
 function data(v,d=0){if(d>6||--outputBudget<0)lsFail('data_limit');
  if(typeof v==='boolean')return v;
  if(Array.isArray(v)&&v.length<=128)return v.map(x=>data(x,d+1));
  return scalar(v);
 }
 if(!inputs||typeof inputs!=='object'||Array.isArray(inputs)||Object.keys(inputs).length>16)lsFail('inputs');
 for(const [k,v] of Object.entries(inputs))top.set(name(k),data(v));
 let calls=0;
 function expr(x,s,d=0){
  use();if(d>=24)lsFail('depth');
  if(typeof x==='string'){
   if(x==='true'||x==='false')return x==='true';
   if(lsNumber.test(x))return scalar(Number(x));
   if(s.has(x))return s.get(x);
   lsFail('unknown_name');
  }
  const [op,...a]=x,e=v=>expr(v,s,d+1);
  const exact=n=>{if(a.length!==n)lsFail('arity');};
  if(op==='if'){exact(3);return e(truth(e(a[0]))?a[1]:a[2]);}
  if(op==='and'||op==='or'){exact(2);const v=truth(e(a[0]));return op==='and'?v&&truth(e(a[1])):v||truth(e(a[1]));}
  if(op==='not'){exact(1);return !truth(e(a[0]));}
  if(op==='array')return a.map(e);
  if(op==='len'){exact(1);const v=e(a[0]);if(!Array.isArray(v))lsFail('array');return v.length;}
  if(op==='at'){exact(2);const v=e(a[0]),i=e(a[1]);if(!Array.isArray(v)||!Number.isSafeInteger(i)||i<0||i>=v.length)lsFail('index');return v[i];}
  if(['sqrt','abs','floor','ceil'].includes(op)){exact(1);const v=scalar(e(a[0]));return scalar(op==='sqrt'?Math.sqrt(v):op==='abs'?Math.abs(v):op==='floor'?Math.floor(v):Math.ceil(v));}
  if(['+','-','*','/','%','min','max','<','<=','>','>=','='].includes(op)){
   exact(2);const i=scalar(e(a[0])),j=scalar(e(a[1]));
   if(op==='<')return i<j;if(op==='<=')return i<=j;if(op==='>')return i>j;if(op==='>=')return i>=j;if(op==='=')return i===j;
   return scalar(op==='+'?i+j:op==='-'?i-j:op==='*'?i*j:op==='/'?i/j:op==='%'?i%j:op==='min'?Math.min(i,j):Math.max(i,j));
  }
  const fn=functions.get(op);
  if(!fn)lsFail('unknown_function');
  exact(fn.args.length);
  if(++calls>24)lsFail('depth');
  try{
   const vars=new Map(top);
   fn.args.forEach((n,i)=>vars.set(n,e(a[i])));
   const out=Array.isArray(fn.body)&&["do","return"].includes(fn.body[0])?stmt(fn.body,vars,d+1):{value:expr(fn.body,vars,d+1)};
   if(!out)lsFail('function_return');
   return out.value;
  }finally{calls--;}
 }
 function stmt(x,s,d=0){
  use();if(d>=24)lsFail('depth');
  if(Array.isArray(x)){
   const [op,...a]=x;
   if(op==='return'){if(a.length!==1)lsFail('arity');return {value:expr(a[0],s,d+1)};}
   if(op==='print'){if(a.length!==1||stdout.length>=16)lsFail('log_limit');const value=JSON.stringify(data(expr(a[0],s,d+1)));if(value.length>512)lsFail('log_limit');stdout.push(value);return;}
   if(op==='assert'){if(a.length!==1)lsFail('arity');if(!truth(expr(a[0],s,d+1)))lsFail('assertion_failed');return;}
   if(op==='set'){if(a.length!==2||s.size>64)lsFail('binding');s.set(name(a[0]),expr(a[1],s,d+1));return;}
   if(op==='do'){for(const v of a){const ret=stmt(v,s,d+1);if(ret)return ret;}return;}
   if(op==='for'){
    if(a.length!==4)lsFail('arity');
    const n=name(a[0]),lo=expr(a[1],s,d+1),hi=expr(a[2],s,d+1);
    if(!Number.isSafeInteger(lo)||!Number.isSafeInteger(hi)||hi<lo||hi-lo>300)lsFail('loop_bounds');
    const had=s.has(n),previous=s.get(n);
    try{for(let i=lo;i<hi;i++){use();s.set(n,i);const ret=stmt(a[3],s,d+1);if(ret)return ret;}}
    finally{if(had)s.set(n,previous);else s.delete(n);}
    return;
   }
   if(op==='if'){if(a.length!==3)lsFail('arity');return stmt(truth(expr(a[0],s,d+1))?a[1]:a[2],s,d+1);}
  }
  expr(x,s,d+1);
 }
 const forms=[];
 while(p<tokens.length){
  const x=parse();
  if(Array.isArray(x)&&x[0]==='fn'){
   if(x.length!==4||functions.size>=24||!Array.isArray(x[2])||x[2].length>8)lsFail('function_declaration');
   const tags=x[2].map(name);if(new Set(tags).size!==tags.length)lsFail('function_declaration');
   const n=name(x[1]);if(functions.has(n))lsFail('function_declaration');
   functions.set(n,{args:tags,body:x[3]});
  }else forms.push(x);
 }
 for(let i=0;i<forms.length;i++){
  const out=stmt(forms[i],top);
  if(out){outputBudget=1024;return {value:data(out.value),stdout,exit_code:0,operations:12000-remaining,language:'l1-script'};}
 }
 lsFail('missing_result');
}
