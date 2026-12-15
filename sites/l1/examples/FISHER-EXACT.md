# Exact fixed-margin 2×2 test (offline candidate)

[`wasi_fisher_exact_2x2.py`](wasi_fisher_exact_2x2.py) uses only Python's
standard library. It does not use or add SciPy, a wheel, a package
installation step, a Site/Worker capability, or a new executor. It is
not part of the published hosted workload catalog.

`fisher_exact_2x2([[a,b],[c,d]])` accepts nonnegative integer counts only,
with total 1 through 512. Given fixed margins, let `X` denote the
upper-left cell. The lower and upper tails are inclusive. The
two-sided p-value sums the probabilities of all admissible tables with
probability no larger than the observed table, including ties. It is
not in general twice the smaller tail. All comparisons and returned
fractions are exact. A non-empty table with one admissible outcome
has p-values of 1; an empty table is rejected. This implementation
does not estimate odds ratios or infer whether observations meet
the test's independence assumptions.

Run the synthetic example with `python3 -I -S -B` and the source file.
For `[[1,9],[11,3]]` the two-sided result is `41/14858`, about
`0.00275945618522`. Stdout gives numerator/denominator pairs to avoid
floating-point loss for extreme tails. At most 257 candidate tables
are examined under the total-count cap.

```sh
python3 -B -m unittest discover -s sites/l1/examples \
  -p test_wasi_fisher_exact_2x2.py -v
```

The tests independently enumerate success placements on 80 small
nonempty tables, check probability ordering including ties, and
exercise the count/shape limits. Local results do not certify hosted
execution, performance, or SciPy API compatibility.
