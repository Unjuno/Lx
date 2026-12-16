"""Synthetic artifact checkpoint contract; no dependency on native APIs."""
import hashlib, math
from weighted_regression_oracle import derive, WEIGHTED, HELD
PIN="80e8b8a332b63838d00c69a5c5377d738538e8cb3039fda0e8dc8391c85d6a19"
MAX=4096
FIT_TERM="6de42ca1862ded37ac54361b5077ab01ca3c3eec48343b8d0f8718ae9b049174"
def verified_model(raw):
    assert type(raw) is bytes and 0<len(raw)<=MAX
    assert hashlib.sha256(raw).hexdigest()==PIN
    text=raw.decode("ascii")
    assert text.startswith("tree\nversion=v4\n") and "objective=regression\n" in text.split("Tree=0\n",1)[0]
    return text
def checked_result(scores,leaves,gain):
    reference=derive(WEIGHTED)
    assert leaves==[[0],[0],[1],[1]]
    assert all(math.isclose(a,b,abs_tol=1e-10,rel_tol=0) for a,b in zip(scores,reference["predict"],strict=True))
    assert len(gain)==1 and math.isclose(gain[0],reference["gain"],abs_tol=1e-8,rel_tol=1e-6)
    return dict(scores=scores,leaves=leaves,gain=gain)
