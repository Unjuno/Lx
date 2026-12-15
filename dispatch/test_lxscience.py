"""Differential tests against full host SciPy, plus portable guest fixtures.

Reference generation requires pinned host NumPy/SciPy (not installed in WASI).
This module never changes or substitutes the scipy package inside the guest.
"""
import argparse
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import numpy as np
import scipy
from scipy import stats, interpolate, fft
import lxscience as lx

def vectors():
    rng=np.random.default_rng(20261213)
    cases=[]
    for n,m,offset,scale in [(2,3,0,1),(5,7,1,1),(16,8,2,0.2),(40,32,-0.2,5),(64,48,6,0.3),(12,9,0,0.01),(12,13,1e6,5e5)]:
        a=(rng.normal(size=n)*scale+offset).tolist()
        b=(rng.normal(size=m)*scale).tolist()
        cases.append((a,b))
    cases.append(([2,2,2,2],[1,2,3,4,5]))
    return cases

def correlation_vectors():
    rng=np.random.default_rng(781)
    cases=[]
    for n in (3,5,11,32,64):
        x=rng.normal(size=n)
        y=.45*x+rng.normal(size=n)
        cases.append((x.tolist(),y.tolist()))
    cases.append(([1,1,2,3,4,4],[2,3,3,4,1,1]))
    cases.append(([1,2,3,4,5],[5,4,3,2,1]))
    return cases

class Science(unittest.TestCase):
    def test_welch(self):
        for a,b in vectors():
            r=lx.welch_ttest(a,b)
            s=stats.ttest_ind(a,b,equal_var=False)
            np.testing.assert_allclose([r.statistic,r.pvalue,r.df],[s.statistic,s.pvalue,s.df],rtol=3e-11,atol=1e-13)
    def test_correlations_and_ranks(self):
        for a,b in correlation_vectors():
            for fun,ref in ((lx.pearsonr,stats.pearsonr),(lx.spearmanr,stats.spearmanr)):
                x,y=fun(a,b),ref(a,b)
                np.testing.assert_allclose([x.statistic,x.pvalue],[y.statistic,y.pvalue],rtol=3e-10,atol=1e-13)
            np.testing.assert_array_equal(lx.rank_average(a),stats.rankdata(a))
    def test_interpolation_fft(self):
        x=[0.,1.,3.,6.];y=[-1.,2.,4.,-2.];q=[0.,.25,2.,5.,6.]
        np.testing.assert_allclose(lx.linear_interp(x,y,q),interpolate.interp1d(x,y)(q),rtol=1e-13,atol=1e-13)
        for n in (4,5,16,31,64):
            a=np.sin(2*np.pi*np.arange(n)/n)+.3*np.cos(6*np.pi*np.arange(n)/n)
            f,z=lx.rfft_spectrum(a,0.125)
            np.testing.assert_allclose(f,fft.rfftfreq(n,.125),rtol=1e-13,atol=1e-13)
            np.testing.assert_allclose(z,fft.rfft(a),rtol=1e-12,atol=1e-12)
    def test_latin(self):
        for n,d in ((1,1),(16,3),(127,8)):
            a=lx.latin_hypercube(n,d,29)
            np.testing.assert_array_equal(a,lx.latin_hypercube(n,d,29))
            self.assertTrue((a>=0).all() and (a<1).all())
            for j in range(d):
                np.testing.assert_array_equal(np.sort(np.floor(n*a[:,j]).astype(int)),np.arange(n))
    def test_invalid_inputs(self):
        cases=[(lx.welch_ttest,([1,1],[2,2])),(lx.welch_ttest,([1,2],[1,np.nan])),
               (lx.pearsonr,([1,1,1],[2,3,4])),(lx.spearmanr,([1,2,3],[1,2,3,4])),
               (lx.linear_interp,([0,0],[1,2],[0])),(lx.linear_interp,([0,1],[1,2],[2])),
               (lx.rfft_spectrum,([1+1j,2],)),(lx.rfft_spectrum,([1,2],0)),(lx.latin_hypercube,(2048,32,0))]
        for f,args in cases:
            with self.subTest(f=f.__name__),self.assertRaises(ValueError):f(*args)
    def test_larger_samples(self):
        rng=np.random.default_rng(84)
        for n in (128,1024,4096,16384):
            a=rng.normal(size=n);b=rng.normal(size=n)
            r=lx.welch_ttest(a,b);s=stats.ttest_ind(a,b,equal_var=False)
            np.testing.assert_allclose([r.statistic,r.pvalue,r.df],[s.statistic,s.pvalue,s.df],rtol=2e-10,atol=1e-12)

def generate(out):
    out=Path(out);out.mkdir()
    source=Path(lx.__file__).read_bytes()
    bundle=out/"lxscience.zip"
    with ZipFile(bundle,"x") as z:z.writestr(ZipInfo("lxscience/__init__.py"),source,compress_type=ZIP_DEFLATED,compresslevel=9)
    common="import json,numpy as np,lxscience as lx\nassert lx.__file__.startswith('/work/dependency-')\n"
    tests=[]
    for i,(a,b) in enumerate(vectors()):
        r=stats.ttest_ind(a,b,equal_var=False)
        tests.append([a,b,[float(r.statistic),float(r.pvalue),float(r.df)]])
    code=common+"cases=json.loads("+repr(json.dumps(tests,separators=(",",":")))+")\nfor a,b,r in cases:\n assert np.allclose(lx.welch_ttest(a,b),r,rtol=3e-11,atol=1e-13)\nprint('welch ok')"
    rows=[{"name":"science-welch","code":code,"expected_stdout":"welch ok\n"}]
    tests=[]
    for a,b in correlation_vectors():
        p,s=stats.pearsonr(a,b),stats.spearmanr(a,b)
        tests.append([a,b,list(map(float,p)),list(map(float,s)),stats.rankdata(a).tolist()])
    code=common+"cases=json.loads("+repr(json.dumps(tests,separators=(",",":")))+")\nfor a,b,p,s,r in cases:\n assert np.allclose(lx.pearsonr(a,b),p,rtol=3e-10,atol=1e-13)\n assert np.allclose(lx.spearmanr(a,b),s,rtol=3e-10,atol=1e-13)\n assert np.array_equal(lx.rank_average(a),r)\nprint('correlation ok')"
    rows.append({"name":"science-correlations","code":code,"expected_stdout":"correlation ok\n"})
    rows.append({"name":"science-interp-fft","code":common+"assert np.allclose(lx.linear_interp([0,1,3],[0,2,6],[.5,2]),[1,4])\nf,z=lx.rfft_spectrum([1,0,-1,0],.5)\nassert np.allclose(f,[0,.5,1]) and np.allclose(z,[0,2,0])\nprint('interp fft ok')","expected_stdout":"interp fft ok\n"})
    rows.append({"name":"science-design","code":common+"a=lx.latin_hypercube(128,4,29)\nassert np.array_equal(a,lx.latin_hypercube(128,4,29))\nfor i in range(4): assert np.array_equal(np.sort(np.floor(a[:,i]*128).astype(int)),np.arange(128))\nprint('design ok')","expected_stdout":"design ok\n"})
    rows.append({"name":"science-degenerate","code":common+"try:\n lx.welch_ttest([1,1],[2,2])\nexcept ValueError: print('degenerate ok')\nelse: raise AssertionError('invalid accepted')","expected_stdout":"degenerate ok\n"})
    for row in rows:
        row["bundles"]=["lxscience.zip"]
        assert len(row["code"].encode())<=16384
    (out/"science-cases.json").write_text(json.dumps(rows,indent=2)+"\n")
    (out/"reference-environment.json").write_text(json.dumps({"python":sys.version.split()[0],"numpy":np.__version__,"scipy":scipy.__version__,"tests":"reference vectors in test_lxscience.py"},indent=2)+"\n")

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--generate":
        p=argparse.ArgumentParser();p.add_argument("--generate",type=Path);a=p.parse_args();generate(a.generate)
    else:unittest.main()
