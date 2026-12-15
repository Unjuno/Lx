"""Bounded PEP 440/508 canary with no installs, file writes, or network."""
import json

from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version


def rejects(call, error, value):
    try:
        call(value)
    except error:
        return True
    return False


requirement = Requirement(
    "Science-Kit[fast]>=1.4,<2,!=1.4.7; python_version >= '3.10' and extra == 'fast'"
)
spec = requirement.specifier
compatible = SpecifierSet("~=1.4.5")
print(json.dumps({
    "canonical_name": canonicalize_name(requirement.name),
    "extras": sorted(requirement.extras),
    "bounds": [spec.contains(v, prereleases=False) for v in (
        "1.3.99", "1.4", "1.4.6+cpu", "1.4.7+cpu", "1.9.99", "2.0"
    )],
    "prerelease": [
        spec.contains("1.9rc1"),
        spec.contains("1.9rc1", prereleases=False),
        spec.contains("1.9rc1", prereleases=True),
        spec.contains("2.0rc1", prereleases=True),
        list(spec.filter(["1.9rc1", "1.8", "2.0"])),
        list(spec.filter(["1.9rc1", "2.0rc1"])),
    ],
    "compatible": [compatible.contains(v) for v in ("1.4.4", "1.4.5", "1.4.999", "1.5")],
    "normalization": [Version("v1.04.000") == Version("1.4"), Version("1!0") > Version("999")],
    "marker": [requirement.marker.evaluate({"python_version": v, "extra": e})
               for v, e in (("3.10", "fast"), ("3.9", "fast"), ("3.10", ""))],
    "bad_input": [
        rejects(Version, InvalidVersion, "no-release"),
        rejects(SpecifierSet, InvalidSpecifier, "=>1.4"),
        rejects(Requirement, InvalidRequirement, "Science-Kit[fast"),
    ],
}, sort_keys=True, separators=(",", ":")))
