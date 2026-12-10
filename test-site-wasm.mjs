import assert from 'node:assert/strict';
import worker,{fixedWasmProbe} from './worker.mjs';
const bytes=Buffer.from('0061736d010000000105016000017f030201000707010372756e00000a06010400412a0b','hex');
const module=new WebAssembly.Module(bytes);
assert.deepEqual(await fixedWasmProbe(module),{runtime:'site_worker',wasm_module:true,value:42});
assert.equal((await fixedWasmProbe(null)).code,'site_wasm_module_unavailable');
const ask=new Request('https://l1.test/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list'})});
const {result}=await (await worker.fetch(ask)).json();
assert.ok(result.tools.some(x=>x.name==='runner_probe_wasm'));
