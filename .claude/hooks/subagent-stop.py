#!/usr/bin/env python3
"""SubagentStop hook: capture subagent run summary into agent-memory.

Триггерится когда субагент (Task) завершает работу. Извлекает:
- subagent_type (researcher / max-transcriber / etc.)
- task description (из user_prompt субагента)
- что субагент сделал (tool uses)
- финальный ответ (короткое summary)

Пишет в `.claude/agent-memory/<agent>/<date>.md` (append).
Если агент не определяется — пишет в `_unknown/<date>.md`.

NEVER blocks execution: на любую ошибку — exit 0, лог в _errors.log.
"""
from __future__ import annotations

import json
import os
import re
import sys
import traceback
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Windows cp1251 ломает любые юникод-символы (стрелки, эмодзи) в print
# Принудительно UTF-8 на stdout/stderr
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

try:
    PROJECT_DIR = Path(os.environ["CLAUDE_PROJECT_DIR"])
except KeyError:
    # Fail loud — иначе на любой не-Cortex машине хук тихо пишет в несуществующий путь
    print(
        "[SubagentStop] CLAUDE_PROJECT_DIR env var not set. "
        "Hook does nothing. (Set in Claude Code session — automatic; for manual runs export it.)",
        file=sys.stderr,
    )
    sys.exit(0)
AGENT_MEMORY_DIR = PROJECT_DIR / ".claude" / "agent-memory"
ERROR_LOG = AGENT_MEMORY_DIR / "_errors.log"


def msk_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=3)))


def log_error(msg: str) -> None:
    """Тихо логгировать ошибку — не падать."""
    try:
        AGENT_MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        with ERROR_LOG.open("a", encoding="utf-8") as f:
            f.write(f"[{msk_now().isoformat()}] {msg}\n")
    except Exception:
        pass


def read_transcript(transcript_path: str) -> list[dict]:
    """Прочитать transcript jsonl. Empty list при любой ошибке."""
    try:
        path = Path(transcript_path)
        if not path.exists():
            return []
        entries = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return entries
    except Exception as e:  # noqa: BLE001
        log_error(f"read_transcript failed: {e}")
        return []


def extract_subagent_info(entries: list[dict]) -> dict:
    """Достать из transcript:
    - subagent_type (если есть Task tool call с этим параметром)
    - description (Task description)
    - prompt (Task prompt — первые 200 символов)
    - tool_uses (счётчик каждого тула что субагент использовал)
    - final_text (последний text response из subagent)
    - duration_seconds (если есть timestamps)
    """
    info: dict = {
        "subagent_type": None,
        "description": None,
        "prompt_preview": None,
        "tool_uses": {},
        "final_text": None,
        "errors": [],
        "started_at": None,
        "ended_at": None,
    }

    # Если transcript subagent — то это его собственный лог, его сообщения
    # Структура: каждая запись имеет {"type": "user"|"assistant"|"system", "message": {...}, "timestamp": ...}
    for entry in entries:
        ts = entry.get("timestamp")
        if ts and not info["started_at"]:
            info["started_at"] = ts
        if ts:
            info["ended_at"] = ts

        msg = entry.get("message") or {}
        content = msg.get("content")

        # parent_tool_use в metadata подсказывает что это запуск из родительской Agent tool call
        if entry.get("parent_tool_use_id") and not info["subagent_type"]:
            # Иногда subagent_type есть в metadata
            md = entry.get("metadata") or {}
            if "subagent_type" in md:
                info["subagent_type"] = md["subagent_type"]

        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "tool_use":
                    name = block.get("name", "?")
                    info["tool_uses"][name] = info["tool_uses"].get(name, 0) + 1
                    # Если это сам Task call — извлечь параметры
                    if name == "Task":
                        params = block.get("input", {}) or {}
                        if not info["subagent_type"]:
                            info["subagent_type"] = params.get("subagent_type")
                        if not info["description"]:
                            info["description"] = params.get("description")
                        if not info["prompt_preview"]:
                            prompt = str(params.get("prompt", ""))[:200]
                            info["prompt_preview"] = prompt
                elif btype == "text":
                    text = block.get("text", "")
                    if text:
                        info["final_text"] = text[:500]
                elif btype == "tool_result":
                    is_error = block.get("is_error", False)
                    if is_error:
                        result_content = block.get("content", "")
                        if isinstance(result_content, list):
                            for rc in result_content:
                                if isinstance(rc, dict) and rc.get("type") == "text":
                                    info["errors"].append(rc.get("text", "")[:300])
                        elif isinstance(result_content, str):
                            info["errors"].append(result_content[:300])

    return info


def find_agent_dir(agent_name: str | None) -> Path:
    if not agent_name:
        agent_name = "_unknown"
    # sanitize
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", agent_name)
    d = AGENT_MEMORY_DIR / safe
    d.mkdir(parents=True, exist_ok=True)
    return d


def append_lesson(agent_dir: Path, info: dict, session_id: str) -> Path:
    """Записать summary в lessons.md (append). Один файл на агента, не разбивать по дате."""
    lessons_file = agent_dir / "lessons.md"
    now = msk_now()
    date_str = now.strftime("%Y-%m-%d %H:%M")

    # короткий формат
    tools_summary = ", ".join(f"{k}×{v}" for k, v in sorted(info["tool_uses"].items())) or "—"
    desc = info.get("description") or "(без описания)"

    block = [
        f"\n## {date_str} — {desc}",
        f"- Сессия: `{session_id[:8]}`",
        f"- Tool uses: {tools_summary}",
    ]
    if info.get("prompt_preview"):
        block.append(f"- Промпт: {info['prompt_preview']!r}")
    if info.get("errors"):
        block.append(f"- ⚠️ Ошибки: {len(info['errors'])}")
        for err in info["errors"][:3]:
            block.append(f"  - {err[:200]}")
    if info.get("final_text"):
        # обрезать финальный текст до 200 символов для краткости
        ft = info["final_text"][:200].replace("\n", " ")
        block.append(f"- Итог: {ft}")

    # Создать заголовок если файл новый
    if not lessons_file.exists():
        lessons_file.write_text(
            f"# Lessons — agent runs\n\n> Auto-generated by SubagentStop hook. Append-only.\n",
            encoding="utf-8",
        )

    with lessons_file.open("a", encoding="utf-8") as f:
        f.write("\n".join(block) + "\n")

    return lessons_file


def main() -> None:
    raw = ""
    try:
        if not sys.stdin.isatty():
            raw = sys.stdin.read()

        # Hook input — JSON
        try:
            data = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            data = {}

        transcript_path = data.get("transcript_path", "")
        session_id = data.get("session_id", "unknown")

        entries = read_transcript(transcript_path) if transcript_path else []
        info = extract_subagent_info(entries)

        agent_dir = find_agent_dir(info.get("subagent_type"))
        path = append_lesson(agent_dir, info, session_id)

        # короткое сообщение в stdout — Claude его видит, но это просто info
        agent = info.get("subagent_type") or "unknown"
        tool_count = sum(info["tool_uses"].values())
        print(f"[SubagentStop] logged: {agent} ({tool_count} tool uses) → {path.name}")

    except Exception as e:  # noqa: BLE001
        log_error(f"main failed: {e}\n{traceback.format_exc()}")

    # ВСЕГДА exit 0 — никогда не блокируем
    sys.exit(0)


if __name__ == "__main__":
    main()
