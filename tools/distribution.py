"""Audita los artefactos y ensaya instalaciones externas al checkout. Compatible con 3.10."""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MANIFEST = DIST / "manifest.json"
VERSION = "2.0.0rc1"
PACKAGE = "cmf_chile-" + VERSION
ARTIFACTS = [PACKAGE + "-py3-none-any.whl", PACKAGE + ".tar.gz"]
MODULES = {
    "cmf/" + name
    for name in (
        "__init__.py",
        "_clients.py",
        "_routes.py",
        "_transport.py",
        "_response.py",
        "errors.py",
        "py.typed",
    )
}


def clean(data):
    if re.search(
        rb"(?im)^\s*(?:export\s+)?API_CMF(?:_BEST)?\s*=\s*[A-Za-z0-9]+|"
        rb"(?:[?&]apikey=|x-api-key:\s*)[A-Za-z0-9_+-]{8,}|"
        rb"(?:SBIF|CMF)[0-9a-f]{4}(?:SBIF|CMF)|-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|"
        rb"(?:C:\\Users\\|/Users/|/home/)[\w .-]+[/\\]",
        data,
    ):
        raise SystemExit("Contenido privado detectado")


def audit():
    for name in ARTIFACTS:
        path = DIST / name
        if name.endswith(".whl"):
            with zipfile.ZipFile(path) as archive:
                files = {f: archive.read(f) for f in archive.namelist()}
                assert len(files) == len(archive.namelist())
            info = PACKAGE + ".dist-info/"
            assert set(files) == MODULES | {
                info + k for k in ("licenses/LICENSE", "METADATA", "WHEEL", "RECORD")
            }
            assert b"Root-Is-Purelib: true" in files[info + "WHEEL"]
            metadata = files[info + "METADATA"]
        else:
            with tarfile.open(path) as archive:
                files = {}
                for member in archive:
                    assert member.isfile() and member.name.startswith(PACKAGE + "/")
                    filename = member.name.split("/", 1)[1]
                    assert filename not in files
                    files[filename] = archive.extractfile(member).read()
            expected = MODULES | {"LICENSE", "README.md", "pyproject.toml", "PKG-INFO"}
            expected.update(f.relative_to(ROOT).as_posix() for f in (ROOT / "docs").glob("*.md"))
            assert set(files) in (expected, expected | {".gitignore"})
            metadata = files["PKG-INFO"]
        for file, data in files.items():
            clean(data)
            if file in MODULES:
                assert data.replace(b"\r\n", b"\n") == (ROOT / file).read_bytes().replace(
                    b"\r\n", b"\n"
                )
        meta = BytesParser().parsebytes(metadata)
        assert [meta[key] for key in ("Name", "Version", "Requires-Python")] == [
            "cmf-chile",
            VERSION,
            ">=3.11",
        ]
        assert meta.get_all("Requires-Dist") == ["requests>=2.32.4"]
        print(name, "OK", len(files), "archivos", flush=True)


def manifest(sha):
    assert re.fullmatch("[a-f0-9]{40}", sha)
    return dict(
        commit=sha, sha256={n: hashlib.sha256((DIST / n).read_bytes()).hexdigest() for n in ARTIFACTS}
    )


def check_environment():
    if any(k in os.environ for k in ("API_CMF", "API_CMF_BEST")) or not __debug__:
        raise SystemExit("El ensayo requiere un entorno sin claves y con aserciones")


def test_install(name, reject):
    with tempfile.TemporaryDirectory(prefix="cmf-install-") as temp:
        outside = Path(temp).resolve()
        assert not outside.is_relative_to(ROOT)
        venv = outside / "venv"
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.update(
            PIP_DISABLE_PIP_VERSION_CHECK="1",
            PIP_NO_CACHE_DIR="1",
            PYTHONNOUSERSITE="1",
            PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
            CMF_INSTALLED_ONLY="1",
        )
        subprocess.run(
            [sys.executable, "-I", "-m", "venv", str(venv)], check=True, cwd=outside, env=env
        )
        python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

        def run(*args, capture=False):
            return subprocess.run(
                [str(python), *args],
                cwd=outside,
                env=env,
                check=not capture,
                text=True,
                capture_output=capture,
            )

        print("Instalación", name, platform.system(), platform.machine(), sys.version, flush=True)
        run("-m", "pip", "install", "-q", "--upgrade", "pip")
        cmd = ["-m", "pip", "install", "--no-cache-dir", str(DIST / name)]
        if reject:
            assert sys.version_info[:2] == (3, 10)
            result = run(*cmd, "--no-deps", capture=True)
            output = result.stdout + result.stderr
            if not (
                result.returncode
                and re.search(
                    r"(?i)cmf[-_]chile.*requires a different Python.*3\.10.*not in ['\"]>=3\.11['\"]",
                    output,
                )
            ):
                raise RuntimeError("No se demostró el rechazo por Requires-Python")
            print("Rechazo confirmado por Requires-Python >=3.11", name)
            return
        run(*cmd)
        run("-m", "pip", "check")
        run(
            "-I",
            "-c",
            "import cmf,sys,pathlib; from cmf import CMF,CmfBest,CmfBancos; "
            "assert pathlib.Path(cmf.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve()); "
            "print(cmf.__file__)",
        )
        run("-m", "pip", "install", "-q", "pytest>=8", "mypy>=1.17", "types-requests")
        for directory in ("tests", "tools"):
            dest = outside / directory
            dest.mkdir()
            for source in (ROOT / directory).iterdir():
                if source.suffix in (".py", ".json") and source.name not in (
                    "distribution.py",
                    "test_inventory.py",
                ):
                    shutil.copyfile(source, dest / source.name)
        assert not (outside / "cmf").exists()
        run("-m", "pytest", "-q", "tests")
        run("-m", "mypy", "--strict", "tests/typing_examples.py")
        run("-m", "pip", "check")
        print("Validado", name, flush=True)


if __name__ == "__main__":
    check_environment()
    mode, sha = sys.argv[1:]
    assert mode in ("audit", "check", "install", "reject")
    assert {f.name for f in DIST.iterdir()} <= set(ARTIFACTS) | {"manifest.json"}
    data = manifest(sha)
    if mode == "audit":
        audit()
        MANIFEST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    else:
        assert data == json.loads(MANIFEST.read_text(encoding="utf8"))
        if mode == "check":
            audit()
        else:
            for artifact in ARTIFACTS:
                test_install(artifact, mode == "reject")
