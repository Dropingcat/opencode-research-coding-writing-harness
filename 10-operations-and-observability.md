# Эксплуатация, наблюдаемость и runbook

## 1. Operating model

Первый runtime — локальный single process с SQLite и artifact directory. Один supervisor MAY перезапускать процесс. Распределённая эксплуатация не требуется.

## 2. Run manifest

Каждый run сохраняет application build, DB schema, contracts, policies, validators, adapters, skills, prompts, model policies, input hashes и budgets. Секреты не сохраняются.

## 3. Структурированные логи

Обязательные поля: timestamp UTC, level, run_id, operation_id, attempt_id, correlation_id, component, event/reason code, duration и outcome. Source spans и prompts не дублируются; используются artifact refs/hash.

## 4. Метрики

- run outcomes/duration;
- operation latency/failure/retry;
- claims by status;
- evidence и numeric provenance coverage;
- weighted gaps/conflicts;
- stale propagation size;
- adapter availability/rate limits;
- token/query/document budgets;
- writer forbidden/invented claim findings;
- outbox age и lease recovery.

## 5. Health

`liveness` означает, что process отвечает. `readiness` проверяет DB migration version, writable workspace, registries и обязательные adapters. Внешний optional provider не делает весь runtime unready.

## 6. Backup

Перед migration и важным run создаётся SQLite online backup и manifest. Artifact directory копируется content-addressed или сохраняется отдельно. Recovery регулярно тестируется, а не только описывается.

## 7. Runbook: зависший run

1. Проверить phase, active operations, lease expiry и outbox age.
2. Не менять таблицы вручную.
3. Выполнить `status`/`inspect`.
4. Если lease истёк — `resume` по policy.
5. Если external side effect uncertain — пометить operation `NEEDS_REVIEW`.
6. При invariant violation остановить run и сохранить diagnostic bundle.

## 8. Runbook: повреждённый output adapter

Raw payload помещается в quarantine, фиксируется schema error и adapter version. Graph не меняется. После исправления parser создаётся новая attempt; raw исторический payload сохраняется.

## 9. Runbook: budget exhaustion

Run завершается `PARTIAL`; snapshot содержит открытые high-impact gaps. Writer получает их как ограничения. Бюджет не увеличивается автоматически.

## 10. Runbook: retraction/source change

Создать новую source content revision и validation event, отозвать affected evidence, запустить bounded dirty propagation и revalidation. Старый snapshot не переписывать.

## 11. Диагностический пакет

Включает run manifest, state summary, event range, operation attempts, reason codes, DB integrity report и redacted logs. Credentials, полный private content и unredacted prompts исключаются.

## 12. Ручные вмешательства

Любое ручное решение оформляется command/event с actor, reason и exact target revision. Прямое редактирование SQLite допустимо только как аварийное восстановление копии с отдельным incident report; результат не считается штатным authoritative run.

