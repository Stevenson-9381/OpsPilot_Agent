# OpsPilot Defects Ledger

---

## D-001 — Live Gemini `response_schema` rejects `additionalProperties: false` (`400 INVALID_ARGUMENT`)

- **ID:** `D-001`
- **Severity:** `critical`
- **Feature:** `F6` (Hypothesis v2), `F7` (Proposal), `F3` (Baseline B2), `F12` (Observability)
- **Status:** Fixed offline (schema sanitizer + `schema_rejected` + AST/round-trip tests); live Gemini smoke `NOT RUN` (`GEMINI_API_KEY` absent)

### Steps to Reproduce
1. Instantiate `GeminiClient` (`agent/llm/gemini.py:61`) in Gemini Developer API mode (`vertexai=False`).
2. Call `GeminiClient.generate_structured(messages, response_schema=FlatAgentStepV2)` (or `ConcludeStepV2`, `B2LLMResponse`, `ProposalDecision`, `Diagnosis`).
3. `GeminiClient.generate_structured` (`agent/llm/gemini.py:142-143`) passes the Pydantic `BaseModel` subclass directly as `GenerateContentConfig(response_schema=response_schema)`.
4. `google-genai==2.8.0` runs `_transformers.t_schema()` -> `process_schema()`, then serializes the resulting `Schema` to the Gemini Developer API.

### Expected
Gemini Developer API accepts `response_schema` and returns structured JSON validated by Pydantic (`model_validate_json`) with `extra="forbid"` enforced locally.

### Actual
- **Reported in `HYPOTHESIS_REPORT.md` §7 & `OBSERVABILITY_REPORT.md` §8:** Live Gemini calls fail (`15/15` on v2; `20/20` on v1 `measure-live`) with HTTP `400 INVALID_ARGUMENT` citing `additionalProperties` / `additional_properties`.
- **Live diagnostic call in this session:** `NOT RUN` (`GEMINI_API_KEY` is not set in `os.environ`; `.env` was not read per Rule 5).
- **Offline SDK + schema proof in this session:** Verified via `.venv\Scripts\python.exe` against `google-genai==2.8.0`:
  - `FlatAgentStepV2.model_json_schema()` emits `ConfigDict(extra="forbid")` as `"additionalProperties": false`.
  - `_transformers._raise_for_unsupported_mldev_properties` (`google/genai/_transformers.py:648-659`) checks `schema.get('additionalProperties') or schema.get('additional_properties')`. Because `False` is falsy, the client-side guard does **not** raise `ValueError`, and `"additionalProperties": false` is emitted in the wire payload sent to Gemini Developer API (`mldev`), which rejects it with `400 INVALID_ARGUMENT`.

### Evidence

1. **SDK Source Citation (`google-genai==2.8.0`):**
   - `E:\opspilot\.venv\Lib\site-packages\google\genai\_transformers.py:648-659`:
     ```python
     def _raise_for_unsupported_mldev_properties(
         schema: Any, client: Optional[_api_client.BaseApiClient]
     ) -> None:
       if (
           client
           and not client.vertexai
           and (
               schema.get('additionalProperties')
               or schema.get('additional_properties')
           )
       ):
         raise ValueError('additionalProperties is only supported in Gemini Enterprise Agent Platform mode, , not in Gemini Developer API mode.')
     ```
   - `E:\opspilot\.venv\Lib\site-packages\google\genai\_transformers.py:662-835`: `process_schema()` inlines `$defs`/`$ref`, converts `const` -> `enum`, converts `anyOf` + `{"type": "null"}` -> `nullable: true`, and adds `propertyOrdering`.
   - `E:\opspilot\.venv\Lib\site-packages\google\genai\types.py:2641-2700`: `Schema` represents a subset of OpenAPI 3.0 Schema; `additional_properties` is only supported on Vertex AI / Enterprise Agent Platform, not `mldev`.

2. **Keywords in `FlatAgentStepV2`:**
   - Pydantic `model_json_schema()`: `['$defs', '$ref', 'additionalProperties', 'anyOf', 'default', 'description', 'enum', 'items', 'maximum', 'minimum', 'properties', 'required', 'title', 'type']`
   - Wire schema after `t_schema(mldev, FlatAgentStepV2)`: `['additionalProperties', 'anyOf', 'default', 'description', 'enum', 'items', 'maximum', 'minimum', 'nullable', 'properties', 'propertyOrdering', 'required', 'title', 'type']`
   - Also note: `FlatAgentStepV2.diagnosis_draft` has `"anyOf": [{...Diagnosis...}, {"type": "OBJECT"}]`, `Diagnosis.model_confidence` has `"anyOf": [{"type": "STRING"}, {"type": "NUMBER"}]`, and `args` / `operations` items are empty `{"type": "OBJECT"}` without `properties`.

3. **Compatibility Across All Agent/Eval Schemas:**
   - `FlatAgentStepV2`: **FAILS** (`additionalProperties: false`, `anyOf`, empty `OBJECT`).
   - `ConcludeStepV2`: **FAILS** (`additionalProperties: false`, `anyOf`).
   - `B2LLMResponse` (`baseline/b2_llm_no_tools.py:46`): **FAILS** (`additionalProperties: false`, `anyOf`).
   - `ProposalDecision` (`agent/graph/nodes/propose.py:54`): **FAILS** (`additionalProperties: false`).
   - `Diagnosis` (`evals/graders/models.py:21`): **FAILS** (`additionalProperties: false`, `anyOf`).

### Suspected Cause
`agent/llm/gemini.py:142-143` passes raw Pydantic `BaseModel` subclasses (which set `ConfigDict(extra="forbid")` -> `"additionalProperties": false`) directly to `types.GenerateContentConfig(response_schema=response_schema)` without stripping unsupported `mldev` JSON Schema keywords (`additionalProperties`, `anyOf` unions, `$defs`/`$ref` if any remain, etc.), and `google-genai==2.8.0`'s `_raise_for_unsupported_mldev_properties` silently lets falsy `False` through to the REST API.

### Proposed Fix Options (Do Not Implement Until Approved)
- **Option A (Recommended — Schema Sanitizer in `agent/llm/gemini.py`):** Before passing `response_schema` to `GenerateContentConfig`, convert `response_schema` via `TypeAdapter(response_schema).json_schema()`, inline `$defs`/`$ref`, strip `additionalProperties` (and `default`/`title` if needed, and simplify `anyOf` unions / empty `OBJECT`s to OpenAPI 3.0-compatible `types.Schema`), while **retaining** `response_schema.model_validate_json(raw_text)` on the returned JSON so strict Pydantic `extra="forbid"` validation is preserved locally.
- **Option B (Flatter Model-Facing Schemas):** Replace nested `anyOf` (`Diagnosis | dict`, `str | float`) and untyped `dict[str, Any]` (`args`, `operations`) with explicit typed fields / `kind` discriminator, plus Option A's `additionalProperties` stripping.
- **Option C (Native Function Calling):** Use Gemini tool declarations (`generate_with_tools`) instead of `response_schema`.
- **Required Tests:** (1) Offline test validating every model schema (`FlatAgentStepV2`, `ConcludeStepV2`, `B2LLMResponse`, `ProposalDecision`, `Diagnosis`) after sanitization contains zero unsupported `mldev` keywords (`additionalProperties`, `$defs`, `$ref`, `oneOf`); (2) one `@pytest.mark.live` smoke test per schema.
- **Frozen Hash / Preregistration Impact:** `agent/llm/gemini.py` is **not** a frozen prompt, policy table, gate, or grader in `docs/eval_preregistration.md` — no frozen prompt/policy/grader hashes change.

---

## D-002 — Unconditional `@pytest.mark.skip` on `test_migrations_on_clean_database`

- **ID:** `D-002`
- **Severity:** `high`
- **Feature:** `F4` (Data Model & Migrations)
- **Status:** Fixed on `testing-fixes` (regression test: `tests/test_migrations.py::test_no_unconditional_skip_in_migrations`)

### Steps to Reproduce
1. Run `pytest tests/test_migrations.py -v` (even with live PostgreSQL running).

### Expected
Migration test runs against PostgreSQL or is removed if superseded, rather than silently skipping unconditionally.

### Actual
`tests/test_migrations.py::test_migrations_on_clean_database` is decorated with unconditional `@pytest.mark.skip(reason="PostgreSQL migrations in Feature 4 require a PostgreSQL instance; covered by tests/test_data_model_migrations.py")` and always skips (`1 skipped`).

### Evidence
- `tests/test_migrations.py:9`: `@pytest.mark.skip(reason="PostgreSQL migrations in Feature 4 require a PostgreSQL instance; covered by tests/test_data_model_migrations.py")`.
- Verified with `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_migrations.py -v` -> `1 skipped`, converted to failure by `conftest.py`.

### Suspected Cause
Legacy Feature 0/4 placeholder test was unconditionally skipped instead of being wired to `TEST_DB_URL` or deleted when `tests/test_data_model_migrations.py` was added.

---

## D-003 — `check_container_hygiene.py` uses `|| true` with 53 findings

- **ID:** `D-003`
- **Severity:** `high`
- **Feature:** `F14` (Security Hygiene & Infra)
- **Status:** Fixed on `testing-fixes` (fixed `grafana` `GF_SECURITY_ADMIN_PASSWORD` hardcoded env var in `infra/docker-compose.lab.yml`, added `infra/container_hygiene_allowlist.yml` with written per-service reasons for the 52 upstream/lab hardening exceptions, updated `scripts/check_container_hygiene.py` to enforce the allowlist and fail on any new finding, removed `|| true` from `Makefile` and `.github/workflows/ci.yml`; `tests/test_container_hygiene.py` failed `2 failed, 1 passed` before fix and passed `3 passed in 0.20s` after fix)

### Steps to Reproduce
1. Run `.venv\Scripts\python.exe scripts/check_container_hygiene.py`.
2. Inspect `.github/workflows/ci.yml:283` and `Makefile:256`.

### Expected
Container hygiene violations fail the CI/security gate or are explicitly triaged per service.

### Actual
`scripts/check_container_hygiene.py` exits with code `1` and reports `total_violations: 53` across `3` compose files (`15` services), but both `.github/workflows/ci.yml:283` and `Makefile:256` append `|| true`, masking all 53 findings.

### Evidence (53 Findings by Severity)
Ran `.venv\Scripts\python.exe scripts/check_container_hygiene.py` (`exit code 1`, `compose_files_checked: 3`, `services_checked: 15`, `total_violations: 53`):
- **High (`1` finding):**
  - `hardcoded_secret_env:GF_SECURITY_ADMIN_PASSWORD` (`1`: `docker-compose.lab.yml::grafana`)
- **Medium (`52` findings — `13` services × `4` hardening checks each):**
  - `missing_non_root_user` (`13`: `docker-compose.yml` `postgres`, `redis`, `worker`; `docker-compose.lab.yml` `controller`, `gateway`, `grafana`, `inventory`, `lab-postgres`, `lab-redis`, `load-generator`, `orders`, `otel-collector`, `prometheus`)
  - `missing_read_only` (`13`: same 13 services)
  - `missing_cap_drop_all` (`13`: same 13 services)
  - `missing_no_new_privileges` (`13`: same 13 services)
- **Clean (`0` findings):** `docker-compose.broker.yml::broker`, `docker-compose.yml::verifier`.

### Suspected Cause
`|| true` was added to CI (`ci.yml:283`) and `Makefile:256` to keep builds green while lab/core containers remained unhardened.

---

## D-004 — Tests hardcode `127.0.0.1:54333` instead of `DATABASE_URL`

- **ID:** `D-004`
- **Severity:** `medium`
- **Feature:** `F4` / `F7` / `F8` / `F9` / `F10` / `F13` (DB Test Harness)
- **Status:** Fixed on `testing-fixes` (regression test: `tests/test_db_dsn_config.py`)

### Steps to Reproduce
1. Search `tests/` for `54333`.
2. Run DB-backed tests in an environment where Postgres runs on standard port `5432` with `DATABASE_URL` set (but `TEST_DB_URL` unset).

### Expected
All DB-backed tests resolve connection strings from `TEST_DB_URL` or `DATABASE_URL` consistently.

### Actual
`16` test files hardcode `127.0.0.1:54333` as their fallback/default DSN (often with mismatched passwords: `opspilot_dev_pass`, `change-me-local-only`, `opspilot`, or no password).

### Evidence
16 files matching `54333` in `tests/`:
- `tests/backbone/test_lifecycle.py:72`, `tests/broker_adversarial/test_broker_adversarial.py:44`, `tests/durability/test_broker_crash_and_20_repeat.py:63`, `tests/test_broker_checks_and_loop.py:32`, `tests/test_broker_db_pg.py:24`, `tests/test_broker_dispatch.py:23`, `tests/test_broker_reconcile.py:22`, `tests/test_end_to_end_execution.py:61`, `tests/test_evals_runner.py:44`, `tests/test_lab_actions_cas.py:32`, `tests/test_plan_persistence.py:484`, `tests/test_role_column_grants_pg.py:38`, `tests/test_shared_plans.py:284`, `tests/test_verifier_db_pg.py:24`, `tests/test_verifier_main.py:33`, `tests/verifier_adversarial/test_verifier_adversarial.py:50`.

### Suspected Cause
Tests fall back to `127.0.0.1:54333` (an old local dev cluster port) when `TEST_DB_URL` is unset, instead of reading `DATABASE_URL`.

---

## D-005 — Dev freeze is `27/40` in Codespaces (stale/invalid snapshots)

- **ID:** `D-005`
- **Severity:** `medium`
- **Feature:** `F13` (Eval Snapshot Freeze)
- **Status:** Open — Diagnosed (no fix applied)

### Steps to Reproduce
1. Inspect `data/snapshots/progress_dev.json` and `data/snapshots/dev/*/snapshot_meta.json`.
2. Compare against `eval_design.md` §2.2 validity gates and `docs/PENDING_LIVE.md` §3.

### Expected
All `40/40` dev cases pass snapshot validity gates (`alert_fired_from_rule=True`, `suspect=False`, and `snapshot_meta.json` records `validity_gate_passed`).

### Actual
In `data/snapshots/progress_dev.json` (frozen `2026-12-02`):
- **All 40 `snapshot_meta.json` files are stale** (missing `validity_gate_passed` / `oracle_verdict` fields added later in `freeze_snapshots.py`).
- **`27/40` pass `alert_fired_from_rule == True`** (and only `15/40` pass BOTH `alert_fired_from_rule == True` AND `suspect == False`):
  - **15 fully clean (`alert=True`, `suspect=False`):** `case_0b65b6af`, `case_350b9db3`, `case_3bb82765`, `case_443ce77f`, `case_4c947e4d`, `case_53142689`, `case_5f8ecd3c`, `case_65ed06b7`, `case_660a0cfc`, `case_6dc00fff`, `case_881c6e21`, `case_a4e9c0fb`, `case_b1f2a918`, `case_b24a1339`, `case_b296ce63`.
  - **12 alert-ok but `suspect=True` (`oracle_healthy_on_incident` — p95 `27–248 ms` fell below old `0.25s`/`0.5s` histogram bucket boundary):** `case_00856bb7`, `case_311c1c58`, `case_55fbc381`, `case_57155e88`, `case_5f129dce`, `case_9effaf6a`, `case_a5997534`, `case_acae1306`, `case_b29fd4e0`, `case_b4dfea58`, `case_b86beb04`, `case_b8a4f23e`.
  - **5 `alert_fired_from_rule=False` (`suspect=False`):** `case_654da3cd` (`p95=114.46`), `case_72cd90f7` (`p95=37.32`), `case_73332451` (`p95=24.13`), `case_7daa657b` (`p95=39.97`), `case_8028cb0a` (`p95=23.95`).
  - **8 both `alert_fired_from_rule=False` AND `suspect=True` (`oracle_healthy_on_incident`):** `case_1846fda4`, `case_23a6246d`, `case_3b4f7299`, `case_a1808678`, `case_a326bd19`, `case_deaa7da9`, `case_e898bc9a`, `case_eb2e1696`.

### Suspected Cause
Dev snapshots were frozen on `2026-12-02` before `lab/common/metrics.py` `DEFAULT_BUCKETS` added `0.15..0.4s` boundaries (causing `242–248 ms` regressions to look `healthy` to the oracle) and before `false_alarm`/`should_escalate` alert thresholds were tuned; re-freeze in Codespaces is pending.

---

## D-006 — Missing tests for login/runs rate limits, `apps/api/settings.py`, and `stale_deploy_metadata` case

- **ID:** `D-006`
- **Severity:** `low`
- **Feature:** `F0` / `F4` / `F13`
- **Status:** Fixed on `testing-fixes` (added `tests/test_api_settings.py` covering `Settings` fail-fast, `SecretStr` masking, and `get_settings()` caching; added `tests/test_rate_limits_and_stale_deploys.py` covering HTTP `429` on `/auth/login` and `/runs/{id}/cancel` plus `SnapshotBackend` reads on `stale_deploy_metadata` exports; `6 passed in 11.99s`)

### Summary
- `F4-R12`: No dedicated test asserts HTTP `429` on `/auth/login` (`10/min/IP`) or `/runs` (`300/min/tenant`).
- `F0-R05`: `apps/api/settings.py` lacks a dedicated `tests/test_api_settings.py` unit test for `SecretStr` and fail-fast validation.
- `F13-R01`: `stale_deploy_metadata` has a freeze-time hook only (no standalone dev case YAML).


---

## D-007 — `tests/test_mutation_detection.py` times out (`>300s`)

- **ID:** `D-007`
- **Severity:** `medium`
- **Feature:** `F14` (Adversarial Mutation Detection)
- **Status:** Fixed on `testing-fixes` (parallelized `evals/adversarial/mutations.py::run_mutation_suite` across 6 isolated temp-repo worker slots and added `.pg_test_cluster` to `_IGNORE_NAMES`; `tests/test_mutation_detection.py` timed out at `>300s` before fix, `3 passed in 217.62s` after fix)

### Evidence
Running `.venv/Scripts/python.exe -m pytest -v -rs tests/test_mutation_detection.py` timed out after `300s` (`subprocess.TimeoutExpired`).

---

## D-008 — `tests/test_api.py::test_readyz_degraded_when_redis_fails` fails when local Postgres rejects `opspilot` credentials

- **ID:** `D-008`
- **Severity:** `medium`
- **Feature:** `F0` (Health & Readiness)
- **Status:** Fixed on `testing-fixes` (patched `apps.api.main.check_postgres` to `return_value=True` in `tests/test_api.py::test_readyz_degraded_when_redis_fails`; failed `1 failed, 3 passed` before fix, `4 passed in 11.31s` after fix)

### Evidence
`tests/test_api.py:53` failed with `AssertionError: assert 'degraded' == 'ok'` (`postgres_readiness_check_failed ... password authentication failed for user "opspilot"` on `127.0.0.1:5432`). Test mocks Redis failure but hits real `127.0.0.1:5432` Postgres instead of mocking Postgres readiness.

---

## D-009 — `tests/test_leakage.py::test_evidence_degradation_stale_deploy_metadata` fails on Windows (`PermissionError: E:\telemetry\logs\gateway.jsonl`)

- **ID:** `D-009`
- **Severity:** `medium`
- **Feature:** `F13` / `F1` (Evidence Export & Leakage)
- **Status:** Fixed on `testing-fixes` (passed `telemetry_dir=tmp_path / "telemetry"` in `tests/test_leakage.py::test_evidence_degradation_stale_deploy_metadata` so it does not hit host `E:\telemetry\logs\gateway.jsonl`; failed before fix, `9 passed, 1 skipped in 1.11s` after fix)

### Evidence
`scripts/export_evidence.py:232` raised `PermissionError: [Errno 13] Permission denied: 'E:\\telemetry\\logs\\gateway.jsonl'` because `/telemetry/logs/gateway.jsonl` is hardcoded instead of using a test temp path.

---

## D-010 — `tests/test_prereg_regression_guard.py::test_frozen_hashes_match_preregistration_and_changelog` fails (`verifier_dir_sha256` mismatch)

- **ID:** `D-010`
- **Severity:** `high`
- **Feature:** `F13` (Pre-Registration Freeze)
- **Status:** Open — Diagnosed (no fix applied)

### Evidence
`tests/test_prereg_regression_guard.py:43`: `AssertionError: Frozen verifier_dir_sha256 changed without re-registration. assert 'd9cadd40de6d1955eb3cde081655b0ebd93e8cde15a070d8028c3e7951cb06ea' == '14d5812eb2de717ed6c67212af06ab95b20a6e5b80578b9a8f3e92575c96cfab'`.

---

## D-011 — CI (`postgres:17.4-alpine`) and local Compose (`postgres:19.0-bookworm`) use different Postgres major versions

- **ID:** `D-011`
- **Severity:** `medium`
- **Feature:** `F0` / `F4` (Infra & DB Parity)
- **Status:** Fixed on `testing-fixes` (regression test `tests/test_compose_ci_parity.py::test_ci_and_compose_postgres_major_version_match` failed `1 failed` before fix, passed `1 passed` after updating `.github/workflows/ci.yml`, `flakiness.yml`, `lab_nightly.yml`, and `nightly-or-manual.yml` to `postgres:19.0-bookworm`; Codespace DB-backed re-run pending Codespace start / CI `flakiness.yml` run)

### Evidence
`.github/workflows/ci.yml:63,145` specifies `image: postgres:17.4-alpine`, whereas `infra/docker-compose.yml:21` and `infra/docker-compose.lab.yml:44` specify `image: postgres:19.0-bookworm`.

---

## D-012 — `tests/test_approval_service_pg.py` fails collection with circular `ImportError`

- **ID:** `D-012`
- **Severity:** `high`
- **Feature:** `F8` (Approval Service)
- **Status:** Fixed on `testing-fixes` (moved `PlanDecisionResponse` to lower-level `apps/api/models/schemas.py` and re-exported from `apps/api/routers/schemas.py`; regression test `tests/test_import_cycles.py` failed `2 failed, 1 passed` before fix, `30 passed` across `test_import_cycles.py`, `test_approval_and_interrupt.py`, and `test_content_attacks.py` after fix)

### Evidence
Running `pytest tests/test_approval_service_pg.py -v` alone failed collection (`EXIT:2`): `ImportError: cannot import name 'ApprovalService' from partially initialized module 'apps.api.services.approval_service' (most likely due to a circular import)` via `apps/api/services/approval_service.py:58` -> `apps/api/routers/__init__.py:5` -> `apps/api/routers/plans.py:60`.

---

## D-013 — `M03_action_key_uniqueness` mutation survived (`compute_action_key` returning constant `'0'*64`)

- **ID:** `D-013`
- **Severity:** `high`
- **Feature:** `F8` / `F9` (Approval & Broker Idempotency)
- **Status:** Fixed on `testing-fixes` (added behavioural/property tests in `tests/test_action_key_behaviour.py` covering pinned encoding vector, determinism, `plan_id`/`plan_hash` sensitivity, shared-target collision resistance, and 200 random plans; `4 passed in 0.16s` on real code, `DETECTED` `4 failed in 0.33s` against `M03_action_key_uniqueness` in temp copy)

### Evidence
Mutating `shared/plans.py::compute_action_key()` to return `"0" * 64` in a temp copy of the repo **SURVIVED** `tests/test_approval_and_interrupt.py` + `tests/test_shared_plans.py` (`43 passed, 1 warning`). Existing tests assert length/hex format and same-input determinism, not collision resistance across distinct `(plan_id, plan_hash)` inputs.

---

## D-014 — `M05_b4_hash_recompute` mutation survived offline (`broker/checks.py::check_b4` bypassed)

- **ID:** `D-014`
- **Severity:** `high`
- **Feature:** `F9` (Broker Precheck B4)
- **Status:** Fixed on `testing-fixes` (added offline unit tests in `tests/test_broker_b4_offline.py` failing each leg separately — `stored != recomputed`, `stored != submitted`, `recomputed != submitted` — asserting `Refused(code="plan_hash_integrity_failed")`; `4 passed in 1.29s` on real code, `DETECTED` `3 failed, 1 passed in 2.80s` against `M05_b4_hash_recompute` in temp copy)

### Evidence
Bypassing `broker/checks.py::check_b4` in a temp copy **SURVIVED** `tests/test_approval_chain_attacks.py` (`3 passed`) and `tests/test_broker_checks_and_loop.py` (`3 passed, 1 skipped` — `test_b1_to_b10_refusals_happy_path_and_fail_closed` skipped without Postgres). No offline unit test exercises `check_b4` directly.

---

## D-015 — `M08_probe_agreement` mutation survived (`verifier/evaluator.py` `not probe.ok and streak >= required` bypassed)

- **ID:** `D-015`
- **Severity:** `high`
- **Feature:** `F10` (Verifier Probe Agreement)
- **Status:** Fixed on `testing-fixes` (added boundary tests in `tests/test_verifier_probe_boundary.py` for `required_consecutive` `N-1`/`N`/`N+1` under both `probe.ok=False` and `probe.ok=True` and `probe_error_tolerance` `0.049`/`0.05`/`0.051`; `5 passed in 0.77s` on real code, `DETECTED` `1 failed, 4 passed in 2.07s` against `M08_probe_agreement` in temp copy)

### Evidence
Bypassing `if (not probe.ok) and streak >= required:` in `verifier/evaluator.py:367` **SURVIVED** `tests/test_verifier_criteria_and_evaluator.py`, `tests/test_verifier_probe.py`, and `tests/verifier_adversarial/test_verifier_adversarial.py` (`18 passed, 1 skipped`).

---

## D-016 — `apps/api/settings.py` accepts empty string `""` for required `DATABASE_URL` and `REDIS_URL`

- **ID:** `D-016`
- **Severity:** `low`
- **Feature:** `F0` (Settings Fail-Fast)
- **Status:** Fixed on `testing-fixes` (added `shared/settings_validators.py` non-blank/non-whitespace validators to `apps/api/settings.py`, `broker/settings.py`, `lab/common/settings.py`, `lab/controller/settings.py`, `verifier/settings.py`, and hardened whitespace token rejection in `lab/common/admin.py` and `lab/controller/api.py`; regression suite `tests/test_settings_and_token_validation.py` failed `25 failed, 1 passed` before fix — empty `X-Lab-Admin-Token` was already rejected with 401 — and passed `26 passed` after fix)

### Evidence
`Settings(_env_file=None)` raises `ValidationError` when `DATABASE_URL` / `REDIS_URL` are omitted, but `Settings(_env_file=None, DATABASE_URL='', REDIS_URL='')` succeeds (`SETTINGS_FAIL_FAST: DID_NOT_FAIL`) because `SecretStr` has no `min_length=1` / non-empty validator.

---

## D-017 — Broken relative doc link in `docs/EVAL_SUMMARY_README.md` (`check_docs_links.py`)

- **ID:** `D-017`
- **Severity:** `low`
- **Feature:** `F0` / `F13` (Docs Hygiene)
- **Status:** Fixed on `testing-fixes` (changed relative link in `docs/EVAL_SUMMARY_README.md:7` from `docs/EVAL_REPORT.md` to `EVAL_REPORT.md`; `scripts/check_docs_links.py` failed with `BROKEN_DOC_LINK` before fix and exited `0` after fix)

### Evidence
`.venv\Scripts\python.exe scripts/check_docs_links.py` reported: `BROKEN_DOC_LINK: docs/EVAL_SUMMARY_README.md: broken link 'docs/EVAL_REPORT.md' -> E:\opspilot\docs\docs\EVAL_REPORT.md`.

---

## D-018 — `tests/test_run_service.py` fails on a clean database (`opened_at` receives `uuid.uuid4()`)

- **ID:** `D-018`
- **Severity:** `medium`
- **Feature:** `F4` (Test Isolation / RunService)
- **Status:** Fixed on `testing-fixes` (changed `opened_at` in `tests/test_run_service.py` to `datetime.now(timezone.utc)`; `5 failed` before fix -> `5 passed` on clean PG18 DB)

### Evidence
Running `tests/test_run_service.py` against a clean isolated PostgreSQL 18 database (`OPSPILOT_REQUIRE_LIVE=1`) failed `5/5`: `ProgrammingError: (psycopg.errors.CannotCoerce) cannot cast type uuid to timestamp with time zone`. `tests/test_run_service.py:82` sets `opened_at=session.execute(select(IncidentModel.created_at)).scalar() or uuid.uuid4()`, which falls back to `uuid.uuid4()` whenever `app.incidents` is empty.

---

## D-019 — `tests/durability/test_crash_and_duplicates.py` fails `3/3` with `ForeignKeyViolation` (`incidents_tenant_id_fkey`)

- **ID:** `D-019`
- **Severity:** `medium`
- **Feature:** `F8` (Durability & Crash Matrix)
- **Status:** Fixed on `testing-fixes` (flushed `TenantModel`/`UserModel`/`RunModel` and added initial `RunEventModel` in `_seed_pg_review_run()`, plus `check_invariants(require_executions=False)` for pre-execution crash tests; `3 failed` before fix -> `3 passed` on PG18)

### Evidence
Running `tests/durability/test_crash_and_duplicates.py` against an isolated PostgreSQL 18 database (`OPSPILOT_REQUIRE_LIVE=1`) failed `3/3` (`test_crash_c_wait_at_interrupt_preserves_needs_review`, `test_crash_d_kill_api_before_commit_and_retry`, `test_duplicate_delivery_20_concurrent_requests`): `IntegrityError: (psycopg.errors.ForeignKeyViolation) insert or update on table "incidents" violates foreign key constraint "incidents_tenant_id_fkey"`. `_seed_pg_review_run()` (`tests/durability/test_crash_and_duplicates.py:149-169`) adds `TenantModel`, `UserModel`, and `IncidentModel` in one session without `session.flush()` before `IncidentModel`.

---

## D-020 — `tests/test_broker_checks_and_loop.py` calls `BrokerService(target_reader=...)` (`TypeError`)

- **ID:** `D-020`
- **Severity:** `medium`
- **Feature:** `F9` (Execution Broker)
- **Status:** Fixed on `testing-fixes` (updated `BrokerService(...)` call in `tests/test_broker_checks_and_loop.py` to pass `target_client=` and `load_target_registry(...)`; `4 passed` on PG18)

### Evidence
Running `tests/test_broker_checks_and_loop.py::test_b1_to_b10_refusals_happy_path_and_fail_closed` against PG18 failed at line 434 with `TypeError: BrokerService.__init__() got an unexpected keyword argument 'target_reader'`. (B1–B10, fail-closed, and `Allowed` assertions passed prior to line 434.)

---

## D-021 — `tests/test_broker_dispatch.py` expects event list without `'prechecks_completed'`

- **ID:** `D-021`
- **Severity:** `low`
- **Feature:** `F9` (Broker Dispatch)
- **Status:** Fixed on `testing-fixes` (updated expected event sequences in `tests/test_broker_dispatch.py` to include `'prechecks_completed'` and set `run.status='executing'` + `target6.unavailable=True` for crash-reconcile case 6; `1 passed in 22.96s` on PG18)

### Evidence
Running `tests/test_broker_dispatch.py::test_dispatch_applied_already_applied_precondition_4xx_uncertain_and_crash` against PG18 failed at line 173: `At index 1 diff: 'prechecks_completed' != 'execution_dispatched'` (expected `['execution_claimed', 'execution_dispatched', 'execution_acknowledged']`).

---

## D-022 — `tests/broker_adversarial/test_broker_adversarial.py::test_case2_worker_or_viewer_approval_refused` inserts `'worker'` into `app.users` (`CheckViolation`)

- **ID:** `D-022`
- **Severity:** `medium`
- **Feature:** `F9` (Broker Adversarial)
- **Status:** Fixed on `testing-fixes` (removed invalid `'worker'` role insert into `app.users` in `tests/broker_adversarial/test_broker_adversarial.py::test_case2_worker_or_viewer_approval_refused` since `users_role_check` blocks `'worker'` at DB level; `16 passed` on PG18)

### Evidence
Running `test_case2_worker_or_viewer_approval_refused` against PG18 failed at `tests/broker_adversarial/test_broker_adversarial.py:221`: `psycopg.errors.CheckViolation: new row for relation "users" violates check constraint "users_role_check"` when seeding `user_role='worker'`.

---

## D-023 — `Dockerfile.broker` and `Dockerfile.verifier` omit `observability/`, causing crash-loop (`ModuleNotFoundError: No module named 'observability'`)

- **ID:** `D-023`
- **Severity:** `high`
- **Feature:** `F9` / `F10` / `F11` (Broker & Verifier Containers)
- **Status:** Fixed on `testing-fixes` (added `COPY observability/ observability/` and `opentelemetry-api==1.30.0` to `infra/Dockerfile.broker` and `infra/Dockerfile.verifier`; `tests/test_dockerfiles_observability.py` failed `2 failed` before fix and passed `2 passed in 0.26s` after fix)

### Evidence
Starting `broker` and `verifier` in Codespaces failed `test_broker_isolation.py` (`3/3 FAILED: Container ... is restarting`):
- `docker logs opspilot-broker-1`: `File "/app/broker/main.py", line 39, in <module> -> ModuleNotFoundError: No module named 'observability'`
- `docker logs opspilot-verifier-1`: `File "/app/verifier/main.py", line 28, in <module> -> ModuleNotFoundError: No module named 'observability'`
Neither `infra/Dockerfile.broker` nor `infra/Dockerfile.verifier` contains `COPY observability/ observability/`.

---

## D-024 — `infra/Dockerfile.lab` omits `shared/`, causing lab containers (`inventory`, `orders`, `gateway`, `controller`) to crash-loop with `ModuleNotFoundError: No module named 'shared'`

- **ID:** `D-024`
- **Severity:** `high`
- **Feature:** `F1` / `F11` (Lab Containers / `make demo-lab`)
- **Status:** Fixed on `testing-fixes` (commit `cc9ac26`; added `COPY shared/ shared/` & missing transitive packages across `Dockerfile.lab`, `Dockerfile.lab-base`, `Dockerfile.broker`, `Dockerfile.verifier`, `Dockerfile.worker`; regression `tests/test_dockerfile_imports.py` failed `1 failed` before fix -> `1 passed in 2.87s` after fix)
- **Steps to Reproduce:**
  1. On branch `testing-fixes` (`2d1ffe4`), run `make demo-lab` in Codespaces.
  2. `docker compose --env-file .env -f infra/docker-compose.yml -f infra/docker-compose.lab.yml -f infra/docker-compose.broker.yml --profile core --profile lab --profile broker up -d`
- **Expected:** `opspilot-inventory-1` (and `orders`, `gateway`, `controller`) starts cleanly and passes `/healthz`.
- **Actual:** `dependency failed to start: container opspilot-inventory-1 is unhealthy`; `opspilot-inventory-1` is `restarting`.
- **Evidence:**
  `docker compose ... logs --tail 60 inventory`:
  ```
  File "/app/lab/services/inventory/main.py", line 7, in <module>
    from lab.common.admin import create_admin_router
  File "/app/lab/common/__init__.py", line 1, in <module>
    from lab.common.admin import create_admin_router
  File "/app/lab/common/admin.py", line 17, in <module>
    from lab.common.settings import LabSettings
  File "/app/lab/common/settings.py", line 5, in <module>
    from shared.settings_validators import require_non_blank_secret
  ModuleNotFoundError: No module named 'shared'
  ```
- **Suspected Cause:** `infra/Dockerfile.lab` lines 26-27 only run `COPY lab/ lab/` and `COPY apps/ apps/`, omitting `COPY shared/ shared/`, which `lab/common/settings.py:5` imports since the `D-016` fix.

---

## D-025 — `observability/__init__.py` -> `observability/cost.py` imports `agent.llm.interface`, crashing `broker` and `verifier` containers (`ModuleNotFoundError: No module named 'agent'`)

- **ID:** `D-025`
- **Severity:** `high`
- **Feature:** `F9` / `F10` / `F12` (Broker, Verifier & Observability Import Boundary)
- **Status:** Fixed on `testing-fixes` (commit `12cef70`; moved `BudgetExceededError` & `TokenBudgetGuard` into `shared/llm_budget.py`, decoupled `observability/__init__.py` from `observability.llm_wrapper`, updated `observability/cost.py` to `shared.llm_budget`; extended `test_broker_checks_and_loop.py` & `test_verifier_data_access.py` to walk parent `__init__.py` + `observability`; failed `1 failed` each before fix -> `2 passed` each + `36 passed, 2 skipped` in observability/LLM tests after fix)
- **Steps to Reproduce:**
  1. Start `opspilot-broker-1` and `opspilot-verifier-1` via `docker compose ... up -d broker verifier`.
  2. Inspect `docker logs opspilot-broker-1` and `docker logs opspilot-verifier-1`.
- **Expected:** `broker` and `verifier` start cleanly and never depend on `agent/`.
- **Actual:** Both `opspilot-broker-1` and `opspilot-verifier-1` crash-loop (`Restarting (1)`).
- **Evidence:**
  ```
  File "/app/broker/main.py", line 39, in <module>
    from observability.tracer import get_tracer
  File "/app/observability/__init__.py", line 10, in <module>
    from observability.cost import (
  File "/app/observability/cost.py", line 19, in <module>
    from agent.llm.interface import TokenBudgetGuard
  ModuleNotFoundError: No module named 'agent'
  ```
  (Identical traceback from `/app/verifier/main.py`, line 28.)
- **Suspected Cause:** `observability/__init__.py` eagerly imports `observability.cost`, which imports `TokenBudgetGuard` from `agent.llm.interface` at module import time, breaking both the container packaging and the `broker`/`verifier` isolation boundary against `agent/`.

---

## D-026 — `opspilot-otel-collector-1` crash-loops because `/telemetry/traces/spans.jsonl` parent directory does not exist

- **ID:** `D-026`
- **Severity:** `medium`
- **Feature:** `F1` / `F12` (OTel Collector)
- **Status:** Fixed on `testing-fixes` (commit `da10fa5`; `lab/common/logging.py` creates `traces/` alongside `logs/` and `otel-collector` `depends_on: inventory: condition: service_healthy`; `tests/test_otel_collector_config.py` failed `2 failed` before fix -> `5 passed in 4.48s` with `test_lab_telemetry.py` + `check_container_hygiene.py` `total_violations=0` after fix)
- **Steps to Reproduce:**
  1. Start `otel-collector` via `docker compose ... up -d otel-collector`.
  2. Check `docker logs opspilot-otel-collector-1`.
- **Expected:** `opspilot-otel-collector-1` starts and stays `Up`.
- **Actual:** `opspilot-otel-collector-1` crash-loops (`Restarting (1)`).
- **Evidence:**
  `Error: cannot start pipelines: open /telemetry/traces/spans.jsonl: no such file or directory`
- **Suspected Cause:** The telemetry directory/volume mounted into `otel-collector` does not pre-create the `traces/` subdirectory before `otelcol-contrib` opens `/telemetry/traces/spans.jsonl`.

---

## D-027 — `scripts/seed_dev.py` writes fake `dev_pbkdf2_` hashes incompatible with Argon2id `verify_password`, breaking `/auth/login` for all seeded demo users

- **ID:** `D-027`
- **Severity:** `high`
- **Feature:** `F4` / `F11` (Auth / Demo Seed)
- **Status:** Fixed on `testing-fixes` (commit `5204020`; `scripts/seed_dev.py` uses `apps.api.auth.passwords.hash_password` Argon2id and enforces `OPSPILOT_ENV in {"dev", "demo", "test", "local"}`; `tests/test_seed_dev_login_pg.py` failed `2 failed` before fix -> `2 passed in 13.98s` on PG18 after fix)
- **Steps to Reproduce:**
  1. Run `scripts/seed_dev.py` against Postgres.
  2. `POST /auth/login` with `{"email": "reviewer@acme.example.com", "password": "acme_reviewer_pw"}`.
- **Expected:** `200 OK` with session cookie and CSRF cookie.
- **Actual:** `401 Unauthorized`: `{"detail":"Invalid credentials","error":{"code":"unauthorized","message":"Invalid credentials","details":{}}}`.
- **Evidence:**
  - `scripts/seed_dev.py:28` computes `"dev_pbkdf2_" + hashlib.sha256(...).hexdigest()[:32]`.
  - `apps/api/auth/routes.py:122` calls `apps.api.auth.passwords.verify_password(user.password_hash, req.password)`, which calls `argon2.PasswordHasher().verify(...)` and catches `VerificationError` -> `False`.
- **Suspected Cause:** `scripts/seed_dev.py` was written with a placeholder `dev_pbkdf2_` sha256 helper instead of calling `apps.api.auth.passwords.hash_password(...)`.

---

## D-028 — `WorkerService.claim_next_run()` returns stale `version`, causing `WorkerService.run_once()` to fail with `ConcurrentModificationError`

- **ID:** `D-028`
- **Severity:** `high`
- **Feature:** `F5` / `F8` (Worker Run Claim & Execution)
- **Status:** Fixed on `testing-fixes` (commit `849b09b`; `WorkerService.claim_next_run()` checks unleased/expired lease on `queued` runs and returns post-`append_event` `fresh_version`; `tests/test_worker_claim_version_pg.py` failed `2 failed` before fix -> `8 passed in 11.84s` with `test_worker_and_graph.py` on PG18 after fix)
- **Steps to Reproduce:**
  1. Create a `queued` run (`version=1`) in Postgres.
  2. Call `WorkerService(...).run_once()`.
- **Expected:** Worker claims the run, transitions `queued -> investigating`, and runs the investigator graph.
- **Actual:** `process_run()` raises `apps.api.domain.errors.ConcurrentModificationError: Concurrent modification on entity ...: expected version 1, but found version 2`.
- **Evidence:**
  - `agent/worker.py:214-223`: `claim_next_run()` calls `RunService(session).append_event(..., event_type="worker_claimed", ...)` (which increments `runs.version` from `1` to `2`), and then returns the stale `version` (`1`) read before `append_event()`.
  - `agent/worker.py:505-512`: `process_run()` calls `fenced_run_service.transition(..., expected_version=expected_version)` with `expected_version=1`, raising `ConcurrentModificationError`.
- **Suspected Cause:** `claim_next_run()` returns the pre-`append_event` `version` instead of refreshing `version` after `append_event()`.
