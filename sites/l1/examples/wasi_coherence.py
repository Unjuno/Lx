"""L1/WASI sample: four-window coherence on two vibration sensors."""
import json
import numpy as np
from lxscience import rfft_spectrum

FS = 128
BLOCK = 128
BINS = [8, 24]


def fixture():
    """1 s blocks; shared 8 Hz, alternating relative phase at 24 Hz."""
    t = np.arange(BLOCK, dtype=np.float64) / FS
    common = 2 * np.pi * 8 * t
    separate = np.sin(2 * np.pi * 24 * t)
    a = np.tile(3.0 + np.sin(common) + 0.75 * separate, (4, 1))
    b = np.array([-2.0 + 2.0 * np.cos(common) + 1.5 * sign * separate
                  for sign in (1, -1, 1, -1)])
    return a, b


def measure():
    a, b = fixture()
    window = np.hanning(BLOCK + 1)[:-1]  # Periodic Hann; no overlap.
    spectra = []
    for blocks in (a, b):
        z = []
        for row in blocks:
            f, x = rfft_spectrum((row - row.mean()) * window, 1.0 / FS)
            if not np.array_equal(f[BINS], BINS):
                raise AssertionError("frequency bins do not match sampling")
            z.append(x[BINS])
        spectra.append(np.asarray(z))
    x, y = spectra
    pxx = np.mean(np.abs(x)**2, axis=0)
    pyy = np.mean(np.abs(y)**2, axis=0)
    if not (np.allclose(pxx, [1024.0, 576.0], rtol=1e-12, atol=1e-12)
            and np.allclose(pyy, [4096.0, 2304.0], rtol=1e-12, atol=1e-12)):
        raise AssertionError('both sensors must measure both frequencies')
    # Identical window/bin normalizations cancel from the coherence ratio.
    pxy = np.mean(np.conj(x) * y, axis=0)
    c = np.abs(pxy)**2 / (pxx * pyy)
    if not np.allclose(c, [1.0, 0.0], rtol=1e-12, atol=1e-12):
        raise AssertionError('coherence must distinguish stable and reversing phase')
    return c


if __name__ == "__main__":
    print(json.dumps({"bins_hz": BINS, "coherence": np.round(measure(), 12).tolist(),
                      "segments": 4, "overlap_samples": 0}, separators=(",", ":")))
