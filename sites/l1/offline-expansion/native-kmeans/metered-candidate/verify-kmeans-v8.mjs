import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const binary=readFileSync(process.argv[2]);
assert(WebAssembly.validate(binary),'V8 rejected Wasm bytes');
console.log(JSON.stringify({v8_validation:true,bytes:binary.length,sha256:createHash('sha256').update(binary).digest('hex'),node:process.version,v8:process.versions.v8}));
const m=await WebAssembly.compile(binary);
assert.deepEqual(WebAssembly.Module.exports(m),[{name:'memory',kind:'memory'},{name:'_start',kind:'function'},{name:'__l1_remaining',kind:'global'}]);
console.log(JSON.stringify({v8_static_compile:true,instances_created:0,guest_executed:false,exports:WebAssembly.Module.exports(m),imports:WebAssembly.Module.imports(m).length,max_rss_kib:process.resourceUsage().maxRSS}));
