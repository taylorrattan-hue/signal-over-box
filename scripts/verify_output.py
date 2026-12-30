"""Check every chart in charts/. Standard library only.

    python scripts/verify_output.py          report, exit 1 if anything blocks
    python scripts/verify_output.py --hook   same, in the format a Claude Code hook expects
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "references" / "policy.json").read_text(encoding="utf-8"))


def read_png(path: Path) -> tuple[tuple[int, int], dict[str, str]]:
    """Pixel size and embedded text of a PNG."""
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    size, text, i = (0, 0), {}, 8
    while i + 8 <= len(raw):
        n, kind = struct.unpack(">I4s", raw[i:i + 8])
        body = raw[i + 8:i + 8 + n]
        if kind == b"IHDR":
            size = struct.unpack(">II", body[:8])
        elif kind == b"tEXt":
            k, _, v = body.partition(b"\0")
            text[k.decode("latin-1")] = v.decode("latin-1")
        elif kind == b"iTXt":
            k, _, rest = body.partition(b"\0")
            text[k.decode("latin-1")] = rest[2:].split(b"\0", 2)[2].decode("utf-8")
        i += 12 + n
    return size, text


def check(path: Path) -> list[str]:
    """Reasons this chart must not be published. Empty means it passes."""
    problems = []
    try:
        size, text = read_png(path)
    except (ValueError, struct.error, IndexError) as e:
        return [f"cannot read the file ({e})"]

    draft = path.stem.endswith("-DRAFT")
    csv = path.with_name(path.stem.removesuffix("-DRAFT") + ".csv")
    if not csv.exists():
        problems.append(f"no matching {csv.name}")
    elif len([r for r in csv.read_text(encoding="utf-8").splitlines() if r.strip()]) < 2:
        problems.append(f"{csv.name} has no rows")
    if list(size) not in POLICY["chart_sizes"]:
        allowed = ", ".join(f"{w}x{h}" for w, h in POLICY["chart_sizes"])
        problems.append(f"size is {size[0]}x{size[1]}, must be one of {allowed}")
    if path.stat().st_size > POLICY["max_chart_mb"] * 1_000_000:
        problems.append(f"over {POLICY['max_chart_mb']} MB")

    foot = text.get("Footer", "")
    sources = [s for s in text.get("Sources", "").split(",") if s]
    if not foot.startswith(f"{POLICY['brand']} | {POLICY['handle']} | Data: ") or not sources:
        problems.append("no data credit footer (was it saved with chart_theme.save?)")
    for s in sources:
        if s not in POLICY["credits"]:
            problems.append(f"unknown source '{s}'")
        elif POLICY["credits"][s] not in foot:
            problems.append(f"footer is missing the credit for {s}")
    if not text.get("Subtitle"):
        problems.append("no scope line under the headline")
    if draft == (text.get("Final") == "True"):
        problems.append("file name and DRAFT stamp disagree")
    return problems


def main() -> int:
    images = sorted(p for ext in ("png", "webp", "jpg", "jpeg") for p in (ROOT / "charts").glob(f"*.{ext}"))
    bad = {p.name: found for p in images if (found := check(p))}
    lines = [f"{name}: {'; '.join(found)}" for name, found in bad.items()]
    if "--hook" in sys.argv:
        if bad:
            reason = "Chart check failed. Fix and rerun before using these charts.\n" + "\n".join(lines)
            print(json.dumps({"decision": "block", "reason": reason}))
        return 0
    print("\n".join(f"BLOCK {x}" for x in lines) or f"PASS {len(images)} chart(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
