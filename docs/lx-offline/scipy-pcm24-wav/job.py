"""Bounded two-channel acoustic-sensor reduction with original SciPy WAV I/O."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
import struct
import warnings

import numpy as np
import upstream_wavfile as wav

def inspect(raw):
    if not 44 <= len(raw) <= 44+256*6:
        raise ValueError("WAV input length")
    header, size, wave, fmt, fmtsize, codec, channels, rate, byte_rate, align, bits, data, size_data = struct.unpack_from("<4sI4s4sIHHIIHH4sI",raw)
    if (header,wave,fmt,fmtsize,codec,channels,align,bits,data) != (b"RIFF",b"WAVE",b"fmt ",16,1,2,6,24,b"data"):
        raise ValueError("must be canonical PCM24 stereo")
    if rate not in (16000,24000,32000,48000,96000) or byte_rate!=rate*6 or size!=len(raw)-8 or size_data!=len(raw)-44 or size_data<12 or size_data%12:
        raise ValueError("WAV rates, sizes, or pair shape")
    return rate

def process(raw):
    expected=inspect(raw)
    with warnings.catch_warnings():
        warnings.simplefilter("error",wav.WavFileWarning)
        rate,samples=wav.read(BytesIO(raw),mmap=False)
    if rate!=expected or samples.dtype!=np.dtype("int32") or samples.shape!=((len(raw)-44)//6,2) or np.any(samples & 255):
        raise ValueError("unexpected upstream PCM24 decoding")
    # Exact arithmetic: remove common mode and average adjacent frames, then
    # use nearest/even quantization. Keep full signed-24 range without wrap.
    counts=samples.astype(np.int64)//256
    differential=(counts[:,0]-counts[:,1]).reshape(-1,2).sum(axis=1)
    q=np.rint(differential/4).astype(np.int64)
    y=np.clip(np.column_stack((q,-q)),-8388608,8388607)
    scaled=(y*256).astype("<i4")
    stream=BytesIO()
    wav.write(stream,rate//2,scaled)
    binary=stream.getvalue()
    out_rate,recovered=wav.read(BytesIO(binary),mmap=False)
    if out_rate!=rate//2 or recovered.dtype!=np.dtype("int32") or not np.array_equal(recovered,scaled):
        raise ValueError("SciPy readback mismatch")
    return dict(input=dict(rate_hz=rate,frames=len(samples),channels=2,source_pcm_bits=24,array_dtype="int32",sha256=sha256(raw).hexdigest()),
                output=dict(rate_hz=out_rate,frames=len(recovered),channels=2,codec="pcm_s32le",sample_scale=256,
                            sha256=sha256(binary).hexdigest(),base64=b64encode(binary).decode("ascii")),
                clipped_cells=int(np.count_nonzero(np.abs(y-q[:,None]*np.array([1,-1])))))

def run_project(path):
    with ZipFile(path) as project, project.open("source.txt") as f:
        raw=b64decode(f.read(2108),validate=True)
        if f.read(1):
            raise ValueError("encoded input limit")
    print(json.dumps(process(raw),separators=(",",":"),sort_keys=True,allow_nan=False))

if __name__=="__main__":
    run_project("/work/project.zip")
