# Аудит: SDPA + Predictive Planner — сопоставление с проектом DOM

Дата: 2026-11-28
Автор: аудит по запросу Arhys
Источник: claim `2b49deab` (revision 247)

---

## 1. Исходный материал

Два концепта:
1. **State-Dependent Prompt Assembly (SDPA)** — адаптивная сборка промпта из 4 слоёв (STATE, HISTORY, HORIZON, CONSTRAINTS) с бюджетом токенов и резкой по приоритету.
2. **Predictive Planner** — система анализа харнесса действий модели: ActionInterpreter → DispositionComparator → NextStepPredictor → PathConstructor.

---

## 2. Что уже есть в проекте (текущая архитектура)

| Компонент | Путь | Назначение | Статус |
|---|---|---|---|
| `plan_hook.py` | `hooks/plan_hook.py` | Хук на ExitPlanMode — забирает план, сохраняет в DOM | ✅ Работает |
| `plan_check_hook.py` | `hooks/plan_check_hook.py` | Хук на UserPromptSubmit — проверяет, не пора ли запросить план | ✅ Работает |
| `harness.py` | `researcher_core/harness.py` | `TraceAuditor` — пассивный наблюдатель событий | ✅ Есть, не интегрирован с хуками |
| `SKILL.md` | `.opencode/skills/dom-memory/SKILL.md` | Статичное описание DOM для агента | ✅ Статичный |
| `brief` (инжекция) | Плагин DOM | Инжекция DOM MEMORY INDEX в системные блоки | ⚠️ 5→6 blocks, 2192 chars, inject'ит пустой CAP |
| CAP (capabilities) | brief.py | Проверка возможностей перед инжекцией (M2) | ⚠️ Пустой CAP |
| schema_version per branch | IA100 | Polyfill совместимости на стороне чтения | ✅ Внедрено |
| GF audit r33 | IA100 | Выявил: current_task=П15 на архивированную задачу | ✅ Зафиксировано |

### Уже сохранено как claims (но не внедрено в код)

- `2b49deab` — SDPA + Predictive Planner (полный текст)
- `2c016de0` — Adaptive Distillation & Risk-Driven Planning Loop
- `fdf79b10` — Lookahead / factory_cycle / queue_producer
- `f2171918` — Рекурсивная коррекция и structured feedback

Все — `quote` в `main`, без привязки к плану.

---

## 3. 5 направлений внедрения

### Направление 1: PromptComposer → brief.py (ПРИОРИТЕТ 1)

**Суть:** Вместо статичного SKILL.md — адаптивная сборка промпта из 4 слоёв.

**Что нужно сделать:**
1. Сохранить `prompt_composer.py` в `scripts/` (рядом с `plan_hook.py`)
2. Модифицировать `brief.py`/`plan_check_hook.py`: при инжекции вызывать `build_scenario_prompt(state)`
3. Обновить `SKILL.md` — добавить раздел "Адаптивный промптинг"

**Сложность:** 3-4 часа | **Риск:** Низкий

### Направление 2: PredictivePlanner → harness.py (ПРИОРИТЕТ 2)

**Суть:** Превратить пассивный `TraceAuditor` в активный анализатор харнесса.

**Что нужно сделать:**
1. Сохранить `predictive_planner.py` в `src/researcher_core/`
2. Интегрировать `PredictivePlanner.plan_next()` в цикл обработки харнесса
3. Связать с `TraceAuditor`: после `record()` → запускать `plan_next()`

**Сложность:** 4-6 часов | **Риск:** Средний

### Направление 3: tell_agent_structured → plan_hook.py (ПРИОРИТЕТ 3)

**Суть:** Структурированная обратная связь агенту (JSON/XML).

**Сложность:** 1-2 часа | **Риск:** Низкий

### Направление 4: Feedback Loop (state → action → outcome → update) (ПРИОРИТЕТ 4)

**Суть:** `state_{t+1} = update(state_t, action_t, outcome_t, dendroid_t)`

**Сложность:** 3-4 часа | **Риск:** Риск зацикливания (лимит попыток 3, контракт 09)

### Направление 5: Pre-mortem / blocker_instruction в SKILL.md (ПРИОРИТЕТ 5)

**Суть:** Если в STATE есть `<blocker level="2">` — агент получает инструкцию на Pre-mortem.

**Сложность:** 0.5 часа | **Риск:** Низкий

---

## 4. GOOD/BAD анализ

| Аспект | GOOD | BAD | Митигация |
|---|---|---|---|
| **PromptComposer** | Детерминирован, один state → один промпт | Нужны тесты на все комбинации | `pytest tests/test_prompt_composer.py` |
| **Резка по приоритету** | CONSTRAINTS не режутся никогда | HORIZON режется первым | Waiver'ы в CONSTRAINTS, не в HORIZON |
| **PredictivePlanner** | Бесплатно, без LLM | `_estimate_helps` по ключевым словам | Заменить на LLM-анализ позже |
| **Интеграция с дендроидом** | Блокеры влияют на прогноз | Дендроид может быть устаревшим | Асинхронное обновление |
| **Бюджет 3000 токенов** | Жёсткое ограничение | Потеря контекста при резке | Логирование state перед инжекцией |

---

## 5. Статус решения

**Выбрано:** только аудит, без внедрения кода (ветка IA).

Claim `9cb65ada` (IA branch, revision 7) фиксирует решение.