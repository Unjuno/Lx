"""Dependency-only projection of pinned XGBoost 3.0.2 upstream utility TUs."""
from hashlib import sha256
from pathlib import Path
import sys

src, out = map(Path, sys.argv[1:])
def read(p, pin):
    raw=(src/p).read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw.decode('ascii')

def cut(s,a,b):
    assert s.count(a)==1
    i=s.index(a); j=s.index(b,i+len(a))
    return s[:i]+s[j:]

log=read('src/logging.cc','295afd48e83d0a1740cabc002a235bd7a4196d9352cf50589014782a789ce60e')
log=cut(log,'#include "collective/communicator-inl.h"','#if !defined')
log=cut(log,'TrackerLogger::~TrackerLogger()', '}  // namespace xgboost')
common=read('src/common/common.cc','2e07f815752a334f652ed95942cb5896aedd6b2f9bf9e515fb0d71724cc672ea')
common=cut(common,'#include "./random.h"', 'namespace xgboost::common {')
common=cut(common,'/*! \\brief thread local', 'void EscapeU8(')
for name,s in [('logging-model.cc',log),('common-model.cc',common)]:
    with (out/name).open('x') as f:f.write(s)
