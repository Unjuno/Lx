import test from 'node:test';
import { verifyDenseInt32ZarrV3, DenseZarrError, DENSE_INT32_LIMITS } from '../server-addons/server/wasi/fixed-profile/dense-int32-zarr-v3.mjs';

// Synthetic format-level vectors only. Raw and RLE Zstandard frames below are
// actual RFC 8878 representations. Dummy entropy-coded payloads are used only
// for rejection and adapter-boundary tests, never as a successful decoder proof.
const assert = (v,m='assertion') => { if(!v) throw Error(m); };
const enc = s => Uint8Array.from(s, c=>c.charCodeAt(0));
function join(...parts) {
  const n=parts.reduce((s,p)=>s+p.length,0), b=new Uint8Array(n);let o=0;
  for(const p of parts){b.set(p,o);o+=p.length} return b;
}
function block(type,size,payload,last=true) {
  const h=(size<<3)|(type<<1)|(last?1:0);
  return join(Uint8Array.of(h&255,(h>>>8)&255,(h>>>16)&255),payload);
}
function frame(rawSize, blocks, options={}) {
  let head;
  const width=options.width??1;
  if(options.unknown) head=Uint8Array.of(0,options.windowDescriptor??0);
  else if(width===1) { assert(rawSize<=255); head=Uint8Array.of(32,rawSize); }
  else if(width===2) {
    const n=rawSize-256;assert(n>=0&&n<=65535);
    head=Uint8Array.of(96,n&255,(n>>>8)&255);
  } else if(width===4) head=Uint8Array.of(160,rawSize&255,(rawSize>>>8)&255,(rawSize>>>16)&255,(rawSize>>>24)&255);
  else if(width===8) {
    let n=BigInt(rawSize);const bytes=[224];for(let i=0;i<8;i++){bytes.push(Number(n&255n));n>>=8n}
    head=Uint8Array.from(bytes);
  } else throw Error('test frame width');
  return join(Uint8Array.of(0x28,0xb5,0x2f,0xfd),head,...blocks);
}
const rawFrame=(raw,options={})=>frame(raw.length,[block(0,raw.length,raw)],options);
function fixture(o={}) {
  const shape=o.shape??[3,5], chunkShape=o.chunkShape??[2,3], fillValue=o.fillValue??-7,
    endian=o.endian??'little', level=o.level??0,
    values=o.values??Array.from({length:shape[0]*shape[1]},(_,i)=>i-5);
  const expected={shape,chunkShape,fillValue,endian,level,values};
  const metadata={zarr_format:3,node_type:'array',shape,data_type:'int32',
    chunk_grid:{name:'regular',configuration:{chunk_shape:chunkShape}},
    chunk_key_encoding:{name:'default',configuration:{separator:'/'}},
    fill_value:fillValue,codecs:[{name:'bytes',configuration:{endian}},
      {name:'zstd',configuration:{level,checksum:false}}],attributes:{},storage_transformers:[]};
  const rawByKey=new Map(), chunks=[], [h,w]=shape,[ch,cw]=chunkShape;
  for(let r=0;r<Math.ceil(h/ch);r++)for(let c=0;c<Math.ceil(w/cw);c++){
    const raw=new Uint8Array(ch*cw*4), d=new DataView(raw.buffer);let k=0;
    for(let y=0;y<ch;y++)for(let x=0;x<cw;x++){
      const i=r*ch+y,j=c*cw+x,n=i<h&&j<w?values[i*w+j]:fillValue;
      d.setInt32(4*k++,n,endian==='little');
    }
    const key='c/'+r+'/'+c;rawByKey.set(key,raw);
    chunks.push([key,rawFrame(raw,o.frameOptions??{})]);
  }
  return {expected,metadata,chunks,rawByKey};
}
const metaBytes=f=>enc(JSON.stringify(f.metadata));
const call=(f,decoder)=>verifyDenseInt32ZarrV3(metaBytes(f),f.chunks,f.expected,decoder);
const setFirst=(f,bytes)=>{f.chunks[0]=[f.chunks[0][0],bytes];return f;};
const editFirst=(f,fn)=>{const b=f.chunks[0][1].slice();fn(b);return setFirst(f,b);};
const dummyEntropy=f=>{
  const b=Array.from(f.rawByKey.values())[0];
  return frame(b.length,[block(2,3,Uint8Array.of(1,2,3))]);
};
export function runSyntheticZarrSmoke() {
  const passed=[];
  const good=(name,fn)=>{fn();passed.push(name)};
  const bad=(name,code,fn)=>{
    let e;try{fn()}catch(x){e=x}
    assert(e instanceof DenseZarrError && e.code===code,name+': '+(e?.code??'not rejected'));passed.push(name);
  };
  good('raw-little-edge-padding-shuffled-roster',()=>{
    const f=fixture();f.chunks.reverse();
    const r=call(f,()=>{throw Error('raw frame must not call adapter')});
    assert(r.status==='artifact_match'&&r.logicalCells===15&&r.paddingCells===9&&r.chunks===4&&
      r.decodedBytes===96&&r.rawRleChunks===4&&r.externalDecoderChunks===0&&r.sum===30);
  });
  good('raw-big-endian-signed',()=>{
    const f=fixture({endian:'big',values:[-2147483648,2147483647,...Array(13).fill(-2)]});
    const r=call(f);assert(r.logicalCells===15&&r.sum===-27&&r.paddingCells===9);
  });
  good('rle-actual-frame',()=>{
    const f=fixture({shape:[2,3],chunkShape:[2,3],values:Array(6).fill(-1)});
    setFirst(f,frame(24,[block(1,24,Uint8Array.of(255))]));
    const r=call(f);assert(r.rawRleChunks===1&&r.sum===-6&&r.paddingCells===0);
  });
  good('mixed-raw-rle-blocks-one-frame',()=>{
    const f=fixture({shape:[2,3],chunkShape:[2,3],values:[-1,-1,-1,2,3,4]});
    const raw=f.rawByKey.get('c/0/0');
    setFirst(f,frame(raw.length,[block(1,12,Uint8Array.of(255),false),block(0,12,raw.subarray(12))]));
    assert(call(f).sum===6);
  });
  good('unknown-content-size-bounded-window',()=>assert(call(fixture({frameOptions:{unknown:true}})).logicalCells===15));
  good('two-byte-content-size-plus-256',()=>{
    const f=fixture({shape:[8,8],chunkShape:[8,8],frameOptions:{width:2}});
    assert(call(f).decodedBytes===256);
  });
  good('four-byte-content-size-small',()=>assert(call(fixture({frameOptions:{width:4}})).rawRleChunks===4));
  good('eight-byte-content-size-small',()=>assert(call(fixture({frameOptions:{width:8}})).rawRleChunks===4));
  good('metadata-whitespace-key-order-checksum-omitted',()=>{
    const f=fixture();delete f.metadata.codecs[1].configuration.checksum;
    const reversed=Object.fromEntries(Object.entries(f.metadata).reverse());
    const r=verifyDenseInt32ZarrV3(enc(JSON.stringify(reversed,null,2)+'\n'),f.chunks,f.expected);
    assert(r.logicalCells===15);
  });
  bad('duplicate-decoded-json-key','metadata_duplicate_key',()=>{
    const f=fixture(),s=JSON.stringify(f.metadata).replace('"zarr_format":3','"zarr_format":3,"zarr\\u005fformat":3');
    verifyDenseInt32ZarrV3(enc(s),f.chunks,f.expected);
  });
  bad('metadata-bom','metadata_encoding',()=>{const f=fixture();verifyDenseInt32ZarrV3(join(Uint8Array.of(239,187,191),metaBytes(f)),f.chunks,f.expected)});
  bad('metadata-over-cap','metadata_size',()=>{const f=fixture();verifyDenseInt32ZarrV3(new Uint8Array(DENSE_INT32_LIMITS.metadataBytes+1),f.chunks,f.expected)});
  bad('metadata-oversized-own-byteLength-spoof','metadata_size',()=>{
    const f=fixture(), b=new Uint8Array(DENSE_INT32_LIMITS.metadataBytes+1);
    Object.defineProperty(b,'byteLength',{value:4});verifyDenseInt32ZarrV3(b,f.chunks,f.expected);
  });
  const resizableSupported=!!Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'resizable');
  if(resizableSupported) bad('metadata-resizable-buffer-spoof','metadata_size',()=>{
    const f=fixture(), b=new Uint8Array(new ArrayBuffer(4,{maxByteLength:8}));
    Object.defineProperty(b,'buffer',{value:new ArrayBuffer(4)});verifyDenseInt32ZarrV3(b,f.chunks,f.expected);
  });
  const sharedSupported=typeof SharedArrayBuffer==='function';
  if(sharedSupported) bad('metadata-shared-buffer-spoof','metadata_size',()=>{
    const f=fixture(), b=new Uint8Array(new SharedArrayBuffer(4));
    Object.defineProperty(b,'buffer',{value:new ArrayBuffer(4)});verifyDenseInt32ZarrV3(b,f.chunks,f.expected);
  });
  if(sharedSupported) bad('metadata-shared-buffer-prototype-spoof','metadata_size',()=>{
    const f=fixture(), sb=new SharedArrayBuffer(4), b=new Uint8Array(sb);
    Object.setPrototypeOf(sb,ArrayBuffer.prototype);verifyDenseInt32ZarrV3(b,f.chunks,f.expected);
  });
  bad('metadata-complexity','metadata_complexity',()=>{
    const f=fixture();f.metadata.attributes={x:[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]};
    call(f);
  });
  bad('metadata-integer-overflow','metadata_integer',()=>{
    const f=fixture(),s=JSON.stringify(f.metadata).replace('"zarr_format":3','"zarr_format":9007199254740993');
    verifyDenseInt32ZarrV3(enc(s),f.chunks,f.expected);
  });
  bad('metadata-fraction-rejected','metadata_json',()=>{
    const f=fixture(),s=JSON.stringify(f.metadata).replace('"zarr_format":3','"zarr_format":3.0');
    verifyDenseInt32ZarrV3(enc(s),f.chunks,f.expected);
  });
  bad('metadata-unknown-key','metadata_profile',()=>{const f=fixture();f.metadata.extra=true;call(f)});
  bad('metadata-boolean-shape','metadata_profile',()=>{const f=fixture();f.metadata.shape=[true,5];call(f)});
  bad('metadata-grid-mismatch','metadata_grid',()=>{const f=fixture();f.metadata.chunk_grid.configuration.chunk_shape=[1,3];call(f)});
  bad('metadata-separator-mismatch','metadata_keys',()=>{const f=fixture();f.metadata.chunk_key_encoding.configuration.separator='.';call(f)});
  bad('metadata-transformer','metadata_extensions',()=>{const f=fixture();f.metadata.storage_transformers=[{}];call(f)});
  bad('metadata-endian-mismatch','metadata_codecs',()=>{const f=fixture();f.metadata.codecs[0].configuration.endian='big';call(f)});
  bad('metadata-checksum-unsupported','metadata_zstd',()=>{const f=fixture();f.metadata.codecs[1].configuration.checksum=true;call(f)});
  bad('metadata-level-mismatch','metadata_zstd',()=>{const f=fixture();f.metadata.codecs[1].configuration.level=23;call(f)});
  bad('expected-sparse-values','expected_values',()=>{const f=fixture();delete f.expected.values[0];call(f)});
  bad('expected-size-cap','expected_size',()=>{const f=fixture();f.expected.shape=[65537,2];call(f)});
  bad('duplicate-chunk','chunk_roster',()=>{const f=fixture();f.chunks[3]=f.chunks[0];call(f)});
  bad('missing-chunk','chunk_roster',()=>{const f=fixture();f.chunks.pop();call(f)});
  bad('alias-chunk-key','chunk_roster',()=>{const f=fixture();f.chunks[0][0]='c/00/0';call(f)});
  bad('extra-chunk-key','chunk_roster',()=>{const f=fixture();f.chunks[0][0]='c/9/9';call(f)});
  bad('chunk-cap','chunk_size',()=>call(setFirst(fixture(),new Uint8Array(DENSE_INT32_LIMITS.encodedChunkBytes+1))));
  bad('chunk-oversized-own-byteLength-spoof','chunk_size',()=>{
    const b=new Uint8Array(DENSE_INT32_LIMITS.encodedChunkBytes+1);
    Object.defineProperty(b,'byteLength',{value:4});call(setFirst(fixture(),b));
  });
  bad('chunk-uint16-prototype-spoof','chunk_size',()=>{
    const b=new Uint16Array([1,2,3]);Object.setPrototypeOf(b,Uint8Array.prototype);
    call(setFirst(fixture(),b));
  });
  bad('encoded-total-cap','chunk_total_size',()=>{
    const f=fixture({shape:[1,17],chunkShape:[1,1]});
    const large=new Uint8Array(DENSE_INT32_LIMITS.encodedChunkBytes);
    f.chunks=f.chunks.map(([k])=>[k,large]);call(f);
  });
  bad('zstd-magic','zstd_magic',()=>call(editFirst(fixture(),b=>{b[0]=0x50})));
  for(const [name,bit] of [['dict',1],['checksum',4],['reserved',8],['unused',16]]) {
    bad('zstd-descriptor-'+name,'zstd_descriptor',()=>call(editFirst(fixture(),b=>{b[4]|=bit})));
  }
  bad('zstd-content-size-mismatch','zstd_content_size',()=>call(editFirst(fixture(),b=>{b[5]++})));
  bad('zstd-window-cap','zstd_window',()=>{
    const f=fixture(),raw=f.rawByKey.get('c/0/0');
    call(setFirst(f,rawFrame(raw,{unknown:true,windowDescriptor:248})));
  });
  bad('zstd-truncated-block-header','zstd_block_header',()=>{const f=fixture();call(setFirst(f,f.chunks[0][1].slice(0,7)))});
  bad('zstd-truncated-block-payload','zstd_block_truncated',()=>{const f=fixture();call(setFirst(f,f.chunks[0][1].slice(0,-1)))});
  bad('zstd-reserved-block-type','zstd_block_type_size',()=>call(editFirst(fixture(),b=>{b[6]|=6})));
  bad('zstd-trailing-byte','zstd_trailing',()=>{const f=fixture();call(setFirst(f,join(f.chunks[0][1],Uint8Array.of(0))))});
  bad('zstd-concatenated-frame','zstd_trailing',()=>{const f=fixture(),b=f.chunks[0][1];call(setFirst(f,join(b,b)))});
  bad('zstd-known-decoded-size-short','zstd_decoded_size',()=>{
    const f=fixture(),raw=f.rawByKey.get('c/0/0');
    call(setFirst(f,frame(raw.length,[block(0,raw.length-4,raw.subarray(0,-4))])));
  });
  bad('zstd-block-count-cap','zstd_block_header',()=>{
    const f=fixture(),raw=f.rawByKey.get('c/0/0'),blocks=[];
    for(let i=0;i<DENSE_INT32_LIMITS.blocks;i++)blocks.push(block(0,0,new Uint8Array(0),false));
    blocks.push(block(0,raw.length,raw));call(setFirst(f,frame(raw.length,blocks)));
  });
  bad('value-mismatch','value_mismatch',()=>{
    const f=fixture(),raw=f.rawByKey.get('c/0/0').slice();raw[0]^=1;
    call(setFirst(f,rawFrame(raw)));
  });
  bad('boundary-padding-mismatch','padding_mismatch',()=>{
    const f=fixture(),key='c/1/1',raw=f.rawByKey.get(key).slice();
    new DataView(raw.buffer).setInt32(raw.length-4,123,true);
    f.chunks[f.chunks.findIndex(r=>r[0]===key)]=[key,rawFrame(raw)];call(f);
  });
  bad('entropy-block-needs-trusted-decoder','zstd_decoder_required',()=>{const f=fixture();call(setFirst(f,dummyEntropy(f)))});
  bad('entropy-decoder-failure','zstd_decoder_failed',()=>{const f=fixture();call(setFirst(f,dummyEntropy(f)),()=>{throw Error('decode unavailable')})});
  bad('entropy-decoder-size','zstd_decoder_size',()=>{
    const f=fixture();call(setFirst(f,dummyEntropy(f)),(b,lim)=>{
      assert(lim.expectedBytes===24&&lim.maxWindowBytes===24);return new Uint8Array(23);
    });
  });
  bad('entropy-decoder-input-mutation','zstd_decoder_mutated_input',()=>{
    const f=fixture();call(setFirst(f,dummyEntropy(f)),(b,lim)=>{b[0]=0;return new Uint8Array(lim.expectedBytes)});
  });
  bad('entropy-decoder-size-own-byteLength-spoof','zstd_decoder_size',()=>{
    const f=fixture();call(setFirst(f,dummyEntropy(f)),(b,lim)=>{
      const raw=new Uint8Array(lim.expectedBytes-1);
      Object.defineProperty(raw,'byteLength',{value:lim.expectedBytes});return raw;
    });
  });
  bad('entropy-decoder-uint16-prototype-spoof','zstd_decoder_size',()=>{
    const f=fixture();call(setFirst(f,dummyEntropy(f)),(b,lim)=>{
      const raw=new Uint16Array(lim.expectedBytes/2);Object.setPrototypeOf(raw,Uint8Array.prototype);
      return raw;
    });
  });
  bad('entropy-decoder-mutation-own-every-spoof','zstd_decoder_mutated_input',()=>{
    const f=fixture();call(setFirst(f,dummyEntropy(f)),(b,lim)=>{
      b[0]=0;Object.defineProperty(b,'every',{value:()=>true});return new Uint8Array(lim.expectedBytes);
    });
  });
  good('all-envelopes-gated-before-decoder',()=>{
    const f=fixture();setFirst(f,dummyEntropy(f));f.chunks[1][1][0]=0;
    let calls=0,e;try{call(f,()=>{calls++;throw Error('must not call')})}catch(x){e=x}
    assert(e instanceof DenseZarrError&&e.code==='zstd_magic'&&calls===0);
  });
  return Object.freeze({status:'synthetic_go',groups:passed.length,passed,
    actualGuest:0,actualArtifacts:0,externalDecoderSuccessClaim:false,
    resizableBufferNegativeExecuted:resizableSupported,sharedBufferNegativeExecuted:sharedSupported});
}
test('bounded dense int32 Zarr artifact oracle',ctx=>{const r=runSyntheticZarrSmoke();assert(r.groups===58+Number(r.resizableBufferNegativeExecuted)+2*Number(r.sharedBufferNegativeExecuted));ctx.diagnostic('LX_ZARR_SYNTH '+JSON.stringify({...r,nodeVersion:process.version}));});
