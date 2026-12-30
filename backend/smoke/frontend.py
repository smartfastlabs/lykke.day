"""Building the frontend that is tested, separately from frontend/dist."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
BUILDS = Path(__file__).parent / ".cache" / "frontend"
_SOURCES = ("src", "public", "index.html", "package-lock.json", "vite.config.ts")


def _source_hash() -> str:
    digest = hashlib.sha256()
    for name in _SOURCES:
        root = FRONTEND / name
        for path in sorted(root.rglob("*")) if root.is_dir() else [root]:
            if path.is_file():
                digest.update(str(path.relative_to(FRONTEND)).encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def build_frontend() -> Path:
    """Build the app unless this exact source was built before, and return its folder."""
    build_id = _source_hash()
    target = BUILDS / build_id
    if target.exists():
        return target
    if not (FRONTEND / "node_modules").exists():
        raise RuntimeError("Run `npm ci` in frontend/ first")

    print("Building the frontend...")
    unfinished = BUILDS / "unfinished"
    result = subprocess.run(
        ["npx", "vite", "build", "--outDir", str(unfinished), "--emptyOutDir"],
        cwd=FRONTEND,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            "Building the frontend failed. It needs the Node version in "
            f"frontend/.nvmrc.\n{result.stderr[-3000:]}"
        )
    (unfinished / "version.json").write_text(json.dumps({"buildId": build_id}))
    for old in BUILDS.iterdir():
        if old != unfinished:
            shutil.rmtree(old)
    unfinished.rename(target)
    return target
