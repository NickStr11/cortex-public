Сохрани прогресс сессии перед закрытием.

Diary и CURRENT_CONTEXT живут в **per-user shared folder**, общем для всех worktree, НЕ в git:
- `<USER_PROJECT_DIR>/memory/diary/`
- `<USER_PROJECT_DIR>/CURRENT_CONTEXT.md`

Из git-bash на Windows: `<USER_PROJECT_DIR>/...`

Шаги:

1. Запиши дневниковую запись (выполни всё из `/diary`) — это ТВОЯ запись за этот чат
2. Прочитай **последние 5 файлов** в `<USER_PROJECT_DIR>/memory/diary/` (включая только что созданный):
   - Если другие чаты тоже сегодня писали — там их записи (без коллизий, общая папка)
   - Используй для понимания общего контекста при обновлении CURRENT_CONTEXT
3. **Перед обновлением CURRENT_CONTEXT — почисти старое**:
   ```bash
   py -3.12 scripts/archive_old_context.py
   ```
   Скрипт парсит `> Закрыто YYYY-MM-DD ...` и `### Session NNN артефакты (YYYY-MM-DD)`
   блоки в CURRENT_CONTEXT.md, и всё старше 7 дней атомарно переносит в
   `<USER_PROJECT_DIR>/CURRENT_CONTEXT_archive.md`. Архив не автозагружается
   в сессии — только для ручного просмотра.

   - Скрипт сам ничего не пишет если нечего архивировать (выводит «nothing older than 7 days»).
   - Для проверки: `py -3.12 scripts/archive_old_context.py --dry-run`
   - Без этого шага CURRENT_CONTEXT раздувается до 50+ КБ за месяц-два и убивает старт сессии.

4. Обнови `<USER_PROJECT_DIR>/CURRENT_CONTEXT.md` на основе агрегации, **через atomic_context_merge.py** (OS-level file lock — гарантирует zero lost updates при параллельных `/handoff`).

   - **Шаг 3a — Прочитай текущий CURRENT_CONTEXT.md** через `Read` tool. Запомни структуру: текущий фокус, активные треки, известные хвосты, ссылки.
   - **Шаг 3b — Подготовь новую версию**:
     - **Текущий фокус** — что активно во ВСЕХ треках (не только своём, агрегируй из последних 5 diary)
     - **Активные треки** — объедини, не затирай чужое
     - **Ссылки** — если появились новые в любом diary
     - Если конфликт статусов — поверь более свежему diary (бо́льший номер = позднее)
     - Сохрани полный текст в переменную (для следующего шага).
   - **Шаг 3c — Atomic write через helper с file lock**:
     ```bash
     CTX="$(py -3.12 scripts/per_user_dir.py)/CURRENT_CONTEXT.md"
     # Передай новый полный текст через stdin:
     echo "<твой обновлённый CURRENT_CONTEXT>" | py -3.12 scripts/atomic_context_merge.py replace "$CTX"
     ```
     Helper открывает `<CTX>.lock` файл в exclusive mode (msvcrt.locking на Windows / fcntl.flock на POSIX), пока держит lock — никакая другая сессия не может писать. Read+modify+write выполняется атомарно. Lost updates исключены даже при 5 параллельных запусках (smoke-test: `runtime/test_handoff_race.py` показал 5/5 правок сохранены).
5. **НЕ коммить в git** — diary и CURRENT_CONTEXT теперь не версионируются (per-user). Файлы просто на диске.
6. **Skill scan если прошло 7+ дней:**
   - Проверь `<USER_PROJECT_DIR>/cache/last-skill-scan.txt` (timestamp последнего скана, per-user)
   - Если файла нет ИЛИ прошло 7+ дней:
     - Прогони `python scripts/scan-skills.py > runtime/skill-scans/YYYY-MM-DD.md` (создай папку если надо)
     - Запиши текущую дату в `<USER_PROJECT_DIR>/cache/last-skill-scan.txt`
     - В CURRENT_CONTEXT добавь короткий пункт «Skill scan сделан: stale=X, broken-refs=Y» если нашлось что-то новое
   - Если меньше 7 дней — пропускай молча
7. **Personal observations — на паузе (с 2026-05-22).** Юзер отказался от staging-механизма через мои наблюдения за чатами. Aboutme будет обновляться из его собственных дневников (Obsidian), когда он сам попросит. Не surface ничего, не append ничего. См. `<USER_PROJECT_DIR>/memory/personal_observations.md` § 2026-05-22.
8. Скажи: «Можно делать /clear. Последний diary: NNN. Треков подхвачено: X. Архивировано: Y блоков (если было).»

## Правила агрегации

- Не затирай чужие пункты в CURRENT_CONTEXT — только дополняй и актуализируй
- Если два чата делали одну задачу — слей оба diary в один пункт, укажи оба источника
- Параллельно запущенные `/handoff` — race защищён через **OS file lock** (`scripts/atomic_context_merge.py`) в шаге 4 для CURRENT_CONTEXT.md, **`O_CREAT|O_EXCL`** в шаге 1 для diary (см. `commands/diary.md`), и **temp+os.replace** в шаге 3 для архивации (`scripts/archive_old_context.py`). Smoke-тест `runtime/test_handoff_race.py` подтвердил zero lost updates на 5 параллельных воркерах.
