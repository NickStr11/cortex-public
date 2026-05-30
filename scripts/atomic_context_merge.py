#!/usr/bin/env python3
"""Append/replace CURRENT_CONTEXT.md (or any text file) atomically across processes.

Использует OS-level file lock (msvcrt на Windows, fcntl на POSIX) — гарантирует
что между read и write не было другого writer'а. Покрывает TOCTOU window который
mtime-baseline + os.replace pattern (4-фазный merge-protocol) не закрывает.

Usage (как helper для commands/handoff.md):

    # Append текст:
    py -3.12 scripts/atomic_context_merge.py append <path> < new_content.txt

    # Replace целиком:
    py -3.12 scripts/atomic_context_merge.py replace <path> < new_content.txt

stdin = новое содержимое (для append) или новый полный текст (для replace).

Lock файл: <path>.lock рядом с target, создаётся автоматически.
Lock держится только на время read+write, отпускается при exit.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl


def _atomic_write(target: Path, content: str) -> None:
    """Write content to target atomically: temp file in same dir + os.replace.

    Why: ``Path.write_text`` opens the target in ``w`` mode which truncates it
    BEFORE writing. If anything fails between truncate and write (process
    crash, OS kill, disk full, even Antivirus scan delay) the target is left
    at 0 bytes. ``os.replace`` swaps inode atomically — observers either see
    the old content or the new, never empty.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + f".tmp.{os.getpid()}")
    try:
        # Use binary write + explicit utf-8 + fsync so the bytes are durable
        # before we replace. Without fsync, a power loss right after replace
        # could leave us with a renamed-but-empty file on some filesystems.
        with open(tmp, "wb") as fp:
            fp.write(content.encode("utf-8"))
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(tmp, target)  # atomic on POSIX; atomic on NTFS since Vista
    except Exception:
        # Best-effort cleanup of orphan temp on failure
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def with_lock_append(target: Path, new_content: str) -> None:
    """Атомарно прочитать target, append new_content, записать обратно."""
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_path = target.with_suffix(target.suffix + ".lock")
    with open(lock_path, "w", encoding="utf-8") as lock_fp:
        _acquire(lock_fp)
        try:
            existing = target.read_text(encoding="utf-8") if target.exists() else ""
            _atomic_write(target, existing + new_content)
        finally:
            _release(lock_fp)


def with_lock_replace(target: Path, new_content: str) -> None:
    """Атомарно записать new_content в target (без чтения существующего)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_path = target.with_suffix(target.suffix + ".lock")
    with open(lock_path, "w", encoding="utf-8") as lock_fp:
        _acquire(lock_fp)
        try:
            _atomic_write(target, new_content)
        finally:
            _release(lock_fp)


def _acquire(fp) -> None:
    """OS-level exclusive lock. Blocking — ждёт пока другой процесс отпустит."""
    if sys.platform == "win32":
        # msvcrt.locking блокирует один байт начиная с текущей позиции
        # LK_LOCK = blocking (waits up to 10s, retries automatically)
        # Если файл новый — нужно записать байт чтобы было что лочить
        fp.write("L")
        fp.flush()
        fp.seek(0)
        # На Windows LK_LOCK retry'ит ~1с per attempt, до 10 attempts
        # Для надёжности — несколько попыток
        for _ in range(60):
            try:
                msvcrt.locking(fp.fileno(), msvcrt.LK_LOCK, 1)
                return
            except OSError:
                continue
        raise RuntimeError("could not acquire lock after 60 attempts")
    else:
        fcntl.flock(fp.fileno(), fcntl.LOCK_EX)


def _release(fp) -> None:
    if sys.platform == "win32":
        fp.seek(0)
        try:
            msvcrt.locking(fp.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
    else:
        fcntl.flock(fp.fileno(), fcntl.LOCK_UN)


def main() -> int:
    parser = argparse.ArgumentParser(description="Atomically merge content into a text file with OS-level lock.")
    parser.add_argument("mode", choices=["append", "replace"], help="append: read+modify+write; replace: just write")
    parser.add_argument("path", help="Target file path")
    args = parser.parse_args()

    target = Path(args.path)
    # Read stdin as bytes and decode UTF-8 explicitly. Without this, Python on
    # Windows decodes stdin via the console codepage (cp1251 on RU locale),
    # which mangles UTF-8 input into surrogate pseudo-chars that then fail to
    # re-encode on `write_text(encoding="utf-8")`. Doing this here means callers
    # don't need to set PYTHONIOENCODING=utf-8 every time.
    new_content = sys.stdin.buffer.read().decode("utf-8")

    if args.mode == "append":
        with_lock_append(target, new_content)
    else:
        with_lock_replace(target, new_content)

    return 0


if __name__ == "__main__":
    sys.exit(main())
