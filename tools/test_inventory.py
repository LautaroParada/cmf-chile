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
