import pytest
from pydantic import ValidationError

from reorg.schemas import Idea, IdeaList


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
