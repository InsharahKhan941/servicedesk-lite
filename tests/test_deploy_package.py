"""Phase 6: the App Service deployment package (scripts/make_deploy_zip.py). No database needed."""
import importlib.util
import zipfile

from tests.conftest import ROOT


def _module():
    spec = importlib.util.spec_from_file_location("make_deploy_zip", ROOT / "scripts" / "make_deploy_zip.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_package_has_files_at_root_and_nothing_secret(tmp_path):
    target = tmp_path / "deploy.zip"
    count = _module().build(target)
    names = zipfile.ZipFile(target).namelist()
    assert count == len(names) > 50
    for required in ("requirements.txt", "alembic.ini", "app/main.py", "app/static/app.js",
                     "app/templates/console.html", "migrations/env.py",
                     "migrations/versions/0001_baseline_schema.py", "migrations/versions/0002_team_membership_history.py"):
        assert required in names, required
    assert not any(n.startswith(("tests/", ".venv/", "dist/", "scripts/")) for n in names)
    assert not any("__pycache__" in n or n.endswith((".pyc", ".env", ".key", ".pfx")) for n in names)
    assert not any(n.split("/")[-1] in (".env", ".samba-test.env") for n in names)


def test_requirements_pin_every_runtime_dependency():
    lines = [l.strip() for l in (ROOT / "requirements.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
    assert lines and all("==" in l for l in lines)
    assert any(l.startswith("gunicorn==") for l in lines) and any(l.startswith("uvicorn[standard]==") for l in lines)
