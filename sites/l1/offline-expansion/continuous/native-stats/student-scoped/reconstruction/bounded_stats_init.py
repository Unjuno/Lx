"""LX's bounded SciPy statistics profile: genuine Student-t and SEM only."""

__all__ = ("sem", "t")


def __getattr__(name):
    if name == "sem":
        from ._stats_py import sem as value
    elif name == "t":
        from ._continuous_distns import t as value
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(__all__) | {name for name in globals() if name.startswith("_")})
