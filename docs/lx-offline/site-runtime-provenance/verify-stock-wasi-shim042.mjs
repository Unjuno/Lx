// Verify only the stock browser_wasi_shim 0.4.2 fixture; no package execution.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import vm from 'node:vm';
import { pathToFileURL } from 'node:url';
const rows = [
  {
    "path": "LICENSE-APACHE",
    "bytes": 11357,
    "sha256": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
  },
  {
    "path": "LICENSE-MIT",
    "bytes": 1023,
    "sha256": "23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3"
  },
  {
    "path": "dist/debug.js",
    "bytes": 414,
    "sha256": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
    "git": "b7e03accbd70afae265ba4fdfcb712ac88225657"
  },
  {
    "path": "dist/fd.js",
    "bytes": 1906,
    "sha256": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
    "git": "f71cd9b697fcd88296decb4f98891769a0281792"
  },
  {
    "path": "dist/fs_mem.js",
    "bytes": 12206,
    "sha256": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
    "git": "35f0026855c7fabd70dd9d46df671036ecddc19a"
  },
  {
    "path": "dist/fs_opfs.js",
    "bytes": 2280,
    "sha256": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
    "git": "b9b8b3c5fa04c9e6e5a1d60e7a75073d1ea92797"
  },
  {
    "path": "dist/index.js",
    "bytes": 316,
    "sha256": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
    "git": "ee618558c431843a728588303a7808d2db440603"
  },
  {
    "path": "dist/strace.js",
    "bytes": 318,
    "sha256": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
    "git": "a7573568f2c2325384e71a54e96b038cd443a139"
  },
  {
    "path": "dist/wasi.js",
    "bytes": 16429,
    "sha256": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
    "git": "02579a144f96e652ead09fc848205ac7f7f932ee"
  },
  {
    "path": "dist/wasi_defs.js",
    "bytes": 9027,
    "sha256": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
    "git": "90b025279e23539f7e03bf0e17b19921f3a235e0"
  },
  {
    "path": "package.json",
    "bytes": 1373,
    "sha256": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"
  }
];
const edges = {
  "dist/debug.js": [],
  "dist/fd.js": [
    "./wasi_defs.js"
  ],
  "dist/fs_mem.js": [
    "./debug.js",
    "./wasi_defs.js",
    "./fd.js"
  ],
  "dist/fs_opfs.js": [
    "./wasi_defs.js",
    "./fd.js"
  ],
  "dist/index.js": [
    "./wasi.js",
    "./fd.js",
    "./fs_mem.js",
    "./fs_opfs.js",
    "./strace.js",
    "./wasi_defs.js"
  ],
  "dist/strace.js": [],
  "dist/wasi.js": [
    "./wasi_defs.js",
    "./debug.js"
  ],
  "dist/wasi_defs.js": []
};
const bindings = Object.freeze(["WASI","File","OpenFile","ConsoleStdout","PreopenDirectory","Directory"]);
const expected = new Map(rows.map(r => [r.path, r]));
const hash = (algo,b) => crypto.createHash(algo).update(b).digest('hex');
const fail = message => { throw Error(message); };
const requireExact = (x,message) => { if (!x) fail(message); };
const eq = (x,y) => JSON.stringify(x) === JSON.stringify(y);
const stamp = s => [s.dev,s.ino,s.mode,s.uid,s.gid,s.nlink,s.size,s.mtimeNs,s.ctimeNs].map(String);
const identity = (p) => {
  const z = fs.lstatSync(p,{bigint:true});
  requireExact(z.isDirectory() && !z.isSymbolicLink(),'directory type mismatch');
  return stamp(z);
};
const sorted = arr => [...arr].sort();
const rootNames = ['LICENSE-APACHE','LICENSE-MIT','dist','package.json'];
const distNames = rows.filter(r => r.git).map(r => r.path.slice(5));
const readBounded = (p, n) => {
  const f = fs.openSync(p, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
  try {
    const z = fs.fstatSync(f,{bigint:true});
    requireExact(z.isFile() && z.nlink === 1n && z.size === BigInt(n),'invalid leaf size/type');
    const b = Buffer.alloc(n);
    let cursor=0;
    while (cursor<n) {
      const got=fs.readSync(f,b,cursor,n-cursor,cursor);
      requireExact(got>0,'short leaf');
      cursor+=got;
    }
    requireExact(fs.readSync(f,Buffer.alloc(1),0,1,n)===0,'unexpected leaf suffix');
    requireExact(eq(stamp(z),stamp(fs.fstatSync(f,{bigint:true}))) &&
      eq(stamp(z),stamp(fs.lstatSync(p,{bigint:true}))),'leaf metadata changed');
    return b;
  } finally { fs.closeSync(f); }
};
export function readFixture(dir) {
  const root = path.resolve(dir);
  requireExact(fs.realpathSync(root)===root,'fixture path has symlink');
  const dist=path.join(root,'dist');
  const before=identity(root), sub=identity(dist);
  const namespace=()=>{
    requireExact(eq(sorted(fs.readdirSync(root)),sorted(rootNames)),'root namespace mismatch');
    requireExact(eq(sorted(fs.readdirSync(dist)),sorted(distNames)),'dist namespace mismatch');
  };
  namespace();
  const contents=new Map(rows.map(r=>[r.path,readBounded(path.join(root,r.path),r.bytes)]));
  namespace();
  requireExact(eq(identity(root),before) && eq(identity(dist),sub),'directory metadata changed');
  return contents;
}
export async function verifyFixture(contents) {
  requireExact(contents instanceof Map && eq(sorted(contents.keys()),sorted(expected.keys())),'selected file roster mismatch');
  for (const r of rows) {
    const b=contents.get(r.path);
    requireExact(Buffer.isBuffer(b) && b.length===r.bytes && hash('sha256',b)===r.sha256,'size/SHA mismatch: '+r.path);
    if (r.git) requireExact(hash('sha1',Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]))===r.git,'Git blob mismatch: '+r.path);
  }
  const pkg=JSON.parse(contents.get('package.json').toString('utf8'));
  requireExact(pkg.name==='@bjorn3/browser_wasi_shim' && pkg.version==='0.4.2' &&
    pkg.type==='module' && pkg.main==='dist/index.js' && pkg.types==='dist/index.d.ts' &&
    pkg.typings==='./typings/index.d.ts' && pkg.license==='MIT OR Apache-2.0' &&
    pkg.exports['.'].types==='./typings/index.d.ts' &&
    pkg.exports['.'].import==='./dist/index.js' && pkg.exports['.'].default==='./dist/index.js','package export mismatch');
  requireExact(typeof vm.SourceTextModule==='function','Node requires --experimental-vm-modules');
  const context=vm.createContext(Object.create(null),{codeGeneration:{strings:false,wasm:false}});
  const modules=new Map();
  const deny=()=>fail('dynamic import forbidden');
  const reqs = m => {
    requireExact(typeof m.linkRequests==='function' && typeof m.instantiate==='function' &&
      m.moduleRequests!=null,'Node moduleRequests/linkRequests/instantiate required');
    return Array.from(m.moduleRequests,r=>{
      requireExact(r && typeof r.specifier==='string' && r.phase==='evaluation' &&
        Object.keys(r.attributes||{}).length===0,'unsupported module request shape');
      return r.specifier;
    });
  };
  for (const r of rows.filter(r=>r.git)) {
    const m = new vm.SourceTextModule(new TextDecoder('utf-8',{fatal:true}).decode(contents.get(r.path)),{
      identifier:r.path,context,importModuleDynamically:deny
    });
    requireExact(eq(reqs(m),edges[r.path]),'static import roster mismatch: '+r.path);
    modules.set(r.path,m);
  }
  const probe=new vm.SourceTextModule('import { '+bindings.join(', ')+' } from "./dist/index.js";',{
    identifier:'probe.mjs',context,importModuleDynamically:deny
  });
  const checkedEdges = [...modules.values()].reduce((n,m)=>n+reqs(m).length,0);
  requireExact(checkedEdges===14 && eq(reqs(probe),['./dist/index.js']),'static edge count mismatch');
  modules.set('probe.mjs',probe);
  for (const [name,m] of modules) {
    const targets=reqs(m).map(spec=>{
      requireExact(/^\.\/[A-Za-z0-9_./-]+\.js$/.test(spec),'nonrelative module request');
      const wanted=name==='probe.mjs'?['./dist/index.js']:edges[name];
      requireExact(wanted && wanted.includes(spec),'unexpected module request');
      const resolved=path.posix.normalize(path.posix.join(path.posix.dirname(name),spec));
      requireExact(modules.has(resolved) && resolved!=='probe.mjs','missing module target');
      return modules.get(resolved);
    });
    m.linkRequests(targets);
  }
  for (const m of [probe,...[...modules.values()].filter(m=>m!==probe)]) {
    if (m.status==='unlinked') m.instantiate();
  }
  requireExact([...modules.values()].every(m=>m.status==='linked'),'not all modules linked');
  return {version:'0.4.2',files:rows.length,jsFiles:modules.size-1,jsBytes:42896,selectedBytes:56649,
    stockStaticEdges:checkedEdges,requiredBindings:bindings,allLinked:true,evaluation:0,guest:0};
}
if (process.argv[1] && import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href) {
  if (process.argv.length!==3) fail('Usage: node --experimental-vm-modules verify-stock-wasi-shim042.mjs FIXTURE_DIR');
  console.log(JSON.stringify(await verifyFixture(readFixture(process.argv[2]))));
}
