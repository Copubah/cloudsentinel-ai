#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="$repo_root/build/lambda"
archive="$repo_root/build/cloudsentinel.zip"
rm -rf "$build_dir"
mkdir -p "$build_dir"
python3 -m pip install --disable-pip-version-check --no-compile \
  --platform manylinux2014_aarch64 --python-version 3.12 --implementation cp --abi cp312 \
  --only-binary=:all: --target "$build_dir" -r "$repo_root/requirements.txt"
cp -R "$repo_root/src/cloudsentinel" "$build_dir/"
python3 - "$build_dir" "$archive" <<'PY'
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(sys.argv[1])
target = Path(sys.argv[2])
target.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(target, "w", ZIP_DEFLATED) as archive:
    for path in root.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(root))
print(target)
PY
