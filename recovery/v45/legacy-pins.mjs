const assets=Object.freeze({
 stdlib:Object.freeze({bytes:2545550,sha256:'2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28'}),
 numpy_wheel:Object.freeze({bytes:2960568,sha256:'a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf'}),
});
const prefix='research-runner/legacy-archive/v1/';
export async function fetchLegacyAsset(bucket,role) {
 if(!Object.hasOwn(assets,role))throw Error('legacy_asset_role_invalid');
 const expected=assets[role];
 const fail=(reason)=>Error('legacy_'+role+'_'+reason);
 let object;
 try{object=await bucket?.get(prefix+expected.sha256);}catch{throw fail('unavailable');}
 if(!object?.body)throw fail('missing');
 if(object.size!==expected.bytes){await object.body.cancel().catch(()=>{});throw fail('size_mismatch');}
 const data=new Uint8Array(expected.bytes);
 const reader=object.body.getReader();
 let pos=0;
 try{
  for(;;){
   let item;
   try{item=await reader.read();}catch{throw fail('unavailable');}
   if(item.done)break;
   if(!(item.value instanceof Uint8Array)||pos+item.value.byteLength>data.byteLength)throw fail('size_mismatch');
   data.set(item.value,pos);pos+=item.value.byteLength;
  }
 }catch(e){await reader.cancel().catch(()=>{});throw e;}finally{reader.releaseLock();}
 if(pos!==data.byteLength)throw fail('size_mismatch');
 const sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(x=>x.toString(16).padStart(2,'0')).join('');
 if(sha!==expected.sha256)throw fail('hash_mismatch');
 return data;
}
