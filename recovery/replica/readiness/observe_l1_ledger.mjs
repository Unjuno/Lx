// Offline L1 operator read-only ledger observation. Not an endpoint, a
// backup, a drain verifier, or permission to write. The caller must obtain
// the subject from verified Site identity + deployment/binding metadata,
// and the expected pin from independent trusted evidence. Never request JSON.
const KEY = "research-runner/v1/state.json";
const MAX = 2 * 1024 * 1024;
const hash = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const jid = value => typeof value === "string" && /^[a-f0-9]{32}$/.test(value);
const tag = value => typeof value === "string" && /^[A-Za-z0-9_.:-]{1,160}$/.test(value);
const requestID = value => typeof value === "string" && /^[A-Za-z0-9_-]{1,80}$/.test(value);
const time = value => Number.isSafeInteger(value) && value >= 0;
const record = value => value !== null && typeof value === "object" && !Array.isArray(value);
const exact = (value, keys) => record(value) && Object.keys(value).length === keys.length
  && keys.every(k => Object.hasOwn(value,k));
const summary = (state, reason) => ({state,reason,drain_verified:false});
const hold = reason => summary("hold",reason);

const scopeKeys = ["site","owner","project","deployment","binding","storage","build"];
const pinKeys = ["version","etag","sha256","bytes"];
const target = s => exact(s,scopeKeys) && s.site === "L1" && s.binding === "PROBE_LOG"
  && tag(s.owner) && tag(s.project) && tag(s.deployment) && tag(s.storage) && hash(s.build);
const pin = p => exact(p,pinKeys) && tag(p.version) && tag(p.etag) && hash(p.sha256)
  && Number.isSafeInteger(p.bytes) && p.bytes > 0 && p.bytes <= MAX;

function shape(s) {
  // v68 writers persist all three explicit fields, not rrRead's derived
  // fallback. Unknown or malformed future versions are not attested here.
  if (!exact(s,["active","past","requests"]) || !Array.isArray(s.past)
    || !Array.isArray(s.requests) || s.past.length > 24 || s.requests.length > 2048)
    return false;
  const requests = new Map(), names = new Set(), seen = new Set();
  for (const r of s.requests) {
    if (!exact(r,["id","request_id","fingerprint","submitted_at"])
      || !jid(r.id) || !requestID(r.request_id) || !hash(r.fingerprint) || !time(r.submitted_at)
      || requests.has(r.id) || names.has(r.request_id)) return false;
    requests.set(r.id,r); names.add(r.request_id);
  }
  function known(j) {
    if (!record(j) || !requests.has(j.id) || seen.has(j.id)) return false;
    const r = requests.get(j.id);
    if (j.request_id !== r.request_id || j.fingerprint !== r.fingerprint || j.submitted_at !== r.submitted_at)
      return false;
    seen.add(j.id);
    return true;
  }
  if (s.active !== null && (!known(s.active) ||
    !["queued","running","recovery_required","stopped_outcome_unknown"].includes(s.active.state))) return false;
  return s.past.every(j => known(j) && ["succeeded","failed"].includes(j.state)
    && time(j.finished_at) && j.finished_at >= j.submitted_at);
}

async function readExact(body,length) {
  const reader = body.getReader();
  const data = new Uint8Array(length);
  let offset=0, complete=false;
  try {
    for (;;) {
      const {done,value} = await reader.read();
      if (done === true) {
        complete=true;
        return offset === length ? data : null;
      }
      if (done !== false || !(value instanceof Uint8Array) || !value.length
        || value.length > length-offset) return null;
      data.set(value,offset);
      offset+=value.length;
    }
  } finally {
    if (!complete) reader.cancel().catch(()=>{});
    reader.releaseLock();
  }
}

/**
 * scope: owner + authenticated actual Site / project / deployment / physical
 *        storage binding / build. Obtained by the trusted caller, not here;
 *        never infer it from client headers, OAuth claims alone or aliases.
 * expected: independently pinned {scope, ledger:{version,etag,sha256,bytes}}.
 * source: read-only R2 adapter for this already authenticated binding.
 * Public return values contain only fixed enums. "observed" means this one
 * pinned ledger was present, valid and contained explicit active:null.
 */
export async function observeL1Ledger(scope,expected,source) {
  let p;
  try {
    if (!target(scope) || !exact(expected,["scope","ledger"]) || !target(expected.scope)
      || !scopeKeys.every(k => scope[k] === expected.scope[k]) || !pin(expected.ledger)
      || typeof source?.get !== "function") return hold("target");
    p = {...expected.ledger};
  } catch {
    return hold("target");
  }

  let bytes, digest;
  try {
    const stored=await source.get(KEY);
    if (!stored?.body || typeof stored.body.getReader !== "function") return hold("unavailable");
    if (stored.version !== p.version || stored.etag !== p.etag || stored.size !== p.bytes) {
      stored.body.cancel().catch(()=>{});
      return hold("integrity");
    }
    bytes=await readExact(stored.body,p.bytes);
    if (!bytes) return hold("integrity");
    digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),
      z => z.toString(16).padStart(2,"0")).join("");
  } catch {
    return hold("unavailable");
  }
  if (digest !== p.sha256) return hold("integrity");

  try {
    const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes);
    const ledger=JSON.parse(text);
    // Real rrWrite emits JSON.stringify. Requiring that form also rejects
    // ambiguous duplicate fields/equivalent encodings instead of normalizing.
    if (JSON.stringify(ledger) !== text || !shape(ledger)) return hold("schema");
    if (ledger.active !== null) return hold("unresolved");
    return summary("observed","ok");
  } catch {
    return hold("schema");
  }
}
