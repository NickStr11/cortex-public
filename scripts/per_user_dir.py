#!/usr/bin/env python3
"""Print per-user Cortex folder path derived from CLAUDE_PROJECT_DIR.

Claude Code хранит per-user state (diary, MEMORY.md, CURRENT_CONTEXT.md, cache)
в `~/.claude/projects/<id>/` где `<id>` derives от пути проекта.

Формат id: drive `:` → `-`, separators (`\\`, `/`) → `-`.
  `D:\\code\\2026\\2\\cortex`        → `D--code-2026-2-cortex`
  `D:\\code\\2026\\5\\cortex-main`   → `D--code-2026-5-cortex-main`
  `/home/user/cortex`                → `-home-user-cortex` (Linux/Mac)

Usage:
    USER_DIR=$(py -3.12 scripts/per_user_dir.py)
    DIARY_DIR=$(py -3.12 scripts/per_user_dir.py)/memory/diary
    CACHE_DIR=$(py -3.12 scripts/per_user_dir.py --sub cache)

Exit codes:
  0  — success
  1  — CLAUDE_PROJECT_DIR not set
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def derive_path_id(project_dir: str) -> str:
    """Convert project path to Claude Code per-user folder id."""
    return project_dir.replace(":", "-").replace("\\", "-").replace("/", "-")


def main() -> int:
    parser = argparse.ArgumentParser(description="Print per-user Cortex folder path.")
    parser.add_argument(
        "--sub",
        help="Append subpath (e.g. 'memory/diary' or 'cache'). Default: print folder root.",
        default="",
    )
    args = parser.parse_args()

    project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project_dir:
        print(
            "ERROR: CLAUDE_PROJECT_DIR env var not set. "
            "Run inside Claude Code session or export manually.",
            file=sys.stderr,
        )
        return 1

    path_id = derive_path_id(project_dir)
    base = Path.home() / ".claude" / "projects" / path_id
    if args.sub:
        base = base / args.sub

    # Output as forward-slashed path (cross-platform safe in bash)
    print(str(base).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
