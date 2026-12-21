# Fixed local signal, high-precision, and flow examples

These three add-only examples use packages already in the same pinned LX compact runtime. They do not add a packaged dependency, modify an existing runner, relax an intake limit, change CI, or change the formal LX site.

| Example | Verified scientific result |
| --- | --- |
| SortedContainers 2.4.0, rolling MAD | An ordered multiset tracks the previous five readings. It checks eight points against three times the median absolute deviation, with a one-unit floor. It flags only indices 6 and 10. The point exactly at the threshold is normal. |
| mpmath 1.3.0, dilogarithm | Evaluates Li₂ at −½, ¼, and ½ to 50 decimal places. An independent exact 200-term rational sum and a remainder smaller than 10⁻⁶⁴ certify the rounded values. |
| NetworkX 3.7, minimum-cost flow | Sends seven synthetic units through a five-edge network. Minimum cost rises from 27 to 33 when one transfer edge is unavailable; the two optima are unique. |

The four SortedContainers Python sources and license notice in the pinned compact archive match the official tag; its core metadata also matches the PyPI pin. The retained WHEEL and top-level list were not verified against an original carrier. For mpmath, 51 held source files match the official tag and the PEP 552 source hashes in the 51 corresponding compiled modules. Those are unchecked source headers, not executable signatures. The code uses the exact existing compiled archive; there is no claim to recreate original wheels, compiled modules, or production. For NetworkX the four selected source files and BSD notice match the fixed upstream tag; core metadata matches the PyPI pin. The other 289 compact members and the wheel carrier were not separately verified.

## Offline preparation

The fixture, Project and exact named result pins are in cases.json. The helper checks a pre-admitted exact compact archive and produces only the authored Project and synthetic input, without a download, package installation, or run.

    python3 -IB stage.py rolling-mad /absolute/private/python315.zip /absolute/private/out-mad
    python3 -IB stage.py dilog-points /absolute/private/python315.zip /absolute/private/out-dilog
    python3 -IB stage.py min-cost-flow /absolute/private/python315.zip /absolute/private/out-flow

Each candidate ran exactly once in the guarded, metered local WASI host. Two distinct processes read the same physical named result and a non-author verified the actual bytes' scientific values. The archive clock was simulated. No CI or formal Site/physical R2 is implied by those checks. This is a separate private candidate; publication needs its own approval.
