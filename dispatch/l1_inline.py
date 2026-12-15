"""Small, reviewed named-byte jobs on the existing owner-only L1 v68 WASI tool.

Offline only. Save job.arguments() and job.outputs privately in order; sorting
input or output keys when rebuilding changes the source hash. Submit
job.arguments() ONCE via
runner_submit_site_wasi. Get a terminal runner_request_receipt via job.lookup(),
then runner_result by job_id, both from the same authenticated L1.
Pass those dictionaries to job.collect(). No error here authorizes a retry.

This uses UTF-8 source (16 KiB) and a single ASCII stdout envelope (4000 bytes),
not hosted native dataset streams or archival. Inputs become part of the source;
never include secrets. Save verified outputs privately while still retained.
Use 0-4 nonempty byte inputs and 1-4 required, nonempty byte outputs. Names
match [a-z0-9][a-z0-9_-]{0,31}. Source follows a prelude (no future imports).
Reviewed snippets use lx_input(name) and lx_emit(name, data), reserve _lx_*,
base64, hashlib and json, and must not print or log to stdout/stderr.
"""
import base64
from dataclasses import dataclass
import hashlib
import json
import re

if __package__:
    from .verify_text_result import complete_output
    from .workflow_plan import INPUT_NAME, JOB, integer, matches
else:
    from verify_text_result import complete_output
    from workflow_plan import INPUT_NAME, JOB, integer, matches

BUILD = "a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf"
SOURCE_MAX = 16384
STDOUT_MAX = 4000

_PREFIX = """import base64,hashlib,json
_lx_out={}
_lx_bad=False
def lx_input(name):
    data,digest=_lx_in[name]
    raw=base64.b64decode(data)
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('input hash mismatch')
    return raw
def lx_emit(name,data):
    global _lx_bad
    if type(name) is not str or name not in _lx_limits or name in _lx_out or not isinstance(data,(bytes,bytearray,memoryview)) or not 0<memoryview(data).nbytes<=_lx_limits[name]:
        _lx_bad=True
        raise ValueError('invalid named output')
    raw=bytes(data)
    _lx_out[name]=[name,len(raw),hashlib.sha256(raw).hexdigest(),base64.b64encode(raw).decode('ascii')]
for _lx_name in _lx_in:
    lx_input(_lx_name)
"""
_SUFFIX = """if _lx_bad or set(_lx_out)!=set(_lx_limits):
    raise ValueError('invalid named outputs')
print(json.dumps(['lx.inline/v1',[_lx_out[n] for n in _lx_limits]],separators=(',',':')))
"""


def _pack(rows):
    return json.dumps(["lx.inline/v1", rows], separators=(",", ":")) + "\n"


def _unpack(text, outputs):
    if not text.isascii() or len(text) > STDOUT_MAX:
        raise ValueError("invalid inline envelope size or encoding")
    try:
        envelope = json.loads(text)
    except RecursionError as exc:
        raise ValueError("invalid inline envelope nesting") from exc
    if (not isinstance(envelope, list) or len(envelope) != 2
            or envelope[0] != "lx.inline/v1" or not isinstance(envelope[1], list)
            or len(envelope[1]) != len(outputs)):
        raise ValueError("invalid inline envelope")
    received = {}
    for (name, limit), row in zip(outputs, envelope[1], strict=True):
        if not isinstance(row, list) or len(row) != 4 or row[0] != name:
            raise ValueError("missing or unexpected named output")
        _, size, digest, encoded = row
        if not integer(size, 1, limit) or not isinstance(encoded, str):
            raise ValueError("invalid named output size or encoding")
        data = base64.b64decode(encoded, validate=True)
        if (len(data) != size or hashlib.sha256(data).hexdigest() != digest
                or base64.b64encode(data).decode("ascii") != encoded):
            raise ValueError("named output integrity mismatch")
        received[name] = data
    if text != _pack(envelope[1]):
        raise ValueError("non-canonical inline envelope")
    return received


@dataclass(frozen=True)
class InlineJob:
    request_id: str
    code: str
    outputs: tuple

    def arguments(self):
        return {"request_id": self.request_id, "code": self.code}

    def lookup(self):
        """Arguments for runner_request_receipt, including lost submit replies."""
        # Match v68 JSON.stringify field order for this inline-only payload.
        payload = {"code": self.code, "inputs": {}, "language": "site-wasi-python"}
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return {"request_id": self.request_id, "expected_fingerprint": hashlib.sha256(raw).hexdigest()}

    def collect(self, receipt, result):
        """Check identity, termination and all bytes; never return partial data."""
        if not isinstance(receipt, dict) or not isinstance(result, dict):
            raise ValueError("missing receipt or result")
        if (receipt.get("site") != "L1" or result.get("site") != "L1"
                or receipt.get("request_id") != self.request_id
                or receipt.get("state") != "succeeded" or receipt.get("stop_observed") is not True
                or receipt.get("request_fingerprint") != self.lookup()["expected_fingerprint"]
                or any(not matches(JOB, receipt.get(k)) or receipt[k] != result.get(k)
                       for k in ("job_id", "attempt_id"))):
            raise ValueError("not a matching successful L1 receipt")
        manifest = result.get("execution_manifest")
        raw = self.code.encode("utf-8")
        if (not isinstance(manifest, dict) or manifest.get("schema") != "l1.execution/v1"
                or manifest.get("runtime") != "site-wasi-python"
                or manifest.get("runtime_build") != BUILD
                or manifest.get("request_fingerprint") != receipt["request_fingerprint"]
                or manifest.get("source_sha256") != hashlib.sha256(raw).hexdigest()
                or type(manifest.get("source_bytes")) is not int or manifest["source_bytes"] != len(raw)
                or manifest.get("file_versions") != [] or manifest.get("dependency_ids", []) != []):
            raise ValueError("unexpected inline execution manifest")
        stdout, stderr = complete_output(result)
        if stderr:
            raise ValueError("unexpected stderr")
        return _unpack(stdout, self.outputs)


def prepare(request_id, source, inputs, outputs):
    """Return a bounded job from raw input bytes and declared output byte limits."""
    if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", request_id):
        raise ValueError("use a unique 1-80 character inline request ID")
    if (not isinstance(source, str) or not source.strip() or "\0" in source
            or len(source.encode("utf-8")) > SOURCE_MAX):
        raise ValueError("invalid inline source")
    if (type(inputs) is not dict or len(inputs) > 4 or type(outputs) is not dict
            or not 1 <= len(outputs) <= 4
            or any(not matches(INPUT_NAME, n) for n in (*inputs, *outputs))):
        raise ValueError("invalid inline names or counts")
    bound = {}
    for name, data in inputs.items():
        if type(data) is not bytes or not 1 <= len(data) <= SOURCE_MAX:
            raise ValueError("invalid inline input bytes")
        bound[name] = (base64.b64encode(data).decode("ascii"), hashlib.sha256(data).hexdigest())
    rows = []
    for name, limit in outputs.items():
        if not integer(limit, 1, STDOUT_MAX):
            raise ValueError("invalid inline output limit")
        rows.append([name, limit, "0" * 64, "A" * (4 * ((limit + 2) // 3))])
    if len(_pack(rows)) > STDOUT_MAX:
        raise ValueError("declared outputs exceed L1 stdout envelope")
    code = (f"_lx_in={bound!r}\n_lx_limits={outputs!r}\n" + _PREFIX
            + source.rstrip("\n") + "\n" + _SUFFIX)
    if len(code.encode("utf-8")) > SOURCE_MAX:
        raise ValueError("combined source and inline inputs exceed L1 source limit")
    return InlineJob(request_id, code, tuple(outputs.items()))
