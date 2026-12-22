import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const root='dist/server';
const entry=path.join(root,'index.js');
const marker=/^const l1BuildRuntimeDigest = "[0-9a-f]{64}";\n/;
const bare=fs.readFileSync(entry,'utf8').replace(marker,'');
const hash=crypto.createHash('sha256');
const fingerprint=(name,data)=>{
 const part=crypto.createHash('sha256').update(data).digest('hex');
 hash.update(JSON.stringify([name,part])+'\n');
};
function walk(dir){return fs.readdirSync(dir,{withFileTypes:true}).sort((a,b)=>a.name<b.name?-1:a.name>b.name?1:0).flatMap(e=>{
 const n=path.join(dir,e.name);return e.isDirectory()?walk(n):e.isFile()?[n]:[];
});}
for(const f of walk(root))fingerprint(path.relative(root,f),f===entry?bare:fs.readFileSync(f));
const digest=hash.digest('hex');
fs.writeFileSync(entry,'const l1BuildRuntimeDigest = '+JSON.stringify(digest)+';\n'+bare);
console.log('runtime build sha256 '+digest);
