"""LX normal project entry; model comes from its immutable project ZIP."""
import hashlib
import json
import sys
from zipfile import ZipFile
import profile

def main():
    try:
        with ZipFile("/work/project.zip") as package:
            with package.open("model.json") as f:
                raw=f.read(8193)
        sha=hashlib.sha256(raw).hexdigest()
        if sys.argv[1:]!=[sha]:
            raise ValueError("model_digest_mismatch")
        if profile.select(raw)=="dynamics":
            from user_model import solve_model
            result=solve_model(raw)
        else:
            from bipartite import analyze
            result=analyze(raw)
        line=json.dumps(result,allow_nan=False,separators=(",",":"))
        if len(line.encode())+1>3900:
            raise ValueError("result_byte_limit")
        print(line)
    except (ValueError,OSError) as e:
        print(json.dumps({"format":"lx-qutip-project-error-v1","error":str(e)},separators=(",",":")))
        sys.exit(2)
if __name__=="__main__":
    main()
