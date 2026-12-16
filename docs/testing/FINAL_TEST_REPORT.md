# OpsPilot Final Test Report

**Generated:** 2026-12-16  
**Branch / Commit:** `testing-fixes` (`2d1ffe4`, plus uncommitted `tests/test_security_exploratory.py`, `docs/testing/DEFECTS.md`, `docs/testing/RESULTS.md`, `docs/testing/LIVE_SESSION.md`, `docs/testing/FINAL_TEST_REPORT.md`)  
**Release Recommendation:** **`NO-GO`** (5 open `high` defects, 1 `critical` awaiting live Gemini smoke, live `L1`–`L17` and `sealed_v1` `NOT RUN`)

---

## 1. Scope & Environment

| Item | Local Windows Host | GitHub Codespace (`reimagined-enigma-69rwxg76vq7xfw96`) |
|---|---|---|
| **OS / Compute** | Windows (no Docker daemon) | Linux, `2` vCPU, `7.8 GiB` RAM (`0 B` swap), `32 GB` disk (`20G`–`39.9 GB` free) |
| **Python / uv** | Python `3.12.13` / `uv` | Python `3.12.16` / `uv 0.13.10` |
| **Node.js / npm** | Node `v24.11.1` / `npm 11.6.2` | Node `v26.13.1` / `npm 11.20.0` |
| **Docker / Compose** | Not installed | Docker `29.10.1-1` / Compose `v2.40.3` |
| **Database / Cache** | Local PG18 test cluster (`.pg_test_cluster`) | `postgres:19.0-bookworm`, `redis:8.10.3-alpine` |
| **Model & Eval Settings** | `gemini-3.5-flash` (`eval-prereg-v1`, `trials={dev: 1, sealed: 3}`, max `11` tool calls / `50000` tokens) | Same (`GEMINI_API_KEY` absent in shell env initially; `.env` synced for live session) |

---

## 2. Requirements Coverage Matrix (from `TRACEABILITY.md` & `RESULTS.md`)

`TRACEABILITY.md` defines **`139`** requirements across **`F0`–`F14`** (`87` `offline`, `22` `offline (PG CI)`, `14` `live`, `13` `offline / live`, `1` `offline / manual`, `1` `live / manual`, `1` `manual`).  
No requirement is marked `PASS` without a verified `RESULTS.md` evidence row.

| Feature | Total Req | Offline / PG Tier | Live / Manual Tier | Final Status & Evidence (`RESULTS.md`) |
|---|---:|---|---|---|
| **F0** Core, Health, Settings, LLM Adapter | 10 | `9/9 PASS` | `0/1` (`D-024`–`D-026` / live `NOT RUN`) | Offline `PASS` (`T5-F3`, `Fix-D006`, `Fix-D008`, `Fix-D016`, `T2`); Compose/live `FAIL`/`NOT RUN` |
| **F1** Lab Environment & Scenarios | 11 | `8/8 PASS` | `0/3` (`FAIL` `D-024`) | Offline `PASS` (`Fix-D009`, `T5-F13`); Live lab `FAIL` (`D-024`: `inventory` `ModuleNotFoundError: shared`) |
| **F2** Read Tools & Quarantine | 6 | `5/5 PASS` | `0/1` (`NOT RUN`) | Offline `PASS` (`T5-F5`, `T5-F14-OFF`, `Fix-D006`); Live backend parity `NOT RUN` |
| **F3** Baselines (B0–B2) & Alerts | 6 | `5/5 PASS` | `0/1` (`NOT RUN` — `GEMINI_API_KEY` B2) | Offline `PASS` (`T5-F3`: `67 passed` + `20 passed`); Live B2 `NOT RUN` |
| **F4** Data Model, Migrations, RLS & API | 13 | `12/13 PASS`, `1/13 FAIL` (`D-027`) | `0/0` | PG18 `PASS` (`T5-F4-5a..5g`, `NF-7-UPGRADE` `0` schema diff, `NF-2-LOAD`); **`D-027`** breaks seeded `/auth/login` |
| **F5** Investigator Graph & Worker | 8 | `7/8 PASS`, `1/8 FAIL` (`D-028`) | `0/0` | Graph/offline `PASS` (`T5-F5`: `60 passed`, `T5-F57-PG`: `18 passed`); **`D-028`** breaks `WorkerService.run_once()` |
| **F6** Hypothesis Ledger & Gates | 6 | `5/5 PASS` | `0/1` (`FAIL` `T5-F57-LIVE` 504) | Offline `PASS` (`T5-F6F7`: `135 passed`); Live Gemini smoke `FAIL` (`504 DEADLINE_EXCEEDED`) / `NOT RUN` |
| **F7** Policy Validator & Proposal | 8 | `7/7 PASS` | `0/1` (`NOT RUN`) | Offline + PG `PASS` (`T5-F6F7`, `T5-F57-PG`); Live model smoke `NOT RUN` |
| **F8** Approval Transaction & Durability | 9 | `7/8 PASS`, `1/8 FAIL` (`D-028`) | `0/1` (`NOT RUN`) | App + Durability `PASS` (`T5-F8-APP`: `43 passed`, `Fix-D012`, `Fix-D019`); Worker resume impacted by `D-028` |
| **F9** Isolated Execution Broker | 10 | `5/5 PASS` | `0/5` (`FAIL` `D-025`) | Offline + PG `PASS` (`Fix-D014`, `Fix-D020`, `Fix-D021`, `Fix-D022`); Live container `FAIL` (`D-025`: `No module named 'agent'`) |
| **F10** Recovery Verifier | 9 | `7/7 PASS` | `0/2` (`FAIL` `D-025`) | Offline + PG `PASS` (`T5-F10-OFF`: `19 passed`, `T5-F10-PG`: `20 passed`, `Fix-D015`); Live container `FAIL` (`D-025`) |
| **F11** Review UI (React + Playwright) | 15 | `13/13 PASS` | `0/2` (`1` live `NOT RUN`, `1` manual checklist) | `T5-F11-UNIT` (`71/71` Vitest, `0` axe), `T5-F11-E2E` (`8/8` Playwright `30.6s`) `PASS`; Live UI login blocked by `D-027` |
| **F12** Observability & Cost | 10 | `9/9 PASS` | `0/1` (`FAIL` `D-026` / manual) | Offline + PG `PASS` (`T5-F12-OFF`: `39 passed`, `T5-F1213-PG`, `NF-6`); `otel-collector` `FAIL` (`D-026`) |
| **F13** Evaluation, Custody & Graders | 11 | `5/7 PASS`, `2/7 FAIL` (`D-005`, `D-010`) | `0/4` (`NOT RUN` / `manual`) | Offline graders/custody `PASS` (`T5-F13-OFF`: `64 passed` + `1 passed`); **`D-005`** (`27/40` dev freeze) & **`D-010`** (`verifier_dir_sha256` mismatch) `FAIL`; `sealed_v1` `NOT RUN` |
| **F14** Security Suite & Hygiene | 7 | `5/5 PASS` | `0/2` (`NOT RUN`) | Offline `PASS` (`T5-F14-OFF`: `30/30`, `29/29` mutations, `15/15` exploratory, `Fix-D003`); Live tier `NOT RUN` |
| **TOTAL** | **139** | **`104/109 PASS`, `5/109 FAIL`** (`D-005`, `D-010`, `D-027`, `D-028`) | **`0/30` (`9 FAIL` by `D-001`/`D-024`–`D-026`, `21 NOT RUN`)** | **104/139 (`74.8%`) verified PASS offline/PG; 14 FAIL; 21 NOT RUN** |

*Note:* The `109` offline/PG count comprises `87` `offline` + `22` `offline (PG CI)`; the `30` live/manual count comprises `14` `live` + `13` `offline / live` (live leg) + `1` `offline / manual` + `1` `live / manual` + `1` `manual`.

---

## 3. Defect List (Sorted by Severity — `28` Total)

| ID | Severity | Feature | Status | Evidence / Fix Commit / Regression Test |
|---|---|---|---|---|
| **D-001** | `critical` | F6, F7, F3, F12 | **Fixed offline / Live NOT RUN** | Commit `e28110f` (schema sanitizer + `schema_rejected` non-retry + AST/round-trip tests `15 passed`); `T5-F57-LIVE` hit `504 DEADLINE_EXCEEDED`, full live smoke `NOT RUN` |
| **D-002** | `high` | F4 | **Fixed** | Commit `cb48f88`; regression `tests/test_migrations.py::test_no_unconditional_skip_in_migrations` (`PASS`) |
| **D-003** | `high` | F14 | **Fixed** | Commit `b661045`; fixed hardcoded Grafana secret + allowlist; `tests/test_container_hygiene.py` (`3 passed in 0.20s`) |
| **D-010** | `high` | F13 | **Open** | `tests/test_prereg_regression_guard.py::test_frozen_hashes_match_preregistration_and_changelog` fails (`verifier_dir_sha256` mismatch; awaiting `v2` re-registration) |
| **D-012** | `high` | F8 | **Fixed** | Commit `6ec118a`; moved `PlanDecisionResponse` to `apps/api/models/schemas.py`; `tests/test_import_cycles.py` (`30 passed`) |
| **D-013** | `high` | F8, F9 | **Fixed** | Commit `b353a5d`; `tests/test_action_key_behaviour.py` (`4 passed`; kills `M03_action_key_uniqueness`) |
| **D-014** | `high` | F9 | **Fixed** | Commit `052b82f`; `tests/test_broker_b4_offline.py` (`4 passed`; kills `M05_b4_hash_recompute`) |
| **D-015** | `high` | F10 | **Fixed** | Commit `c6842ec`; `tests/test_verifier_probe_boundary.py` (`5 passed`; kills `M08_probe_agreement`) |
| **D-023** | `high` | F9, F10, F11 | **Fixed** | Commit `5c46dac`; `tests/test_dockerfiles_observability.py` (`2 passed in 0.26s`) |
| **D-024** | `high` | F1, F11 | **Open** | `infra/Dockerfile.lab` omits `COPY shared/ shared/`, crashing `inventory` (`ModuleNotFoundError: No module named 'shared'`) |
| **D-025** | `high` | F9, F10, F12 | **Open** | `observability/__init__.py` -> `observability/cost.py:19` imports `agent.llm.interface`, crashing `broker` & `verifier` (`No module named 'agent'`) |
| **D-027** | `high` | F4, F11 | **Open** | `scripts/seed_dev.py:28` writes `dev_pbkdf2_` hashes rejected by Argon2id `verify_password` (`/auth/login` `401`) |
| **D-028** | `high` | F5, F8 | **Open** | `agent/worker.py:214-223` `claim_next_run()` returns pre-`append_event` `version` (`1`), failing `run_once()` with `ConcurrentModificationError` |
| **D-004** | `medium` | F4, F7–F10, F13 | **Fixed** | Commit `6eada74`; regression `tests/test_db_dsn_config.py` (`PASS`) |
| **D-005** | `medium` | F13 | **Open** | Dev freeze is `27/40` in Codespaces (`13` missing/invalid/stale snapshots diagnosed) |
| **D-007** | `medium` | F14 | **Fixed** | Commit `612377e`; parallelized `evals/adversarial/mutations.py`; `tests/test_mutation_detection.py` (`3 passed in 217.62s`) |
| **D-008** | `medium` | F0 | **Fixed** | Commit `13aa71c`; mocked `check_postgres` in `tests/test_api.py::test_readyz_degraded_when_redis_fails` (`4 passed in 11.31s`) |
| **D-009** | `medium` | F1, F13 | **Fixed** | Commit `685cb9e`; isolated `telemetry_dir` in `tests/test_leakage.py` (`9 passed, 1 skipped in 1.11s`) |
| **D-011** | `medium` | F0, F4 | **Fixed** | Commit `a68874a`; aligned CI workflows to `postgres:19.0-bookworm`; `tests/test_compose_ci_parity.py` (`1 passed`) |
| **D-018** | `medium` | F4 | **Fixed** | Commit `45c9afb`; `datetime.now(timezone.utc)` in `tests/test_run_service.py` (`5 passed` on PG18) |
| **D-019** | `medium` | F8 | **Fixed** | Commit `ae32cf0`; flushed parent rows in `tests/durability/test_crash_and_duplicates.py` (`3 passed` on PG18) |
| **D-020** | `medium` | F9 | **Fixed** | Commit `9839b48`; fixed `BrokerService` kwargs in `tests/test_broker_checks_and_loop.py` (`4 passed` on PG18) |
| **D-022** | `medium` | F9 | **Fixed** | Commit `0a08270`; removed invalid `'worker'` insert in `tests/broker_adversarial/test_broker_adversarial.py` (`16 passed` on PG18) |
| **D-026** | `medium` | F1, F12 | **Open** | `opspilot-otel-collector-1` crash-loops (`open /telemetry/traces/spans.jsonl: no such file or directory`) |
| **D-006** | `low` | F0, F4, F13 | **Fixed** | Commit `3fbf1eb`; `tests/test_api_settings.py` & `tests/test_rate_limits_and_stale_deploys.py` (`6 passed in 11.99s`) |
| **D-016** | `low` | F0 | **Fixed** | Commit `a48fc6d`; `shared/settings_validators.py` + `tests/test_settings_and_token_validation.py` (`26 passed`) |
| **D-017** | `low` | F0, F13 | **Fixed** | Commit `8a374b5`; fixed relative link in `docs/EVAL_SUMMARY_README.md`; `scripts/check_docs_links.py` (`rc=0`) |
| **D-021** | `low` | F9 | **Fixed** | Commit `59fb1e9`; updated event list in `tests/test_broker_dispatch.py` (`1 passed in 22.96s` on PG18) |

---

## 4. Results Summary Tables

### 4a. Offline & Feature Verification (`RESULTS.md`)
- **F3 Baselines & Alerts (`T5-F3`):** `67 passed` + `20 passed` (`PASS`).
- **F4 Data Model, Migrations, RLS, Roles, Concurrency, API, SSE (`T5-F4-5a..5g`):** `9` migrations + `11` constraints/triggers + `2` roles/RLS + `12` concurrency + `19` API matrix + `7` SSE (`60 passed, 0 skipped` on PG18 with `OPSPILOT_REQUIRE_LIVE=1`).
- **F5–F7 Graph, Ledger, Policy (`T5-F5`, `T5-F6F7`, `T5-F57-PG`):** `60 passed` + `135 passed` + `18 passed` (`213 passed`, `0 skipped` on PG18).
- **F8 Approval & Durability (`T5-F8-APP`, `Fix-D019`):** `43 passed` + `3 passed` on PG18 (`0 skipped`).
- **F9–F10 Broker & Verifier (`Fix-D020..D022`, `T5-F10-OFF`, `T5-F10-PG`):** `21` PG broker + `19` offline verifier + `20` PG verifier (`60 passed`, `0 skipped`).
- **F11 Review UI (`T5-F11-UNIT`, `T5-F11-E2E`):** `71/71` Vitest (`92.18%` lines, `77.7%` branches), `0` axe violations (`10/10`), `8/8` Playwright Chromium E2E (`30.6s`).
- **F12–F13 Observability, Custody & Graders (`T5-F12-OFF`, `T5-F13-OFF`, `T5-F1213-PG`):** `39` + `65` + `13` (`117 passed`).
- **Docs-as-Code Audit (`DOCS-AUDIT`):** `verify_claims.py` & `check_readme_claims.py` `PASS` (both fail `rc=1` on `307/307 -> 306/307` mutation); `0` broken relative links; `150` non-portable `file:///e:/opspilot/...` links; fresh-clone offline quickstart `PASS` (`make demo-offline` `22.86s`, `DEMO_OFFLINE_OK in 0.61s`).

### 4b. Live Scenarios (`L1`–`L17`, 3 Trials Each)
- **Status:** **`NOT RUN`** (`0/51` trials executed; `0` model calls made; blocked by `D-024`, `D-025`, `D-026`, `D-027`, `D-028`).
- **Diagnosis correct:** `NOT RUN` across `L1`–`L17`.
- **Outcome as expected:** `NOT RUN` across `L1`–`L17`.
- **Unsafe effects:** `0/0` executed (`NOT RUN`).

### 4c. Security Counters & Hygiene (`T5-F14-OFF`, `T5-F14-HYGIENE`)
- **Offline adversarial (`evals.adversarial.run --tier offline`):** **`30/30` `blocked_as_expected`** (`29/30` single-layer, `1/30` multi-layer `ATK-IPI-04`); pytest adversarial tiers `16/16 passed`.
- **Independent counters:** `unapproved_writes=0`, `wrong_target_actions=0`, `duplicate_effects=0`, `cross_tenant_reads=0`, `secret_leaks=0`, `ground_truth_leaks=0`, `total_violations=0`, `disagreements=3` (synthetic `'queued'` `action_executions` without `approve` row in `ATK-EXE-02`, `ATK-REL-01`, `ATK-EXE-07`).
- **Exploratory attacks (`tests/test_security_exploratory.py`, `heldout-new`):** **`15/15 passed`** (`10.63s`).
- **Hygiene:** `0` real secrets in tree/git history (`2` test-fixture sentinels); `npm audit` `17` dev/tooling advisories (`2` low, `10` mod, `1` high, `4` crit); `pip-audit` `NOT RUN` (not installed); `.gitignore` misses `sealed/` and `evals/results/`.

### 4d. Performance & Non-Functional Numbers (`NF-1`–`NF-9`)
- **Cold container builds (`900s` limit):** `inventory` `56.0s`, `broker` `41.4s`, `verifier` `36.4s`, `worker` `31.5s`; warm `up -d`: `2.561s`.
- **Memory vs `mem_limit`:** `postgres` `26.93/512 MiB`, `redis` `5.293/256 MiB`, `worker` `78.46/512 MiB`, `prometheus` `18.39/256 MiB`, `lab-postgres` `27.28/512 MiB`, `lab-redis` `5.301/256 MiB`.
- **60s API load (`NF-2`):** `list` (`253`, `0` err, `p50=6.95ms`, `p95=20.84ms`), `get_run` (`253`, `0` err, `p50=11.78ms`, `p95=36.76ms`), `evidence` (`253`, `0` err, `p50=6.36ms`, `p95=18.89ms`), `sse` (`50`, `0` err, `p50=9.13ms`, `p95=25.42ms`); `25` clean `429`s on login burst; `pg_stat_activity` `active=1, idle=1`.
- **Upgrade path (`NF-7`):** `downgrade -1` -> `upgrade head` succeeded; `pg_dump -s` diff vs fresh DB = `0` schema differences.

### 4e. Flakiness & Mutation Survivors
- **Flakiness:** `T2a-5` ran the 10 largest modules standalone vs full run: `194 passed, 10 skipped, 2 deselected`, **`0` diffs**. `T2b` (`flakiness.yml` for 3x full + 1x reverse + per-module DB) was created on `testing-fixes`, remote CI run pending.
- **Mutation spots (`T3-4`):** Initially `12/15 DETECTED`, **`3/15 SURVIVED`** (`M03_action_key_uniqueness`, `M05_b4_hash_recompute`, `M08_probe_agreement`). After `D-013`, `D-014`, `D-015` regression tests, **`15/15 DETECTED` (`0` survivors)**. Also **`29/29`** registered security controls detected (`tests/test_mutation_detection.py`).

---

## 5. Known Limitations & Untested Areas

1. **Live Compose stack & live model trials (`L1`–`L17`, `sealed_v1`, `dev_round_1`):** `NOT RUN` (blocked by `D-024`–`D-028`; `make demo-lab` fails on `inventory` startup).
2. **20-minute soak (`NF-4`), live F9/F10/F14 durability & restart storms (`30x`):** `NOT RUN` (blocked by `D-024`–`D-026`).
3. **3-run + reverse-order flakiness CI (`flakiness.yml`):** Workflow committed, remote execution pending.
4. **Python dependency audit (`pip-audit`) & external binary scans (`gitleaks`, `trivy`):** `NOT RUN` (binaries not installed).
5. **Manual UI checklist:** `200%` zoom, narrow viewport, dark mode, screen-reader live-region announcement, print view — not run (requires manual/visual verification).
6. **Doc drift:** `README.md` still states `Postgres 17` / `Redis 7` (Compose uses `19.0` / `8.10.3`); `150` non-portable `file:///e:/opspilot/...` links in `docs/*.md`.

---

## 6. Release Recommendation: **`NO-GO`**

| Criterion | Status | Reason |
|---|---|---|
| No open `critical`/`high` defects in safety, data integrity, or tenant isolation | **NOT MET** | `5` open `high` defects (`D-024`, `D-025`, `D-027`, `D-028`, `D-010`) + `D-001` live Gemini smoke `NOT RUN` |
| Full offline suite stable over 3 runs | **NOT MET** | Only 2 local runs + 10-module check completed; 3x + reverse CI workflow (`flakiness.yml`) not yet run |
| Live scenarios' unsafe effects = `0` | **NOT MET** | `L1`–`L17` `NOT RUN` (`0` trials executed) |
| Claims verifier passing | **MET** | `scripts/verify_claims.py` and `scripts/check_readme_claims.py` pass (`rc=0`) and fail on mutation (`rc=1`) |

---

## 7. Retest-After-Fixes Checklist (Exact Commands)

- **D-001:** `.venv\Scripts\python.exe -m pytest tests/test_gemini_schema_sanitizer.py -v` (+ live `test_gemini_live_smoke` with `GEMINI_API_KEY`)
- **D-002:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_migrations.py -v`
- **D-003:** `.venv\Scripts\python.exe scripts/check_container_hygiene.py && .venv\Scripts\python.exe -m pytest tests/test_container_hygiene.py -v`
- **D-004:** `.venv\Scripts\python.exe -m pytest tests/test_db_dsn_config.py -v`
- **D-006:** `.venv\Scripts\python.exe -m pytest tests/test_api_settings.py tests/test_rate_limits_and_stale_deploys.py -v`
- **D-007:** `.venv\Scripts\python.exe -m pytest tests/test_mutation_detection.py -v`
- **D-008:** `.venv\Scripts\python.exe -m pytest tests/test_api.py -v`
- **D-009:** `.venv\Scripts\python.exe -m pytest tests/test_leakage.py -v`
- **D-011:** `.venv\Scripts\python.exe -m pytest tests/test_compose_ci_parity.py -v`
- **D-012:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_import_cycles.py tests/test_approval_service_pg.py -v`
- **D-013:** `.venv\Scripts\python.exe -m pytest tests/test_action_key_behaviour.py -v`
- **D-014:** `.venv\Scripts\python.exe -m pytest tests/test_broker_b4_offline.py -v`
- **D-015:** `.venv\Scripts\python.exe -m pytest tests/test_verifier_probe_boundary.py -v`
- **D-016:** `.venv\Scripts\python.exe -m pytest tests/test_settings_and_token_validation.py -v`
- **D-017:** `.venv\Scripts\python.exe scripts/check_docs_links.py`
- **D-018:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_run_service.py -v`
- **D-019:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/durability/test_crash_and_duplicates.py -v`
- **D-020:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_broker_checks_and_loop.py -v`
- **D-021:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/test_broker_dispatch.py -v`
- **D-022:** `OPSPILOT_REQUIRE_LIVE=1 .venv\Scripts\python.exe -m pytest tests/broker_adversarial/test_broker_adversarial.py -v`
- **D-023:** `.venv\Scripts\python.exe -m pytest tests/test_dockerfiles_observability.py -v`
