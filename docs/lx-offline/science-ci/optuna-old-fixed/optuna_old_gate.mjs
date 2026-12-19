// Old fixed Optuna GridSampler CI inputs only; no new user calibration or Site path.
import {createHash} from 'node:crypto';

const hash=b=>createHash('sha256').update(b).digest('hex');
export const schema='lx.optuna-old-fixed-ci/v1';
export const bootPin=Object.freeze([1023,'bf9c90b4620b700e7f45f3306506e4d7f7bd39a26818ddbfdb5db83c6d45efad']);
export const mediaPins=Object.freeze({
 project:Object.freeze([685,'ac0287252c7a442b705703523fe3a1915aef315df6453b3fdb444305223a13df']),
 directory:Object.freeze([1345891,'1fe169411aa5531818bca771478939b0869bf4d5ebc19a7cda55cdc4c9f18e35']),
 dependencyA:Object.freeze([85885,'83fa7bf6ae60355317f6238b7e01950c556994f973b3e6aa8ca5a7f51e140d64']),
 dependencyB:Object.freeze([182420,'c58f882ff52d02e15fa2d578f59a1679c96543c04dbaa18ba1a42d6a8d83812a']),
});

const regularPath=/^[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/;
const members=/^optuna\//;
const dist=/^optuna-4\.3\.0\.dist-info\//i;
const directMetadata=/^optuna-4\.3\.0\.dist-info\/(?:METADATA|WHEEL)$/i;
const suffix=/\.(?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed)$/;
function shape(x,names){
 return x && typeof x==='object' && !Array.isArray(x) &&
  Object.keys(x).length===names.length && names.every(k=>Object.hasOwn(x,k));
}
function pin(bytes,[size,sha]){
 return bytes instanceof Uint8Array && bytes.byteLength===size && hash(bytes)===sha;
}
function invalid(){throw new Error('invalid_old_optuna_directory');}

export function parseOldOptunaDirectory(raw){
 if(!(raw instanceof Uint8Array)||raw.length<13||raw.length>2*1024*1024)invalid();
 const bytes=Buffer.from(raw);
 if(!bytes.subarray(0,8).equals(Buffer.from('LXDIR001')))invalid();
 const length=bytes.readUInt32BE(8), start=12+length;
 if(length<1 || length>65_536 || start>bytes.length)invalid();
 const hdr=bytes.subarray(12,start);
 if(hdr.some(x=>x>127))invalid();
 let manifest;
 try{manifest=JSON.parse(hdr.toString('ascii'));}catch{invalid();}
 if(!shape(manifest,['schema','files']) || Object.keys(manifest).join(',')!=='schema,files' ||
    manifest.schema!=='lx.directory/v1' || !Array.isArray(manifest.files) ||
    !manifest.files.length || manifest.files.length>256 ||
    !Buffer.from(JSON.stringify(manifest),'ascii').equals(hdr))invalid();
 const tree=new Map();
 let last='', at=start,nodes=0;
 for(const row of manifest.files){
  if(!shape(row,['path','bytes']) || Object.keys(row).join(',')!=='path,bytes')invalid();
  const p=row.path,n=row.bytes;
  if(typeof p!=='string'||p<=last||p.length>240||!regularPath.test(p)||
     !(directMetadata.test(p)||((members.test(p)||dist.test(p))&&suffix.test(p)))||
     !Number.isSafeInteger(n)||n<0||n>1024*1024||at+n>bytes.length)invalid();
  const parts=p.split('/');
  if(parts.length>12||parts.some(s=>s==='.'||s==='..'))invalid();
  let dir=tree;
  for(const component of parts.slice(0,-1)){
   if(!dir.has(component)){dir.set(component,new Map());nodes++;}
   dir=dir.get(component);
   if(!(dir instanceof Map))invalid();
  }
  const leaf=parts.at(-1);
  if(dir.has(leaf)||++nodes>1024)invalid();
  dir.set(leaf,bytes.subarray(at,at+n));
  last=p;at+=n;
 }
 if(at!==bytes.length)invalid();
 return {tree,count:manifest.files.length};
}

export function admitOldOptuna(code,options){
 const {fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,
        artifact,optunaOldFixture}=options;
 if(typeof code!=='string'||!pin(Buffer.from(code),bootPin)||fuel!==650_000_000||
    workspaceFiles!==undefined||datasetBytes!==undefined||projectFiles!==undefined||
    dependencyFiles!==undefined||dependencyBootstrap!==undefined||artifact!==undefined||
    !shape(optunaOldFixture,['schema',...Object.keys(mediaPins)])||optunaOldFixture.schema!==schema||
    !Object.entries(mediaPins).every(([key,expected])=>pin(optunaOldFixture[key],expected)))
  throw new Error('unapproved_old_optuna_fixture');
 const {tree,count}=parseOldOptunaDirectory(optunaOldFixture.directory);
 const oldRdbSource=tree.get('optuna')?.get('storages')?.get('_rdb')?.get('storage.py');
 if(count!==222||!oldRdbSource||hash(oldRdbSource)!=='36eae5b61ba3729095366a670e1336e46269892e99cfa13c0a7fc1f48b9f35b7')invalid();
 return {tree,files:[['project.zip',Buffer.from(optunaOldFixture.project)],
  ['dependency-0.zip',Buffer.from(optunaOldFixture.dependencyA)],
  ['dependency-1.zip',Buffer.from(optunaOldFixture.dependencyB)]]};
}
