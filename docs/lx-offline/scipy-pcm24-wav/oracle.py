"""Independent RIFF and Fraction reference; no SciPy or NumPy imports."""
import base64, hashlib, io, json, struct, sys, wave
from fractions import Fraction
from pathlib import Path

def riff(raw, width):
    assert raw[:4]==b"RIFF" and raw[8:12]==b"WAVE"
    assert int.from_bytes(raw[4:8],"little")==len(raw)-8
    off=12
    chunks={}
    while off<len(raw):
        assert off+8<=len(raw)
        kind=raw[off:off+4]; size=int.from_bytes(raw[off+4:off+8],"little")
        start=off+8; end=start+size
        assert end+(size%2)<=len(raw) and kind not in chunks
        chunks[kind]=raw[start:end]
        off=end+(size%2)
    assert set(chunks)=={b"fmt ",b"data"} and len(chunks[b"fmt "])==16
    io_format=struct.unpack("<HHIIHH",chunks[b"fmt "])
    format_,n,rate,byte_rate,align,bits=io_format
    assert (format_,n,byte_rate,align,bits)==(1,2,2*width*rate,2*width,8*width)
    f=chunks[b"data"]
    assert len(f)%(2*width)==0
    with wave.open(io.BytesIO(raw),"rb") as sound:
        assert (sound.getnchannels(),sound.getsampwidth(),sound.getframerate(),
                sound.getnframes(),sound.getcomptype())==(2,width,rate,len(f)//(2*width),"NONE")
        assert sound.readframes(sound.getnframes())==f
    signed=[int.from_bytes(f[i:i+width],"little",signed=True) for i in range(0,len(f),width)]
    return rate,list(zip(signed[::2],signed[1::2]))

def verify(raw, value):
    before, after=value["input"],value["output"]
    out=base64.b64decode(after["base64"],validate=True)
    digest=lambda x:hashlib.sha256(x).hexdigest()
    rate,data=riff(raw,3); new_rate,cells=riff(out,4)
    assert before==dict(rate_hz=rate,frames=len(data),channels=2,source_pcm_bits=24,array_dtype="int32",sha256=digest(raw))
    assert {k:v for k,v in after.items() if k!="base64"}==dict(rate_hz=new_rate,frames=len(cells),channels=2,codec="pcm_s32le",sample_scale=256,sha256=digest(out))
    assert new_rate*2==rate and len(data)==len(cells)*2
    expected=[]; clips=0; ties=0
    for i in range(0,len(data),2):
        a,b=data[i]; c,d=data[i+1]
        left=Fraction(a+c-b-d,4)
        ties+=int(left.denominator==2)
        counts=[round(left),round(-left)]
        bounded=[min(8388607,max(-8388608,n)) for n in counts]
        expected.append(tuple(n*256 for n in bounded))
        clips+=sum(x!=y for x,y in zip(counts,bounded))
    assert type(value["clipped_cells"]) is int and value["clipped_cells"]==clips and expected==cells
    return dict(source_frames=len(data),output_frames=len(cells),exact_cells=2*len(cells),
                source_rate_hz=rate,output_rate_hz=new_rate,clipped_cells=clips,ties=ties,
                sha256=digest(out),bytes=len(out),counts=[[l//256,r//256] for l,r in cells])

if __name__=="__main__":
    print(json.dumps(verify(Path("input.wav").read_bytes(),json.load(sys.stdin)),sort_keys=True))
