const ident=/^[a-zA-Z_][a-zA-Z0-9_]{0,23}$/;
const num=/^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
const scalar=x=>{if(typeof x!=="number"||!Number.isFinite(x))throw Error("finite_number_required");return x;};
function vector(x){
 if(!Array.isArray(x)||!x.length||x.length>128)throw Error("vector_required");
 x.forEach(scalar);return x;
}
function given(x){
 if(!Array.isArray(x))return scalar(x);
 if(!Array.isArray(x[0]))return vector(x);
 if(x.length>32||!x[0].length||x.length*x[0].length>256)throw Error("matrix_size");
 for(const row of x)if(vector(row).length!==x[0].length)throw Error("matrix_shape");
 return x;
}
const add=(a,b,f)=>{if(Array.isArray(a)&&Array.isArray(b)){
 const va=vector(a), vb=vector(b);if(va.length!==vb.length)throw Error("vector_shape");return va.map((v,i)=>scalar(f(v,vb[i])));
 }return scalar(f(scalar(a),scalar(b)));};
const plus=(a,b)=>a+b, minus=(a,b)=>a-b;
const dot=(a,b)=>scalar(add(vector(a),vector(b),(u,v)=>u*v).reduce(plus,0));
const OPS=new Map([
 ["add",[2,(a,b)=>add(a,b,plus)]],["sub",[2,(a,b)=>add(a,b,minus)]],
 ["mul",[2,(a,b)=>add(a,b,(u,v)=>u*v)]],["div",[2,(a,b)=>add(a,b,(u,v)=>u/v)]],
 ["scale",[2,(v,s)=>vector(v).map(k=>scalar(k*scalar(s)))]],["dot",[2,dot]],
 ["sum",[1,v=>scalar(vector(v).reduce(plus,0))]],["norm",[1,v=>scalar(Math.hypot(...vector(v)))]],
 ["sqrt",[1,v=>scalar(Math.sqrt(scalar(v)))]],
 ["matvec",[2,(m,x)=>{given(m);if(!Array.isArray(m)||!Array.isArray(m[0]))throw Error("matrix_required");return m.map(row=>dot(row,x));}]]
]);
export const numericTool={
 name:"run_numeric_code",title:"Run bounded numerical expressions on L1",
 description:"Execute a small program written with let and return on the L1 Sites server, not arbitrary JS, Python or C++. Numeric functions: add, sub, mul, div, scale(vector,scalar), dot, sum, norm, sqrt and matvec(matrix,vector). Pass numeric input variables separately. Example code: let h = scale(x, 2); let y = add(h, x); return dot(y, y); with inputs {x:[1,2,3]}. No loops, network, file I/O or background work.",
 inputSchema:{type:"object",properties:{code:{type:"string",maxLength:1024},inputs:{type:"object",maxProperties:16,additionalProperties:{anyOf:[{type:"number"},{type:"array",maxItems:128,items:{anyOf:[{type:"number"},{type:"array",maxItems:128,items:{type:"number"}}]}}]}}},required:["code"],additionalProperties:false},
 annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}
};
export function runNumeric(a){
 if(!a||typeof a.code!=="string"||!a.code.trim()||a.code.length>1024)throw Error("invalid_code");
 const raw=a.inputs??{};
 if(typeof raw!=="object"||raw===null||Array.isArray(raw)||Object.keys(raw).length>16)throw Error("inputs_limit");
 const scope=new Map();
 for(const [k,v] of Object.entries(raw)){
  if(!ident.test(k)||["let","return"].includes(k)||OPS.has(k))throw Error("input_name");
  scope.set(k,given(v));
 }
 const src=a.code.trim(), re=/\s*([a-zA-Z_]\w*|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[(),;=\-])/y;
 const tokens=[];
 while(re.lastIndex<src.length){const got=re.exec(src);if(!got||tokens.length>=256)throw Error("invalid_token_or_limit");tokens.push(got[1]);}
 let i=0, cnt=0,steps=0;
 function expect(t){if(tokens[i++]!==t)throw Error("syntax");}
 function expression(depth=0){
  if(depth>12)throw Error("depth_limit");
  const t=tokens[i++];
  if(t==="-")return scalar(-scalar(expression(depth+1)));
  if(!t)throw Error("missing_expression");
  if(num.test(t))return scalar(Number(t));
  if(!ident.test(t))throw Error("invalid_identifier");
  if(tokens[i]!=="("){if(!scope.has(t))throw Error("unknown_variable");return scope.get(t);}
  if(!OPS.has(t)||++cnt>32)throw Error("unknown_function_or_limit");
  const [arity,fn]=OPS.get(t), values=[];i++;
  for(let k=0;k<arity;k++){if(k)expect(",");values.push(expression(depth+1));}
  expect(")");return fn(...values);
 }
 while(tokens[i]==="let"){
  if(++steps>16)throw Error("statement_limit");i++;const name=tokens[i++];
  if(!ident.test(name??"")||scope.has(name)||OPS.has(name)||["let","return"].includes(name))throw Error("name_conflict");
  expect("=");scope.set(name,expression());expect(";");
 }
 expect("return");
 const value=expression();
 if(tokens[i]===";")i++;
 if(i!==tokens.length)throw Error("unexpected_trailing_input");
 if(Array.isArray(value)&&Array.isArray(value[0]))throw Error("return_scalar_or_vector");
 return {value,operations:cnt};
}
