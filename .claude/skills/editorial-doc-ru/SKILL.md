---
name: editorial-doc-ru
description: Создание длинных текстовых руководств / гайдов / инструкций / документов на русском в editorial-стиле (как Apple support docs / Stripe docs). Триггеры — «сделай гайд», «оформи руководство», «сделай PDF-инструкцию», «editorial-стиль», «как для Лёхи», «как лёшин гайд». Self-contained HTML с тщательно настроенной типографикой (Source Serif 4 + Inter + JetBrains Mono), правилами русской вёрстки (неразрывные пробелы, кавычки), и print-friendly CSS (orphans/widows, контроль разрывов страниц для PDF). НЕ для лендингов, прототипов, слайдов — для тех есть huashu-design или frontend-design.
---

# Editorial Doc RU

Базовый skill для создания длинных текстовых документов на русском языке: гайдов, инструкций, руководств, технических обзоров. Оптимизирован для **чтения с экрана и для печати в PDF**.

## Когда использовать

✅ **Подходит:**
- Многостраничные гайды с пошаговыми инструкциями (как Лёхины: ipad / altstore / proton vpn)
- Технические руководства для нетехнического читателя
- Длинные эссе, аналитика, разборы
- Документы которые потом конвертируются в PDF и пересылаются

❌ **Не подходит** (используй другой skill):
- Лендинги, маркетинговые страницы → `frontend-design`
- Прототипы, мокапы, слайды, анимации → `huashu-design`
- Документы Word (.docx) или Excel (.xlsx) → `docx` / `xlsx`

## Быстрый старт

1. Возьми готовый каркас из `template.html` рядом с этим SKILL.md
2. Замени контент в `<article class="page">` (h1, lede, h2/h3, текст)
3. Сохрани как `runtime/<имя>-guide.html`
4. Скопируй на Desktop: `cp runtime/<имя>.html ~/Desktop/`
5. Конвертируй в PDF через Edge headless (universal — `~` работает на любой машине):
   ```bash
   DESKTOP="$HOME/Desktop"
   "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
     --headless --disable-gpu --no-pdf-header-footer \
     --print-to-pdf="$DESKTOP/<имя>.pdf" \
     "file:///$(cygpath -m "$DESKTOP/<имя>.html")"
   ```

## Правила контента (русская типографика)

### Неразрывные пробелы (`&nbsp;`)
Ставь `&nbsp;` ВМЕСТО обычного пробела в этих ситуациях:

- **После коротких односложных слов**: `в&nbsp;`, `на&nbsp;`, `и&nbsp;`, `с&nbsp;`, `у&nbsp;`, `к&nbsp;`, `о&nbsp;`, `а&nbsp;`, `но&nbsp;`, `по&nbsp;`, `до&nbsp;`, `из&nbsp;`, `за&nbsp;`, `от&nbsp;`, `не&nbsp;`, `что&nbsp;`, `это&nbsp;`, `так&nbsp;`, `это&nbsp;`, `как&nbsp;`
- **Между числом и единицей**: `30&nbsp;минут`, `10&nbsp;ГБ`, `3–4&nbsp;тысячи`
- **Между инициалами/именами**: `Apple&nbsp;ID`, `iPad&nbsp;mini&nbsp;1`
- **В составных терминах**: `iOS&nbsp;9.3.5`, `Phoenix&nbsp;jailbreak`
- **Перед тире и после**: `текст&nbsp;— продолжение`

### Тире и дефисы
- **Длинное тире `—`** (em-dash, U+2014) — для пунктуации, между мыслями. **НЕ дефис `-`**
- **Короткое тире `–`** (en-dash, U+2013) — для диапазонов: `3–4 тысячи`, `iOS 11–14`
- **Дефис `-`** только в составных словах: `e-mail`, `Wi-Fi`

### Кавычки
- **«ёлочки»** для основных кавычек: `«какой-то текст»`
- **„лапки"** для вложенных: `«он сказал „привет"»`
- НЕ английские `"straight quotes"` в русском тексте

### Прочее
- Многоточие как один символ `…` (U+2026), не три точки `...`
- Знак градуса слитно с числом: `25°C`
- Знак процента слитно с числом: `80%`

## Структура документа

```html
<article class="page">
  <!-- Meta — крошки, дата, контекст -->
  <div class="meta">
    <span>Тип документа</span>
    <span class="dot"></span>
    <span>Дата</span>
    <span class="dot"></span>
    <span>Для кого</span>
  </div>

  <!-- H1 — короткий, balance -->
  <h1>Заголовок</h1>

  <!-- Lede — вступление 2-3 предложения, серьёзный тон -->
  <p class="lede">Что это, для кого, зачем читать.</p>

  <!-- Основной контент с h2/h3 -->
  <h2>Раздел</h2>
  <p>...</p>

  <!-- Callout-блоки трёх типов -->
  <div class="callout">⚠️ Warning yellow</div>
  <div class="callout good">✅ Good green</div>
  <div class="callout info">ℹ️ Info blue</div>

  <!-- Пошаговые шаги -->
  <ol class="steps">
    <li>
      <span class="step-title">Заголовок шага</span>
      <p>Описание...</p>
    </li>
  </ol>

  <!-- Glossary словарь -->
  <div class="glossary">
    <dl>
      <dt>термин</dt>
      <dd>определение</dd>
    </dl>
  </div>

  <!-- Recommendation — выделенный главный совет -->
  <div class="recommendation">
    <h4>Что важно</h4>
    <p>Главная мысль...</p>
  </div>

  <!-- Last paragraph должен иметь class="last-para" — защита от orphan -->
  <p class="last-para">Заключительный текст...</p>

  <!-- Footer -->
  <footer>
    <span>Описание</span>
    <span>Дата · Источник</span>
  </footer>
</article>
```

## Правила Print-CSS (избегай моих прошлых ошибок)

### ❌ АНТИПАТТЕРНЫ — что НЕ делать

| Анти | Почему плохо |
|---|---|
| `break-inside: avoid` на больших блоках (steps, glossary) | Edge оставляет огромные пустые куски, переносит весь блок на новую страницу |
| `word-break: break-all` для длинных URL | Уродливо разрывает слова посреди буквы |
| `hyphens: auto` на русском | Русские словари переносов в Chrome/Edge кривые |
| Большой margin у `.section-divider` в @media print | Создаёт большие gap'ы перед h2 |
| `widows: 1` (по умолчанию) | Сирота-строки на следующих страницах |
| Маленький `.last-para` (1-2 строки) без break-inside | Может оторваться |

### Sticky footer на последней странице

Чтобы footer прижимался к низу последней страницы PDF (не висел вверху с пустотой ниже), в `@media print` сделай `.page` flex-контейнером:

```css
@media print {
  .page {
    min-height: calc(100vh - 56px);
    display: flex;
    flex-direction: column;
  }
  .page > footer { margin-top: auto; padding-top: 24px; }
}
```

Это классический sticky-footer паттерн адаптированный под print. Работает в Edge headless.

### ✅ ПАТТЕРНЫ — что делать

| Pattern | Где |
|---|---|
| `text-wrap: balance` | На h1, h2, h3, .lede |
| `text-wrap: pretty` | На body, p, .recommendation |
| `hyphens: none` | На всех headings и lede |
| `overflow-wrap: anywhere; word-break: normal` | На `<a>` для длинных URL |
| `orphans: 4; widows: 4` | На body + конкретно на @media print |
| `break-after: avoid` | На h2, h3, .step-title |
| `break-inside: avoid` | **Только** на КОРОТКИХ блоках: `.callout`, `.recommendation` |
| `.steps > li { break-inside: auto; padding-bottom: 14px }` в print | Чтобы большие шаги могли разорваться + компактные отступы (Edge оставляет меньше пустоты внизу страниц) |
| `font-variant-numeric: tabular-nums` | На code, ol::marker |
| `hanging-punctuation: first last` | На html |
| Уменьшенные margins в @media print | h2: 28/12, h3: 18/8, .section-divider: 24px |

### Цветовая палитра (тёплые beige/sand)

```css
--bg: #fbfaf7;       /* warm off-white */
--surface: #ffffff;
--ink: #1c1917;       /* почти чёрный warm */
--ink-2: #3f3a36;     /* основной body */
--muted: #8a857f;     /* labels, footer */
--line: #ece8e1;      /* dividers */
--code-bg: #f4f1eb;   /* code background */
--accent: #b45309;    /* янтарный — links, h4, accent */

/* Callouts */
--warn-bg: #fef6e0; --warn-border: #d97706; --warn-ink: #6b3a09;
--good-bg: #edf6ec; --good-border: #15803d; --good-ink: #14532d;
--info-bg: #eef3fb; --info-border: #2563eb; --info-ink: #1e3a8a;
```

### Шрифты

```css
--serif: 'Source Serif 4', 'Charter', Georgia, serif;
--sans:  'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
--mono:  'JetBrains Mono', 'SF Mono', 'Cascadia Mono', Menlo, Consolas, monospace;
```

Source Serif 4 — variable, поддерживает `font-variation-settings: "opsz" N` для optical sizing. На h1 ставь opsz 36, на body 14.

## Чек-лист перед export PDF

- [ ] Все «в», «на», «и», «с», «у», «к», «о», «а», «но», «по», «до», «из», «за», «от», «не» имеют `&nbsp;` после
- [ ] Все числа+единицы (минут, ГБ, тысячи, рублей) с `&nbsp;`
- [ ] Apple ID, iPad mini, iOS 9.3.5 и подобные с `&nbsp;`
- [ ] Тире `—` (em-dash), не дефис `-`
- [ ] Кавычки «ёлочки», не `"straight"`
- [ ] Последний параграф имеет `class="last-para"`
- [ ] H1 и H2 не длиннее 60 символов (text-wrap: balance не спасёт длинный)
- [ ] Длинные URL обёрнуты в `<a>` (не голый текст в `<code>`)
- [ ] Callouts проверены — каждый под свой тип (warn/good/info)
- [ ] В preview через Edge headless gap'ов нет, сирот нет

## Как тестировать

```bash
# Быстрый превью HTML в браузере
start runtime/мой-гайд.html

# Конвертация в PDF
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
  --headless --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="C:\Users\User\Desktop\мой-гайд.pdf" \
  "file:///$CLAUDE_PROJECT_DIR/runtime/мой-гайд.html"
```

После — открой PDF и пролистай ВЕСЬ. Ищи:
- Огромные пустые куски страниц (значит break-inside где-то не там)
- Сирот-строк на новой странице (увеличь orphans/widows или дай `.last-para` параграфу)
- Заголовков без следующего контента на той же странице (break-after: avoid не работает)
- Уродские разрывы URL (overflow-wrap: anywhere забыли)

## Существующие примеры в проекте

- `runtime/lesha-ipad-guide.html` — первый, базовый стиль
- `runtime/lesha-altstore-guide.html` — улучшенная типография, glossary
- `runtime/lesha-proton-vpn-guide.html` — последний, самый отполированный

Бери последний как живой пример если template.html почему-то не зашёл.

## Не конфликтует с другими skills

- `huashu-design` — китайский дизайн-skill для прототипов и анимаций. Триггеры другие («做原型», «hi-fi», «mockup»). Не пересекается.
- `frontend-design` — для production web-компонентов и лендингов. Триггеры другие («build a component», «landing page»). Не пересекается.
- `docx` — для Word-документов (.docx). Этот skill — для HTML/PDF. Не пересекается.

Если пользователь просит «сделай гайд для X на русском в виде PDF» — это явный хит этого skill, не других.
