#!/usr/bin/env node
/* Build host only. Outputs one existing GPT Sites Worker distribution from a
 * legitimate complete old Site build. No GitHub/Sites/R2 actions or network.
 * An operator must independently establish authority of the inventory pin.
 */
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {constants,openSync,closeSync,readSync,writeFileSync,fstatSync,lstatSync,realpathSync,existsSync,
 mkdirSync,readdirSync,fsyncSync,fchmodSync} from "node:fs";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {acceptExactPrivateCaseManifest,composeFromCanonicalSource,exactCanonicalSourcePins,
 exactPrivateCaseManifestPin,exactPublicSelectorTemplatePin,renderImage26Selector} from "./compose-lx-six-gpt-sites-entry.mjs";
const root=dirname(dirname(fileURLToPath(import.meta.url)));
const ENTRY="server/index.js",SELECTOR="server/image26-project-selector-disabled.mjs";
const CAP=64*1024*1024,INVENTORY_CAP=512*1024,PRIVATE_CASE_CAP=8*1024;
const BASE=[61982720,"afb91a0452c6f381bcc40dd14aa78ddd26634a551cbea394a44a9fff8e709916"];
const hex=x=>typeof x==="string"&&/^[0-9a-f]{64}$/.test(x);
const sha=x=>createHash("sha256").update(x).digest("hex");
const pin=x=>[x.byteLength,sha(x)];
const mode=s=>Number(s.mode&0o777n);
const identity=s=>[s.dev,s.ino,s.nlink,s.size,s.mode,s.mtimeNs,s.ctimeNs].map(String);
const normal=x=>typeof x==="string"&&x.length>0&&x.length<=320&&
 /^[A-Za-z0-9_.\/-]+$/.test(x)&&!x.startsWith("/")&&x.split("/").every(n=>n&&n!=="."&&n!=="..");
const json=b=>JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b));
function readOnce(p,n,expected,maxBytes=CAP){
 assert(Number.isSafeInteger(maxBytes)&&maxBytes>=0&&maxBytes<=CAP);
 assert.equal(realpathSync(p),p,"symlinks or substituted paths are not allowed");
 const before=lstatSync(p,{bigint:true});
 assert(before.isFile()&&before.nlink===1n&&before.size>=0n&&before.size<=BigInt(maxBytes),
  "unbounded or nonregular source leaf: "+p);
 assert((before.mode&0o7000n)===0n,"special permission bits are forbidden: "+p);
 if(n!==undefined)assert.equal(before.size,BigInt(n));
 const fd=openSync(p,constants.O_RDONLY|constants.O_NOFOLLOW);
 try{
  assert.deepEqual(identity(fstatSync(fd,{bigint:true})),identity(before));
  const bytes=Buffer.alloc(Number(before.size));
  for(let off=0;off<bytes.byteLength;){
   const nread=readSync(fd,bytes,off,bytes.byteLength-off,null);
   assert(nread>0,"short or replaced leaf: "+p);
   off+=nread;
  }
  assert.deepEqual(identity(fstatSync(fd,{bigint:true})),identity(before));
  assert.deepEqual(identity(lstatSync(p,{bigint:true})),identity(before));
  if(expected!==undefined)assert.equal(sha(bytes),expected,"immutable input mismatch "+p);
  return {bytes,mode:mode(before)};
 }finally{closeSync(fd);}
}
function walk(base,relative=""){
 const here=resolve(base,relative);assert.equal(realpathSync(here),here);
 return readdirSync(here,{withFileTypes:true}).flatMap(x=>{
  const p=relative+x.name;assert(normal(p));
  if(x.isDirectory())return walk(base,p+"/");
  assert(x.isFile(),"nonregular baseline or add-on leaf: "+p);return [p];
 });
}
function syncDir(p){const fd=openSync(p,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_DIRECTORY);try{fsyncSync(fd);}finally{closeSync(fd);}}
function outputFile(base,p,bytes,wantMode){
 assert(normal(p));const abs=join(base,p);mkdirSync(dirname(abs),{recursive:true,mode:0o700});
 assert.equal(realpathSync(dirname(abs)),dirname(abs));
 const fd=openSync(abs,constants.O_WRONLY|constants.O_CREAT|constants.O_EXCL|constants.O_NOFOLLOW,0o600);
 try{writeFileSync(fd,bytes);fchmodSync(fd,wantMode);fsyncSync(fd);}finally{closeSync(fd);}
 syncDir(dirname(abs));
}
const [fg,dir,fo,dst,fh,verified]=process.argv.slice(2);
assert(process.argv.length===8&&fg==="--verified-local-input"&&fo==="--new-unstamped-output"&&fh==="--verified-old-inventory-sha256"&&hex(verified),
 "Independently approved existing v71 complete local baseline and exact inventory SHA required.");
const input=resolve(dir),out=resolve(dst);
assert.equal(realpathSync(input),input);assert(!existsSync(out));
assert(!out.startsWith(input+"/")&&!input.startsWith(out+"/")&&out!==input);
assert(!out.startsWith(root+"/")&&!root.startsWith(out+"/")&&out!==root,"fresh output must be separate from source");
const oldRoot=join(input,"baseline"),addRoot=join(input,"addons");
/* The Git checkout has no case values or owner authority. The separate exact
 * private input is validated before any baseline bytes or output writes. */
const [cn,ch]=exactPrivateCaseManifestPin;
const boundCase=acceptExactPrivateCaseManifest(readOnce(join(input,"private-case-bindings.json"),cn,ch,PRIVATE_CASE_CAP).bytes);
const expectedEntry=boundCase.expected_renderings.single_six_entry;
const manifest=readOnce(join(input,"old-inventory.json"),undefined,verified,INVENTORY_CAP).bytes;
const oldProof=json(manifest);
assert(oldProof.version_number===71&&oldProof.archive_bytes===BASE[0]&&oldProof.archive_sha256===BASE[1]&&
 Array.isArray(oldProof.regular_files)&&oldProof.regular_files.length===105,"complete old immutable v71 inventory does not match");
const recipe=json(readOnce(join(root,"material-contract.json"),5766,"d4f9b1ff3c9c2bdc3000c35d18cea7f78c15926359247a36b0e644ab850f0793").bytes);
assert(recipe.schema==="lx.gpt-sites.runtime.build-material-contract/v2"&&recipe.entry.path===ENTRY&&
 recipe.entry.source==="canonical_compose_with_separately_pinned_private_case_input");
assert.equal(recipe.private_case_build_input.supplied_file,"private-case-bindings.json");
assert.deepEqual(recipe.private_case_build_input.pin_of_exact_private_manifest_bytes,exactPrivateCaseManifestPin);
assert(recipe.private_case_build_input.required===true&&recipe.private_case_build_input.no_enable_or_deployment_authority===true);
const old=new Map(),adds=new Map();
for(const r of oldProof.regular_files){
 assert(normal(r?.path)&&!old.has(r.path)&&hex(r.sha256)&&Number.isSafeInteger(r.bytes)&&r.bytes>=0&&r.bytes<=CAP&&
  Number.isInteger(r.mode_bits)&&r.mode_bits>=0&&r.mode_bits<=0o777,"unknown old leaf/mode, duplicate or unsafe mode");
 old.set(r.path,r);
}
for(const row of recipe.new_server){
 assert(normal(row?.path)&&row.path.startsWith("server/")&&!old.has(row.path)&&!adds.has(row.path),
  "additive material collision or unsafe path");
 if(row.path===SELECTOR){
  assert(row.source==="reviewed_template_bound_at_build"&&Object.keys(row).length===2);
  const [bytes,sha256]=boundCase.expected_renderings.image_selector;
  adds.set(row.path,{path:row.path,bytes,sha256});
 }else{
  assert(Object.keys(row).length===3&&Number.isSafeInteger(row.bytes)&&row.bytes>0&&row.bytes<=CAP&&hex(row.sha256),
   "ambiguous additive material pin");
  adds.set(row.path,row);
 }
}
assert(old.has(ENTRY)&&adds.has(SELECTOR)&&adds.size===18&&Array.isArray(recipe.separate_gzip_not_uploaded)&&recipe.separate_gzip_not_uploaded.length===6);
const names=[...old.keys(),...adds.keys()];
assert(!names.some((x,i)=>names.some((y,j)=>i!==j&&x.startsWith(y+"/"))),"file/directory collision");
assert.deepEqual(walk(oldRoot).sort(),[...old.keys()].sort(),"old leaf missing or unlisted");
assert.deepEqual(walk(addRoot).sort(),[...adds.keys()].filter(p=>p!==SELECTOR).sort(),"physical add-on leaf missing or unlisted");
const [tn,th]=exactPublicSelectorTemplatePin;
const template=readOnce(join(root,"server-addons",SELECTOR+".in"),tn,th,64*1024).bytes;
const selector=Buffer.from(renderImage26Selector(new TextDecoder("utf-8",{fatal:true}).decode(template),boundCase),"utf8");
/* Preserve the exact separately supplied hosting identity. It does not
 * participate in source generation and is never emitted separately here. */
readOnce(join(input,"hosting.json"),103,"dac6e846bf02e68e573484d9ed290f5c679fe7d493c367319266701bcf7b8c05");
const inputs=Object.fromEntries(Object.entries(exactCanonicalSourcePins).map(([name,[n,h]])=>[name,
 readOnce(join(root,"source-v71",name),n,h).bytes.toString("utf8")
]));
const candidate=composeFromCanonicalSource(inputs,boundCase),prepared=Buffer.from(candidate.entry,"utf8");
assert.deepEqual(pin(prepared),expectedEntry);
const oldEntry=old.get(ENTRY),oldBytes=readOnce(join(oldRoot,ENTRY),oldEntry.bytes,oldEntry.sha256);
assert.equal(oldBytes.mode,oldEntry.mode_bits);
process.umask(0o077);
mkdirSync(out,{mode:0o700});assert.equal(realpathSync(out),out);
for(const [path,row] of old){
 if(path===ENTRY)continue;
 const leaf=readOnce(join(oldRoot,path),row.bytes,row.sha256);assert.equal(leaf.mode,row.mode_bits);
 outputFile(out,path,leaf.bytes,leaf.mode);
}
for(const [path,row] of adds){
 const bytes=path===SELECTOR?selector:readOnce(join(addRoot,path),row.bytes,row.sha256).bytes;
 outputFile(out,path,bytes,0o644);
}
outputFile(out,ENTRY,prepared,oldEntry.mode_bits);
const expectedNames=names.sort();
assert.deepEqual(walk(out).sort(),expectedNames,"fresh output leaf set differs");
assert.equal(expectedNames.length,123);
const afterInventory=expectedNames.map(path=>{
 const row=old.get(path)||adds.get(path);
 const [n,h]=path===ENTRY?expectedEntry:[row.bytes,row.sha256];
 const wantMode=old.has(path)?row.mode_bits:0o644;
 const reopened=readOnce(join(out,path),n,h);
 assert.equal(reopened.mode,wantMode,"fresh output mode differs: "+path);
 return {path,bytes:n,sha256:h,mode_bits:reopened.mode};
});
const afterInventoryPin=pin(Buffer.from(JSON.stringify(afterInventory)+"\n","utf8"));
syncDir(out);syncDir(dirname(out));
/* Inventory evidence goes to stdout, not into the provider payload tree. */
console.log(JSON.stringify({result:"one_local_unstamped_existing_site_worker",output:out,
 old_original_nonentry_leaves_preserved:104,server_additions:18,entry:expectedEntry,
 old_authority_inventory_sha256:verified,after_regular_file_count:afterInventory.length,
 after_inventory_json_lf_pin:afterInventoryPin,after_inventory:afterInventory,
 next:"existing stamp and supported unpublished Site validation, separately authorized",
 github_writes:0,ci_operations:0,provider_operations:0,guest_starts:0}));
