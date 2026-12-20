"""Generate validated candidate plans with the genuine attrs, packaging and cycler APIs."""
import json
import re

import attrs
from cycler import cycler
from packaging.requirements import InvalidRequirement, Requirement
from packaging.version import InvalidVersion, Version

SCHEMA = "lx.experiment-grid/v1"
KEYS = {"schema", "requirement", "candidates", "alpha", "beta"}


def unique_obj(pairs):
    d = dict(pairs)
    if len(pairs) != len(d):
        raise ValueError("duplicate input key")
    return d


def axis(_record, _attribute, values):
    if (type(values) is not list or not 1 <= len(values) <= 8
            or any(type(v) is not int or not -1000 <= v <= 1000 for v in values)
            or len(set(values)) != len(values)):
        raise ValueError("axis must contain 1–8 unique integers in [-1000,1000]")


@attrs.define(frozen=True, slots=True)
class Grid:
    alpha: list = attrs.field(validator=axis)
    beta: list = attrs.field(validator=axis)


@attrs.define(frozen=True, slots=True)
class Experiment:
    alpha: int
    beta: int


def solve(raw):
    """Apply one version constraint to candidates, then enumerate two independent axes."""
    if type(raw) is not bytes or not 0 < len(raw) <= 4096:
        raise ValueError("input size or type differs")
    d = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_obj)
    if type(d) is not dict or d.keys() != KEYS or d["schema"] != SCHEMA:
        raise ValueError("invalid schema")
    g = Grid(d["alpha"], d["beta"])
    req = d["requirement"]
    releases = d["candidates"]
    if (type(req) is not str or not re.fullmatch(r"[A-Za-z0-9 .!*=<>,_+~-]{1,96}", req)
            or type(releases) is not list or not 1 <= len(releases) <= 16
            or any(type(v) is not str or not re.fullmatch(r"[0-9A-Za-z.+!_-]{1,40}", v) for v in releases)
            or len(set(releases)) != len(releases)):
        raise ValueError("invalid requirement or candidate list")
    try:
        requirement = Requirement(req)
        parsed = [Version(v) for v in releases]
    except (InvalidRequirement, InvalidVersion) as exc:
        raise ValueError("invalid PEP 508 requirement or PEP 440 version") from exc
    if requirement.url or requirement.extras or requirement.marker or not requirement.specifier:
        raise ValueError("a plain version constraint is required")
    accepted = [raw_v for raw_v,parsed_v in zip(releases,parsed)
                if requirement.specifier.contains(parsed_v, prereleases=False)]
    plans = cycler("alpha", g.alpha) * cycler("beta", g.beta)
    return {"package": requirement.name, "accepted": accepted,
            "grid": [attrs.asdict(Experiment(**row)) for row in plans]}
