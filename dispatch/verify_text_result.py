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
if __name__=="__main__":
    print(json.dumps({"cases":cases(),"passed":True}))
