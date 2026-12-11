from io import BytesIO, StringIO
import matplotlib
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image
fig = Figure(figsize=(2,1.5), dpi=100)
canvas = FigureCanvasAgg(fig)
ax = fig.add_subplot()
ax.plot([0,1,2],[0,1,0])
ax.set_title("L1 Agg")
png = BytesIO()
canvas.print_png(png)
assert png.getbuffer()[:8] == b"\x89PNG\r\n\x1a\n"
png.seek(0)
im = Image.open(png)
im.load()
assert im.size == (200,150)
assert im.getextrema()[0][0] < im.getextrema()[0][1]
print({"matplotlib":matplotlib.__version__,"pixels":im.size,"png_bytes":png.getbuffer().nbytes})
