import sys,warnings,json
from pathlib import Path
import scipy
from oracle_logrank import certify
scipy.__path__.insert(0,str(Path("lrhost/scipy").resolve()))
from scipy.stats import CensoredData,logrank
A=([1,2,2,5],[2,4,6]); B=([1,3,4,6],[3,4,7]); C=([],[1,4])
cases=[("ties",A,B,"two-sided"),("less",A,B,"less"),("greater",A,B,"greater"),("swapped",B,A,"two-sided"),
       ("identical",A,A,"two-sided"),("all-censored",C,C,"two-sided"),
       ("zero-overlap",([1],[]),([],[0]),"two-sided")]
with warnings.catch_warnings():
    warnings.filterwarnings("ignore",category=RuntimeWarning)
    results={name:certify(a,b,alt,logrank(CensoredData(uncensored=a[0],right=a[1]),
                                        CensoredData(uncensored=b[0],right=b[1]),alternative=alt))
             for name,a,b,alt in cases}
assert abs(results["less"]["p"]+results["greater"]["p"]-1)<2e-15
assert abs(results["ties"]["z"]+results["swapped"]["z"])<2e-15
assert abs(results["ties"]["p"]-results["swapped"]["p"])<2e-15
print(json.dumps(dict(host=scipy.__version__,upstream_function=logrank.__module__,guest_instances=0,cases=results)))
