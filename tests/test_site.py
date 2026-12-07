import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
VERDICTS = {"rebuild", "migrate", "keep"}


def register():
    return json.loads((SITE / "projects.json").read_text())


def test_site_files_exist():
    for name in ("index.html", "style.css", "app.js", "projects.json"):
        assert (SITE / name).is_file(), name


def test_every_project_has_the_fields_the_page_reads():
    projects = register()
    assert projects
    for p in projects:
        for key in ("name", "url", "date", "verdict", "headline", "before", "after"):
            assert p.get(key), (p.get("name"), key)
        assert p["verdict"] in VERDICTS
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["date"])


def test_every_diagram_edge_joins_two_of_its_nodes():
    for p in register():
        for side in ("before", "after"):
            d = p[side]
            assert d["caption"]
            ids = [n["id"] for n in d["nodes"]]
            assert len(ids) == len(set(ids)), (p["name"], side)
            for n in d["nodes"]:
                assert n["label"] and 0 <= n["x"] <= 3 and 0 <= n["y"] <= 3, n
            for e in d["edges"]:
                assert e["from"] in ids and e["to"] in ids, (p["name"], side, e)


def test_tagline_names_the_day():
    js = (SITE / "app.js").read_text()
    assert "so let's REORG!" in js
    for day in ("Sunday", "Monday", "Saturday"):
        assert day in js
    assert 'id="tagline"' in (SITE / "index.html").read_text()
