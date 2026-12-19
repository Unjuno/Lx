// A fixture-only entrance for local LX CI; not linked into the standard Worker.
import {createHash} from 'node:crypto';

const digest = data => createHash('sha256').update(data).digest('hex');
export const directoryPin = Object.freeze([1_008_949, '075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216']);
export const projectPin = Object.freeze([1472, 'fca40891063f4dac3b9c034a51f3c67fc444b9e6c1c0260783ddf55fbd570503']);
const bootstrapPin = 'a2f5930ff34d3419b2f61bdde07c638d3e4f45e18bc6e7feb4c5c30e17764538';
const limit = 2 * 1024 * 1024, headerLimit = 64 * 1024, fileLimit = 1024 * 1024;
const family = /^ase\/(?:[A-Za-z0-9_.-]+\/)*[A-Za-z0-9_.-]+\.py$/;
const metadata = /^ase-3\.25\.0\.dist-info\/(?:METADATA|WHEEL|licenses\/(?:COPYING|COPYING\.LESSER|LICENSE)\.txt)$/;
const keyShape = (value, fields) => value && !Array.isArray(value) &&
 typeof value === 'object' && Object.keys(value).length === fields.length &&
 fields.every(field=>Object.hasOwn(value,field));

function fileBytes(value, [size, hash]) {
 if (!(value instanceof Uint8Array) || value.byteLength !== size) return false;
 return digest(value) === hash;
}
function invalid() { throw new Error('invalid_ase_directory_snapshot'); }

export function parseAseDirectory(raw) {
 if (!(raw instanceof Uint8Array) || raw.length < 13 || raw.length > limit) invalid();
 const bytes=Buffer.from(raw);
 if (!bytes.subarray(0,8).equals(Buffer.from('LXDIR001','ascii'))) invalid();
 const headLen=bytes.readUInt32BE(8), start=12+headLen;
 if (!headLen || headLen>headerLimit || start>bytes.length) invalid();
 const header=bytes.subarray(12,start);
 if (header.some(x=>x>127)) invalid();
 let doc;
 try { doc=JSON.parse(header.toString('ascii')); } catch { invalid(); }
 if (!keyShape(doc,['schema','files']) || doc.schema!=='lx.directory/v1' ||
     !Array.isArray(doc.files) || !doc.files.length || doc.files.length>256) invalid();
 // Require the original canonical encoder, not a JSON interpretation with
 // duplicate keys, alternate number spellings, or ignored fields.
 if (!Buffer.from(JSON.stringify(doc),'ascii').equals(header)) invalid();
 const trie=new Map();
 let cursor=start, last='', nodes=0;
 for (const row of doc.files) {
  if (!keyShape(row,['path','bytes']) || Object.keys(row).join(',')!=='path,bytes') invalid();
  const name=row.path,count=row.bytes;
  if (typeof name!=='string' || name<=last || name.length>240 ||
      !(family.test(name)||metadata.test(name)) || !/^[A-Za-z0-9_.\/-]+$/.test(name) ||
      !Number.isSafeInteger(count) || count<0 || count>fileLimit || cursor+count>bytes.length) invalid();
  const segments=name.split('/');
  if (segments.length>12 || segments.some(part=>part==='.'||part==='..')) invalid();
  let here=trie;
  for (const dir of segments.slice(0,-1)) {
   if (!here.has(dir)) { here.set(dir,new Map()); nodes++; }
   const child=here.get(dir);
   if (!(child instanceof Map)) invalid();
   here=child;
  }
  const leaf=segments.at(-1);
  if (here.has(leaf) || ++nodes>1024) invalid();
  here.set(leaf,bytes.subarray(cursor,cursor+count));
  cursor+=count;last=name;
 }
 if (Object.keys(doc).join(',')!=='schema,files' || cursor!==bytes.length) invalid();
 return {tree:trie,count:doc.files.length};
}

export function admitAseSnapshot(code, options) {
 const {fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,
        artifact,aseCiDirectoryBytes}=options;
 if (typeof code!=='string' || Buffer.byteLength(code)!==720 || digest(code)!==bootstrapPin ||
     fuel!==650_000_000 || workspaceFiles!==undefined || datasetBytes!==undefined ||
     dependencyFiles!==undefined || dependencyBootstrap!==undefined || artifact!==undefined ||
     !Array.isArray(projectFiles) || projectFiles.length!==1 ||
     !keyShape(projectFiles[0],['name','data']) || projectFiles[0].name!=='project.zip' ||
     !fileBytes(projectFiles[0].data,projectPin) || !fileBytes(aseCiDirectoryBytes,directoryPin))
  throw new Error('unapproved_ase_ci_fixture');
 const {tree,count}=parseAseDirectory(aseCiDirectoryBytes);
 if (count!==76 || !tree.get('ase')?.has('__init__.py')) invalid();
 return tree;
}
