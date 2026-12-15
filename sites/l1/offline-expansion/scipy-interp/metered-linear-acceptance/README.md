# Genuine linear interp1d on metered LX WASI

Real SciPy 1.18.1 on the narrow verified runtime matched all eight experimental outputs, both one-ULP rejections outside the interval, and asymmetric fill. The fixed WABT-verified WASM is 33,695,738 bytes, SHA `f24ffd11…`. This candidate's only added host import is explicitly denied by the existing runner; no permissions were expanded. [Static check](metered-static.json) and [guest terminal result](guest-terminal.json): exit 0, empty stderr, 376,378,402/650M fuel, 4.957 s, memory cap 96 MiB. Interrupted input was not retried.

Linear interpolation only. Smoothing and full SciPy API are not covered. The raw WASM exceeds the historical 32 MiB single-file threshold by 141,306 bytes; exact numerical acceptance locally does not establish packaging or hosted usability.
