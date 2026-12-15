# Real HiGHS sparse min-cost flow

A fixed synthetic 48-node network produced a 47×138 CSC system with 273 stored nonzeros. With presolve disabled the actual solver returned objective 73 in 63 iterations. The independent integer primal/dual certificate matched every returned value; balance, stationarity and complementary-slackness residuals and the duality gap were all zero.

One isolated WASI guest; [receipt](sparse-result.json) records 437,358,795/650M fuel, 11.408 seconds, exit 0, empty stderr, and declared memory cap 96 MiB. This is a tested size, not a maximum-capacity or production claim.
