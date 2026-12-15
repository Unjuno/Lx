# Exact arithmetic for two legacy engineering fixtures

Reproduce the mathematical predicates of the
[old engineering test](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py)
without Linux native extensions:

- nearest 256-bit-significand dyadic approximation to sqrt(2), with exact
  squared residual below 2^-250, and exact 2^200;
- 200-bit-significand outward dyadic enclosure of sqrt(2), whose squared
  endpoints enclose 2; determinant 3 and rational sum 1/2.

For f fractional bits, integer sqrt gives the floor of sqrt(n)*2^f.
Compare squared integers to choose the nearest dyadic point. Bounds are
exact and the independent host Decimal oracle checks 56 input/precision
pairs. This is **not MPFR/Arb code, rounding mode or API parity**, and
does not claim agreement with the old library's rounded residual string.

Host: `python3 -I -S -B -m unittest discover -s . -v`.
Archived guest: `node verify_archived.mjs PINNED_PREFLIGHT_DIR .`.
The guest read the fixed implementation and matched the entire 374-byte
fixture output, exit 0, empty stderr, 39,909,128 fuel. Both native
gmpy2 and python-flint were not used. There was no Site request.
