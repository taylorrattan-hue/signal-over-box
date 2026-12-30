"""Signal Over Box: data briefs and charts from nflverse data."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = json.loads((ROOT / "references" / "policy.json").read_text(encoding="utf-8"))
