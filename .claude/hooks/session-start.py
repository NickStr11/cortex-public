#!/usr/bin/env python3
"""SessionStart hook: auto-load CURRENT_CONTEXT + last diary entry.

Fires on new chat / clear / compact. Prints context to stdout — Claude Code
injects it as additionalContext at session start, so the model picks up
the current focus without manual file reads.

Reads from per-user shared folder (same logic as pre-compact.py):
  <home>/.claude/projects/<derived-id>/
    - CURRENT_CONTEXT.md       — текущий фокус (обновляется /handoff)
    - memory/diary/NNN_*.md    — последняя запись сессии
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

CURRENT_CONTEXT_MAX_LINES = 200
DIARY_PREVIEW_LINES = 60
STALE_DAYS = 7

# Force UTF-8 on stdout — Windows default cp1251 chokes on Cyrillic/arrows.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

try:
    PROJECT_DIR = Path(os.environ["CLAUDE_PROJECT_DIR"])
except KeyError:
    sys.exit(0)

_path_id = str(PROJECT_DIR).replace(":", "-").replace("\\", "-").replace("/", "-")
USER_PROJECT_DIR = Path.home() / ".claude" / "projects" / _path_id
CURRENT_CONTEXT = USER_PROJECT_DIR / "CURRENT_CONTEXT.md"
DIARY_DIR = USER_PROJECT_DIR / "memory" / "diary"


def _read_truncated(path: Path, max_lines: int) -> tuple[str, bool]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "", False
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text, False
    return "\n".join(lines[:max_lines]), True


def _latest_diary() -> Path | None:
    if not DIARY_DIR.is_dir():
        return None
    candidates = []
    for f in DIARY_DIR.glob("*_*.md"):
        try:
            num = int(f.name.split("_")[0])
            candidates.append((num, f))
        except (ValueError, IndexError):
            continue
    if not candidates:
        return None
    return max(candidates, key=lambda x: x[0])[1]


def _staleness_warning() -> str:
    if not CURRENT_CONTEXT.is_file():
        return ""
    mtime = datetime.fromtimestamp(CURRENT_CONTEXT.stat().st_mtime, tz=timezone.utc)
    now = datetime.now(timezone.utc)
    age = (now - mtime).days
    if age >= STALE_DAYS:
        return f"\n⚠️  CURRENT_CONTEXT.md не обновлялся {age} дней — может быть устаревшим.\n"
    return ""


def main() -> None:
    # Drain stdin (Claude Code passes JSON; we don't need it here)
    if not sys.stdin.isatty():
        try:
            sys.stdin.read()
        except Exception:
            pass

    parts: list[str] = []

    if CURRENT_CONTEXT.is_file():
        body, truncated = _read_truncated(CURRENT_CONTEXT, CURRENT_CONTEXT_MAX_LINES)
        if body.strip():
            parts.append("=== CURRENT_CONTEXT.md (per-user) ===")
            parts.append(body)
            if truncated:
                parts.append(f"... [truncated at {CURRENT_CONTEXT_MAX_LINES} lines — read full file if needed]")

    diary = _latest_diary()
    if diary:
        body, truncated = _read_truncated(diary, DIARY_PREVIEW_LINES)
        if body.strip():
            parts.append(f"\n=== Last diary entry: {diary.name} ===")
            parts.append(body)
            if truncated:
                parts.append(f"... [preview only — full entry: {diary}]")

    warn = _staleness_warning()
    if warn:
        parts.append(warn)

    if parts:
        print("[SessionStart] Auto-loaded session context:\n")
        print("\n".join(parts))

    sys.exit(0)


if __name__ == "__main__":
    main()
