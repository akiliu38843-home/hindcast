"""Unit tests for the CONTRADICTS heuristic filter (causal_rag/contradicts_filter.py)."""

from __future__ import annotations

import pytest

from causal_rag.contradicts_filter import filter_pairs, is_real_contradiction


@pytest.fixture
def world():
    """Synthetic entity world covering the patterns each rule needs to catch."""
    ent_type = {
        "Phillips Curve": "concept",
        "Natural Rate Hypothesis": "concept",
        "Austrian Business Cycle Theory": "concept",
        "Keynesian Multiplier": "concept",
        "Sound Money": "concept",
        "Milton Friedman": "person",  # type-error case
        "cattle": "data_signal",  # type-error case
        "Wall Street": "history_case",
        "Mises": "concept",  # near-dup of "Ludwig von Mises"
        "Ludwig von Mises": "concept",
        "consumers": "concept",  # low specificity
        "capitalist-entrepreneurs": "concept",  # low specificity (single lowercase token + hyphen)
        "Phillips Curve (PC)": "concept",  # paren variant should resolve
    }
    ent_chunks = {
        "Phillips Curve": 13,
        "Natural Rate Hypothesis": 4,
        "Austrian Business Cycle Theory": 33,
        "Keynesian Multiplier": 3,
        "Sound Money": 4,
        "Milton Friedman": 12,
        "cattle": 1,
        "Wall Street": 1,
        "Mises": 2,
        "Ludwig von Mises": 5,
        "consumers": 2,
        "capitalist-entrepreneurs": 2,
        "Phillips Curve (PC)": 0,  # not in graph; relies on paren-strip
    }
    return ent_type, ent_chunks


def test_canonical_contradiction_kept(world):
    """The textbook NRH ⊥ Phillips Curve pair should survive."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "Natural Rate Hypothesis", "Phillips Curve", ent_type, ent_chunks
    )
    assert ok, reason


def test_r1_person_endpoint_rejected(world):
    """person ⊥ concept (LLM type error) is dropped."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "Milton Friedman", "Phillips Curve", ent_type, ent_chunks
    )
    assert not ok
    assert reason == "R1_endpoint_type"


def test_r1_data_signal_endpoint_rejected(world):
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "Austrian Business Cycle Theory", "cattle", ent_type, ent_chunks
    )
    assert not ok
    assert reason == "R1_endpoint_type"


def test_r2_low_chunk_depth_rejected(world):
    """Both endpoints with < 3 chunks → drop."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "consumers", "capitalist-entrepreneurs", ent_type, ent_chunks
    )
    assert not ok
    # could fail R2 (chunks 2,2) OR R4 (specificity) — both are valid
    assert reason in ("R2_low_chunk_depth", "R4_low_specificity")


def test_r3_near_duplicate_rejected(world):
    """Mises ⊥ Ludwig von Mises is essentially self-comparison."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "Mises", "Ludwig von Mises", ent_type, ent_chunks
    )
    assert not ok
    assert reason == "R3_near_duplicate"


def test_r4_low_specificity_rejected(world):
    """Both endpoints lowercase single token → drop."""
    ent_type = {"alpha": "concept", "beta": "concept"}
    ent_chunks = {"alpha": 5, "beta": 5}
    ok, reason = is_real_contradiction("alpha", "beta", ent_type, ent_chunks)
    assert not ok
    assert reason == "R4_low_specificity"


def test_r5_unresolved_endpoint_rejected(world):
    """If neither endpoint maps to a known entity, drop."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "phantom A", "phantom B", ent_type, ent_chunks
    )
    assert not ok
    assert reason == "R5_unresolved"


def test_paren_suffix_resolves(world):
    """'Phillips Curve (PC)' should resolve to 'Phillips Curve' for type+chunks."""
    ent_type, ent_chunks = world
    ok, reason = is_real_contradiction(
        "Phillips Curve (PC)", "Natural Rate Hypothesis", ent_type, ent_chunks
    )
    assert ok, reason


def test_filter_pairs_keeps_real_drops_junk(world):
    ent_type, ent_chunks = world
    pairs = [
        # keep
        ("Natural Rate Hypothesis", "Phillips Curve", ""),
        ("Austrian Business Cycle Theory", "Keynesian Multiplier", ""),
        ("Sound Money", "Keynesian Multiplier", ""),
        # drop — person endpoint
        ("Milton Friedman", "Phillips Curve", ""),
        # drop — data_signal endpoint
        ("Austrian Business Cycle Theory", "cattle", ""),
        # drop — near-duplicate
        ("Mises", "Ludwig von Mises", ""),
        # drop — low specificity
        ("consumers", "capitalist-entrepreneurs", ""),
    ]
    kept = filter_pairs(pairs, ent_type, ent_chunks)
    kept_sources = {s for s, _, _ in kept}
    assert "Milton Friedman" not in kept_sources
    assert "Mises" not in kept_sources
    assert "Natural Rate Hypothesis" in kept_sources
    assert "Sound Money" in kept_sources
    assert len(kept) == 3
