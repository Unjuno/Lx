"""Read bounded owner mesh data and write a real meshio VTU as a named result."""
from hashlib import sha256
from io import StringIO
import json
import math
import os
from pathlib import Path
import sys
from zipfile import ZipFile

PROJECT = "/work/project.zip"
MOUNTED = Path("/work/input-mesh.bin")
OUTPUT = "mesh-vtu"
CAP = 65536

sys.path.insert(0, PROJECT)
from lx_mesh_input import validate


def requested_mesh():
    # The owner tool puts input.json inside the immutable project. The same
    # application can also be used with the ordinary named-input API.
    with ZipFile(PROJECT) as project:
        try:
            member = project.getinfo("input.json")
        except KeyError:
            member = None
        has_mounted = MOUNTED.is_file()
        if (member is None) == (not has_mounted):
            raise ValueError("provide exactly one mesh input")
        if member is not None:
            if not 0 < member.file_size <= CAP:
                raise ValueError("mesh input exceeds the byte limit")
            with project.open(member) as stream:
                raw = stream.read(CAP + 1)
        else:
            with MOUNTED.open("rb") as stream:
                raw = stream.read(CAP + 1)
    return validate(raw)


def export_vtu(mesh):
    import meshio
    import numpy as np

    points = np.array(mesh["points"], dtype=np.float64)
    triangles = np.array(mesh["triangles"], dtype=np.int64)
    temperatures = np.array(mesh["temperature"], dtype=np.float64)
    original = meshio.Mesh(points, [("triangle", triangles)],
                           point_data={"temperature": temperatures})
    stream = StringIO()
    meshio.write(stream, original, file_format="vtu", binary=True, compression="zlib")
    xml = stream.getvalue()
    rt = meshio.read(StringIO(xml), file_format="vtu")
    if not (np.array_equal(rt.points, points)
            and np.array_equal(rt.cells_dict["triangle"], triangles)
            and np.array_equal(rt.point_data["temperature"], temperatures)):
        raise ValueError("VTU readback did not match input")
    data = xml.encode("utf-8")
    if not 0 < len(data) <= CAP:
        raise ValueError("VTU exceeds the named output cap")
    return data


def main():
    fds = json.loads(os.environ["L1_OUTPUT_FDS"])
    if set(fds) != {OUTPUT} or type(fds[OUTPUT]) is not int or fds[OUTPUT] < 3:
        raise ValueError("named output descriptor unavailable")
    mesh = requested_mesh()
    data = export_vtu(mesh)
    left = memoryview(data)
    while left:
        sent = os.write(fds[OUTPUT], left)
        if sent <= 0:
            raise OSError("VTU output write incomplete")
        left = left[sent:]
    print(json.dumps({"artifact": OUTPUT, "points": len(mesh["points"]),
                      "triangles": len(mesh["triangles"]),
                      "temperature_sum": math.fsum(mesh["temperature"]),
                      "bytes": len(data), "sha256": sha256(data).hexdigest()},
                     allow_nan=False, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
