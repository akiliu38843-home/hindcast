"""Source adapters. Each module exports `fetch_series(spec, start, end) -> TimeSeries`."""

from . import fred, gpr, ofac, yahoo

REGISTRY = {
    "fred": fred,
    "gpr": gpr,
    "ofac": ofac,
    "yahoo": yahoo,
}

__all__ = ["REGISTRY", "fred", "gpr", "ofac", "yahoo"]
