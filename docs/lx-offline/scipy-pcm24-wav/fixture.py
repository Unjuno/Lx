"""Make the calibration input independently, without NumPy or SciPy."""
from hashlib import sha256
from pathlib import Path
from struct import pack

ROWS = [(0,0),(1,-1),(8388607,-8388608),(8388607,-8388608),
        (-8388608,8388607),(-8388608,8388607),(-23,-11),(100,90),
        (300,200),(201,110),(182,-510),(711,-519),(0,1),(0,0),
        (21,-20),(11,-10),(12,-11),(31,-29),(-14,11),(-19,19),
        (800,800),(-900,-900),(-407,388),(597,-200)]

def encoded(rows=ROWS, rate=48000):
    data=b''.join(v.to_bytes(3,'little',signed=True) for row in rows for v in row)
    fmt=pack('<HHIIHH',1,2,rate,6*rate,6,24)
    chunks=b'fmt '+pack('<I',len(fmt))+fmt+b'data'+pack('<I',len(data))+data
    return b'RIFF'+pack('<I',len(chunks)+4)+b'WAVE'+chunks

if __name__=='__main__':
    data=encoded()
    Path('input.wav').write_bytes(data)
    print(sha256(data).hexdigest())
