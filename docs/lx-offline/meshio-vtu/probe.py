"""Former engineering-v1 meshio fixture and a two-cell variant on memory streams."""
from io import StringIO
import json
import sys

if sys.platform == "wasi":
    sys.path.insert(0, "/work/project.zip")

import meshio
import numpy as np


def run(points, cells, temperature, pressure=None):
    mesh = meshio.Mesh(
        np.array(points, dtype=np.float64),
        [("triangle", np.array(cells, dtype=np.int64))],
        point_data={"temperature": np.array(temperature, dtype=np.float64)},
        cell_data={} if pressure is None else {"pressure": [np.array(pressure, dtype=np.float64)]},
    )
    buf = StringIO()
    meshio.write(buf, mesh, file_format="vtu")
    xml = buf.getvalue()
    m = meshio.read(StringIO(xml), file_format="vtu")
    return {
        "xml": xml,
        "points": m.points.tolist(),
        "triangle": m.cells_dict["triangle"].tolist(),
        "temperature": m.point_data["temperature"].tolist(),
        "pressure": None if pressure is None else m.cell_data["pressure"][0].tolist(),
        "field_sum": float(m.point_data["temperature"].sum()),
    }


pts = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
a = run(pts, [[0, 1, 2]], [1, 2, 3])
b = run(pts + [[1, 1, 0]], [[0, 1, 2], [1, 3, 2]], [1, -2, 3.5, 4], [8, 13])
print(json.dumps([a, b], sort_keys=True, allow_nan=False, separators=(",", ":")))
