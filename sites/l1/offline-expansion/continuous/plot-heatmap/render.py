"""Four steps of conservative lattice heat diffusion, rendered and read in LX."""
from io import BytesIO
import base64
import hashlib
import json

import matplotlib
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
import numpy as np
import PIL
from PIL import Image


def render():
    # Store the numerator of temperature with denominator 8**step.
    # The boundary remains outside the stencil until the last step.
    heat = np.zeros((11, 13), dtype=np.int32)
    heat[4, 5], heat[6, 7] = 1, 2
    for _ in range(4):
        new = 4 * heat
        new[1:] += heat[:-1]
        new[:-1] += heat[1:]
        new[:, 1:] += heat[:, :-1]
        new[:, :-1] += heat[:, 1:]
        heat = new
    if int(heat.sum()) != 3 * 8**4:
        raise ArithmeticError("heat not conserved")

    palette = ["#f7f8fc", "#bdd8ee", "#6eb5bd", "#2a7777", "#ec863f", "#942320"]
    bins = np.zeros_like(heat)
    for threshold in (1, 10, 100, 500, 1000):
        bins += (heat >= threshold)

    fig = Figure(figsize=(13/8, 11/8), dpi=64)
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.imshow(bins, cmap=ListedColormap(palette), vmin=0, vmax=5,
              interpolation="nearest", aspect="auto", origin="upper")
    stream = BytesIO()
    canvas.print_png(stream)
    png = stream.getvalue()
    stream.seek(0)
    image = Image.open(stream)
    image.load()
    if image.size != (104, 88) or image.mode != "RGBA":
        raise ValueError("wrong PNG shape or format")
    if image.tobytes() != bytes(canvas.buffer_rgba()):
        raise ValueError("Pillow and Agg disagree")
    return {
        "matplotlib": matplotlib.__version__, "pillow": PIL.__version__,
        "numpy": np.__version__, "size": list(image.size),
        "mass_numerator": int(heat.sum()), "peak_numerator": int(heat.max()),
        "png_sha256": hashlib.sha256(png).hexdigest(),
        "rgba_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
        "png_b64": base64.b64encode(png).decode("ascii")
    }


if __name__ == "__main__":
    print(json.dumps(render(), separators=(",", ":"), sort_keys=True))
