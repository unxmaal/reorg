import json
import os
import sys
from pathlib import Path

ARCH = {"original": "o", "designs": [{"design": 1, "shape": "s"}], "verdict": "keep", "why": "w"}


IDEA = {
    "id": "idea-one", "title": "T", "designs": [1], "original_does": "a", "proposal": "b",
    "why_better": "c", "adoption_cost": "S", "risk": "d", "evidence": ["e"], "related": [],
}
CANNED = {
    "out/essence.md": "# essence\n",
    "out/design.md": "# design\n",
    "out/ideas.json": json.dumps({"architecture": ARCH, "ideas": [IDEA]}),
    "out/summary.md": "The run found one thing.\n\nShould I file these as issues on repo?\n",
}

prompt = sys.stdin.read()
plan_path = Path("fake_plan.json")
plan = json.loads(plan_path.read_text()) if plan_path.exists() else {}
files = plan["files"] if "files" in plan else {k: v for k, v in CANNED.items() if k in prompt}
for name, content in files.items():
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
observed = {"cwd": os.getcwd(), "env_keys": sorted(os.environ), "argv": sys.argv}
Path("out").mkdir(exist_ok=True)
Path("out/observed.json").write_text(json.dumps(observed))
print(json.dumps({"result": "ok"}))
sys.exit(plan.get("exit", 0))
