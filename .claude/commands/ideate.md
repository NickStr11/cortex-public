Запусти skill `idea-refine` для проработки идеи: $ARGUMENTS

Это ручной триггер скилла на случай если автоматический не сработал.

Идея от юзера — `$ARGUMENTS`. Если аргумент пустой, попроси сформулировать идею одной фразой и подожди ответа, потом запускай скилл.

Используй полный workflow `idea-refine`:
1. **Phase 1 (Diverge)**: переформулировать как «How might we...?», задать 3-5 заостряющих вопросов через `AskUserQuestion`, сгенерировать 5-8 вариантов через линзы (Inversion / Constraint removal / Audience shift / Combination / Simplification / 10x scale / Expert lens).
2. **Phase 2 (Converge)**: кластеризовать в 2-3 направления, стресс-тест (painkiller vs vitamin / feasibility / differentiation), surface hidden assumptions.
3. **Phase 3 (Ship)**: one-pager в `docs/ideas/<имя>.md` со структурой Problem / Recommended Direction / Key Assumptions / MVP Scope / **Not Doing list** / Open Questions.

Тон: honest, not supportive. Push back на слабое. Не yes-machine.
