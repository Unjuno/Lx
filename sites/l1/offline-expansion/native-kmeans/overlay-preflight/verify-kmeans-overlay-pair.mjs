// Strict offline input identity gate. Importing this module runs no guest.
import { closeSync, constants, fstatSync, openSync, readSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

export const KMEANS_OVERLAY_PIN = Object.freeze({
  bytes: 33429007,
  sha256: "12b6144deae974f6a89187b250455fdf76fb45093639d92ce83692579246decf",
});
export const KMEANS_WASM_PIN = Object.freeze({
  bytes: 57189096,
  sha256: "0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819",
});

function readExact(path, label, pin) {
  // Nonblocking open makes an accidental FIFO/device reject instead of hanging.
  // fstat and digest refer to the same open file and actual returned bytes.
  const fd = openSync(path, constants.O_RDONLY | constants.O_NONBLOCK);
  try {
    const before = fstatSync(fd, { bigint: true });
    if (!before.isFile()) throw Error(label + " is not a regular file");
    if (before.size !== BigInt(pin.bytes)) throw Error(label + " length mismatch");
    const bytes = Buffer.allocUnsafe(pin.bytes);
    for (let n = 0; n < bytes.length;) {
      const got = readSync(fd, bytes, n, Math.min(1 << 20, bytes.length - n), n);
      if (got === 0) throw Error(label + " truncated while hashing");
      n += got;
    }
    if (readSync(fd, Buffer.allocUnsafe(1), 0, 1, bytes.length) !== 0) {
      throw Error(label + " grew while hashing");
    }
    const after = fstatSync(fd, { bigint: true });
    if (before.size !== after.size || before.ctimeNs !== after.ctimeNs ||
        before.mtimeNs !== after.mtimeNs) throw Error(label + " changed while hashing");
    const digest = createHash("sha256").update(bytes).digest("hex");
    if (digest !== pin.sha256) throw Error(label + " SHA-256 mismatch");
    return bytes;
  } finally {
    closeSync(fd);
  }
}

/** Return the exact checked pair, not paths the caller must reopen.
 *  A real replay must use these buffers and keep its separate runner/fixture
 *  checks, before importing/compiling/starting the guest.
 */
export function readVerifiedKMeansOverlayPair(overlayZipPath, meteredWasmPath) {
  const pythonZip = readExact(overlayZipPath, "KMeans overlay ZIP", KMEANS_OVERLAY_PIN);
  const wasm = readExact(meteredWasmPath, "KMeans metered WASM", KMEANS_WASM_PIN);
  return Object.freeze({ pythonZip, wasm });
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const argv = process.argv.slice(2);
  try {
    if (argv.length !== 2) {
      throw Error("usage: node verify-kmeans-overlay-pair.mjs OVERLAY_ZIP METERED_WASM");
    }
    readVerifiedKMeansOverlayPair(argv[0], argv[1]);
    console.log(JSON.stringify({
      scope: "exact reviewed overlay and metered Wasm identity only",
      passed: true,
      python_zip: KMEANS_OVERLAY_PIN,
      metered_wasm: KMEANS_WASM_PIN,
      wasm_compiled: false,
      guest_starts: 0,
    }, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}
