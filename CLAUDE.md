# Cortex

> **Note:** `<USER_PROJECT_DIR>` — это per-user folder Claude Code, derive'ится автоматически от `CLAUDE_PROJECT_DIR` env var.
> На текущей машине путь получить через `py -3.12 scripts/per_user_dir.py` (или с подпапкой: `py -3.12 scripts/per_user_dir.py --sub memory/diary`).
> На разных машинах путь разный — старые упоминания `D--code-2026-2-cortex` в этом файле трактовать как **placeholder**, не литерал.

Personal AI monorepo. `.claude/` — платформа (commands, skills, hooks, agents). `tools/` — продукты (каждый самодостаточный).

## Стек

- Python 3.12+, `uv`, `pyright` (strict), `ruff`, `beartype`
- AI: Claude Code CLI (primary), Gemini (digests/image gen), Codex CLI MCP (second opinion)
- DB: SQLite

## Commands

```bash
cd tools/<tool> && uv sync && uv run python main.py   # запуск тула
bash scripts/ops.sh test      # тесты
bash scripts/ops.sh lint      # ruff
bash scripts/ops.sh check     # pyright
bash scripts/ops.sh secrets   # секреты в tracked files
```

## Architecture

```
.claude/          → commands, skills, hooks, agents (платформа)
tools/<tool>/     → самодостаточные продукты (свой .venv, pyproject.toml)
docs/             → устойчивые правила (git-flow, python-rules, verify)
memory/           → diary + subagents-playbook (в git)
runtime/          → gitignored, сырые данные
archive/          → старые контексты (читать по запросу)
```

> `MEMORY.md`, feedback/project/user/reference/topic файлы и `reflections/` живут
> в `<USER_PROJECT_DIR>\memory\` — per-user,
> автозагружаются в контекст, не версионируются в git.

## Conventions

- Плоская структура, минимум зависимостей. Код объясняет себя сам.
- 700 строк макс на файл, 70 строк на функцию, 4 уровня вложенности.
- Перед новой библиотекой — Web Search. Актуальные доки > знания модели.
- Новый скрипт/хук/тул → smoke test в той же сессии. Не оставлять непроверенным.
- Ошибки: сначала причина, затем фикс.
- Conventional Commits: `<type>(<scope>): <description>`. См. `docs/git-flow.md`
- **SSOT**: каждый факт живёт в ОДНОМ файле. Остальные ссылаются, не дублируют.
- **INDEX.json для production-тулов**: тул стал production-сервисом ИЛИ перешагнул ~1500 LOC ИЛИ имеет 5+ модулей → завести `INDEX.json` рядом с кодом. Cемантическая карта подсистем/доменов/danger_zones/implicit_couplings (~15-25k токенов) — экономит токены AI-агентам, даёт карту без чтения всего исходника, не заменяет код. **НЕ делать** для мелких тулов — оверинжиниринг. (метод: Founder OS #28, Глеб Калинин).
- **Правило обновления INDEX.json**: если в сессии правишь исходник тула который имеет `INDEX.json` — **обязан обновить INDEX в той же сессии** перед закрытием. Иначе следующая сессия работает с устаревшей картой. Логика: ты уже в контексте правок → знаешь что менялось → дешевле всего регенерить семантику сразу, а не через cron/таймер.

## Workflow

- Explore → Plan → Implement → Verify. Большие задачи → мелкие шаги.
- Git: коммить только по запросу (`/quick-commit`, "закоммить") или при `/handoff`.
- Quality gates автоматизированы через `pre-commit` git hook (tests + secrets + lint).
- Делегируй: 3+ шагов ресёрча → субагент. Независимые задачи → параллельные Task-ы. Перед делегированием — прочитай `memory/subagents-playbook.md`.
- Codex CLI MCP (`reasoningEffort: xhigh`): ресёрч, второе мнение. Использовать активно.

## Memory & Diary

Цикл: **наблюдение → рефлексия → поведение**.

> **Diary и CURRENT_CONTEXT живут в per-user shared folder, НЕ в git** —
> `<USER_PROJECT_DIR>/`. Это решает проблему
> коллизий номеров между параллельными worktree-ветками. Все 5 worktree
> сразу видят одни и те же diary-файлы и общий CURRENT_CONTEXT.

- `/diary` → `<USER_PROJECT_DIR>/memory/diary/NNN_YYYY-MM-DD.md`
- `/reflect` → синтез паттернов из diary в правила
- `/handoff` = `/diary` + автоархивация старого (>7д) + обновление per-user `CURRENT_CONTEXT.md`
- PreCompact hook автоматически пишет structured diary при сжатии контекста (mechanical extraction из transcript.jsonl, без LLM)
- **Автоархив:** `CURRENT_CONTEXT.md` имеет partner `CURRENT_CONTEXT_archive.md`. В `/handoff` срабатывает `scripts/archive_old_context.py` — переносит `> Закрыто YYYY-MM-DD` и `### Session NNN артефакты` блоки старше 7 дней. Архив **НЕ автозагружается**, только ручной просмотр.

## Where information goes

| Что | Куда |
|-----|------|
| Правило для агента | `CLAUDE.md` или `.claude/rules/` (в git) |
| Текущий фокус | `<USER_PROJECT_DIR>/CURRENT_CONTEXT.md` (per-user, лимит ~5 строк в Фокусе) |
| Закрытое >7 дней | `<USER_PROJECT_DIR>/CURRENT_CONTEXT_archive.md` (per-user, **НЕ автозагружается**) — авто через `scripts/archive_old_context.py` в `/handoff` |
| Запись сессии | `/diary` → `<USER_PROJECT_DIR>/memory/diary/` (per-user) |
| Авто-запись при сжатии | PreCompact hook → `<USER_PROJECT_DIR>/memory/diary/NNN_*.md` (structured, без LLM — для качественного summary запускай `/handoff` руками) |
| Паттерны | `/reflect` → `<USER_PROJECT_DIR>/memory/MEMORY.md` (per-user) |
| Reusable workflow | `.claude/skills/` (в git) |
| Сырые данные | `runtime/` (gitignored) |

## When uncertain

- Если требования неясны — задай 2-3 уточняющих вопроса.
- 1 провал инструмента → пробуй другой инструмент, не reretry тот же (см. `feedback_tool-selection.md`). После 2 разных подходов оба провалились — остановись и объясни что пробовал и почему не сработало.
- Архитектурные решения — предложи варианты с трейдоффами, а не один ответ.

## Mandatory actions

| Момент | Действие |
|--------|----------|
| Старт сессии | Прочитать `<USER_PROJECT_DIR>/CURRENT_CONTEXT.md` |
| Ретроспективный вопрос юзера («когда мы решали X», «что было с Y», «помнишь как…») | `python scripts/session-search.py "<query>"` (grep по diary + memory + reflections + research, без индекса). |
| Production-баг / странный симптом («сломалось», «не работает», «опять то же что было») | Сначала `grep -i "<symptom>" docs/learned-the-hard-way.md` — recipe может быть готов. Если нет — после фикса добавить новую запись (формат: симптом / причина / фикс с командой / источник) |
| Исследование внешнего репо/проекта | Скопировать `.claude/templates/recon-report.md` в `runtime/research/<name>-recon-YYYY-MM-DD.md` и заполнить по полям (не писать в свободной форме) |
| После кода | Авто (pre-commit hook) |
| Значимые изменения | `/verify` |
| Удалил/переименовал ≥3 файла ИЛИ сделал consolidate / refactor / cleanup | Запустить `code-reviewer` субагента в режиме cold-review (5 мин max, sandbox: только READ + write в `runtime/research/`). Цель — найти drift который ты создал. См. `subagents-playbook.md` § Антипаттерны для жёсткого scope |
| `/handoff` если прошло 7+ дней с прошлого `scripts/scan-skills.py` (есть `<USER_PROJECT_DIR>/cache/last-skill-scan.txt`) | Прогнать `scan-skills`, сохранить отчёт в `runtime/skill-scans/YYYY-MM-DD.md`, обновить timestamp |
| Финиш сессии | `/handoff` |

## Repo invariants

> Принято осознанно. Менять только при явном симптоме.

- Cortex = intentional personal monorepo. Lab + продукты вместе.
- `.claude/` = platform, `tools/` = products. Уже разведены.
- Claude Code = выбранный стек. Без vendor-neutral абстракций.
- Без future-proofing и extra layers без запроса.

## Instruction precedence

1. Явный запрос пользователя
2. `CLAUDE.md` + `.claude/rules/`
3. `~/.claude/CLAUDE.md` (global)
4. `<USER_PROJECT_DIR>/memory/MEMORY.md`

## Reference

> Читать по запросу, не грузятся автоматически.

- `docs/verify.md` — verification workflow
- `docs/git-flow.md` — git conventions
- `docs/python-rules.md` — Python rules
- `memory/subagents-playbook.md` — делегирование
