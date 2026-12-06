import json

import pytest
from pydantic import ValidationError

from reorg.schemas import Idea, IdeaList, SchemaError, load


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
    }
    d.update(kw)
    return d


def test_valid():
    assert len(IdeaList(ideas=[mk(), mk(id="idea-two", designs=[1, 2])]).ideas) == 2


def test_duplicate_ids_fail():
    with pytest.raises(ValidationError):
        IdeaList(ideas=[mk(), mk()])


def test_bad_id_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(id="Bad_ID"))


def test_31_ideas_fail():
    with pytest.raises(ValidationError):
        IdeaList(ideas=[mk(id=f"idea-{i}") for i in range(31)])


def test_empty_designs_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(designs=[]))


def test_empty_evidence_fails():
    with pytest.raises(ValidationError):
        Idea(**mk(evidence=[]))


def test_load_good(tmp_path):
    p = tmp_path / "i.json"
    p.write_text(json.dumps({"ideas": [mk()]}))
    assert load(p, IdeaList).ideas[0].id == "idea-one"


def test_load_bad_json(tmp_path):
    p = tmp_path / "i.json"
    p.write_text("{nope")
    with pytest.raises(SchemaError, match=str(p)):
        load(p, IdeaList)


def test_load_schema_invalid(tmp_path):
    p = tmp_path / "i.json"
    p.write_text(json.dumps({"ideas": [mk(id="BAD")]}))
    with pytest.raises(SchemaError, match=str(p)):
        load(p, IdeaList)
