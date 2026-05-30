#!/usr/bin/env python3
"""PreCompact hook: auto-save structured diary entry before context compression.

Reads transcript.jsonl from hook input, extracts structured fields, writes
diary entry to per-user diary folder.

Schema (matches /diary command):
- Что хотели (первое user-сообщение)
- Что сделано (агрегация tool_use: файлы, команды, субагенты)
- Файлы тронутые (полные пути, dedup)
- Bash-команды (значимые, фильтр от мусора)
- Субагенты (что запускали и зачем)
- Веб-ресёрч (URLs если были)
- Остановились на (последнее user-сообщение)

Без LLM — чистый mechanical extraction. /handoff даёт LLM-качественный
summary, этот хук гарантирует что хоть что-то сохранится при автосжатии.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

# UTF-8 stdout — без этого Windows cp1251 ломает кириллицу в print()
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, OSError):
    pass

try:
    PROJECT_DIR = Path(os.environ["CLAUDE_PROJECT_DIR"])
except KeyError:
    print(
        "[PreCompact] CLAUDE_PROJECT_DIR env var not set. Diary not saved.",
        file=sys.stderr,
    )
    sys.exit(0)

_path_id = str(PROJECT_DIR).replace(":", "-").replace("\\", "-").replace("/", "-")
USER_PROJECT_DIR = Path.home() / ".claude" / "projects" / _path_id
DIARY_DIR = USER_PROJECT_DIR / "memory" / "diary"

MAX_USER_PREVIEW = 400
MAX_BASH_CMD = 120
MAX_SUBAGENT_PROMPT = 200
MAX_LIST_ITEMS = 25

# Bash команды которые засоряют diary и не несут информации
BASH_NOISE = {"ls", "cat", "pwd", "cd", "echo", "head", "tail", "wc", "which"}


def claim_diary_path(date_str: str) -> Path:
    """Atomically claim next available diary path via O_CREAT|O_EXCL."""
    DIARY_DIR.mkdir(parents=True, exist_ok=True)
    existing = list(DIARY_DIR.glob("*_*.md"))
    start = 1
    if existing:
        nums = []
        for f in existing:
            try:
                nums.append(int(f.name.split("_")[0]))
            except (ValueError, IndexError):
                pass
        start = max(nums, default=0) + 1

    for n in range(start, start + 1000):
        candidate = DIARY_DIR / f"{n:03d}_{date_str}.md"
        try:
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            try:
                os.write(fd, f"# Сессия {n:03d} — {date_str} — WIP (claim_diary_path)\n".encode("utf-8"))
            finally:
                os.close(fd)
            return candidate
        except FileExistsError:
            continue
    raise RuntimeError(f"could not claim diary number after 1000 attempts (start={start})")


def _flatten_user_content(content: Any) -> str:
    """User-сообщение может быть строкой или массивом content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))
                elif "content" in block and isinstance(block["content"], str):
                    parts.append(block["content"])
        return "\n".join(p for p in parts if p)
    return ""


def parse_transcript(transcript_path: str) -> dict[str, Any]:
    """Extract structured fields from Claude Code transcript.jsonl."""
    result: dict[str, Any] = {
        "first_user": "",
        "last_user": "",
        "files_touched": [],
        "bash_commands": [],
        "subagent_calls": [],
        "web_fetches": [],
        "skills_invoked": [],
        "raw_user_count": 0,
    }
    if not transcript_path or not Path(transcript_path).is_file():
        return result

    user_messages: list[str] = []
    files_seen: set[str] = set()
    files_ordered: list[str] = []

    try:
        with open(transcript_path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue

                # Определяем role: верхний "type" (для user) или message.role (для assistant)
                msg = rec.get("message", {}) if isinstance(rec.get("message"), dict) else {}
                role = rec.get("type") or msg.get("role", "")

                if role == "user":
                    text = _flatten_user_content(msg.get("content"))
                    text = text.strip()
                    if text and not text.startswith("<") and len(text) > 5:
                        user_messages.append(text)
                    continue

                if role == "assistant":
                    content = msg.get("content", [])
                    if not isinstance(content, list):
                        continue
                    for block in content:
                        if not isinstance(block, dict) or block.get("type") != "tool_use":
                            continue
                        name = block.get("name", "")
                        inp = block.get("input", {}) or {}

                        if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                            fp = inp.get("file_path") or inp.get("notebook_path") or ""
                            if fp and fp not in files_seen:
                                files_seen.add(fp)
                                files_ordered.append(fp)
                        elif name == "Bash":
                            cmd = (inp.get("command") or "").strip()
                            if cmd:
                                first_word = cmd.split()[0] if cmd.split() else ""
                                # Отсечь мусорные команды
                                if first_word not in BASH_NOISE:
                                    desc = inp.get("description", "")
                                    short = cmd if len(cmd) <= MAX_BASH_CMD else cmd[:MAX_BASH_CMD] + "…"
                                    result["bash_commands"].append({"cmd": short, "desc": desc})
                        elif name in ("Agent", "Task"):
                            desc = inp.get("description", "")
                            stype = inp.get("subagent_type", "general")
                            prompt = (inp.get("prompt") or "")[:MAX_SUBAGENT_PROMPT]
                            result["subagent_calls"].append({
                                "desc": desc, "type": stype, "prompt": prompt
                            })
                        elif name in ("WebFetch", "mcp__exa__web_fetch_exa"):
                            urls = inp.get("urls") or [inp.get("url")] if inp.get("url") else inp.get("urls", [])
                            if isinstance(urls, list):
                                result["web_fetches"].extend(u for u in urls if u)
                        elif name == "mcp__exa__web_search_exa" or name == "WebSearch":
                            q = inp.get("query", "")
                            if q:
                                result["web_fetches"].append(f"search: {q[:80]}")
                        elif name == "Skill":
                            skill = inp.get("skill", "")
                            if skill:
                                result["skills_invoked"].append(skill)
    except OSError:
        pass

    result["files_touched"] = files_ordered[:MAX_LIST_ITEMS]
    result["bash_commands"] = result["bash_commands"][:MAX_LIST_ITEMS]
    result["subagent_calls"] = result["subagent_calls"][:MAX_LIST_ITEMS]
    result["web_fetches"] = result["web_fetches"][:MAX_LIST_ITEMS]
    result["skills_invoked"] = list(dict.fromkeys(result["skills_invoked"]))[:MAX_LIST_ITEMS]
    result["raw_user_count"] = len(user_messages)

    if user_messages:
        first = user_messages[0]
        result["first_user"] = first if len(first) <= MAX_USER_PREVIEW else first[:MAX_USER_PREVIEW] + "…"
        last = user_messages[-1]
        result["last_user"] = last if len(last) <= MAX_USER_PREVIEW else last[:MAX_USER_PREVIEW] + "…"

    return result


def format_diary(num: int, date_str: str, fields: dict[str, Any]) -> str:
    """Build markdown diary entry from extracted fields."""
    lines = [
        f"# Сессия {num:03d} — {date_str} — Auto-saved (PreCompact)",
        "",
        "> Запись автоматически сгенерирована при сжатии контекста — без LLM,",
        "> через mechanical extraction из transcript.jsonl. Для полноценного",
        "> summary с решениями и причинами запускай `/handoff` вручную.",
        "",
        "## Что хотели",
    ]
    if fields["first_user"]:
        lines.append(f"```\n{fields['first_user']}\n```")
    else:
        lines.append("- (первое user-сообщение не извлечено)")
    lines.append("")

    lines.append("## Что сделано")
    summary_bits = []
    if fields["files_touched"]:
        summary_bits.append(f"тронуто файлов: {len(fields['files_touched'])}")
    if fields["bash_commands"]:
        summary_bits.append(f"bash-команд: {len(fields['bash_commands'])}")
    if fields["subagent_calls"]:
        summary_bits.append(f"субагентов запущено: {len(fields['subagent_calls'])}")
    if fields["web_fetches"]:
        summary_bits.append(f"веб-запросов: {len(fields['web_fetches'])}")
    if fields["skills_invoked"]:
        summary_bits.append(f"skills: {', '.join(fields['skills_invoked'])}")
    if summary_bits:
        lines.append("- " + "; ".join(summary_bits))
    else:
        lines.append("- (без активных действий)")
    lines.append(f"- всего user-сообщений в сессии: {fields['raw_user_count']}")
    lines.append("")

    lines.append("## Файлы тронутые")
    if fields["files_touched"]:
        for fp in fields["files_touched"]:
            lines.append(f"- `{fp}`")
    else:
        lines.append("- (файлы не редактировались)")
    lines.append("")

    if fields["bash_commands"]:
        lines.append("## Bash-команды")
        for item in fields["bash_commands"]:
            desc_part = f" — _{item['desc']}_" if item['desc'] else ""
            lines.append(f"- `{item['cmd']}`{desc_part}")
        lines.append("")

    if fields["subagent_calls"]:
        lines.append("## Субагенты")
        for item in fields["subagent_calls"]:
            lines.append(f"- **{item['desc']}** (`{item['type']}`)")
            if item["prompt"]:
                preview = item["prompt"].replace("\n", " ").strip()
                lines.append(f"  - prompt: _{preview}…_")
        lines.append("")

    if fields["web_fetches"]:
        lines.append("## Веб-ресёрч")
        for url in fields["web_fetches"]:
            lines.append(f"- {url}")
        lines.append("")

    lines.append("## Решения")
    lines.append("- (не извлекаются без LLM — запусти `/handoff` для разбора)")
    lines.append("")

    lines.append("## Остановились на")
    if fields["last_user"]:
        lines.append(f"```\n{fields['last_user']}\n```")
    else:
        lines.append("- (последнее user-сообщение не извлечено — проверь CURRENT_CONTEXT.md)")
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    stdin_payload = ""
    if not sys.stdin.isatty():
        try:
            stdin_payload = sys.stdin.read()
        except Exception:
            pass

    transcript_path = ""
    try:
        payload = json.loads(stdin_payload) if stdin_payload else {}
        transcript_path = payload.get("transcript_path") or payload.get("transcript") or ""
    except (json.JSONDecodeError, TypeError):
        pass

    fields = parse_transcript(transcript_path)

    now = datetime.now(timezone(timedelta(hours=3)))  # MSK
    date_str = now.strftime("%Y-%m-%d")
    path = claim_diary_path(date_str)
    num = int(path.name.split("_")[0])

    content = format_diary(num, date_str, fields)
    path.write_text(content, encoding="utf-8")

    print(f"[PreCompact] Diary #{num:03d} auto-saved to {path.name} "
          f"(files={len(fields['files_touched'])}, "
          f"bash={len(fields['bash_commands'])}, "
          f"agents={len(fields['subagent_calls'])})")
    print("Контекст сжимается. Diary записан со структурой. Для LLM-summary запусти /handoff.")
    sys.exit(0)


if __name__ == "__main__":
    main()
