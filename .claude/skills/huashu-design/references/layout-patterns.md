# Layout Patterns — Composite Blocks для Technical/Editorial Documents

> Эта библиотека — **словарь композиционных блоков**, не шаблон. Каждый паттерн ложится на любой стиль из `design-styles.md` (Pentagram / iA / Brockmann / Ash Thorp / etc.). Использовать выборочно когда контент сложнее линейного текста.
>
> **Источник**: distilled из работы Codex над `nickCodex-READY-Arthur-terminal-dossier.pdf` (2026-05-01) + `CLAUDE-PDF-DESIGN-BRIEF.md` от того же автора. Codex's verstka сильнее моего default'а — забираю в свой набор.

## Когда использовать паттерн (decision-rules)

| Контент | Паттерн |
|---|---|
| Перечисление 3-6 групп с под-элементами | Bordered group cards с corner-label |
| Линейный процесс из 4-6 шагов | Pipeline с semantic labels (НЕ bare numbers) |
| История событий / commits / changelog | Colored anchor timeline |
| Каталог из 10+ items с короткими именами | Skill chips/pills в group-card контейнерах |
| 3 ключевых принципа/направления | 3-up colored callouts (разные accents) |
| Status / severity / category | Color semantics (red=warning, green=ok, amber=action, blue=info) |
| Tech labels внутри body text | Inline outlined badges с `white-space: nowrap` |
| Hub-and-spoke структура (агенты, tools) | Bordered grid из labeled blocks |
| Один важный тезис | Labeled callout с side-accent (НЕ giant text между линиями) |

---

## 1. Bordered group cards с corner-label

**Когда:** перечисление 3-6 групп, у каждой 3-8 sub-items.

**Антипаттерн:** 6 одинаковых pastel cards равномерно. AI-slop.

**Паттерн:** bordered контейнер + uppercase tracked corner-label сверху + content внутри. Группа знает «что я».

```html
<div class="group">
  <span class="group-label">Root contract</span>
  <ul>
    <li><code>AGENTS.md</code> — главный контракт</li>
    <li><code>CODEX-USAGE.md</code> — режим Codex</li>
  </ul>
</div>
```

```css
.group {
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 10px 12px 12px;
  break-inside: avoid;
}
.group-label {
  display: block;
  font-size: 9px;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
  margin-bottom: 6px;
}
```

**Особенность:** один из cards в hierarchy может быть `dominant` (в 1.5-2× размера) — это превращает grid в asymmetric.

---

## 2. Pipeline с semantic labels (не bare numbers)

**Когда:** процесс из 4-6 этапов.

**Антипаттерн:**
```
1 → 2 → 3 → 4 → 5
AGENTS.md  rules/...  ...
```
Bare numbers floating above text. Читателю надо glance touring.

**Паттерн:**
```
ROOT      BEHAVIOR    WORK STYLE   PROFILE    NEAREST
AGENTS.md rules/      work-style   aboutme    локальный
канон     поведение   режим        тон        AGENTS.md
```

Каждая stage: **uppercase label** (semantic, не «1») + primary path/file + 1 muted explanation line.

```html
<ol class="pipeline">
  <li><b>ROOT</b><span class="path">AGENTS.md</span><span class="hint">канон для агента</span></li>
  <li><b>BEHAVIOR</b><span class="path">rules/agent-behavior.md</span><span class="hint">тон</span></li>
  ...
</ol>
```

```css
.pipeline {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 4mm;
  list-style: none;
  padding: 0;
}
.pipeline li {
  border: 1px solid var(--rule);
  border-radius: 4px;
  padding: 8px 9px;
  position: relative;
}
.pipeline li:not(:last-child)::after {
  content: "→";
  position: absolute;
  right: -3.5mm;
  top: 50%;
  transform: translateY(-50%);
  color: var(--accent-muted);
  font-weight: 700;
}
.pipeline b { display: block; font-size: 9px; letter-spacing: .12em; color: var(--accent); margin-bottom: 4px; }
.pipeline .path { display: block; font-size: 11px; }
.pipeline .hint { display: block; font-size: 10px; color: var(--muted); margin-top: 2px; }
```

**Хорошие labels:** root, behavior, work style, profile, nearest, input, context, tools, patch, proof, verify.

**Стрелки:** secondary, не dominant. Тонкие, muted color, не размером с label.

---

## 3. Colored anchor timeline (для commit history / changelog)

**Когда:** последовательность событий с identifier (commit hash, date, version) + description.

**Паттерн:** левая колонка — coloured anchor (commit hash в accent color), правая — title + description с muted explanation.

```html
<div class="timeline">
  <div class="event">
    <code class="anchor">b4fb7a9</code>
    <div>
      <strong>context pack recon automation</strong>
      <p>RECON-TEMPLATE.md, search-session-notes.ps1, scan-context-pack-health.ps1.</p>
    </div>
  </div>
</div>
```

```css
.timeline { display: grid; gap: 6mm; }
.event {
  display: grid;
  grid-template-columns: 22mm 1fr;
  gap: 5mm;
  border-bottom: 1px solid var(--rule);
  padding-bottom: 5mm;
}
.event .anchor {
  color: var(--accent-amber);
  font-size: 11px;
  font-weight: 700;
}
.event strong { display: block; font-size: 11px; margin-bottom: 2mm; }
.event p { margin: 0; font-size: 11px; color: var(--ink); }
```

**Color choice:** один accent (orange/amber/red) на anchor. Не радуга по событиям — это для `Color Semantics` (паттерн 6).

---

## 4. Skill chips / pills в group-card контейнерах

**Когда:** каталог из 10+ items с короткими именами (skills, tags, tools).

**Антипаттерн:** длинный inline-список через запятую — глаз не находит item.

**Паттерн:** group cards (паттерн 1) внутри которых outlined pills.

```html
<div class="group">
  <span class="group-label">Core OS layer</span>
  <span class="pill">daily-session</span>
  <span class="pill">handoff-session</span>
  <span class="pill">close-session</span>
</div>
```

```css
.pill {
  display: inline-block;
  padding: 2px 8px;
  margin: 2px 2px 2px 0;
  border: 1px solid var(--rule);
  border-radius: 999px;
  font-size: 10px;
  font-family: var(--font-mono);
  white-space: nowrap;
  color: var(--ink);
}
```

**Pill всегда `nowrap`** — не разрывается между строк.

---

## 5. 3-up colored callouts с разными accents

**Когда:** 3 ключевых принципа, направления, варианта.

**Антипаттерн:** 6 cards в pastel-распределении — все равноправны → нет иерархии → AI-slop.

**Паттерн:** 3 (или 4) callouts, **каждый со своим accent-color**. Цвета обоснованные (semantic), не декоративные.

```html
<div class="callouts-3">
  <div class="callout" data-accent="amber">
    <span class="callout-label">brand assets first</span>
    <p>реальные logo/screenshots/colors до визуального решения</p>
  </div>
  <div class="callout" data-accent="green">
    <span class="callout-label">design directions</span>
    <p>3 разных направления вместо «единственного ответа»</p>
  </div>
  <div class="callout" data-accent="blue">
    <span class="callout-label">anti AI slop</span>
    <p>не purple-gradient dashboard, artifact-specific design</p>
  </div>
</div>
```

```css
.callouts-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; }
.callout {
  border-left: 3px solid currentColor;
  padding: 8px 10px 10px 12px;
  background: rgba(255, 255, 255, .04);
  break-inside: avoid;
}
.callout[data-accent="amber"] { color: #d18a3a; }
.callout[data-accent="green"] { color: #4a9b6e; }
.callout[data-accent="blue"]  { color: #4a7bc8; }
.callout[data-accent="red"]   { color: #c25a4a; }
.callout-label {
  display: block;
  font-size: 8.5px;
  letter-spacing: .13em;
  text-transform: uppercase;
  font-weight: 800;
  margin-bottom: 4px;
}
.callout p { color: var(--ink); margin: 0; font-size: 11px; line-height: 1.5; }
```

**Особенность:** body внутри callout всегда `var(--ink)` (нормальный contrast), не accent-color (тогда нечитабельно). Accent живёт только на side-bar и label.

---

## 6. Color semantics

**Не декорация. Цвет = информация.**

| Color | Semantic | Когда |
|---|---|---|
| **Red** (`#c25a4a` / `#a33d2e`) | Warning, error, caveat | Runtime caveat, security finding, breaking change |
| **Amber/orange** (`#d18a3a` / `#b7651e`) | Action, attention, in-progress | Commit anchor, TODO, action callout |
| **Green** (`#4a9b6e` / `#2f7d4c`) | OK, verified, confirmed | Verified marker, passed check, complete |
| **Blue** (`#4a7bc8` / `#315c9b`) | Info, link, reference | External link, source ref, neutral info |
| **Muted gray** (`#666` / `#888`) | Secondary, metadata | Source footers, timestamps, meta-labels |

**Запрет:** использовать color для декорации (4 cards, каждый своего цвета без причины). Это AI-slop, см. паттерн 5.

---

## 7. Inline outlined badges (`white-space: nowrap`)

**Когда:** technical labels / confidence markers / status tags внутри body text.

**Антипаттерн:** `[verified: gh]` разрывается переносом строки → читается как два слова.

**Паттерн:** outlined frame вокруг tag, `nowrap`, монохромный.

```html
<p>
  Локально: <code>AGENTS.md</code>, <code>CODEX-USAGE.md</code>.
  Удалённо: <span class="badge">[verified: gh]</span>
  repo публичный.
</p>
```

```css
.badge {
  display: inline-block;
  padding: 1px 6px;
  border: 1px solid var(--accent);
  border-radius: 3px;
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--accent);
  white-space: nowrap;
  vertical-align: baseline;
}
```

Always `nowrap`. Always `nbsp` перед badge если нужно.

---

## 8. Bordered grid agents/tools (hub-and-spoke catalog)

**Когда:** каталог из 6-12 items, у каждого имя (mono, accent) + 1-2 line description.

**Паттерн:** 2-колонный (или 3-колонный) grid из bordered blocks. В каждом блоке — name (mono, accent color) + paragraph 1-2 строки.

```html
<div class="agent-grid">
  <div class="agent">
    <span class="name">repo_recon</span>
    <p>read-only карта repo: stack, entrypoints, execution path, hotspots.</p>
  </div>
  <div class="agent">
    <span class="name">security_reviewer</span>
    <p>секреты, auth, unsafe defaults, network/deploy risk.</p>
  </div>
</div>
```

```css
.agent-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; }
.agent {
  border: 1px solid var(--rule);
  padding: 8px 10px;
  break-inside: avoid;
}
.agent .name {
  display: block;
  font-family: var(--font-mono);
  font-weight: 700;
  font-size: 11px;
  color: var(--accent);
  margin-bottom: 3px;
}
.agent p { margin: 0; font-size: 10.5px; line-height: 1.45; color: var(--ink); }
```

---

## 9. Labeled callout для тезиса (вместо giant quote between lines)

**Когда:** один важный тезис в конце секции / документа.

**Антипаттерн:** огромный текст между двумя горизонтальными линиями. Слишком декоративно.

```
━━━━━━━━━━━━
ОГРОМНЫЙ ТЕЗИС
━━━━━━━━━━━━
```

**Паттерн:** labeled callout — `data-label="OPERATING THESIS"` + side-accent + restrained body size.

```html
<div class="thesis" data-label="Operating thesis">
  Это не «AI всё сделает». Это setup, где агенту заранее задано
  как думать, где искать, кого звать на помощь.
</div>
```

```css
.thesis {
  margin: 5mm 0 4mm;
  padding: 4mm 5mm;
  border-left: 4px solid var(--accent);
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  break-inside: avoid;
}
.thesis::before {
  content: attr(data-label);
  display: block;
  font-size: 8.5px;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--accent);
  font-weight: 800;
  margin-bottom: 6px;
}
```

Body тезиса — обычный editorial size (13-15px), не poster size.

---

## 10. Spacing system (не «увеличить шрифт»)

Заимствовано из `CLAUDE-PDF-DESIGN-BRIEF.md`. Когда контент тесный — не увеличивай шрифт. Иди по spacing-стэку:

1. **line-height** (1.5 → 1.6)
2. **column width** (66ch → 72ch)
3. **section gaps** (8mm → 10mm)
4. **grid gaps** (3mm → 4mm)
5. **card padding** (8px → 10px)

Один параметр в вакууме не меняется — после правки прогнать render и проверить плотные страницы. Если стало тесно где-то ещё — откат и попытка через другой уровень.

---

## Anti-patterns (быстрая сводка)

| Anti-pattern | Замена |
|---|---|
| 6 одинаковых pastel cards | 1 dominant + sidekicks ИЛИ 3-up callouts с разными accents |
| `1 → 2 → 3` numbered pipeline | Semantic labels (`ROOT → BEHAVIOR → ...`) |
| Длинный inline-список через запятую | Pills в group-cards |
| Giant text между двумя линиями | Labeled thesis callout |
| Цвета для декорации | Color semantics (red/amber/green/blue) |
| `[verified: gh]` рвётся переносом | Inline badge с `white-space: nowrap` |
| Бесконечная вертикальная прокрутка | Print-first A4 page-break сетка |
| Поднимать шрифт когда тесно | Идти по spacing-стэку (паттерн 10) |

---

## Примеры компоновки (НЕ пресеты)

Эти 10 паттернов **не образуют шаблон документа**. Ниже — примеры из прошлой работы, какие паттерны для каких контентов реально пригождались. **Не использовать как «формулу типа Х»** — каждый раз выбирать заново под конкретный контент:

- Technical dossier (Codex terminal-dossier 2026-05-01) использовал: 1 (group cards) + 2 (pipeline) + 3 (timeline) + 7 (badges) + 9 (thesis)
- Skill catalog (тот же артефакт, page 5) использовал: 1 + 4 (pills) + 5 (3-up callouts для трёх ключевых принципов)
- Agent reference (page 4) использовал: 8 (agent grid) + 6 (color semantics) + 9 (operating thesis в конце)
- Changelog/release notes — потенциально подойдёт: 3 (timeline) + 7 (badges) + 6 (color по типу change)

Это **post-hoc описание того что сработало**, не предписание. Aesthetic direction (из `design-styles.md`) выбирается отдельно. Паттерны накладываются на любой стиль.
