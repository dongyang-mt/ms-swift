#!/usr/bin/env python3
"""Generate a MUSA-porting copy of an ms-swift checkout.

Run this script inside a TrainingSuite image that already contains torch_musa.
It keeps the original checkout unchanged and writes a sibling directory by
default, for example:

    python scripts/musa/musify_ms_swift.py --src /workspace/ms-swift

The porting rules come from torch_musa.utils.simple_porting_via_musify.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Iterable


DEFAULT_IGNORE_PATTERNS = [
    ".git",
    ".github",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    "*.egg-info",
    "docs/resources",
    "asset",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.ipynb",
]


def run(cmd: list[str], cwd: pathlib.Path | None = None) -> None:
    print("+ " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def existing_files(paths: Iterable[str]) -> list[str]:
    return [path for path in paths if os.path.isfile(path)]


def default_mapping_files() -> list[str]:
    try:
        import torch_musa  # noqa: F401
        from torch_musa.utils import simple_porting_via_musify
    except Exception as exc:  # pragma: no cover - depends on runtime image
        raise SystemExit(
            "torch_musa musify tool is not available. "
            "Run inside TrainingSuite:v2.1.6 or another TorchMUSA image. "
            f"Original error: {exc}"
        ) from exc

    mapping_dir = pathlib.Path(simple_porting_via_musify.__file__).resolve().parent / "mapping"
    preferred = [
        mapping_dir / "general.json",
        mapping_dir / "include.json",
        mapping_dir / "dnn-header.json",
        mapping_dir / "dnn-naming.json",
        mapping_dir / "extra.json",
    ]
    files = existing_files(str(path) for path in preferred)
    if not files:
        files = [str(path) for path in sorted(mapping_dir.glob("*.json"))]
    if not files:
        raise SystemExit(f"No musify mapping files found under {mapping_dir}")
    return files


def verify_runtime() -> None:
    code = (
        "import torch, torch_musa; "
        "print('torch', torch.__version__); "
        "print('torch_musa', torch_musa.__version__); "
        "print('musa_available', torch.musa.is_available()); "
        "print('musa_device_count', torch.musa.device_count())"
    )
    run([sys.executable, "-c", code])


def musify(src: pathlib.Path, dst: pathlib.Path, ignore_patterns: list[str], mapping: list[str]) -> None:
    from torch_musa.utils.simple_porting_via_musify import SimplePortingViaMusify

    if not (src / "swift").is_dir():
        raise SystemExit(f"{src} does not look like an ms-swift checkout: missing swift/")

    if dst.exists():
        shutil.rmtree(dst)

    # The TorchMUSA helper always writes to '<src>_musa'. Use a temporary name
    # and move it to the requested destination afterwards.
    generated = src.with_name(src.name + "_musa")
    if generated.exists():
        shutil.rmtree(generated)

    SimplePortingViaMusify(
        cuda_dir_path=str(src),
        ignore_patterns=ignore_patterns,
        mapping=mapping,
        output_method="inplace",
        direction="c2m",
    ).run()

    if generated != dst:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.move(str(generated), str(dst))


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a MUSA-porting copy of ms-swift.")
    parser.add_argument("--src", default=".", help="ms-swift source checkout")
    parser.add_argument("--dst", default="", help="output directory; default: <src>_musa")
    parser.add_argument(
        "--ignore-pattern",
        action="append",
        default=[],
        help="extra shutil ignore pattern; can be used more than once",
    )
    parser.add_argument(
        "--mapping",
        action="append",
        default=[],
        help="extra or replacement musify mapping json; can be used more than once",
    )
    parser.add_argument("--skip-runtime-check", action="store_true")
    args = parser.parse_args()

    src = pathlib.Path(args.src).resolve()
    dst = pathlib.Path(args.dst).resolve() if args.dst else src.with_name(src.name + "_musa")
    ignore_patterns = DEFAULT_IGNORE_PATTERNS + args.ignore_pattern
    mapping = args.mapping or default_mapping_files()

    if not args.skip_runtime_check:
        verify_runtime()

    print("source:", src)
    print("output:", dst)
    print("ignore_patterns:", json.dumps(ignore_patterns, ensure_ascii=False))
    print("mapping:", json.dumps(mapping, ensure_ascii=False))

    musify(src, dst, ignore_patterns, mapping)
    print("MUSA copy generated:", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
