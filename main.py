#!/usr/bin/env python3
"""news-image-20261203 v6 — entry point.

Copies the rendered front page (entry.png) to the make.fun output
directory. The image itself is produced by build.py (stdlib + Pillow);
this file only moves bytes, so the submission is deterministic.
"""
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    src = HERE / "entry.png"
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "out"))
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, out_dir / "entry.png")


if __name__ == "__main__":
    main()
