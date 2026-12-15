"""Trace the first external dependency failure of unmodified control.statesp."""
import hashlib
import sys
from zipfile import ZipFile


def trace_control_module():
    archive="/work/project.zip"
    member="control/statesp.py"
    with ZipFile(archive) as z:
        raw=z.read(member)
    exact="5caee15a773aeb4b6956a5f497fcd9bb077d949b28b5776d362f2f63d740a29d"
    if hashlib.sha256(raw).hexdigest()!=exact:
        raise ValueError("wrong hash-pinned control source")
    try:
        # The StateSpace import precedes any reference to missing control files.
        # Stop at the external boundary, do not stub scipy or the package.
        exec(compile(raw,archive+"/"+member,"exec"),
             {"__name__":"control.statesp","__package__":"control"})
    except ImportError as exc:
        if exc.name!="scipy.signal" or "StateSpace" not in str(exc):
            raise
        signal=sys.modules["scipy.signal"]
        if hasattr(signal,"StateSpace"):
            raise ArithmeticError("unexpected StateSpace availability")
        return {"module":"control.statesp","member_sha256":exact,
                "status":"blocked_before_control_internal_imports",
                "missing_scipy_signal_StateSpace":True,
                "scipy_signal_cont2discrete_available":hasattr(signal,"cont2discrete")}
    raise ArithmeticError("expected control dependency boundary did not fail")
