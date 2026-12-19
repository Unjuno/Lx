"""The original engineering-v1 triangle, with a named artifact instead of Linux /tmp."""
from hashlib import sha256
from io import StringIO
import json
import os
import sys

sys.path.insert(0, "/work/project.zip")
import meshio
import numpy as np


def main():
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    cells = [("triangle", np.array([[0, 1, 2]], dtype=np.int64))]
    values = np.array([1., 2., 3.])
    mesh = meshio.Mesh(points, cells, point_data={"temperature": values})
    buf = StringIO()
    meshio.write(buf, mesh, file_format="vtu")
    xml = buf.getvalue()
    read = meshio.read(StringIO(xml), file_format="vtu")
    assert np.array_equal(read.points, points)
    assert np.array_equal(read.cells_dict["triangle"], cells[0][1])
    assert np.array_equal(read.point_data["temperature"], values)
    p = xml.encode("utf-8")
    fd = json.loads(os.environ["L1_OUTPUT_FDS"])["legacy_triangle_vtu"]
    assert type(fd) is int and fd >= 3 and 0 < len(p) <= 4096
    pending = memoryview(p)
    while pending:
        n = os.write(fd, pending)
        assert n > 0
        pending = pending[n:]
    print(json.dumps({"points": len(read.points), "triangles": len(read.cells_dict["triangle"]),
                      "field_sum": float(read.point_data["temperature"].sum()),
                      "artifact_bytes": len(p), "sha256": sha256(p).hexdigest(),
                      "numpy_version": np.__version__}, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
