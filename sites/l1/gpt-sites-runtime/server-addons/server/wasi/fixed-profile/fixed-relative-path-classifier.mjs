// Pure fixed-profile virtual path classification. No filesystem, I/O, or FD authority.
const MAX_ENTRIES = 4096;
const MAX_BYTES = 4096;
const MAX_DEPTH = 64;
const OPTION_KEYS = ['allowDotSelf','directories','files','maxBytes','maxDepth'];
const TA = Object.getPrototypeOf(Uint8Array.prototype);
const intrinsicTag=Object.getOwnPropertyDescriptor(TA,Symbol.toStringTag).get;
const byteLength = Object.getOwnPropertyDescriptor(TA,'byteLength').get;
const bufferOf = Object.getOwnPropertyDescriptor(TA,'buffer').get;
const ordinaryBufferLength=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
const DENIED = Object.freeze(Object.fromEntries(
  ['base-directory','input','bounds','syntax','not-listed'].map(reason =>
    [reason,Object.freeze({ok:false,key:null,kind:null,reason})])
));
const goodInt = (n,max) => Number.isSafeInteger(n) && n >= 1 && n <= max;
function configError(){throw new RangeError('invalid fixed virtual path policy')}
function canonicalParts(key,maxBytes,maxDepth){
  if(typeof key !== 'string' || key.length === 0 || key.length > maxBytes)return null;
  const parts=key.split('/');
  if(parts.length > maxDepth || parts.some(p => p === '' || p === '.' || p === '..' || /[^A-Za-z0-9._-]/.test(p)))return null;
  return parts;
}
function allowedKey(key,kind){return Object.freeze({ok:true,key,kind,reason:null})}
function parent(key){const slash=key.lastIndexOf('/');return slash<0?'':key.slice(0,slash)}

// Configuration is a trusted caller's finite policy; guest bytes are untrusted.
// The accepted grammar is an explicit ASCII subset of UTF-8, not generic Unicode.
// Direct byte validation therefore rejects all BOMs and all malformed/non-ASCII
// encodings without any decoder normalization or lossy character substitution.
export function makeFixedRelativePathClassifier(options){
  if(!options || typeof options!=='object' || Array.isArray(options) ||
     Reflect.ownKeys(options).length!==OPTION_KEYS.length || !OPTION_KEYS.every(k=>Object.hasOwn(options,k)))configError();
  const {directories,files,maxBytes,maxDepth,allowDotSelf}=options;
  if(!Array.isArray(directories) || !Array.isArray(files) ||
     !goodInt(maxBytes,MAX_BYTES) || !goodInt(maxDepth,MAX_DEPTH) ||
     typeof allowDotSelf!=='boolean')configError();
  const dirCount=directories.length,fileCount=files.length;
  if(!Number.isSafeInteger(dirCount) || !Number.isSafeInteger(fileCount) ||
     dirCount<0 || fileCount<0 || dirCount+fileCount>MAX_ENTRIES)configError();
  const lookup=new Map([['',allowedKey('','directory')]]);
  for(const [rows,kind,n] of [[directories,'directory',dirCount],[files,'file',fileCount]]){
    for(let i=0;i<n;i++){
      if(!Object.hasOwn(rows,i))configError();
      const key=rows[i];
      if(!canonicalParts(key,maxBytes,maxDepth) || lookup.has(key))configError();
      lookup.set(key,allowedKey(key,kind));
    }
  }
  for(const [key] of lookup){
    if(key!=='' && lookup.get(parent(key))?.kind!=='directory')configError();
  }
  function classify(baseDirectory,raw){
    // Caller must establish the base directory's live object identity and rights.
    const base=lookup.get(baseDirectory);
    if(!base || base.kind!=='directory')return DENIED['base-directory'];
    if(!ArrayBuffer.isView(raw) || !(raw instanceof Uint8Array) || intrinsicTag.call(raw)!=='Uint8Array')return DENIED.input;
    const len=byteLength.call(raw), backing=bufferOf.call(raw);
    // The ordinary ArrayBuffer brand check rejects SharedArrayBuffer, including
    // a shared backing from another realm, regardless of globally exposed names.
    try{ordinaryBufferLength.call(backing)}catch{return DENIED.input}
    if(len===0 || len>maxBytes)return DENIED.bounds;
    // One bounded snapshot. The caller must dispatch using the returned canonical
    // predeclared key, not a second interpretation of these guest bytes.
    const bytes=new Uint8Array(raw);
    let key='';
    for(const v of bytes){
      if(v<0x20 || v>0x7e)return DENIED.syntax;
      key+=String.fromCharCode(v);
    }
    if(key==='.')return allowDotSelf?base:DENIED.syntax;
    if(!canonicalParts(key,maxBytes,maxDepth))return DENIED.syntax;
    const full=base.key===''?key:base.key+'/'+key;
    if(full.length>maxBytes || full.split('/').length>maxDepth)return DENIED.bounds;
    return lookup.get(full)??DENIED['not-listed'];
  }
  return Object.freeze({classify});
}
