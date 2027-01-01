function sha256StockTraceAsciiLF(lines) {
  // Deterministic bounded streaming hash for normalized ASCII JSONL evidence.
  const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  let h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const buf=new Uint8Array(64),d=new DataView(buf.buffer),w=new Uint32Array(64),ror=(a,n)=>(a>>>n|a<<(32-n))>>>0;
  let used=0,bytes=0;
  function block(){
    for(let i=0;i<16;i++)w[i]=d.getUint32(i*4);
    for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];w[i]=((ror(y,17)^ror(y,19)^(y>>>10))+w[i-7]+(ror(x,7)^ror(x,18)^(x>>>3))+w[i-16])>>>0}
    let[a,b,c,z,e,f,g,k]=h;
    for(let i=0;i<64;i++){let t1=(k+(ror(e,6)^ror(e,11)^ror(e,25))+(e&f^~e&g)+K[i]+w[i])>>>0,t2=((ror(a,2)^ror(a,13)^ror(a,22))+(a&b^a&c^b&c))>>>0;k=g;g=f;f=e;e=(z+t1)>>>0;z=c;c=b;b=a;a=(t1+t2)>>>0}
    h=h.map((x,i)=>(x+[a,b,c,z,e,f,g,k][i])>>>0);used=0;
  }
  const push=x=>{buf[used++]=x;if(used===64)block()};
  if(!Array.isArray(lines)||lines.length>100000)throw Error("hash_lines");
  for(const s of lines){if(typeof s!=="string"||!/^[\x20-\x7e]*$/.test(s))throw Error("hash_ascii");if(bytes+s.length+1>8388608)throw Error("hash_cap");for(let i=0;i<s.length;i++)push(s.charCodeAt(i));push(10);bytes+=s.length+1}
  push(128);while(used!==56)push(0);const bits=bytes*8;for(let i=7;i>=0;i--)push(i>=4?0:(bits>>>(8*i))&255);
  return [bytes,h.map(x=>x.toString(16).padStart(8,"0")).join("")];
}

function canonicalStockSourceManifestLines(spec) {
  const roots=[...spec.roots].sort(), files=[...spec.files].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0),dirs=[...spec.emptyDirectories].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  return [JSON.stringify(["roots",...roots]),...files.map(f=>JSON.stringify(["file",f.path,f.bytes,f.sha256,f.scope,f.mode,f.dataClassification])),...dirs.map(d=>JSON.stringify(["empty-dir",d.path,d.scope]))];
}
function canonicalStockNativeRegistryLines(spec) {
  return [...spec.nativeRegistry].sort((a,b)=>a.name<b.name?-1:a.name>b.name?1:0).map(n=>JSON.stringify(["native",n.name,n.kind,n.identity]));
}

function createPassiveStockTraceCollector(limits) {
  // This observer never changes a stock call's return or exception. Any
  // recording failure is sticky H for evidence, not a new guest exception.
  const need=(x,k)=>{if(!x)throw Error(k)};
  const int=n=>Number.isSafeInteger(n)&&n>=0;
  need(limits&&int(limits.maxEvents)&&limits.maxEvents>0&&limits.maxEvents<=100000&&int(limits.maxTraceBytes)&&limits.maxTraceBytes>0&&limits.maxTraceBytes<=8388608,"trace_limits");
  const rows=[];let bytes=0,sticky=false,sealed=false,attempts=0,late=0;
  const scalar=x=>typeof x==="string"&&x.length<=240&&/^[\x20-\x7e]*$/.test(x)||int(x);
  const field=x=>scalar(x)||Array.isArray(x)&&x.length<=2048&&x.every(scalar);
  function record(event) {
    if(sealed){sticky=true;late++;return}
    attempts++;
    if(sticky)return;
    try{
      need(Array.isArray(event)&&event.length>=1&&event.length<=8&&event.every(field),"event_shape");
      const line=JSON.stringify([rows.length+1,...event]);
      need(line.length+1<=262144&&rows.length<limits.maxEvents&&bytes+line.length+1<=limits.maxTraceBytes,"trace_cap");
      rows.push(line);bytes+=line.length+1;
    }catch{sticky=true}
  }
  function forward(thisArg,base,args,normalize) {
    // normalize must be source-reviewed as observational; it receives only
    // the original result or exception, and must not mutate it.
    let value;
    try{value=Reflect.apply(base,thisArg,args)}catch(error){
      try{record(normalize(false,error))}catch{sticky=true}
      throw error;
    }
    try{record(normalize(true,value))}catch{sticky=true}
    return value;
  }
  function seal() {
    if(sealed)sticky=true;
    sealed=true;
    return Object.freeze({lines:Object.freeze(rows.slice()),actualEventCount:rows.length,actualTraceUTF8LFBytes:bytes,actualObservationAttempts:attempts,get actualPostSealAttempts(){return late},get actualTraceStickyH(){return sticky},get actualAllObservationsRecorded(){return !sticky&&attempts===rows.length}});
  }
  return Object.freeze({record,forward,seal});
}

function reduceColdStockMaterialTrace(spec, trace, authority, packagePlan=null) {
  // Pure reducer over separately authenticated exact manifests and an
  // independently verified passive observer. It cannot prove those inputs.
  const fail=k=>{throw Error(k)},need=(x,k)=>{if(!x)fail(k)};
  const int=n=>Number.isSafeInteger(n)&&n>=0;
  const sha=s=>typeof s==="string"&&/^[0-9a-f]{64}$/.test(s);
  const pin=p=>Array.isArray(p)&&p.length===2&&int(p[0])&&sha(p[1]);
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const logical=(p,rootOK=false)=>typeof p==="string"&&(rootOK&&p===""||p.length>0&&p.length<=240&&/^[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/.test(p)&&p.split("/").length<=12&&p.split("/").every(x=>x!=="."&&x!==".."&&x!==".git"));
  const moduleName=n=>typeof n==="string"&&n.length<=240&&/^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$/.test(n);
  const zipType=p=>/\.(?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed)$/.test(p)||/^[A-Za-z0-9_.-]+[.]dist-info\/(?:METADATA|WHEEL)$/.test(p);
  const forbiddenNative=p=>/\.(?:so(?:\.[0-9.]+)?|pyd|dll|dylib|wasm|a|o|exe|pyc)$/i.test(p);
  const parent=p=>p.includes("/")?p.slice(0,p.lastIndexOf("/")):"";
  const exactKeys=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).sort().join("|")===keys.slice().sort().join("|");
  const limits=spec?.limits;
  need(limits&&int(limits.maxEvents)&&limits.maxEvents>0&&limits.maxEvents<=100000&&int(limits.maxTraceBytes)&&limits.maxTraceBytes>0&&limits.maxTraceBytes<=8388608&&int(limits.maxManifestFiles)&&limits.maxManifestFiles>0&&limits.maxManifestFiles<=20000&&int(limits.maxDirectories)&&limits.maxDirectories>0&&limits.maxDirectories<=8192&&int(limits.maxOpenHandles)&&limits.maxOpenHandles>0&&limits.maxOpenHandles<=4096,"limits");
  const pinKeys=["fixture","inputs","nativeModule","nativeRegistry","sourceManifest","observer","expectedResult"];
  need(exactKeys(spec.expectedPins,pinKeys)&&pinKeys.every(k=>pin(spec.expectedPins[k]))&&exactKeys(authority.boundPins,pinKeys)&&pinKeys.every(k=>eq(spec.expectedPins[k],authority.boundPins[k]))&&pin(authority.eventStreamPin)&&pin(authority.actualResultPin)&&eq(authority.actualResultPin,spec.expectedPins.expectedResult),"authority_pins");
  const proofKeys=["coldStart","sameFixtureAndInputs","sameNativeABI","noFixtureOrStockDataMutation","allMaterialPathAndFDOperationsObserved","allDirectoryEnumerationsComplete","immutableMaterialReadBytesBoundToSourceManifest","baseCallResultsAndExceptionsUnchanged","observerBudgetAndCleanupKnown","allResolvedImportsObservedIncludingDynamicAndLate","allResourceReadsObservedThroughTerminal","exactImportOriginIdentity","noOpaqueZIPOrUnknownOrigin","noUnknownFSAccess","knownStopAndCleanup","noDroppedEvents","noPostSealEvents","sourceManifestIndependentlyVerified"];
  need(exactKeys(authority.proofs,proofKeys)&&proofKeys.every(k=>authority.proofs[k]===true),"authority_completeness");
  need(trace&&trace.actualTraceStickyH===false&&trace.actualAllObservationsRecorded===true&&Array.isArray(trace.lines)&&trace.lines.length>0&&trace.lines.length<=limits.maxEvents&&trace.actualEventCount===trace.lines.length&&trace.actualObservationAttempts===trace.lines.length&&trace.actualPostSealAttempts===0,"trace_status");
  const files=new Map(),dirs=new Map([["","baseline"]]),roots=new Set(),registry=new Map();
  need(Array.isArray(spec.roots)&&spec.roots.length>0&&spec.roots.length<=64&&spec.roots.every(p=>logical(p)&&!p.includes("/"))&&new Set(spec.roots).size===spec.roots.length,"roots");
  for(const r of spec.roots)roots.add(r);
  const inRoot=p=>p===""||roots.has(p.split("/")[0]);
  function addDir(p,scope){
    need(logical(p,true)&&inRoot(p),"directory");if(p==="")return;
    const old=dirs.get(p);if(!dirs.has(p))need(dirs.size<limits.maxDirectories,"directory_cap");dirs.set(p,old&&old!==scope?"mixed":scope);
    addDir(parent(p),scope);
  }
  need(Array.isArray(spec.files)&&spec.files.length>0&&spec.files.length<=limits.maxManifestFiles,"manifest_count");
  let manifestBytes=0;
  for(const f of spec.files){
    need(exactKeys(f,["path","bytes","sha256","scope","mode","dataClassification"])&&logical(f.path)&&inRoot(f.path)&&!files.has(f.path)&&int(f.bytes)&&f.bytes<=134217728&&sha(f.sha256)&&f.mode==="100644"&&["stock","generated","baseline"].includes(f.scope)&&["python-source","data-resource"].includes(f.dataClassification),"manifest_file");
    need(!forbiddenNative(f.path)&& (f.dataClassification!=="python-source"||/\.(?:py|pyi)$/.test(f.path)),"data_only");
    files.set(f.path,Object.freeze({...f}));manifestBytes+=f.bytes;need(int(manifestBytes)&&manifestBytes<=1073741824,"manifest_bytes");
    addDir(parent(f.path),f.scope);
  }
  need(Array.isArray(spec.emptyDirectories)&&spec.emptyDirectories.length<=4096,"empty_dirs");
  const emptyPaths=new Set();
  for(const d of spec.emptyDirectories){need(exactKeys(d,["path","scope"])&&logical(d.path)&&inRoot(d.path)&&!dirs.has(d.path)&&!emptyPaths.has(d.path)&&["stock","generated","baseline"].includes(d.scope),"empty_dir");emptyPaths.add(d.path)}
  for(const p of emptyPaths){for(let a=parent(p);a;a=parent(a))need(!emptyPaths.has(a),"empty_dir_descendant")}
  for(const d of spec.emptyDirectories)addDir(d.path,d.scope);
  for(const p of files.keys())need(!dirs.has(p),"file_dir_collision");need(dirs.size<=limits.maxDirectories,"directory_cap");
  need(Array.isArray(spec.nativeRegistry)&&spec.nativeRegistry.length<=10000,"registry");
  for(const n of spec.nativeRegistry){need(exactKeys(n,["name","kind","identity"])&&moduleName(n.name)&&["builtin","frozen"].includes(n.kind)&&sha(n.identity)&&!registry.has(n.name),"registry_row");registry.set(n.name,n)}
  need(eq(sha256StockTraceAsciiLF(canonicalStockSourceManifestLines(spec)),spec.expectedPins.sourceManifest)&&eq(sha256StockTraceAsciiLF(canonicalStockNativeRegistryLines(spec)),spec.expectedPins.nativeRegistry),"canonical_manifest_registry_pin");
  const childPaths=new Map([...dirs.keys()].map(d=>[d,[]]));for(const p of [...files.keys(),...dirs.keys()])if(p)childPaths.get(parent(p)).push(p);
  function children(d){return childPaths.get(d).map(p=>p.split("/").at(-1)).sort()}
  const chosen=new Set(),retainedDirs=new Set(),opens=new Map(),openedFiles=new Set(),imports=new Map(),reads=new Map(),negatives=new Set(),lists=new Map();
  const retainFile=p=>{const f=files.get(p);need(f,"unknown_file");if(f.scope!=="baseline"){chosen.add(p);let d=parent(p);while(d){retainedDirs.add(d);d=parent(d)}}};
  const retainDir=p=>{need(dirs.has(p),"unknown_dir");if(p&&dirs.get(p)!=="baseline"){let d=p;while(d){retainedDirs.add(d);d=parent(d)}}};
  const enumeratedSubtrees=new Set();function retainSubtree(p){if(enumeratedSubtrees.has(p))return;enumeratedSubtrees.add(p);retainDir(p);for(const child of childPaths.get(p)){if(files.has(child))retainFile(child);else retainSubtree(child)}}
  const ids=new Set();let bytes=0,readCalls=0,readReturned=0;
  for(let i=0;i<trace.lines.length;i++){
    const line=trace.lines[i];need(typeof line==="string"&&line.length<=262144&&/^[\x20-\x7e]+$/.test(line),"trace_line");bytes+=line.length+1;need(bytes<=limits.maxTraceBytes,"trace_bytes");
    let e;try{e=JSON.parse(line)}catch{fail("trace_json")}need(Array.isArray(e)&&e.length>=2&&e[0]===i+1&&JSON.stringify(e)===line,"trace_sequence");
    const op=e[1],v=e.slice(2);
    if(op==="lookup"){
      need(v.length===2&&logical(v[0],true)&&inRoot(v[0])&&["file","dir","missing"].includes(v[1]),"lookup_shape");
      const [p,k]=v;let expected=files.has(p)?"file":dirs.has(p)?"dir":"missing";need(k===expected,"lookup_identity");
      if(k==="file")retainFile(p);else if(k==="dir")retainDir(p);else negatives.add(p);
    }else if(op==="open"){
      need(v.length===2&&logical(v[0])&&inRoot(v[0])&&int(v[1])&&!ids.has(v[1])&&opens.size<limits.maxOpenHandles,"open_shape");
      const [p,h]=v;need(files.has(p),"open_identity");retainFile(p);openedFiles.add(p);ids.add(h);opens.set(h,{p,offset:0});
    }else if(op==="read"||op==="pread"){
      need(v.length===4&&v.every(int)&&opens.has(v[0]),"read_shape");
      const [h,off,asked,actual]=v,o=opens.get(h),f=files.get(o.p);
      need(actual<=asked&&int(off+actual)&& (actual===0||off+actual<=f.bytes)&& (op==="pread"||off===o.offset),"read_extent");
      if(op==="read")o.offset=off+actual;
      const r=reads.get(o.p)??{calls:0,returnedBytes:0,minOffset:null,maxEnd:null};r.calls++;r.returnedBytes+=actual;need(int(r.returnedBytes),"read_sum");if(actual){r.minOffset=r.minOffset===null?off:Math.min(r.minOffset,off);r.maxEnd=Math.max(r.maxEnd??0,off+actual)}reads.set(o.p,r);readCalls++;readReturned+=actual;need(int(readReturned),"read_sum");
    }else if(op==="seek"){
      need(v.length===3&&v.every(int)&&opens.has(v[0]),"seek_shape");const o=opens.get(v[0]);need(o.offset===v[1],"seek_origin");o.offset=v[2];
    }else if(op==="close"){
      need(v.length===1&&int(v[0])&&opens.has(v[0]),"close_shape");opens.delete(v[0]);
    }else if(op==="readdir"){
      need(v.length===2&&logical(v[0],true)&&inRoot(v[0])&&dirs.has(v[0])&&Array.isArray(v[1])&&v[1].length<=2048&&v[1].every(n=>logical(n)&&!n.includes("/"))&&new Set(v[1]).size===v[1].length,"readdir_shape");
      const [p,names]=v;need(eq(names.slice().sort(),children(p)),"readdir_membership");if(lists.has(p))need(eq(lists.get(p),names),"readdir_order");lists.set(p,names.slice());retainDir(p);
      // Conservative: do not substitute fabricated placeholders or remove
      // enumerated descendants merely because no individual read was seen.
      retainSubtree(p);
    }else if(op==="import"){
      need(v.length===3&&moduleName(v[0])&&["file","builtin","frozen","namespace"].includes(v[1]),"import_shape");
      const [n,k,p]=v;const binding=[k,p];if(imports.has(n))need(eq(imports.get(n),binding),"import_origin_changed");
      if(k==="file"){need(logical(p)&&inRoot(p)&&files.has(p),"import_file");retainFile(p)}
      else if(k==="namespace"){need(Array.isArray(p)&&p.length>0&&p.length<=64&&new Set(p).size===p.length&&p.every(d=>logical(d,true)&&inRoot(d)&&dirs.has(d)),"namespace");for(const d of p)retainDir(d)}
      else need(sha(p)&&registry.has(n)&&registry.get(n).kind===k&&registry.get(n).identity===p,"native_origin");
      imports.set(n,binding);
    }else fail("unsupported_event");
  }
  need(bytes===trace.actualTraceUTF8LFBytes&&eq(sha256StockTraceAsciiLF(trace.lines),authority.eventStreamPin)&&opens.size===0&&imports.size>0,"terminal_trace");
  for(const [n,[k,p]] of imports)if(k==="file")need(openedFiles.has(p),"import_file_not_observed_open");
  for(const p of negatives)need(!chosen.has(p)&&!retainedDirs.has(p),"negative_path_changed");
  const rows=[...chosen].sort().map(p=>files.get(p));
  const raw=rows.reduce((s,r)=>s+r.bytes,0);need(int(raw),"raw_sum");
  const dirRows=[...retainedDirs].sort(),readRows=[...reads].sort((a,b)=>a[0].localeCompare(b[0])).map(([path,r])=>({path,sha256:files.get(path).sha256,...r}));
  const actualCandidateRawProjection={fileCount:rows.length,rawBytes:raw,maxFileBytes:rows.reduce((x,r)=>Math.max(x,r.bytes),0),directoryCount:dirRows.length,raw72KiBChunks:Math.ceil(raw/73728),bestGenericCombinedFileUpperBound:512,bestGenericCombinedExpandedBytes:6291456,possibleUnderCombinedCountAndRawOnly:rows.length<=512&&raw<=6291456&&rows.every(r=>r.bytes<=1048576)};
  let packageMeasured=null;
  if(packagePlan!==null){
    need(exactKeys(packagePlan,["directory","zips"])&&Array.isArray(packagePlan.zips)&&packagePlan.zips.length<=3,"package_plan");
    const seen=new Set(),seenDirs=new Set();
    const checkFile=e=>{
      need(exactKeys(e,["path","bytes","sha256"])&&chosen.has(e.path)&&!seen.has(e.path)&&int(e.bytes)&&sha(e.sha256)&&e.bytes===files.get(e.path).bytes&&e.sha256===files.get(e.path).sha256&&e.bytes<=1048576,"package_file");
      seen.add(e.path);let d=parent(e.path);while(d){seenDirs.add(d);d=parent(d)}
    };
    let dirBytes=0,dirCount=0,dirUsed=packagePlan.directory!==null;
    if(dirUsed){
      const d=packagePlan.directory;need(exactKeys(d,["containerPin","independentExactContentsPin","files"])&&pin(d.containerPin)&&d.containerPin[0]>0&&d.containerPin[0]<=2097152&&pin(d.independentExactContentsPin)&&Array.isArray(d.files)&&d.files.length>0&&d.files.length<=256,"package_directory");
      const nodes=new Set();for(const f of d.files){checkFile(f);dirBytes+=f.bytes;let p=f.path;while(p){nodes.add(p);p=parent(p)}}dirCount=d.files.length;need(dirBytes<=2097152&&nodes.size<=1024,"package_directory_limits");
    }
    need(packagePlan.zips.length<=(dirUsed?2:3),"package_zip_slots");
    const zipMeasured=[];for(const z of packagePlan.zips){
      need(exactKeys(z,["wirePin","independentExactContentsPin","entries"])&&pin(z.wirePin)&&z.wirePin[0]>0&&z.wirePin[0]<=262144&&pin(z.independentExactContentsPin)&&Array.isArray(z.entries)&&z.entries.length>0&&z.entries.length<=128,"package_zip");
      let expanded=0;const local=new Set();
      for(const e of z.entries){
        need(e&&logical(e.path)&&!local.has(e.path),"package_zip_entry");local.add(e.path);
        if(e.kind==="dir"){need(exactKeys(e,["kind","path"])&&retainedDirs.has(e.path)&&!files.has(e.path),"package_zip_dir");seenDirs.add(e.path)}
        else {need(e.kind==="file"&&exactKeys(e,["kind","path","bytes","sha256"])&&zipType(e.path),"package_zip_type");const {kind,...f}=e;checkFile(f);expanded+=e.bytes}
      }
      need(expanded<=2097152,"package_zip_expanded");zipMeasured.push({entries:z.entries.length,expandedBytes:expanded,wireBytes:z.wirePin[0]});
    }
    need(seen.size===chosen.size&&[...chosen].every(p=>seen.has(p))&&dirRows.every(p=>seenDirs.has(p)),"package_incomplete");
    packageMeasured={actualDirectoryFiles:dirCount,actualDirectoryRawBytes:dirBytes,actualZIPs:zipMeasured,GO_suppliedGenericCapPredicatesOnly:true,independentExactContainerAndZIPReadbackRequired:true,H_representationAndSameGuestCandidateSemanticsNotProvenByReducer:true};
  }
  return {GO_observation_bound_reduced_material_candidate_source_only:true,actualCandidateFiles:rows,actualCandidateRosterPin:sha256StockTraceAsciiLF(rows.map(f=>JSON.stringify([f.path,f.bytes,f.sha256,f.scope,f.mode,f.dataClassification]))),actualRetainedLogicalDirectories:dirRows,actualDirectoryEnumerationConstraints:[...lists].sort((a,b)=>a[0].localeCompare(b[0])),actualObservedMissingPaths:[...negatives].sort(),actualResolvedImportOrigins:[...imports].sort((a,b)=>a[0].localeCompare(b[0])),actualFileReadSummaries:readRows,actualReadCalls:readCalls,actualReadReturnedBytes:readReturned,actualTraceBytes:bytes,actualCandidateRawProjection,suppliedMeasuredGenericPackageRejoin:packageMeasured,H_independentActualTraceAuthorityAndCandidateParityStillRequired:true,H_noFormalGuestOrNativeCapacityClaim:true};
}

function runColdStockMaterialSyntheticSelftest() {
  const assert=(x,k)=>{if(!x)throw Error("synthetic_"+k)};
  const clone=x=>JSON.parse(JSON.stringify(x));
  const fake=c=>c.repeat(64),pin=(n,c)=>[n,fake(c)];
  const file=(path,bytes,c,scope="stock")=>({path,bytes,sha256:fake(c),scope,mode:"100644",dataClassification:path.endsWith(".py")?"python-source":"data-resource"});
  const limits={maxEvents:100,maxTraceBytes:65536,maxManifestFiles:50,maxDirectories:100,maxOpenHandles:8};
  const spec={limits,roots:["jax","jaxlib","stdlib"],files:[file("jax/__init__.py",12,"a"),file("jax/api.py",30,"b"),file("jax/lazy.py",7,"c"),file("jax/data.txt",10,"d"),file("jax/_unused.py",99,"e"),file("jaxlib/version.py",8,"f"),file("stdlib/site.py",5,"1","baseline")],emptyDirectories:[{path:"jax/optional",scope:"stock"}],nativeRegistry:[{name:"_lx_static_pjrt",kind:"builtin",identity:fake("2")},{name:"sys",kind:"builtin",identity:fake("3")}]};
  spec.expectedPins={fixture:pin(1,"4"),inputs:pin(1,"5"),nativeModule:pin(1,"6"),nativeRegistry:sha256StockTraceAsciiLF(canonicalStockNativeRegistryLines(spec)),sourceManifest:sha256StockTraceAsciiLF(canonicalStockSourceManifestLines(spec)),observer:pin(1,"7"),expectedResult:pin(1,"8")};
  const proofKeys=["coldStart","sameFixtureAndInputs","sameNativeABI","noFixtureOrStockDataMutation","allMaterialPathAndFDOperationsObserved","allDirectoryEnumerationsComplete","immutableMaterialReadBytesBoundToSourceManifest","baseCallResultsAndExceptionsUnchanged","observerBudgetAndCleanupKnown","allResolvedImportsObservedIncludingDynamicAndLate","allResourceReadsObservedThroughTerminal","exactImportOriginIdentity","noOpaqueZIPOrUnknownOrigin","noUnknownFSAccess","knownStopAndCleanup","noDroppedEvents","noPostSealEvents","sourceManifestIndependentlyVerified"];
  const authorityFor=(trace,s=spec)=>({boundPins:clone(s.expectedPins),eventStreamPin:sha256StockTraceAsciiLF(trace.lines),actualResultPin:clone(s.expectedPins.expectedResult),proofs:Object.fromEntries(proofKeys.map(k=>[k,true]))});
  const events=[
    ["lookup","jax/__init__.py","file"],["open","jax/__init__.py",1],["read",1,0,12,12],["close",1],["import","jax","file","jax/__init__.py"],
    ["open","jax/api.py",2],["read",2,0,10,10],["seek",2,10,15],["read",2,15,20,15],["pread",2,0,3,3],["close",2],["import","jax.api","file","jax/api.py"],
    ["open","jax/data.txt",3],["read",3,0,20,10],["close",3],
    ["lookup","jax/not_present.py","missing"],["lookup","jax/optional","dir"],
    ["open","jaxlib/version.py",4],["read",4,0,8,8],["close",4],["import","jaxlib.version","file","jaxlib/version.py"],
    ["open","stdlib/site.py",5],["read",5,0,5,5],["close",5],["import","site","file","stdlib/site.py"],["import","sys","builtin",fake("3")],["import","_lx_static_pjrt","builtin",fake("2")],
    // A later import/read arises after earlier work, not only startup.
    ["open","jax/lazy.py",6],["read",6,0,7,7],["close",6],["import","jax.lazy","file","jax/lazy.py"]
  ];
  const collect=list=>{const c=createPassiveStockTraceCollector(limits);for(const e of list)c.record(e);return c.seal()};
  const evalRows=(es=events,s=spec,change=null,packagePlan=null)=>{const t=collect(es),a=authorityFor(t,s);if(change)change(a,t);return reduceColdStockMaterialTrace(s,t,a,packagePlan)};
  assert(sha256StockTraceAsciiLF(["abc"])[1]==="edeaaff3f1774ad2888673770c6d64097e391bc362d7d6fb34982ddf0efd18cb"&&sha256StockTraceAsciiLF([])[1]==="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","sha");
  let positive=1,negative=0;
  const t=collect(events),auth=authorityFor(t),r=reduceColdStockMaterialTrace(spec,t,auth);
  assert(r.actualCandidateRawProjection.fileCount===5&&r.actualCandidateRawProjection.rawBytes===67&&r.actualCandidateFiles.some(f=>f.path==="jax/lazy.py")&&!r.actualCandidateFiles.some(f=>f.path==="jax/_unused.py"||f.path.startsWith("stdlib/")),"closure");
  assert(r.actualObservedMissingPaths.includes("jax/not_present.py")&&r.actualRetainedLogicalDirectories.includes("jax/optional")&&r.actualFileReadSummaries.find(f=>f.path==="jax/api.py").returnedBytes===28,"file_read_and_paths");positive++;
  const entries=r.actualCandidateFiles.map(f=>({kind:"file",path:f.path,bytes:f.bytes,sha256:f.sha256}));entries.push({kind:"dir",path:"jax/optional"});
  const pack={directory:null,zips:[{wirePin:pin(95,"9"),independentExactContentsPin:pin(8,"a"),entries}]};
  const packaged=reduceColdStockMaterialTrace(spec,t,auth,pack);assert(packaged.suppliedMeasuredGenericPackageRejoin.GO_suppliedGenericCapPredicatesOnly===true&&packaged.suppliedMeasuredGenericPackageRejoin.H_representationAndSameGuestCandidateSemanticsNotProvenByReducer===true,"pack");positive++;
  const listed=evalRows([...events,["readdir","jax",["data.txt","api.py","__init__.py","lazy.py","optional","_unused.py"]]]);
  assert(listed.actualCandidateFiles.some(f=>f.path==="jax/_unused.py")&&listed.actualCandidateRawProjection.rawBytes===166,"conservative_dir");positive++;
  const object={tag:"same"};let calls=0;const c=createPassiveStockTraceCollector(limits);assert(c.forward(null,()=>{calls++;return object},[],()=>["lookup","jax/api.py","file"])===object&&calls===1,"return_identity");
  const original=new Error("synthetic");let caught=null;try{c.forward(null,()=>{calls++;throw original},[],()=>["lookup","jax/not_present.py","missing"])}catch(e){caught=e}assert(caught===original&&calls===2,"exception_identity");const snap=c.seal();assert(!snap.actualTraceStickyH&&snap.actualEventCount===2,"observer");positive++;
  c.record(["lookup","jax/api.py","file"]);assert(snap.actualTraceStickyH&&snap.actualPostSealAttempts===1,"postseal_sticky");negative++;
  const limited=createPassiveStockTraceCollector({maxEvents:1,maxTraceBytes:1000});limited.record(["lookup","jax/api.py","file"]);assert(limited.forward(null,()=>object,[],()=>["lookup","jax/api.py","file"])===object&&limited.seal().actualTraceStickyH,"overflow_preserves");negative++;
  function reject(f){let rejected=false;try{f()}catch{rejected=true}assert(rejected,"negative_accepted");negative++}
  reject(()=>evalRows(events,spec,a=>{a.proofs.allResolvedImportsObservedIncludingDynamicAndLate=false}));
  reject(()=>evalRows(events,spec,a=>{a.proofs.allResourceReadsObservedThroughTerminal=false}));
  reject(()=>evalRows(events,spec,a=>{a.proofs.baseCallResultsAndExceptionsUnchanged=false}));
  reject(()=>evalRows(events,spec,a=>{a.proofs.allDirectoryEnumerationsComplete=false}));
  reject(()=>evalRows(events,spec,a=>{a.proofs.immutableMaterialReadBytesBoundToSourceManifest=false}));
  reject(()=>evalRows(events,spec,a=>{a.proofs.noOpaqueZIPOrUnknownOrigin=false}));
  reject(()=>evalRows(events,spec,a=>{a.eventStreamPin[1]=fake("0")}));
  reject(()=>evalRows(events,spec,a=>{a.actualResultPin[1]=fake("0")}));
  const changed=clone(spec);changed.files[0].sha256=fake("0");reject(()=>evalRows(events,changed));
  reject(()=>evalRows([...events,["import","jax._unused","file","jax/_unused.py"]]));
  reject(()=>evalRows([...events,["import","unknown_native","builtin",fake("3")]]));
  reject(()=>evalRows([...events,["import","jax.api","file","jax/lazy.py"]]));
  reject(()=>evalRows([...events,["read",999,0,1,1]]));
  reject(()=>evalRows([...events,["open","jax/api.py",7],["read",7,1,1,1],["close",7]]));
  reject(()=>evalRows([...events,["open","jax/api.py",7]]));
  reject(()=>evalRows([...events,["lookup","jax/api.py","missing"]]));
  reject(()=>evalRows([...events,["readdir","jax",["api.py"]]]));
  reject(()=>evalRows([...events,["opaque_zip","jax.zip"]]));
  const cap=clone(pack);cap.zips[0].wirePin[0]=262145;reject(()=>reduceColdStockMaterialTrace(spec,t,auth,cap));
  const missing=clone(pack);missing.zips[0].entries.pop();reject(()=>reduceColdStockMaterialTrace(spec,t,auth,missing));
  const duplicate=clone(pack);duplicate.zips[0].entries.push(duplicate.zips[0].entries[0]);reject(()=>reduceColdStockMaterialTrace(spec,t,auth,duplicate));
  const badSHA=clone(pack);badSHA.zips[0].entries[0].sha256=fake("0");reject(()=>reduceColdStockMaterialTrace(spec,t,auth,badSHA));
  const badSeq={...t,lines:t.lines.slice()};badSeq.lines[0]=badSeq.lines[0].replace("[1,","[2,");const aseq=authorityFor(badSeq);reject(()=>reduceColdStockMaterialTrace(spec,badSeq,aseq));
  const parentFirst=clone(spec);parentFirst.emptyDirectories.push({path:"jax/optional/child",scope:"stock"});parentFirst.expectedPins.sourceManifest=sha256StockTraceAsciiLF(canonicalStockSourceManifestLines(parentFirst));
  const childFirst=clone(parentFirst);childFirst.emptyDirectories.reverse();assert(JSON.stringify(sha256StockTraceAsciiLF(canonicalStockSourceManifestLines(childFirst)))===JSON.stringify(parentFirst.expectedPins.sourceManifest),"same_canonical_empty_pin");
  reject(()=>evalRows(events,parentFirst));reject(()=>evalRows(events,childFirst));
  const exactDir=clone(spec);exactDir.limits.maxDirectories=5;assert(evalRows(events,exactDir).actualCandidateRawProjection.fileCount===5,"exact_directory_cap");positive++;
  const tooFewDirs=clone(spec);tooFewDirs.limits.maxDirectories=4;let capCode=null;try{evalRows(events,tooFewDirs)}catch(e){capCode=e.message}
  assert(capCode==="directory_cap","insertion_directory_cap");negative++;
  const nativeFile=clone(spec);nativeFile.files.push(file("jax/bad.so",4,"f"));nativeFile.expectedPins.sourceManifest=sha256StockTraceAsciiLF(canonicalStockSourceManifestLines(nativeFile));reject(()=>evalRows(events,nativeFile));
  return {positive,negative,syntheticCandidateFiles:5,syntheticCandidateRawBytes:67,syntheticConservativeDirectoryBytes:166,syntheticGenericCapsOnly:true,actualGuestStarts:0,actualFileReads:0,actualNativeOrCI:0};
}

export {sha256StockTraceAsciiLF,canonicalStockSourceManifestLines,canonicalStockNativeRegistryLines,createPassiveStockTraceCollector,reduceColdStockMaterialTrace,runColdStockMaterialSyntheticSelftest};
