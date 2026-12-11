import io, os
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

# Previously verified v59 held-out confusion matrix, not a predictor retrain.
matrix = [[1, 0], [1, 2]]
fig=Figure(figsize=(2,1.5),dpi=100)
FigureCanvasAgg(fig)
ax=fig.add_subplot(111)
ax.imshow(matrix,cmap="Blues",vmin=0,vmax=2)
ax.set_title("Confusion matrix",fontsize=9)
ax.set_xticks([0,1]); ax.set_yticks([0,1])
for i,row in enumerate(matrix):
    for j,v in enumerate(row):
        ax.text(j,i,str(v),ha="center",va="center",color="white" if v==2 else "black")
out=io.BytesIO()
fig.savefig(out,format="png")
png=out.getvalue()
assert os.write(int(os.environ["L1_ARTIFACT_FD"]),png)==len(png)
print({"matrix":matrix,"png_dimensions":[200,150]})
