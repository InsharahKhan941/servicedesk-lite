"""Build the App Service deployment package: dist/servicedesk-lite-v2-deploy.zip

    py -3.12 scripts\\make_deploy_zip.py        (Windows)
    python3 scripts/make_deploy_zip.py          (Linux/macOS)

ONE package for BOTH web apps (app-sdl-prod-1 with APP_MODE=employee, app-sdl-internal-01 with
APP_MODE=internal). Only what the web app needs goes in, with files at the ROOT of the zip (App Service expects
requirements.txt there): app/, migrations/, alembic.ini, requirements.txt, README.md.
Never included: .env, .venv, tests, test credentials, caches, private keys.
App Service installs requirements.txt itself during deployment (SCM_DO_BUILD_DURING_DEPLOYMENT=true).
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = ["app", "migrations", "alembic.ini", "requirements.txt", "README.md"]
SKIP_DIRS = {"__pycache__", ".venv", ".pytest_cache", ".git"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".key", ".pfx", ".p12", ".env"}
SKIP_NAMES = {".env", ".samba-test.env"}


def files():
    for item in INCLUDE:
        path = ROOT / item
        if path.is_file():
            yield path
        elif path.is_dir():
            for f in sorted(path.rglob("*")):
                if f.is_file() and not (SKIP_DIRS & set(f.relative_to(ROOT).parts)) \
                        and f.suffix.lower() not in SKIP_SUFFIXES and f.name not in SKIP_NAMES:
                    yield f
        else:
            raise SystemExit(f"Missing {item} - run this from a complete copy of the project.")


def build(target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files():
            z.write(f, f.relative_to(ROOT).as_posix())
            count += 1
    return count


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "servicedesk-lite-v2-deploy.zip"
    n = build(out)
    print(f"Created {out} ({n} files, {out.stat().st_size // 1024} KB).")
    print("Deploy the same file to both apps (docs/AZURE_DEPLOYMENT.md, Part E):")
    for name in ("app-sdl-internal-01", "app-sdl-prod-1"):
        print(f"  az webapp deploy --resource-group sdl-rg-01 --name {name} --src-path \"{out}\" --type zip")
