"""Contrasta los inventarios sin evaluar código de Markdown."""

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT / "openspec/changes/cmf-update"
MANIFEST = ROOT / "tests/routes.json"
FAMILIES = dict(BAL=10, ER=10, FIC=3, CAP=20, DOL=13, EUR=13, IPC=9, TIP=6, TMC=6, UF=12, UTM=9, BEST=6)
EXPECTED = {f"{family}-{i:02}" for family, n in FAMILIES.items() for i in range(1, n + 1)}
V = set("FIC-03 EUR-11 IPC-05 IPC-08 IPC-09 UTM-05 UTM-08 UTM-09 TIP-04 TIP-06 TMC-04 TMC-06".split())


def read_spec():
    text = (CHANGE / "routes.md").read_text(encoding="utf8")
    keys = dict(re.findall(r'^- \x60([ST]) = "([A-Z0-9_]+)"\x60', text, re.M))
    rows = []
    for line in text.splitlines():
        if not re.match(r"^\| \[?[A-Z]+-\d\d\b.*\| [DVP] \|$", line):
            continue
        ident, call, route, state = [part.strip(" \x60") for part in line.split("|")[1:-1]]
        ident = ident.split("]")[0].lstrip("[")
        method, args = call[:-1].split("(")
        params = {}
        for item in filter(None, args.split(", ")):
            k, arg = item.split("=", 1) if "=" in item else ("code", item)
            assert k.isidentifier() and k not in params
            params[k] = keys[arg] if arg in keys else json.loads(arg)
        assert state == ("V" if ident in V else "D")
        rows.append(
            dict(id=ident, method=method, params=params, path=route.format(**keys), state=state)
        )
    return rows


def check(rows):
    assert len(rows) == 117 and {row["id"] for row in rows} == EXPECTED
    assert len({row["method"] for row in rows}) == 13
    assert len({row["path"] for row in rows}) == 117
    assert Counter(row["state"] for row in rows) == {"D": 105, "V": 12}
    assert {row["id"] for row in rows if row["state"] == "V"} == V


def manifest():
    rows = json.loads(MANIFEST.read_text(encoding="utf8"))
    check(rows)
    return rows


def verify():
    rows = read_spec()
    check(rows)
    assert rows == manifest()
    specs = list(CHANGE.glob("specs/*/spec.md"))
    text = "\n".join(f.read_text(encoding="utf8") for f in specs)
    assert (
        len(specs) == 5 and text.count("### Requirement:") == 20 and text.count("#### Scenario:") == 59
    )
    print("R3: 117 IDs únicos, 105 D, 12 V, 13 métodos, 20 requisitos, 59 escenarios")


if __name__ == "__main__":
    verify()
