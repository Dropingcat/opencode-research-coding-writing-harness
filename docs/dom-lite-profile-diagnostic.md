# DOM Lite Profile Diagnostic

## 1. Профиль: lite

| Параметр | Значение | Статус |
|---|---|---|
| `profile` | `lite` (prod alias) | — |
| `simulated` | `true` | ❗ |
| `state` | `READY` | ✅ |
| `work_ref` | `lite:0b82d8fac1079e33eff6` | — |
| `review_level` | `self` (всегда) | ❗ |
| `admitted_total` | 853 | — |
| `admitted_independent` | 0 | ❗❗ |
| `pending` | 5 | ❗ |
| `branches` | 200+ | ❗ |
| `plan_revision` | r56 (51 items, все open) | ❗ |
| `plan_check_due` | `true` | ❗ |
| `STORAGE_BUSY` | SQLITE_BUSY на записи | ❗❗ |

---

## 2. Проблемы по категориям

### 2.1 SIMULATED (Критическая)
**Симптом:** `simulated: true` — все OMH/Git delivery targets симулированы. Outbox никуда не доставляется.
**Код:** `server.py:31` — `PROFILES = ('prod', 'lab', 'lite', 'strict')`, `INSTRUCTIONS = ('Synthetic DOM/OMH laboratory. All evidence is simulated; no live OMH/Git delivery targets. For production use a strict-profile server.')`
**Следствие:**
- `dom_sync` → `status SYNCED` но никуда не отправлено
- Нет реальной chain-of-custody вне SQLite
- `dom_export` → локальный YAML, не в Git

### 2.2 NO INDEPENDENT REVIEW (Критическая)
**Симптом:** `admitted_independent: 0` из 853 claims. `review_level` всех claims = `self`.
**Код:** `storage.py` — `reviews.review_level` колонка существует, но в lite профиле все claims получают `self`.
**Следствие:**
- Нет доверия к claims со стороны внешнего аудитора
- `tribunal-judge` не может рецензировать, потому что нет механизма independent review
- Метрика `readiness.admitted_independent` всегда 0 → `ready_for_owner_review: false`

### 2.3 STORAGE_BUSY (Критическая)
**Симптом:** `STORAGE_BUSY` при попытке `dom_plan_ingest`. SQLite возвращает `SQLITE_BUSY`.
**Код:** `storage.py:202` — `BUSY_TIMEOUT_MS=10000`, `storage.py:211` — `PRAGMA busy_timeout=10000`.
**Корень:** 
- Единственное SQLite-соединение без WAL mode
- `PRAGMA synchronous=FULL` — блокирует на каждой транзакции
- `isolation_level=None` — autocommit, нет явного контроля транзакций
- Ретрай-механизм есть в `watcher.py:67-73` но **не** в MCP-слое (`dom_server.py`): когда MCP-запрос приходит, он вызывает `Service` напрямую без retry

**Следствие:**
- Невозможно обновить план (r56 → r57)
- Невозможно записать claim при конкурентном доступе
- Любая операция с записью может упасть с STORAGE_BUSY

### 2.4 BRANCH EXPLOSION (Серьёзная)
**Симптом:** 200+ branches, большинство с 1 claim (header plan item). Например:
- IV, IV100, IV200, IV300, IV400, IV500, IV600 — каждый с 1 claim
- IY, IY100, IY200, IY300, IY400, IY500 — те же
- AB, AB-V1, AB-V2, AB-V3 — версионные копии
- IZ, IZ100, IZ200, IZ300, IZ400 — ещё 5 с 1 claim

**Код:** `dom_plan_ingest` создаёт branch на каждый plan item (П1=AA, П1.1=AA100, ...). Каждый claim пишется в свою branch.

**Следствие:**
- Read operations (`dom_trace`, `dom_query`) всё медленнее
- Переключение между branches — накладные расходы
- Нельзя получить "вид проекта целиком" одним запросом

### 2.5 PLAN STALENESS (Серьёзная)
**Симптом:** r56 с 51 open items, `plan_check_due: true`, но update заблокирован STORAGE_BUSY.
**Детали:**
- `open_items: 51` из 51 — ни один пункт не закрыт
- `iterations_since_change: 13` — 13 итераций без изменений плана
- `plan_check_due: true` — система запрашивает проверку плана

**Следствие:**
- План не синхронизирован с фактическим состоянием проекта
- Новые концепты (spec_variant) не регистрируются
- E-Anchor Engine не может начать работу на устаревшем плане

### 2.6 MISSING CLAIMS (Умеренная)
**Симптом:** Каждый plan item имеет ровно 1 claim (header). Нет content-claims: ни `type="decision"`, ни `type="data"`, ни `type="text"` под plan items.
**Подтверждение:** `dom_task_claims(task="П1")` покажет пустые `claims_by_role`.
**Следствие:**
- Нет прослеживаемости «почему этот план-айтем существует»
- Нет basis/refines цепочек
- Proof Map (П1.3) не может показать spec_variant chain

---

## 3. Корневая причина

**`lite` profile — это симулятор для разработки, а не production-сервер.**

| Аспект | lite проблема | strict решение |
|---|---|---|
| delivery | simulated OMH/Git | real OMH push + Git commit |
| review | self (0 independent) | independent reviewer (≥1) |
| storage | single SQLite, no WAL | SQLite + WAL + retry in MCP |
| branches | flat per-item | именованные, с агрегацией |
| plan | 51 open items, stale | closed items, auto-check |
| claims | headers only | full claims per item |

---

## 4. Цепочка последствий для E-Anchor Engine

```
Lite profile SIMULATED + SELF_REVIEW + STORAGE_BUSY
    │
    ├──→ E-Anchor Trigger (L0) не может детектировать spec_variant
    │     потому что plan_hook не может записать новый claim
    │
    ├──→ Heuristic Runner (L1) не может запуститься
    │     потому что factory_run_queue не получит актуальный контекст
    │
    ├──→ Weight Matrix (L2) будет с review_level=self
    │     → admitted_independent = 0 для всех весовых клаймов
    │     → никакой аудит не сможет подтвердить веса
    │
    ├──→ Route Decider (L3) будет на simulated данных
    │     → решение ADOPT/REJECT не имеет chain-of-custody
    │
    └──→ Integration (L4) упадёт на STORAGE_BUSY при dom_plan_ingest
          → новый план-айтем не создастся
          → цикл не замкнётся
```

---

## 5. Рекомендации

### 5.1 Немедленные (в рамках lite)
1. **Retry-прослойка в MCP:** добавить `_retry(3, fn)` в `dom_server.py` для всех write-операций
2. **WAL mode:** `PRAGMA journal_mode=WAL` для конкурентного чтения
3. **Увеличить BUSY_TIMEOUT:** с 10s до 30s (`storage.py:202`)
4. **Закрыть завершённые plan items:** `dom_annotate(kind="archive")` для items, которые уже имплементированы
5. **Добавить independent reviewer** через `dom_claim` с review_level — если сервер поддерживает

### 5.2 Архитектурные (strict profile)
1. **Перейти на strict profile** когда OMH/Git targets настроены
2. **Independent review pipeline** — tribunal-judge получает write-доступ к DOM
3. **WAL + connection pool** для production нагрузки
4. **Branch compaction** — периодическая агрегация branches в snapshot

### 5.3 Для E-Anchor Engine (адаптация к lite)
- Использовать `purpose="heuristic_weight"` даже с `review_level=self` — потом переверится
- Все route decisions писать с `assumptions=[\"lite profile: self review\"]`
- В Layer 5 (Audit) добавить gate: если все весы self-reviewed — требовать escalation