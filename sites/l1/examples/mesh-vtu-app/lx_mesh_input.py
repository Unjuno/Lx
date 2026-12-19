"""Validate a bounded user-owned input for the LX triangle-to-VTU project.

This module does not read files, access a network, or instantiate meshio.
Coordinates and temperatures become floats; triangle indices remain integers.
"""
import json
import math

SCHEMA = "lx.meshio.vtu/v1"
MAX_INPUT_BYTES = 64 * 1024
MAX_POINTS = 64
MAX_TRIANGLES = 96
MAX_ABS_VALUE = 1_000_000
_FIELDS = {"schema", "points", "triangles", "temperature"}


class MeshInputError(ValueError):
    """A refused request. Messages do not include submitted values."""


def _unique_object(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise MeshInputError("duplicate JSON field")
        fields[key] = value
    return fields


def _nonfinite_constant(_token):
    raise MeshInputError("JSON numbers must be finite")


def _scalar(value, field):
    if type(value) not in (int, float) or not (-MAX_ABS_VALUE <= value <= MAX_ABS_VALUE):
        raise MeshInputError(f"{field} values must be finite numbers between -1000000 and 1000000")
    n = float(value)
    if not math.isfinite(n):
        raise MeshInputError(f"{field} values must be finite")
    return n


def validate(raw: bytes) -> dict:
    """Validate UTF-8 JSON and return the normalized mesh, without changing index order."""
    if not isinstance(raw, bytes):
        raise TypeError("mesh input must be bytes")
    if not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise MeshInputError("mesh input must contain 1 to 65536 bytes")
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_nonfinite_constant,
        )
    except MeshInputError:
        raise
    except (ValueError, RecursionError):
        raise MeshInputError("mesh input must be valid UTF-8 JSON") from None
    if not isinstance(parsed, dict) or parsed.keys() != _FIELDS:
        raise MeshInputError("mesh input requires exactly schema, points, triangles and temperature")
    if parsed["schema"] != SCHEMA:
        raise MeshInputError("unsupported mesh input schema")

    points = parsed["points"]
    if not isinstance(points, list) or not 3 <= len(points) <= MAX_POINTS:
        raise MeshInputError("points must contain 3 to 64 rows")
    normalized_points = []
    for point in points:
        if not isinstance(point, list) or len(point) != 3:
            raise MeshInputError("each point must have exactly three coordinates")
        normalized_points.append([_scalar(value, "point") for value in point])

    triangles = parsed["triangles"]
    if not isinstance(triangles, list) or not 1 <= len(triangles) <= MAX_TRIANGLES:
        raise MeshInputError("triangles must contain 1 to 96 rows")
    faces = set()
    for indices in triangles:
        if (not isinstance(indices, list) or len(indices) != 3
                or any(type(i) is not int or not 0 <= i < len(points) for i in indices)
                or len(set(indices)) != 3):
            raise MeshInputError("each triangle must have three distinct in-range integer point indices")
        face = tuple(sorted(indices))
        if face in faces:
            raise MeshInputError("duplicate triangle")
        faces.add(face)
        a, b, c = (normalized_points[i] for i in indices)
        u = [b[j] - a[j] for j in range(3)]
        v = [c[j] - a[j] for j in range(3)]
        if (u[1]*v[2]-u[2]*v[1] == 0 and u[2]*v[0]-u[0]*v[2] == 0
                and u[0]*v[1]-u[1]*v[0] == 0):
            raise MeshInputError("triangle must have nonzero area")

    temperature = parsed["temperature"]
    if not isinstance(temperature, list) or len(temperature) != len(points):
        raise MeshInputError("temperature must have one value per point")
    return {
        "schema": SCHEMA,
        "points": normalized_points,
        "triangles": triangles,
        "temperature": [_scalar(value, "temperature") for value in temperature],
    }

