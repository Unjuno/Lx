import {createHash} from 'node:crypto';
import {constants, existsSync, lstatSync, fstatSync, openSync, closeSync, readSync,
        writeSync, fsyncSync, mkdirSync, realpathSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

function deepFreeze(value) {
  if (value && typeof value==='object' && !Object.isFrozen(value)) {
    for (const nested of Object.values(value)) deepFreeze(nested);
    Object.freeze(value);
  }
  return value;
}
export const spec = deepFreeze({
  'transfer-session.mjs': {
    old: [19357, 'e4f44b76a3707cceb706f36bc5028dcaa9cfdd4e2762a13aeee18a2956c82a32'],
    next: [19359, 'd8b3fa7c1011d2acb11d80fb8ba6163e55768cb5d68b0b1fccb20f44c30554d5'],
    substitutions: [
      ['export const l1TransferMax=1024*1024, l1ChunkSize=64*1024;',
       'export const l1TransferMax=2*1024*1024, l1ChunkSize=64*1024;'],
      ['Start a private segmented transfer of at most 1 MiB with a fixed expected SHA-256.',
       'Start a private segmented transfer of at most 2 MiB with a fixed expected SHA-256.']
    ]
  },
  'runner-diagnostics.mjs': {
    old: [10238, 'd01b0a3a54c93ad5e2e22a0d28792596bbccd2081bb80b2753ae7ed999a09f6f'],
    next: [10238, 'f2bcd2ba34ca21d3f3600392545ea1a66043d586bf5d2b5726cb44d61a314727'],
    substitutions: [['segmented_transfer_bytes:1048576', 'segmented_transfer_bytes:2097152']]
  }
});
const pin = bytes => [bytes.length, createHash('sha256').update(bytes).digest('hex')];
const same = (a,b) => a.length===b.length && a.every((x,i)=>x===b[i]);
const stamp = z => [z.dev,z.ino,z.mode,z.uid,z.gid,z.nlink,z.size,z.mtimeNs,z.ctimeNs];
function demand(ok, label) { if (!ok) throw new Error(label); }

export function amend(name, input) {
  const rule = spec[name];
  demand(Object.hasOwn(spec,name) && Buffer.isBuffer(input), 'exact named Buffer input required');
  demand(same(pin(input),rule.old), 'old source pin mismatch');
  let text=new TextDecoder('utf-8',{fatal:true}).decode(input);
  for (const [old,next] of rule.substitutions) {
    const i=text.indexOf(old);
    demand(i>=0 && i===text.lastIndexOf(old),'exact one old literal required');
    text=text.slice(0,i)+next+text.slice(i+old.length);
  }
  const bytes=Buffer.from(text,'utf8');
  demand(same(pin(bytes),rule.next),'new source pin mismatch');
  return bytes;
}

function exactSource(root,name) {
  demand(path.isAbsolute(root) && realpathSync(root)===root && lstatSync(root).isDirectory(),
         'canonical absolute source directory required');
  const file=path.join(root,name), size=spec[name].old[0];
  const fd=openSync(file,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
  try {
    const pre=fstatSync(fd,{bigint:true});
    demand(pre.isFile() && pre.nlink===1n && pre.size===BigInt(size) &&
      same(stamp(pre),stamp(lstatSync(file,{bigint:true}))), 'exact regular source metadata');
    const bytes=Buffer.alloc(size);
    for(let off=0;off<size;) {
      const n=readSync(fd,bytes,off,size-off,null);
      demand(n>0,'short source');off+=n;
    }
    demand(same(stamp(pre),stamp(fstatSync(fd,{bigint:true}))) &&
      same(stamp(pre),stamp(lstatSync(file,{bigint:true}))), 'source changed during read');
    return bytes;
  } finally {closeSync(fd);}
}

function makeOverlay(src) {
  return Object.entries(spec).map(([name])=>{
    const old=exactSource(src,name), next=amend(name,old);
    return {name, old:pin(old), next:pin(next), bytes:next};
  });
}
function emitFresh(src,output,rows) {
  demand(path.isAbsolute(output) && path.resolve(output)===output &&
      realpathSync(path.dirname(output))===path.dirname(output) && !existsSync(output),
      'fresh canonical absolute output required');
  const rel=path.relative(src,output);
  demand(rel==='..' || rel.startsWith('..'+path.sep) || path.isAbsolute(rel),
      'output must be outside historical source root');
  mkdirSync(output,{mode:0o700});
  const root=lstatSync(output,{bigint:true});
  demand(root.isDirectory() && realpathSync(output)===output,'fresh canonical output root');
  const rootId=z=>[z.dev,z.ino,z.mode];
  for (const row of rows) {
    const fd=openSync(path.join(output,row.name),
      constants.O_RDWR|constants.O_CREAT|constants.O_EXCL|constants.O_NOFOLLOW,0o600);
    try {
      for(let off=0;off<row.bytes.length;) {
        const n=writeSync(fd,row.bytes,off,row.bytes.length-off,null);
        demand(n>0,'short output write');off+=n;
      }
      fsyncSync(fd);
      const written=fstatSync(fd,{bigint:true});
      demand(written.isFile() && written.nlink===1n && written.size===BigInt(row.bytes.length),
        'fresh output ordinary size');
      const readback=Buffer.alloc(row.bytes.length);
      for(let off=0;off<readback.length;) {
        const n=readSync(fd,readback,off,readback.length-off,off);
        demand(n>0,'short output readback');off+=n;
      }
      demand(same(pin(readback),row.next) &&
        same(stamp(written),stamp(fstatSync(fd,{bigint:true}))) &&
        same(stamp(written),stamp(lstatSync(path.join(output,row.name),{bigint:true}))),
        'sameFD output readback or named stamp mismatch');
    } finally {closeSync(fd);}
  }
  demand(same(rootId(root),rootId(lstatSync(output,{bigint:true}))) &&
      realpathSync(output)===output,'output root identity changed');
}

export function main(args) {
  const [op,src,out,...rest]=args;
  demand(!rest.length && ((op==='verify' && src && !out)||(op==='emit'&&src&&out)),
    'usage: node segmented-transfer-v2-overlay.mjs verify <absolute-source-dir> | emit <absolute-source-dir> <fresh-output-dir>');
  const rows=makeOverlay(src);
  if (op==='emit') emitFresh(src,out,rows);
  return {
    schema:'lx.segmented-transfer-source-overlay/v2',
    segmentedBytes:2097152, chunkBytes:65536,
    files:rows.map(({name,old,next})=>({name,old,next})),
    emitted:op==='emit',
    sourceOnly:true,
    siteDeployment:false, nativeExecution:false, formalCaseAdmission:false
  };
}
if (process.argv[1] && fileURLToPath(import.meta.url)===path.resolve(process.argv[1])) {
  try {console.log(JSON.stringify(main(process.argv.slice(2)),null,2));}
  catch(error){console.error(error.message);process.exitCode=1;}
}
