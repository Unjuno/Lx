/** Assemble an owner-local meshio VTU project ZIP from pinned assets and data. No I/O. */
const PROFILE_BYTES = 71156;
const PROFILE_SHA256 = '642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7';
const MAX_PROJECT_BYTES = 256 * 1024;
const MAX_SOURCE_BYTES = 16 * 1024;
export const MAX_MESH_INPUT_BYTES = 64 * 1024;
export const MESH_VTU_ENTRY = 'lx_meshio_project';
const PROFILE_FILES = [
  'LICENSE.txt',
  'meshio/__about__.py',
  'meshio/__init__.py',
  'meshio/_common.py',
  'meshio/_cxml/__init__.py',
  'meshio/_cxml/etree.py',
  'meshio/_exceptions.py',
  'meshio/_files.py',
  'meshio/_helpers.py',
  'meshio/_mesh.py',
  'meshio/_vtk_common.py',
  'meshio/vtu/__init__.py',
  'meshio/vtu/_vtu.py',
];
const encoder = new TextEncoder();
const utf8 = new TextDecoder('utf-8', { fatal: true });
const crcTable = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let i = 0; i < 8; i++) n = (n >>> 1) ^ ((n & 1) === 0 ? 0 : 0xedb88320);
  return n >>> 0;
});

function crc32(data) {
  let value = 0xffffffff;
  for (const byte of data) value = crcTable[(value ^ byte) & 255] ^ (value >>> 8);
  return (value ^ 0xffffffff) >>> 0;
}

async function sha256(data) {
  const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
}

function take(data, bound, code, text = false) {
  if (!(data instanceof Uint8Array) || data.byteLength === 0 || data.byteLength > bound)
    throw new Error(code);
  const copy = Uint8Array.from(data);
  if (text) {
    // This is an encoding check, not mesh validation. The guest validates the exact bytes.
    try { utf8.decode(copy); } catch { throw new Error(code); }
  }
  return copy;
}

function extractPinnedProfile(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let offset = 0;
  const files = [];
  const fail = () => { throw new Error('mesh_profile_format'); };
  // The caller has already checked the exact size and digest of this one known ZIP.
  // Do not treat this helper as a general ZIP parser.
  for (const name of PROFILE_FILES) {
    if (offset + 30 > bytes.length || view.getUint32(offset, true) !== 0x04034b50 ||
        view.getUint16(offset + 6, true) !== 0 || view.getUint16(offset + 8, true) !== 0)
      fail();
    const length = view.getUint32(offset + 18, true);
    const nameLength = view.getUint16(offset + 26, true);
    const expected = encoder.encode(name);
    const start = offset + 30 + nameLength;
    const end = start + length;
    if (view.getUint32(offset + 22, true) !== length || nameLength !== expected.length ||
        view.getUint16(offset + 28, true) !== 0 || end > bytes.length ||
        !expected.every((b, i) => bytes[offset + 30 + i] === b)) fail();
    const data = bytes.subarray(start, end);
    if (view.getUint32(offset + 14, true) !== crc32(data)) fail();
    files.push({ name, data });
    offset = end;
  }
  if (offset + 4 > bytes.length || view.getUint32(offset, true) !== 0x02014b50)
    fail();
  return files;
}

function writeStoredZip(files) {
  const entries = files
    .sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : 0)
    .map(({ name, data }) => ({ name: encoder.encode(name), data, crc: crc32(data) }));
  const localLength = entries.reduce((n, e) => n + 30 + e.name.length + e.data.length, 0);
  const centralLength = entries.reduce((n, e) => n + 46 + e.name.length, 0);
  const length = localLength + centralLength + 22;
  if (length > MAX_PROJECT_BYTES) throw new Error('mesh_project_too_large');
  const bytes = new Uint8Array(length);
  const view = new DataView(bytes.buffer);
  const u16 = (at, n) => view.setUint16(at, n, true);
  const u32 = (at, n) => view.setUint32(at, n, true);
  let local = 0, dir = localLength;
  for (const e of entries) {
    const size = e.data.length;
    u32(local, 0x04034b50);
    u16(local + 4, 20); // Needed ZIP version; flags and compression are zero (STORED).
    u16(local + 12, 33); // DOS calendar date 1980-01-01; time is midnight.
    u32(local + 14, e.crc);
    u32(local + 18, size);
    u32(local + 22, size);
    u16(local + 26, e.name.length);
    bytes.set(e.name, local + 30);
    bytes.set(e.data, local + 30 + e.name.length);

    u32(dir, 0x02014b50);
    u16(dir + 4, 0x0314); // Created by Unix, version 20.
    u16(dir + 6, 20);
    u16(dir + 14, 33);
    u32(dir + 16, e.crc);
    u32(dir + 20, size);
    u32(dir + 24, size);
    u16(dir + 28, e.name.length);
    u32(dir + 38, 0o100644 * 65536); // Regular file, never an executable or symlink.
    u32(dir + 42, local);
    bytes.set(e.name, dir + 46);
    local += 30 + e.name.length + size;
    dir += 46 + e.name.length;
  }
  u32(dir, 0x06054b50);
  u16(dir + 8, entries.length);
  u16(dir + 10, entries.length);
  u32(dir + 12, centralLength);
  u32(dir + 16, localLength);
  return bytes;
}

/**
 * profileZip, entrySource, and inputValidator must come from the server's checked assets,
 * not arbitrary tool arguments. Only inputJson is data supplied to the tool.
 * All four arguments are Uint8Array. Files are copied before the first async digest.
 */
export async function buildMeshVtuProject({ profileZip, entrySource, inputValidator, inputJson }) {
  const profile = take(profileZip, PROFILE_BYTES, 'mesh_profile_pin');
  const entry = take(entrySource, MAX_SOURCE_BYTES, 'mesh_entry_bytes', true);
  const validator = take(inputValidator, MAX_SOURCE_BYTES, 'mesh_validator_bytes', true);
  const input = take(inputJson, MAX_MESH_INPUT_BYTES, 'mesh_input_bytes', true);
  if (profile.byteLength !== PROFILE_BYTES || await sha256(profile) !== PROFILE_SHA256)
    throw new Error('mesh_profile_pin');
  const files = extractPinnedProfile(profile);
  files.push({ name: MESH_VTU_ENTRY + '.py', data: entry });
  files.push({ name: 'lx_mesh_input.py', data: validator });
  files.push({ name: 'input.json', data: input });
  const bytes = writeStoredZip(files);
  const [projectId, inputSha256] = await Promise.all([sha256(bytes), sha256(input)]);
  return { bytes, projectId, inputSha256 };
}
