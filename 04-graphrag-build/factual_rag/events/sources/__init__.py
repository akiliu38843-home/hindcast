"""Event source adapters — each module exports `fetch_recent(limit=N) -> list[EventRecord]`."""

from . import boe, ecb_press, fed_fomc, gdelt, ofac_actions, ustr

REGISTRY = {
    "fed_fomc": fed_fomc,
    "ecb_press": ecb_press,
    "ustr": ustr,
    "ofac_actions": ofac_actions,
    "boe": boe,
    "gdelt": gdelt,
}

__all__ = ["REGISTRY", "fed_fomc", "ecb_press", "ustr", "ofac_actions", "boe", "gdelt"]
