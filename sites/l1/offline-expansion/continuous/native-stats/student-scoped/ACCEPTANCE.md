# Bounded public SciPy Student-t: actual local acceptance

One guest on the exact restored pair tested public `sem` and `t` as identical to the original SciPy 1.18.1 objects. Input [0,1,3,4], three degrees of freedom, confidence 0.959480673646166. The interval was [-1.1622776601683786, 5.162277660168382]; analytic endpoints 2 ± √10 agree to 1.78e-15. SEM 0.9128709291752769. Exit 0, empty stderr, 8.202 s, 612,529,329 out of 650,000,000 fuel; 96 MiB cap. This does not certify the rest of scipy.stats, a general import facade, larger inputs or Sites.
