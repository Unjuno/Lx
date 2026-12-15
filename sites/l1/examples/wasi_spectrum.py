"""WASI: recover two tones with NumPy where scipy.fft is unavailable."""
import json
import numpy as np

n = 256
sample_hz = 256
t = np.arange(n, dtype=float) / sample_hz
signals = np.stack((2.0*np.sin(2*np.pi*7*t), .75*np.cos(2*np.pi*19*t)))
spectrum = np.abs(np.fft.rfft(signals.sum(axis=0))) * (2.0 / n)
frequency = np.fft.rfftfreq(n, 1.0/sample_hz)
top = sorted(np.argsort(spectrum[1:])[-2:] + 1)
answer = {"hz":[float(frequency[i]) for i in top],
          "amplitude":[round(float(spectrum[i]), 10) for i in top]}
assert answer == {"hz":[7.0,19.0],"amplitude":[2.0,.75]}, answer
np.testing.assert_allclose(spectrum[top], [2.0,.75], atol=1e-10, rtol=0)
print(json.dumps(answer, separators=(",", ":"), sort_keys=True))
