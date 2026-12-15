# Serial joblib dependency test

Original joblib 1.5.3 ran on the pinned scikit-learn candidate under archived offline WASI with `JOBLIB_MULTIPROCESSING=0` and `n_jobs=1`, returning `[4,9,25]`. threadpoolctl 3.6.0 imported but introspection was not exercised. Clean one-shot [terminal](serial-guest-1/terminal.json), 259,749,230/350M fuel, 1.733 s including compilation. Versions and source are independently pinned; this does not count a second compatibility result for either library, or a scikit-learn estimator/Sites pass.
