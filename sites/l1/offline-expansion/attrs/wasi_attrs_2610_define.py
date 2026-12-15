"""Bounded standalone fixture for attrs 26.1.0 (no Affine dependency)."""
import json
import sys
from importlib.metadata import version

import attr
import attrs
from attrs import asdict, define, evolve, field

FIXTURE_ARCHIVE = "/work/dependency-0.zip"


def verify_module_origins(attrs_file, attr_file):
    if (attrs_file != FIXTURE_ARCHIVE + "/attrs/__init__.py" or
        attr_file != FIXTURE_ARCHIVE + "/attr/__init__.py"):
        raise RuntimeError("attrs and attr must originate from the exact mounted ZIP")


def bounded_count(_instance, _attribute, value):
    if type(value) is not int:
        raise TypeError("count must be an integer, not bool")
    if not 1 <= value <= 64:
        raise ValueError("count outside [1, 64]")


@define(frozen=True)
class Sensor:
    name: str
    count: int = field(validator=bounded_count)


@define(frozen=True)
class Sample:
    sensor: Sensor
    batch: str


def run_case():
    if version("attrs") != "26.1.0":
        raise RuntimeError("wrong attrs version")
    if sys.platform == "wasi":
        verify_module_origins(attrs.__file__, attr.__file__)
    sample = Sample(Sensor("bench", 3), "cal")
    evolved = evolve(sample, sensor=evolve(sample.sensor, count=7))
    rejected = []
    for name, value, error in (
        ("bool", True, TypeError), ("above_range", 65, ValueError),
        ("below_range", 0, ValueError),
    ):
        try:
            evolve(sample.sensor, count=value)
        except error:
            rejected.append(name)
        else:
            raise RuntimeError("validator accepted an out-of-contract value")
    original, updated = asdict(sample), asdict(evolved)
    expected = {"sensor": {"name": "bench", "count": 3}, "batch": "cal"}
    if original != expected or updated != {**expected, "sensor": {"name": "bench", "count": 7}}:
        raise RuntimeError("nested attrs behavior disagrees with the fixed fixture")
    return {"attrs": "26.1.0", "original": original, "evolved": updated,
            "validator_rejections": rejected}


if __name__ == "__main__":
    print(json.dumps(run_case(), sort_keys=True, separators=(",", ":"), allow_nan=False))
