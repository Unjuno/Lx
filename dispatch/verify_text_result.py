"""Strict acceptance for complete text results from the L1 v68 MCP runner.

Call complete_output(reply) before parsing or passing stdout to another job.
A ValueError does not authorize a replay. Keep the original receipt.
This helper does not read files, submit jobs, or change the runtime.
"""


def complete_output(reply):
    """Return (stdout, stderr) only for a complete, stopped, successful result."""
    if not isinstance(reply, dict) or reply.get("state") != "succeeded" or reply.get("stop_observed") is not True:
        raise ValueError("job not stopped and successful")
    result = reply.get("result")
    if not isinstance(result, dict):
        raise ValueError("missing result")
    code = result.get("exit_code")
    if type(code) is not int or code != 0 or "termination" not in result or result["termination"] is not None:
        raise ValueError("job did not exit normally")
    for channel in ("stdout", "stderr"):
        if result.get(channel + "_truncated") is not False:
            raise ValueError(channel + " truncated or completeness unknown")
        captured = result.get(channel + "_captured_bytes")
        total = result.get(channel + "_total_bytes")
        value = result.get(channel)
        if type(captured) is not int or type(total) is not int or captured < 0 or captured != total:
            raise ValueError(channel + " byte metadata missing or incomplete")
        if not isinstance(value, str):
            raise ValueError(channel + " is not text")
        try:
            encoded_size = len(value.encode("utf-8", errors="strict"))
        except UnicodeError as exc:
            raise ValueError(channel + " is not valid UTF-8 text") from exc
        if encoded_size != captured:
            raise ValueError(channel + " does not match capture size")
    return result["stdout"], result["stderr"]


def _sha256_hex(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def complete_wasi_handoff(receipt, reply, *, request_id, expected_build, expected_source_sha256=None,
                          expected_fingerprint=None):
    """Validate a stopped L1 WASI request receipt and result; never dispatch.

    request_id and expected_build must come from the caller's own pins.
    For provenance beyond linking the two replies, pass the independently
    known source SHA-256 and/or request fingerprint.
    """
    if not isinstance(receipt, dict) or not isinstance(reply, dict):
        raise ValueError("missing receipt or reply")
    if not isinstance(request_id, str) or not request_id or receipt.get("request_id") != request_id:
        raise ValueError("request ID mismatch")
    if receipt.get("site") != "L1" or reply.get("site") != "L1":
        raise ValueError("wrong site")
    if receipt.get("state") != "succeeded" or receipt.get("stop_observed") is not True:
        raise ValueError("request not stopped and successful")
    for key in ("job_id", "attempt_id"):
        value = receipt.get(key)
        if not isinstance(value, str) or not value or reply.get(key) != value:
            raise ValueError(key + " missing or mismatched")
    manifest = reply.get("execution_manifest")
    if not isinstance(manifest, dict) or manifest.get("schema") != "l1.execution/v1" or manifest.get("runtime") != "site-wasi-python":
        raise ValueError("missing or incompatible WASI manifest")
    if not _sha256_hex(expected_build) or manifest.get("runtime_build") != expected_build:
        raise ValueError("runtime build mismatch")
    digest = manifest.get("source_sha256")
    if not _sha256_hex(digest) or (expected_source_sha256 is not None and digest != expected_source_sha256):
        raise ValueError("source digest missing or mismatched")
    fingerprint = receipt.get("request_fingerprint")
    if not _sha256_hex(fingerprint) or manifest.get("request_fingerprint") != fingerprint:
        raise ValueError("request fingerprint missing or mismatched")
    if expected_fingerprint is not None and fingerprint != expected_fingerprint:
        raise ValueError("request fingerprint differs from caller pin")
    return complete_output(reply)


# Executable contract checks: output boundaries match the L1 v68 probe.
import copy, json
def receipt(text="あ"*1333, err="界"*666):
    r=dict(exit_code=0,termination=None)
    for name,v in (("stdout",text),("stderr",err)):
        r[name]=v
        r[name+"_truncated"]=False
        r[name+"_captured_bytes"]=len(v.encode("utf-8"))
        r[name+"_total_bytes"]=len(v.encode("utf-8"))
    return {"state":"succeeded","stop_observed":True,"result":r}
def cases():
    good=receipt()
    assert complete_output(good)==(good["result"]["stdout"],good["result"]["stderr"])
    partial=receipt("あ"*1333+"\ufffd","界"*666+"\ufffd")
    partial["result"].update(stdout_truncated=True,stderr_truncated=True,stdout_total_bytes=4002,
        stderr_total_bytes=2001,stdout_captured_bytes=4000,stderr_captured_bytes=2000)
    def rejects(bad):
        try:
            complete_output(bad)
        except ValueError:
            return
        raise AssertionError("incomplete output was accepted")
    rejects(partial)
    for k,v in (("stdout_truncated",None),("stdout_total_bytes",4000),("stderr_captured_bytes",0),
                ("stdout",b"bytes"),("stdout","\ud800"),("exit_code",124),("exit_code",False),
                ("termination","fuel_exhausted")):
        bad=copy.deepcopy(good);bad["result"][k]=v;rejects(bad)
    bad=copy.deepcopy(good);del bad["result"]["stderr_truncated"];rejects(bad)
    for k,v in (("stop_observed",False),("state","running"),("result",None)):
        bad=copy.deepcopy(good);bad[k]=v;rejects(bad)
    assert complete_output(receipt("",""))==("","")
    return 15
def handoff_cases():
    build, source, fingerprint = "a"*64, "b"*64, "c"*64
    req = {"site":"L1","request_id":"fixture","job_id":"j","attempt_id":"a",
           "request_fingerprint":fingerprint,"state":"succeeded","stop_observed":True}
    out = receipt("あ", "")
    out.update(site="L1",job_id="j",attempt_id="a",execution_manifest={
        "schema":"l1.execution/v1","runtime":"site-wasi-python","runtime_build":build,
        "source_sha256":source,"request_fingerprint":fingerprint})
    def verify(r, o, **kwargs):
        return complete_wasi_handoff(r,o,request_id="fixture",expected_build=build,**kwargs)
    assert verify(req,out,expected_source_sha256=source,expected_fingerprint=fingerprint)==("あ","")
    bad = [
        ("req","request_id","other"),("req","site","L2"),("req","stop_observed",False),
        ("req","state","running"),("req","job_id",""),("req","attempt_id",None),
        ("req","request_fingerprint","D"*64),("req","request_fingerprint","d"*64),
        ("out","job_id","j2"),("out","attempt_id","a2"),("out","stop_observed",False),
        ("out","site","L2"),("manifest","runtime","python"),("manifest","runtime_build","d"*64),
        ("manifest","source_sha256",None),("manifest","request_fingerprint","d"*64),
        ("result","stdout_truncated",True),("result","stdout_total_bytes",2),
        ("result","exit_code",1),("result","termination","timeout"),
    ]
    for where,key,value in bad:
        a,b=copy.deepcopy(req),copy.deepcopy(out)
        target={"req":a,"out":b,"manifest":b["execution_manifest"],"result":b["result"]}[where]
        target[key]=value
        try:
            verify(a,b)
        except ValueError:
            continue
        raise AssertionError((where,key,"accepted"))
    for kwargs in (dict(expected_source_sha256="d"*64),dict(expected_fingerprint="d"*64)):
        try:
            verify(req,out,**kwargs)
        except ValueError:
            continue
        raise AssertionError("wrong caller pin accepted")
    return 1+len(bad)+2


if __name__=="__main__":
    print(json.dumps({"cases":cases(),"passed":True}))
