import json
import os
import sys
from pathlib import Path

sys.stdin.read()
plan_path = Path("fake_plan.json")
plan = json.loads(plan_path.read_text()) if plan_path.exists() else {}
for name, content in plan.get("files", {}).items():
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
observed = {"cwd": os.getcwd(), "env_keys": sorted(os.environ), "argv": sys.argv}
Path("out").mkdir(exist_ok=True)
Path("out/observed.json").write_text(json.dumps(observed))
print(json.dumps({"result": "ok"}))
sys.exit(plan.get("exit", 0))
