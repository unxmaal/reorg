import json

import pytest
from pydantic import ValidationError

from reorg.schemas import Idea, IdeaList, SchemaError, load

ARCH = {"original": "o", "designs": [{"design": 1, "shape": "s"}], "verdict": "keep", "why": "w"}



def mk(**kw):
    d = {
        "id": "idea-one",
        "title": "t",
        "designs": [1],
        "original_does": "a",
        "proposal": "b",
        "why_better": "c",
        "adoption_cost": "S",
        "risk": "r",
        "evidence": ["e"],
        "related": [],
    }
    d.update(kw)
    return d


def test_valid():
    assert len(IdeaList(architecture=ARCH, ideas=[mk(), mk(id="idea-two", designs=[1, 2])]).ideas) == 2


def test_duplicate_ids_fail():
    with pytest.raises(ValidationError):
        IdeaList(architecture=ARCH, ideas=[mk(), mk()])


def test_bad_id_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(id="Bad_ID"))


def test_31_ideas_fail():
    with pytest.raises(ValidationError):
        IdeaList(architecture=ARCH, ideas=[mk(id=f"idea-{i}") for i in range(31)])


def test_empty_designs_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(designs=[]))


def test_empty_evidence_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(evidence=[]))


def test_load_good(tmp_path):
    p = tmp_path / "i.json"
    p.write_text(json.dumps({"architecture": ARCH, "ideas": [mk()]}))
    assert load(p, IdeaList).ideas[0].id == "idea-one"


def test_load_bad_json(tmp_path):
    p = tmp_path / "i.json"
    p.write_text("{nope")
    with pytest.raises(SchemaError, match=str(p)):
        load(p, IdeaList)


def test_load_schema_invalid(tmp_path):
    p = tmp_path / "i.json"
    p.write_text(json.dumps({"architecture": ARCH, "ideas": [mk(id="BAD")]}))
    with pytest.raises(SchemaError, match=str(p)):
        load(p, IdeaList)


def test_architecture_required():
    with pytest.raises(ValidationError):
        IdeaList(ideas=[mk()])


def test_architecture_verdict_values():
    with pytest.raises(ValidationError):
        IdeaList(architecture={**ARCH, "verdict": "maybe"}, ideas=[mk()])
    for v in ("rebuild", "migrate", "keep"):
        assert IdeaList(architecture={**ARCH, "verdict": v}, ideas=[]).architecture.verdict == v




def test_relation_kinds():
    from reorg.schemas import Relation
    for k in ("duplicates", "extends", "conflicts"):
        Relation(ref="#1", kind=k, note="n")
    with pytest.raises(ValidationError):
        Relation(ref="#1", kind="likes", note="n")


def test_idea_without_related_is_rejected():
    from reorg.schemas import Idea
    data = {"id": "abc", "title": "t", "designs": [1], "original_does": "a", "proposal": "b",
                "why_better": "c", "adoption_cost": "S", "risk": "d", "evidence": ["e"]}
    with pytest.raises(ValidationError):
        Idea(**data)
    Idea(**data, related=[{"ref": "DECISION #12", "kind": "conflicts", "note": "n"}])
