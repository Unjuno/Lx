import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';

const root=process.argv[2];
const read=(f)=>fs.readFileSync(root+'/'+f,'utf8');
const put=(f,d)=>fs.writeFileSync(root+'/'+f,d);
const sum=(b)=>createHash('sha256').update(b).digest('hex');
const loader=read('cpython-loader.mjs'), probe=read('cpython-probe.mjs');
if (!fs.existsSync(root+'/numpy-wheel.mjs')) {
 assert(loader.includes('import l1Stdlib from "./cpython-stdlib.bin";') && probe.includes("import('./numpy-wheel.bin')"));
 assert.equal(sum(fs.readFileSync(root+'/cpython-stdlib.bin')),'2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28');
 assert.equal(sum(fs.readFileSync(root+'/numpy-wheel.bin')),'a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf');
 process.exit(0);
}
const wheel=read('numpy-wheel.mjs');
const std=loader.match(/^const l1Stdlib="([A-Za-z0-9+/=]+)";$/m);
const wh=wheel.match(/^export default "([A-Za-z0-9+/=]+)";\s*$/);
assert(std && wh,'Unexpected legacy fixture');
const stdBytes=Buffer.from(std[1],'base64'), whBytes=Buffer.from(wh[1],'base64');
assert.equal(sum(stdBytes),'2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28');
assert.equal(sum(whBytes),'a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf');
const exact=(s,a,b)=>{assert.equal(s.split(a).length,2);return s.replace(a,b);};
const loaderNext=exact(exact(loader,std[0],'import l1Stdlib from "./cpython-stdlib.bin";'),'Uint8Array.from(atob(l1Stdlib),c=>c.charCodeAt(0))','new Uint8Array(l1Stdlib)');
const probeNext=exact(exact(probe,"import('./numpy-wheel.mjs')","import('./numpy-wheel.bin')"),'Uint8Array.from(atob(wheel),c=>c.charCodeAt(0))','new Uint8Array(wheel)');
put('cpython-stdlib.bin',stdBytes);put('numpy-wheel.bin',whBytes);
put('cpython-loader.mjs',loaderNext);put('cpython-probe.mjs',probeNext);
fs.unlinkSync(root+'/numpy-wheel.mjs');
console.log(JSON.stringify({space_saved: Buffer.byteLength(loader)+Buffer.byteLength(probe)+Buffer.byteLength(wheel)-Buffer.byteLength(loaderNext)-Buffer.byteLength(probeNext)-stdBytes.length-whBytes.length}));
