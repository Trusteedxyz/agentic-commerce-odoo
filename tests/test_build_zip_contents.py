"""El zip instalable lleva TODO lo que el addon necesita al actualizar: ``migrations/`` incluida (faltaba)."""
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def zip_names(tmp_path_factory):
    if not shutil.which("zip"):
        pytest.skip("zip no instalado")
    out = tmp_path_factory.mktemp("zip")
    env = {"PATH": "/usr/bin:/bin", "TRUSTEED_ZIP_OUT": str(out)}
    subprocess.run(["bash", str(ROOT / "bin" / "build-zip.sh")], check=True, env=env, capture_output=True)
    with zipfile.ZipFile(next(out.glob("*.zip"))) as z:
        return set(z.namelist())


def test_migrations_travel_in_the_zip(zip_names):
    assert "trusteed/migrations/18.0.1.2.13/post-migration.py" in zip_names


def test_every_runtime_folder_of_the_manifest_is_in_the_zip(zip_names):
    for folder in ("models", "views", "security", "data", "i18n", "utils", "controllers", "migrations"):
        assert any(n.startswith(f"trusteed/{folder}/") for n in zip_names), folder


def test_tests_never_ship(zip_names):
    assert not any(n.startswith("trusteed/tests/") for n in zip_names)
