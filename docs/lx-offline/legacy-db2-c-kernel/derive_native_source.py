"""Reproduce an isolated wasm32 fixture from the exact upstream 1.8.0 C kernels."""
from hashlib import sha1, sha256
from pathlib import Path
import re
import sys

UPSTREAM = Path(sys.argv[1])
OUTPUT = Path(sys.argv[2])


def git_read(name, expected):
    data = (UPSTREAM / name).read_bytes()
    if sha1(("blob %d\0" % len(data)).encode() + data).hexdigest() != expected:
        raise ValueError("unexpected Upstream: " + name)
    return data.decode("utf-8")


c = git_read("convolution.template.c", "4153200e121eb6f2cde6d05d029c3a1cef2ec4e3")
coeff = git_read("wavelets_coeffs.template.h", "8f5853c1aed99082f4093da57aae8e948cb1f4e1")
wf = git_read("wavelets.c", "a45531e603cd56cd5cc23aec1727177dfb4cd394")
git_read("LICENSE", "0f67833e624e99056e9323fef07cfa3e87b74e42")


def take(prefix):
    where = c.index(prefix)
    end = c.index("\n}\n", where) + len("\n}\n")
    return c[where:end]


down = take("int CAT(TYPE, _downsampling_convolution_periodization)(")
up = take("static int CAT(TYPE, _upsampling_convolution_valid_sf_periodization)(")
db2 = re.search(r"static const TYPE CAT\(db2_, TYPE\)\[4\] = \{.*?\n\};", coeff, re.S).group(0)
assert re.search(r"w->rec_lo_double\[i\] = db_double\[coeffs_idx\]\[i\];", wf)
assert re.search(r"w->dec_lo_double\[i\] = db_double\[coeffs_idx\]\[w->dec_len-1-i\];", wf)
prefix = """/* PyWavelets v1.8.0: periodization convolution bodies kept unchanged.
 * Copyright (c) 2006-2012 Filip Wasilewski
 * Copyright (c) 2012-2020 The PyWavelets Developers
 * MIT; see upstream/LICENSE. The small constrained ABI driver is separate.
 */
typedef __SIZE_TYPE__ size_t;
typedef __UINTPTR_TYPE__ uintptr_t;
#define CAT1(a,b) a##b
#define CAT(a,b) CAT1(a,b)
#define TYPE double
#define REAL_TYPE double
"""
wrapper = """
static double signal[32], approx[16], detail[16], output[32];

uintptr_t lx_signal(void) { return (uintptr_t)signal; }
uintptr_t lx_approx(void) { return (uintptr_t)approx; }
uintptr_t lx_detail(void) { return (uintptr_t)detail; }
uintptr_t lx_output(void) { return (uintptr_t)output; }

static int usable(unsigned n) { return n==4 || n==8 || n==16 || n==32; }

int lx_analyze(unsigned n) {
    if (!usable(n)) return -1;
    double low[4], high[4];
    for (unsigned i=0; i<4; ++i) {
        low[i] = db2_double[3-i];
        high[i] = (i % 2 ? 1.0 : -1.0) * db2_double[i];
    }
    int first = double_downsampling_convolution_periodization(signal,n,low,4,approx,2,1);
    if (first) return first;
    return double_downsampling_convolution_periodization(signal,n,high,4,detail,2,1);
}

int lx_synthesize(unsigned n) {
    if (!usable(n)) return -1;
    double high[4];
    for (unsigned i=0; i<4; ++i) high[i] = (i % 2 ? -1.0 : 1.0) * db2_double[3-i];
    volatile double *dst = output;
    for (unsigned i=0; i<n; ++i) dst[i] = 0.0;
    int first = double_upsampling_convolution_valid_sf_periodization(approx,n/2,db2_double,4,output,n);
    if (first) return first;
    return double_upsampling_convolution_valid_sf_periodization(detail,n/2,high,4,output,n);
}
"""
text = prefix + "\n" + db2 + "\n\n" + down + "\n\n" + up + wrapper
out = OUTPUT
with out.open("x",encoding="utf-8") as f:
    f.write(text)
print(sha256(text.encode()).hexdigest(),out)
