// Prospective WASIp1 virtual console filestat helper. Pure data only, no host/guest IO.
// Internal helper, not a rights grant or production wire format.
// Existing protected descriptor identity and destination checks belong to each caller.
export function virtualConsoleFilestat64(result) {
  const fail = errno => ({errno,bytes:null});
  if (!result || typeof result !== 'object') return fail(28);
  const {ret,filestat:s} = result;
  if (!Number.isInteger(ret) || ret < 0 || ret > 76) return fail(28);
  if (ret !== 0) return fail(ret);
  const u64 = x => typeof x === 'bigint' && x >= 0n && x <= 0xffffffffffffffffn;
  if (!s || s.filetype !== 2 || s.size !== 0n ||
      ![s.dev,s.ino,s.nlink,s.size,s.atim,s.mtim,s.ctim].every(u64)) return fail(28);
  const bytes = new Uint8Array(64), st = new DataView(bytes.buffer);
  st.setBigUint64(0,s.dev,true);
  st.setBigUint64(8,s.ino,true);
  st.setUint8(16,s.filetype);
  st.setBigUint64(24,s.nlink,true);
  st.setBigUint64(32,s.size,true);
  st.setBigUint64(40,s.atim,true);
  st.setBigUint64(48,s.mtim,true);
  st.setBigUint64(56,s.ctim,true);
  return {errno:0,bytes};
}
