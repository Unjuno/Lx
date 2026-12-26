// Bounded, path-free verification of a deliberately narrow Zarr v3 dense int32 profile.
// Original implementation; no filesystem, network, runtime loading or guest execution.
// Format references: Zarr v3 core, regular grid, default key encoding, bytes codec,
// Zarr Extensions zstd codec, RFC 8878 (frame/block envelope).
// Not a universal Zarr reader and not an execution/decoder-attestation mechanism.
// The caller independently binds the immutable artifact receipt and trusted expectation.
export const DENSE_INT32_LIMITS = Object.freeze({
  metadataBytes: 4096, jsonDepth: 12, jsonNodes: 1024,
  logicalCells: 65536, chunkCells: 16384, chunks: 256,
  encodedChunkBytes: 131072, encodedTotalBytes: 2097152,
  decodedTotalBytes: 2097152, windowBytes: 1048576, blocks: 256
});
export class DenseZarrError extends Error {
  constructor(code) { super(code); this.name = 'DenseZarrError'; this.code = code; }
}
const fail = code => { throw new DenseZarrError(code); };
const ck = (yes, code) => { if (!yes) fail(code); };
const own = (o,k) => Object.hasOwn(o,k);
const exactKeys = (o,ks) => o !== null && typeof o === 'object' && !Array.isArray(o) &&
  Object.keys(o).length === ks.length && ks.every(k => own(o,k));
const int32 = n => Number.isInteger(n) && n >= -2147483648 && n <= 2147483647;
const dim = n => Number.isSafeInteger(n) && n > 0;
const pair = v => Array.isArray(v) && v.length === 2 && own(v,0) && own(v,1) && dim(v[0]) && dim(v[1]);
const samePair = (a,b) => pair(a) && pair(b) && a[0] === b[0] && a[1] === b[1];
// Use intrinsic view and buffer accessors, not spoofable own properties.
const typedProto = Object.getPrototypeOf(Uint8Array.prototype);
const intrinsicBuffer = Object.getOwnPropertyDescriptor(typedProto,'buffer').get;
const intrinsicByteLength = Object.getOwnPropertyDescriptor(typedProto,'byteLength').get;
const intrinsicTypedTag = Object.getOwnPropertyDescriptor(typedProto,Symbol.toStringTag).get;
const intrinsicABByteLength = Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
const intrinsicResizable = Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'resizable')?.get;
const byteArray = b => {
  if (b === null || typeof b !== 'object' || !ArrayBuffer.isView(b) ||
      Object.getPrototypeOf(b) !== Uint8Array.prototype || intrinsicTypedTag.call(b) !== 'Uint8Array') return false;
  const actualBuffer=intrinsicBuffer.call(b);
  if(Object.getPrototypeOf(actualBuffer) !== ArrayBuffer.prototype) return false;
  try {
    intrinsicABByteLength.call(actualBuffer); // internal brand, not a forged prototype
    return !intrinsicResizable || !intrinsicResizable.call(actualBuffer);
  } catch { return false; }
};
const viewBytes = b => intrinsicByteLength.call(b);
const copyBytes = (b,n) => {
  const out=new Uint8Array(n); Uint8Array.prototype.set.call(out,b); return out;
};
const snapshot = (b, cap, code) => {
  ck(byteArray(b),code); const n=viewBytes(b);
  ck(n > 0 && n <= cap,code);
  return copyBytes(b,n);
};
const zlevel = n => Number.isInteger(n) && n >= -131072 && n <= 22;

// Strict small ASCII JSON subset. Reject duplicate decoded keys, numeric spellings
// other than integers, non-finite data, excess nesting and non-ASCII/control strings.
// Whitespace, key order and legal JSON string escapes are accepted. This profile
// intentionally excludes nonempty attributes and unrecognized metadata extensions.
function parseSmallMetadata(bytes) {
  const b = snapshot(bytes, DENSE_INT32_LIMITS.metadataBytes, 'metadata_size');
  let s = '';
  for (const x of b) {
    ck(x < 128, 'metadata_encoding');
    s += String.fromCharCode(x);
  }
  let i = 0, count = 0;
  function ws() { while (i < s.length && /[ \t\r\n]/.test(s[i])) i++; }
  function char(c) { ws(); ck(s[i] === c, 'metadata_json'); i++; }
  function string() {
    ws(); ck(s[i] === '"', 'metadata_json');
    const start = i++;
    while (i < s.length) {
      const c = s.charCodeAt(i++);
      if (c === 92) { ck(i < s.length, 'metadata_json'); i++; continue; }
      if (c === 34) {
        let out;
        try { out = JSON.parse(s.slice(start, i)); } catch { fail('metadata_json'); }
        ck(typeof out === 'string' && /^[\x20-\x7e]*$/.test(out), 'metadata_encoding');
        return out;
      }
      ck(c >= 32, 'metadata_json');
    }
    fail('metadata_json');
  }
  function value(depth) {
    ck(++count <= DENSE_INT32_LIMITS.jsonNodes && depth <= DENSE_INT32_LIMITS.jsonDepth, 'metadata_complexity');
    ws(); const c = s[i];
    if (c === '"') return string();
    if (c === '{') {
      i++; const o = Object.create(null); ws();
      if (s[i] === '}') { i++; return o; }
      for (;;) {
        const k = string(); ck(!own(o,k), 'metadata_duplicate_key');
        char(':'); o[k] = value(depth+1); ws();
        if (s[i] === '}') { i++; return o; }
        char(',');
      }
    }
    if (c === '[') {
      i++; const a = []; ws();
      if (s[i] === ']') { i++; return a; }
      for (;;) {
        a.push(value(depth+1)); ws();
        if (s[i] === ']') { i++; return a; }
        char(',');
      }
    }
    for (const [lit,v] of [['true',true],['false',false],['null',null]]) {
      if (s.startsWith(lit,i)) { i += lit.length; return v; }
    }
    const m = /^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));
    ck(m !== null, 'metadata_json');
    i += m[0].length;
    const n = Number(m[0]); ck(Number.isSafeInteger(n), 'metadata_integer');
    return n;
  }
  const o = value(0); ws(); ck(i === s.length, 'metadata_json');
  return o;
}

function expectation(e) {
  ck(exactKeys(e,['shape','chunkShape','fillValue','endian','level','values']) &&
    pair(e.shape) && pair(e.chunkShape) && int32(e.fillValue) &&
    (e.endian === 'little' || e.endian === 'big') && zlevel(e.level), 'expected_profile');
  const [height,width] = e.shape, [ch,cw] = e.chunkShape;
  const cells = height * width, chunkCells = ch * cw;
  ck(Number.isSafeInteger(cells) && cells <= DENSE_INT32_LIMITS.logicalCells &&
    Number.isSafeInteger(chunkCells) && chunkCells <= DENSE_INT32_LIMITS.chunkCells, 'expected_size');
  const gh = Math.ceil(height/ch), gw = Math.ceil(width/cw), chunks = gh*gw;
  ck(Number.isSafeInteger(chunks) && chunks <= DENSE_INT32_LIMITS.chunks &&
    chunks*chunkCells*4 <= DENSE_INT32_LIMITS.decodedTotalBytes, 'expected_size');
  ck(Array.isArray(e.values) && e.values.length === cells, 'expected_values');
  const expectedValues = [];
  for (let i=0;i<cells;i++) {
    ck(own(e.values,i) && int32(e.values[i]),'expected_values');
    expectedValues.push(e.values[i]);
  }
  return {height,width,ch,cw,cells,chunkCells,gh,gw,chunks,fill:e.fillValue,endian:e.endian,level:e.level,expectedValues};
}
function metaGate(m,q) {
  ck(exactKeys(m,['zarr_format','node_type','shape','data_type','chunk_grid','chunk_key_encoding',
    'fill_value','codecs','attributes','storage_transformers']) &&
    m.zarr_format === 3 && m.node_type === 'array' && m.data_type === 'int32' &&
    samePair(m.shape,[q.height,q.width]) && int32(m.fill_value) && m.fill_value === q.fill, 'metadata_profile');
  ck(exactKeys(m.chunk_grid,['name','configuration']) && m.chunk_grid.name === 'regular' &&
    exactKeys(m.chunk_grid.configuration,['chunk_shape']) &&
    samePair(m.chunk_grid.configuration.chunk_shape,[q.ch,q.cw]), 'metadata_grid');
  ck(exactKeys(m.chunk_key_encoding,['name','configuration']) && m.chunk_key_encoding.name === 'default' &&
    exactKeys(m.chunk_key_encoding.configuration,['separator']) &&
    m.chunk_key_encoding.configuration.separator === '/', 'metadata_keys');
  ck(exactKeys(m.attributes,[]) && Array.isArray(m.storage_transformers) &&
    m.storage_transformers.length === 0, 'metadata_extensions');
  const c = m.codecs;
  ck(Array.isArray(c) && c.length === 2 &&
    exactKeys(c[0],['name','configuration']) && c[0].name === 'bytes' &&
    exactKeys(c[0].configuration,['endian']) && c[0].configuration.endian === q.endian &&
    exactKeys(c[1],['name','configuration']) && c[1].name === 'zstd', 'metadata_codecs');
  const z = c[1].configuration;
  ck((exactKeys(z,['level']) || exactKeys(z,['level','checksum'])) &&
    zlevel(z.level) && z.level === q.level && (!own(z,'checksum') || z.checksum === false), 'metadata_zstd');
}

// RFC 8878 envelope: one standard frame, no dictionary or checksum, bounded window,
// optional content size must equal expected decoded bytes. Raw/RLE blocks are
// decoded directly; entropy-coded blocks require an independently trusted decoder.
// A complete envelope does not prove entropy-coded content is valid.
function inspectFrame(frame, expectedBytes) {
  ck(frame.length >= 6 && frame[0] === 0x28 && frame[1] === 0xb5 &&
    frame[2] === 0x2f && frame[3] === 0xfd, 'zstd_magic');
  let p = 4;
  const desc = frame[p++], single = (desc & 32) !== 0, f = desc >>> 6;
  // The restricted profile disallows dictionary, checksum, reserved and unused bits.
  ck((desc & 31) === 0, 'zstd_descriptor');
  let window = 0;
  if (!single) {
    ck(p < frame.length,'zstd_header');
    const wd = frame[p++], base = 2 ** (10 + (wd >>> 3));
    window = base + (base/8)*(wd & 7);
  }
  const len = f === 0 ? (single ? 1 : 0) : f === 1 ? 2 : f === 2 ? 4 : 8;
  ck(p + len <= frame.length, 'zstd_header');
  if (len > 0) {
    let size = 0n;
    for (let j=0;j<len;j++) size |= BigInt(frame[p+j]) << BigInt(j*8);
    if (len === 2) size += 256n;
    ck(size === BigInt(expectedBytes),'zstd_content_size');
    if (single) window = expectedBytes;
    p += len;
  }
  ck(Number.isSafeInteger(window) && window > 0 && window <= DENSE_INT32_LIMITS.windowBytes, 'zstd_window');
  const blockMax = Math.min(window,131072);
  const blocks = [];
  let last = false, knownDecoded = 0, entropy = false;
  do {
    ck(blocks.length < DENSE_INT32_LIMITS.blocks && p+3 <= frame.length,'zstd_block_header');
    const h = frame[p] | (frame[p+1]<<8) | (frame[p+2]<<16); p += 3;
    last = (h&1)!==0; const type=(h>>>1)&3, size=h>>>3;
    ck(type !== 3 && size <= blockMax && (type === 0 || size > 0), 'zstd_block_type_size');
    const payloadSize = type === 1 ? 1 : size;
    ck(p+payloadSize <= frame.length,'zstd_block_truncated');
    if (type === 2) entropy = true;
    else { knownDecoded += size; ck(knownDecoded <= expectedBytes,'zstd_decoded_size'); }
    blocks.push({type,size,p}); p += payloadSize;
  } while (!last);
  ck(p === frame.length, 'zstd_trailing');
  if (!entropy) ck(knownDecoded === expectedBytes,'zstd_decoded_size');
  return {blocks,window,entropy};
}
function decodeFrame(frame, envelope, expectedBytes, decodeZstd) {
  if (!envelope.entropy) {
    const raw = new Uint8Array(expectedBytes); let off=0;
    for (const b of envelope.blocks) {
      if (b.type === 0) raw.set(frame.subarray(b.p,b.p+b.size),off);
      else raw.fill(frame[b.p],off,off+b.size);
      off += b.size;
    }
    ck(off === expectedBytes,'zstd_decoded_size');
    return raw;
  }
  ck(typeof decodeZstd === 'function', 'zstd_decoder_required');
  // Only frame bytes and a fixed output/window budget are passed, never expected
  // array values. The caller must bind an independently trusted bounded decoder.
  const input = frame.slice();
  let raw;
  try { raw = decodeZstd(input,Object.freeze({expectedBytes, maxWindowBytes:envelope.window})); }
  catch { fail('zstd_decoder_failed'); }
  ck(byteArray(input) && viewBytes(input) === frame.length &&
    Uint8Array.prototype.every.call(input,(x,i)=>x===frame[i]),'zstd_decoder_mutated_input');
  ck(byteArray(raw) && viewBytes(raw) === expectedBytes,'zstd_decoder_size');
  return copyBytes(raw,expectedBytes);
}

// Input chunks are exact [key, Uint8Array] rows, relative to the array's logical
// root, excluding zarr.json which is given separately. All dense chunks are
// required, even all-fill ones. Padding equal to fillValue is this verifier's
// explicit artifact criterion, not a claim that arbitrary Zarr stores must use it.
// A successful result establishes numeric artifact agreement only. It does not
// establish a historical run, actual LocalStore API usage, or decoder provenance.
export function verifyDenseInt32ZarrV3(metadataBytes, chunks, expected, decodeZstd) {
  const q = expectation(expected);
  metaGate(parseSmallMetadata(metadataBytes),q);
  ck(Array.isArray(chunks) && chunks.length === q.chunks,'chunk_roster');
  const wanted = new Set();
  for(let r=0;r<q.gh;r++) for(let c=0;c<q.gw;c++) wanted.add('c/'+r+'/'+c);
  const byKey = new Map();
  let encodedTotal = 0;
  for(let i=0;i<q.chunks;i++) {
    ck(own(chunks,i),'chunk_roster'); const row=chunks[i];
    ck(Array.isArray(row) && row.length===2 && own(row,0) && own(row,1) && typeof row[0]==='string' &&
      wanted.has(row[0]) && !byKey.has(row[0]),'chunk_roster');
    const b=snapshot(row[1],DENSE_INT32_LIMITS.encodedChunkBytes,'chunk_size');
    encodedTotal += b.byteLength;
    ck(encodedTotal <= DENSE_INT32_LIMITS.encodedTotalBytes,'chunk_total_size');
    byKey.set(row[0],b);
  }
  ck(byKey.size === wanted.size,'chunk_roster');
  const expectedBytes=q.chunkCells*4, checked=[];
  // Validate every frame envelope before any external decoder call.
  for(let r=0;r<q.gh;r++) for(let c=0;c<q.gw;c++) {
    const frame=byKey.get('c/'+r+'/'+c);
    checked.push({r,c,frame,envelope:inspectFrame(frame,expectedBytes)});
  }
  let seen=0,padding=0,sum=0,rawRleChunks=0,externalDecoderChunks=0;
  for(const v of checked) {
    const raw=decodeFrame(v.frame,v.envelope,expectedBytes,decodeZstd);
    if(v.envelope.entropy) externalDecoderChunks++; else rawRleChunks++;
    const d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
    for(let y=0;y<q.ch;y++) for(let x=0;x<q.cw;x++) {
      const i=v.r*q.ch+y,j=v.c*q.cw+x;
      const n=d.getInt32(4*(y*q.cw+x),q.endian==='little');
      if(i<q.height && j<q.width) {
        ck(n===q.expectedValues[i*q.width+j],'value_mismatch');
        sum+=n;seen++;
      } else {
        ck(n===q.fill,'padding_mismatch');padding++;
      }
    }
  }
  ck(seen === q.cells && seen+padding === q.chunks*q.chunkCells,'logical_coverage');
  return Object.freeze({status:'artifact_match',scope:'dense int32 artifact only; no execution attestation',
    logicalCells:seen,paddingCells:padding,chunks:q.chunks,encodedBytes:encodedTotal,
    decodedBytes:q.chunks*expectedBytes,sum,rawRleChunks,externalDecoderChunks});
}
