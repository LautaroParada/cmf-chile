"""Controles del checkout separados de los ensayos de instalación."""

from tools.contract import check, read_spec


def test_exclude_historical_tables():
    rows = read_spec()
    check(rows)
    assert [r["id"] for r in rows].count("TMC-04") == 1


def test_audit_patterns():
    import pytest
    from pathlib import Path
    from tools.distribution import clean

    clean(Path("tools/distribution.py").read_bytes())
    with pytest.raises(SystemExit):
        clean(b"-----BEGIN " + b"RSA PRIVATE KEY-----")


def test_scenario_evidence():
    import re
    from pathlib import Path
    from tools.contract import CHANGE

    trace = Path("docs/escenarios.md").read_text(encoding="utf8")
    rows = [s for s in trace.splitlines() if s.startswith("| [")]
    assert len(rows) == 59
    for path in CHANGE.glob("specs/*/spec.md"):
        for scenario in re.findall(r"^#### Scenario: (.*)$", path.read_text(encoding="utf8"), re.M):
            assert sum(f"| {scenario} |" in row for row in rows) == 1
    for file, test in re.findall(r"(test_\w+\.py)::(test_\w+)", trace):
        assert f"def {test}(" in (Path("tests") / file).read_text(encoding="utf8")
