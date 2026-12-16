"""Publish evidence from a saved typed Darcy terminal without disclosing typed field bytes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

def redact(raw):
    terminal=json.loads(raw)
    if terminal.get("state")!="terminal" or terminal.get("verified") is not True:
        raise ValueError("expected a verified original terminal")
    one=terminal["result"]["result"]
    two=terminal["receipt"]["outcome"]["result"]
    stdout=one["stdout"]
    if type(stdout) is not str or stdout!=two["stdout"]:
        raise ValueError("original result and receipt disagree")
    data=stdout.encode("utf-8")
    digest=sha256(data).hexdigest()
    if digest!=terminal["certificate"]["stdout_sha256"]:
        raise ValueError("original stdout digest disagrees with certificate")
    summary=json.loads(stdout)
    proofs={k["id"]:k for k in terminal["certificate"]["certificate"]["cases"]}
    if len(proofs)!=len(summary["cases"]):
        raise ValueError("summary inventory differs from certificate")
    for row in summary["cases"]:
        if row["output_npy_sha256"]!=proofs[row["id"]]["output_npy_sha256"]:
            raise ValueError("field digest disagrees with certificate")
        del row["output_npy_base64"]
    one["stdout"]=None
    two["stdout"]=None
    terminal["publication"]={
        "schema":"lx.redacted-terminal/v1",
        "purpose":"Evidence only; original stdout is not included and cannot be reconstructed from this receipt.",
        "original_terminal_sha256":sha256(raw).hexdigest(),
        "original_terminal_bytes":len(raw),
        "original_stdout_sha256":digest,
        "original_stdout_bytes":len(data),
        "removed_json_pointers":["/result/result/stdout","/receipt/outcome/result/stdout"],
        "stdout_summary_without_field_payloads":summary,
    }
    return terminal

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original",type=Path)
    parser.add_argument("published",type=Path)
    opt=parser.parse_args()
    with opt.original.open("rb") as f:
        raw=f.read(32769)
    if not 0<len(raw)<=32768:raise ValueError("terminal receipt limit")
    with opt.published.open("x",encoding="utf-8") as f:
        json.dump(redact(raw),f,indent=2)
        f.write("\n")

if __name__=="__main__":
    main()
