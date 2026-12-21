"""Turn bounded MessagePack sensor samples into a named energy summary."""

from hashlib import sha256
import json
import os
import re

from msgpack import __version__
from msgpack.exceptions import UnpackException
from msgpack.fallback import Packer, unpackb

INPUT='/work/input-measurements.bin'
OUTPUT='energy-summary'
MAX_INPUT=4096
MAX_OUTPUT=1024
TOKEN=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,23}\Z')


def require_int(v, lo, hi):
    if type(v) is not int or not lo<=v<=hi:
        raise ValueError('bounded integer required')
    return v


def token(v):
    if type(v) is not str or not TOKEN.fullmatch(v):
        raise ValueError('invalid label')
    return v


def summarize(raw):
    if __version__!='1.2.4':
        raise RuntimeError('expected MessagePack 1.2.4')
    if not 1<=len(raw)<=MAX_INPUT:
        raise ValueError('measurement size out of range')
    try:
        value=unpackb(raw,raw=False,max_str_len=48,max_bin_len=48,max_array_len=64,max_map_len=4,max_ext_len=0)
    except (ValueError,UnpackException) as e:
        raise ValueError('invalid measurement encoding') from e
    if type(value) is not list or len(value)!=5 or type(value[0]) is not int or value[0]!=1:
        raise ValueError('invalid measurement schema')
    _,batch,channels,threshold,rows=value
    batch=token(batch)
    if type(channels) is not list or not 2<=len(channels)<=4:
        raise ValueError('two to four channels required')
    channels=[token(v) for v in channels]
    if len(set(channels))!=len(channels):
        raise ValueError('duplicate channel')
    threshold=require_int(threshold,0,1_000_000)
    if type(rows) is not list or not 2<=len(rows)<=32:
        raise ValueError('two to thirty-two rows required')
    valid=[]
    for row in rows:
        if type(row) is not list or len(row)!=len(channels)+1:
            raise ValueError('row width mismatch')
        at=require_int(row[0],0,3_600_000)
        if valid and at<=valid[-1][0]:
            raise ValueError('timestamps must increase')
        valid.append([at,*[require_int(v,0,1_000_000) for v in row[1:]]])
    results=[]
    for i,name in enumerate(channels,1):
        twice_microjoules=sum((q[0]-p[0])*(p[i]+q[i]) for p,q in zip(valid,valid[1:]))
        results.append([name,twice_microjoules,max(row[i] for row in valid),sum(row[i]>=threshold for row in valid)])
    body=Packer(use_bin_type=True,strict_types=True).pack([1,batch,sha256(raw).digest(),[valid[0][0],valid[-1][0]],threshold,results])
    if not 1<=len(body)<=MAX_OUTPUT:
        raise ValueError('summary exceeds limit')
    return body


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate descriptor')
        d[k]=v
    return d


def write_named(body,descriptor):
    out=json.loads(descriptor,object_pairs_hook=unique)
    if not isinstance(out,dict) or set(out)!={OUTPUT}:raise ValueError('missing energy-summary descriptor')
    fd=require_int(out[OUTPUT],3,(1<<31)-1)
    remaining=memoryview(body)
    while remaining:
        n=os.write(fd,remaining)
        if n<=0:raise OSError('short energy-summary write')
        remaining=remaining[n:]


def main():
    with open(INPUT,'rb') as f: raw=f.read(MAX_INPUT+1)
    write_named(summarize(raw),os.environ['L1_OUTPUT_FDS'])


if __name__=='__main__':main()
