---
name: banana
description: "Пользователь просит сгенерировать изображение через \"банану\" / \"Nano Banana\"."
---

Пользователь просит сгенерировать изображение через "банану" / "Nano Banana".

## Что делать

Использовать готовый tool `tools/banana/generate.py` — он подключён к **Vertex AI** на проекте пользователя (`<your-gcp-project-id>`, там $1.5к Google Cloud кредитов). Биллинг идёт туда, не наружу.

**Дефолтная модель** — последний `gemini-3.1-flash-image-preview` (Flash, ~14с/картинка). Pro переключается через `--model gemini-3-pro-image-preview` если нужно качество.

## Запуск

```bash
cd D:/code/2026/2/cortex/tools/banana

# text-to-image
PYTHONIOENCODING=utf-8 uv run python generate.py "описание сцены" --out o.png

# image-to-image edit с одним или несколькими референсами
PYTHONIOENCODING=utf-8 uv run python generate.py "поставь пакет на белый стол" \
  --ref input.jpg --out o.png

# несколько вариантов одной командой
PYTHONIOENCODING=utf-8 uv run python generate.py "..." -n 3 --out base.png
# → base_1.png base_2.png base_3.png

# pro качество (медленнее, дороже)
PYTHONIOENCODING=utf-8 uv run python generate.py "..." \
  --model gemini-3-pro-image-preview --out o.png
```

## Setup (одноразовый, обычно уже сделан)

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project <your-gcp-project-id>
cd D:/code/2026/2/cortex/tools/banana && uv sync
```

## Почему Vertex, а не AI Studio

- Биллинг на свой GCP проект ($1.5к кредитов от Google)
- Доступ к preview-моделям (`gemini-3-pro-image-preview`, `gemini-3.1-flash-image-preview`)
- Не зависит от `GOOGLE_API_KEY` (auth через ADC)
- Регион `global` для preview-моделей, `us-central1` для стабильных

Полный README: `tools/banana/README.md`.
