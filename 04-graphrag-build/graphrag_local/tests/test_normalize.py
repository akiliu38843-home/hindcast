"""Unit tests for entity normalization.

Run:  ./venv/bin/python -m pytest graphrag_local/tests/test_normalize.py -v
"""

from __future__ import annotations

from graphrag_local.normalize import Aliases, _auto_merge_persons, _should_drop, normalize
from graphrag_local.schema import Entity, Relation, SchoolIndex


def _idx(entities: list[Entity], relations: list[Relation] | None = None) -> SchoolIndex:
    return SchoolIndex(
        school=entities[0].school if entities else "austrian",
        entities={e.id: e for e in entities},
        relations=relations or [],
        chunks={},
    )


def _aliases() -> Aliases:
    return Aliases.load()


def test_explicit_alias_merge_persons():
    """Milton Friedman / M. Friedman should canonicalize to 'Milton Friedman'."""
    a = _aliases()
    idx = _idx([
        Entity(id="milton_friedman", name="Milton Friedman", type="person", school="monetarist"),
        Entity(id="m_friedman", name="M. Friedman", type="person", school="monetarist"),
        Entity(id="rose_director_friedman", name="Rose Director Friedman", type="person", school="monetarist"),
    ])
    new, report = normalize(idx, a)
    names = {e.name for e in new.entities.values()}
    assert "Milton Friedman" in names
    assert "M. Friedman" not in names
    # Rose is a different person — must NOT be merged into Milton
    assert "Rose Director Friedman" in names


def test_concept_acronym_merge():
    """ABCT and Austrian Business Cycle Theory should collapse."""
    a = _aliases()
    idx = _idx([
        Entity(id="austrian_business_cycle_theory", name="Austrian Business Cycle Theory", type="concept", school="austrian"),
        Entity(id="abct", name="ABCT", type="concept", school="austrian"),
    ])
    new, report = normalize(idx, a)
    names = {e.name for e in new.entities.values()}
    assert names == {"Austrian Business Cycle Theory"}


def test_stopword_concept_dropped():
    """A bare 'money' concept should be filtered out as a stopword."""
    a = _aliases()
    idx = _idx([
        Entity(id="money", name="money", type="concept", school="austrian"),
        Entity(id="sound_money", name="Sound Money", type="concept", school="austrian"),
    ])
    new, _ = normalize(idx, a)
    names = {e.name for e in new.entities.values()}
    assert "money" not in names
    assert "Sound Money" in names  # compound name survives


def test_short_pattern_dropped():
    """Bare year strings like '1921', '1920s' should be dropped."""
    a = _aliases()
    idx = _idx([
        Entity(id="1921", name="1921", type="concept", school="rational_expectations"),
        Entity(id="1920s", name="1920s", type="concept", school="rational_expectations"),
        Entity(id="lucas_critique", name="Lucas Critique", type="concept", school="rational_expectations"),
    ])
    new, _ = normalize(idx, a)
    names = {e.name for e in new.entities.values()}
    assert names == {"Lucas Critique"}


def test_relation_endpoints_rewritten():
    """If an entity is renamed, relations referring to its old name should
    point to the canonical name."""
    a = _aliases()
    idx = _idx(
        [
            Entity(id="milton_friedman", name="Milton Friedman", type="person", school="monetarist"),
            Entity(id="quantity_theory_of_money", name="Quantity Theory of Money", type="concept", school="monetarist"),
        ],
        [
            Relation(source="M. Friedman", target="QTM", type="PROPOSES", school="monetarist"),
        ],
    )
    new, _ = normalize(idx, a)
    assert len(new.relations) == 1
    rel = new.relations[0]
    assert rel.source == "Milton Friedman"
    assert rel.target == "Quantity Theory of Money"


def test_self_loop_dropped_after_merge():
    """If a relation becomes A→A after canonicalization, drop it."""
    a = _aliases()
    idx = _idx(
        [Entity(id="milton_friedman", name="Milton Friedman", type="person", school="monetarist")],
        [
            Relation(source="M. Friedman", target="Milton Friedman", type="CITED_BY", school="monetarist"),
        ],
    )
    new, report = normalize(idx, a)
    assert len(new.relations) == 0
    assert any("self_loop" in r[3] for r in report.dropped_relations)


def test_auto_merge_unambiguous_lastname():
    """If 'Hayek' is the only signature in its surname group, bare 'Hayek'
    should merge with 'F.A. Hayek'."""
    a = _aliases()
    idx = _idx([
        Entity(id="f_a_hayek", name="F.A. Hayek", type="person", school="austrian"),
        Entity(id="hayek", name="Hayek", type="person", school="austrian"),
    ])
    new, _ = normalize(idx, a)
    names = {e.name for e in new.entities.values()}
    # canonical from aliases dict → "Friedrich Hayek"
    assert "Friedrich Hayek" in names
    assert "Hayek" not in names


def test_chunk_ids_unioned_on_merge():
    a = _aliases()
    idx = _idx([
        Entity(id="milton_friedman", name="Milton Friedman", type="person", school="monetarist", chunk_ids=["c1", "c2"]),
        Entity(id="m_friedman", name="M. Friedman", type="person", school="monetarist", chunk_ids=["c2", "c3"]),
    ])
    new, _ = normalize(idx, a)
    merged = next(iter(new.entities.values()))
    assert merged.name == "Milton Friedman"
    assert set(merged.chunk_ids) == {"c1", "c2", "c3"}


def test_should_drop_year_pattern():
    a = _aliases()
    assert _should_drop("1921", "concept", a)
    assert _should_drop("1920s", "concept", a)
    assert not _should_drop("Lucas Critique", "concept", a)
