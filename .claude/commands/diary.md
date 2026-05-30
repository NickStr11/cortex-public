Запиши дневниковую запись текущей сессии.

1. **Атомарно займи номер сессии** (защита от race при параллельных `/handoff`):
   - Папка: `<USER_PROJECT_DIR>/memory/diary/` (per-user, общий для всех worktree, НЕ в git)
   - На Windows из git-bash путь: `<USER_PROJECT_DIR>/memory/diary/`
   - **НЕ** делай `ls + max+1 + write` — это race-prone. Используй атомарный захват через `O_CREAT|O_EXCL`:
     ```bash
     DIARY_DIR=$(py -3.12 scripts/per_user_dir.py --sub memory/diary)
     py -3.12 -c "
     import os, pathlib, datetime, sys, re
     d = pathlib.Path(sys.argv[1])
     d.mkdir(parents=True, exist_ok=True)
     date = datetime.datetime.now().strftime('%Y-%m-%d')
     # Parse leading digits only — tolerant to suffixes like '001b_*.md' if any.
     nums = []
     for f in d.glob('*_*.md'):
         m = re.match(r'^(\d+)', f.name)
         if m: nums.append(int(m.group(1)))
     nums.sort()
     start = (nums[-1] + 1) if nums else 1
     for n in range(start, start + 1000):
         p = d / f'{n:03d}_{date}.md'
         try:
             fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
             print(p); break
         except FileExistsError: continue
     " "$DIARY_DIR"
     ```
   - Скрипт выведет полный путь — это твой файл (пустой stub уже создан, осталось наполнить через `Write` tool с тем же путём).
   - Helper `scripts/per_user_dir.py` делает derive `CLAUDE_PROJECT_DIR` → per-user folder. Никакого ручного backslash escaping не требуется.

2. Проанализируй что было сделано в этой сессии:
   - Просмотри историю разговора (сообщения, tool calls, изменённые файлы)
   - Если контекст уже сжат — используй `git log --oneline -20` и `git diff`

3. **Запиши** в файл который тебе вернул шаг 1 (через `Write` tool с тем же путём):

   Формат (строго):
   ```
   # Сессия NNN — YYYY-MM-DD — Краткое название (3-5 слов)

   ## Что сделано
   - Конкретные действия, bullet list

   ## Решения
   - Что выбрали и почему
   - Что отклонили и почему

   ## Проблемы
   - Ошибки, тупики, что не получилось (если были)
   - "Нет" если всё прошло гладко

   ## Остановились на
   - Конкретный следующий шаг для resume
   ```

4. Проверь: были ли в сессии фиксы багов или инциденты?
   - Если да — напомни: "Был фикс бага — запиши `/incident`"

5. Подтверди коротко: "Diary #NNN записан"
