"""Require both exact original JSON and canonical bounded wire before execution."""
from hashlib import sha256
from data_soc import frame

MODEL="7b0bf27bb6e172e81f114f21ccd6136571e46b653b1ab5ef68adb2ce5f9c3a2e"
FRAME="641eeab9a4efeb0061c17bbb1f083fd881a718fe62d026541a6c9c40fda9060c"
def authenticate(raw):
    if type(raw) is not bytes or len(raw)>4096 or sha256(raw).hexdigest()!=MODEL:
        raise ValueError("model bytes do not match trusted request")
    wire=frame(raw)
    if len(wire)!=132 or sha256(wire).hexdigest()!=FRAME:
        raise ValueError("frame does not match trusted request")
    return wire
