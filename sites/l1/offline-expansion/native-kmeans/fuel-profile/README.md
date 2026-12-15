# Measured fuel in archived KMeans

One bounded instrumented execution of the held-out fixture added ten fixed markers without changing the estimator, input, runtime, or caps. Ordinary stdout after removing the markers was byte-identical to the verified uninstrumented result. The observer sampled the existing fuel global and [records the measurements](kmeans-fuel-profile-terminal.json).

Total 568,399,868/650M fuel (exit 0 and no stderr). Of that, 521,529,650 (91.75%) had been consumed before fit. `import sklearn` used 407,934,961 fuel; constructor plus fit used 33,651,197; the 11 predictions used 27,061. The marker calibration took 340 fuel. The two runs differ by about 0.042%, so phase measurements should not be treated as exact per-step uninstrumented costs. The normal run left 81,361,961 fuel.

Grouping authorized predictions for one model within one job may amortize the startup. This is not a measured speedup, a warmed-state design, a permission change, or hosted verification.
