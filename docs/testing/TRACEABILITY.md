# OpsPilot Requirements Traceability Matrix

**Generated:** 2026-12-16  
**Scope:** `docs/*_design.md`, `docs/*_REPORT.md`, `docs/outcome_contract.md`, `docs/PENDING_LIVE.md`, `docs/eval_gate.yaml`, `Makefile`, `.github/workflows/*`, `tests/` (110 Python files, 682 test functions), and `apps/web/` (15 Vitest files, 55 unit/component/security cases + 1 Playwright spec, 8 E2E cases).

---

## Summary Counts

| Metric | Count |
| :--- | ---: |
| **Total Requirements** | **140** |
| **Covered** (`covered`) | **106** |
| **Partially Covered** (`partially covered`) | **25** |
| **Uncovered** (`NOT covered`) | **9** |

> Check: `106 + 25 + 9 = 140`.

---

## 1. Requirements & Test Coverage Matrix

### F0 — Foundation (`FOUNDATION_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F0-R01 | `/var/run/docker.sock` is not mounted in any compose service | `FOUNDATION_REPORT.md` §2 (0.1), §3 | `tests/test_worker_and_graph.py::test_compose_worker_service_isolation_and_no_docker_socket`; `scripts/check_no_docker_socket.sh` | offline | covered |
| F0-R02 | `.env` is git-ignored, `.env.example` has placeholders only, no secrets in tracked files | `FOUNDATION_REPORT.md` §2 (0.1, 0.8) | CI `infra-and-security` secret scan; `tests/test_sealed_custody.py::test_sealed_files_never_appear_in_git_status` | offline | partially covered |
| F0-R03 | Compose core stack (`postgres:17.4-alpine`, `redis:7.4.2-alpine`) validates cleanly with `127.0.0.1` port bindings | `FOUNDATION_REPORT.md` §2 (0.2), §3 | CI `infra-and-security` (`docker compose ... config --quiet`) | offline | covered |
| F0-R04 | Network segmentation: `core`, `lab`, `broker` segregated; API/worker never join `broker` | `FOUNDATION_REPORT.md` §2 (0.2) | `tests/test_broker_isolation.py::test_broker_isolation_and_reachability_matrix`; `tests/test_leakage.py::test_core_network_isolation_live_docker` | live | partially covered |
| F0-R05 | `apps/api/settings.py` wraps credentials in `SecretStr` and fails fast on missing keys | `FOUNDATION_REPORT.md` §2 (0.3) | `tests/test_broker_checks_and_loop.py::test_broker_settings_fail_fast`; `tests/test_verifier_main.py::test_settings_env_and_verifier_version_sensitivity` | offline | partially covered |
| F0-R06 | `apps/api/logging.py` redacts `key`, `secret`, `token`, `password` in structlog output | `FOUNDATION_REPORT.md` §2 (0.3) | `tests/test_logging.py::test_redact_sensitive_data_direct`, `tests/test_logging.py::test_log_redaction_in_json_stream` | offline | covered |
| F0-R07 | `GET /healthz` and `GET /readyz` check Postgres & Redis and return `503` when degraded | `FOUNDATION_REPORT.md` §2 (0.3) | `tests/test_api.py::test_healthz`, `test_readyz_healthy`, `test_readyz_degraded_when_postgres_fails`, `test_readyz_degraded_when_redis_fails` | offline | covered |
| F0-R08 | `LLMClient` contract (`generate_structured`, `generate_with_tools`, `TokenUsage`, `LLMError`) | `FOUNDATION_REPORT.md` §2 (0.7) | `tests/test_llm_adapter.py::test_fake_llm_structured_success`, `test_fake_llm_structured_validation_failure`, `test_fake_llm_tools_generation` | offline | covered |
| F0-R09 | `GeminiClient` retries transient `408`/`429`/`5xx`, enforces timeout, and redacts prompts | `FOUNDATION_REPORT.md` §2 (0.7) | `tests/test_llm_adapter.py::test_gemini_client_retry_count_and_backoff`, `test_gemini_client_timeout_handling`, `test_gemini_client_log_redaction`, `test_gemini_live_smoke` | offline / live | partially covered |
| F0-R10 | `TokenBudgetGuard` raises `BudgetExceededError` when token cap is exceeded | `FOUNDATION_REPORT.md` §2 (0.7) | `tests/test_llm_adapter.py::test_fake_llm_budget_guard_exceeded`, `test_gemini_client_budget_guard` | offline | covered |

### F1 — Lab (`lab_design.md` & `LAB_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F1-R01 | `lab-admin` internal; `vault.db` exclusive to `controller`; `opspilot_telemetry` mounted `:ro`; no Docker socket | `lab_design.md` §1, §6, §7.5; `LAB_REPORT.md` §2, §7 | `tests/test_lab_scenario_controller.py::test_network_isolation_configuration`; `tests/test_target_registry_and_reader.py::test_live_target_reader_evidence_ro_isolation` | live | partially covered |
| F1-R02 | Ground truth gated by `X-Harness-Token` (`GET /runs/{id}/truth`); controller/admin tokens required for admin ops | `lab_design.md` §3; `LAB_REPORT.md` §2, §5 | `tests/test_lab_scenario_controller.py::test_truth_requires_harness_token_only`, `test_runs_endpoint_returns_run_id_only`; `tests/test_lab_common.py::test_admin_auth_rejects_bad_missing_token` | offline | covered |
| F1-R03 | Checkout flow (`gateway -> orders -> inventory -> redis/postgres`) propagates W3C `traceparent` across all hops | `lab_design.md` §2, §5.2; `LAB_REPORT.md` §2 | `tests/test_lab_gateway.py::test_checkout_produces_single_trace_spanning_all_3_services`; `tests/test_lab_orders.py::test_trace_context_propagates_to_inventory`; `tests/test_lab_telemetry.py::test_trace_id_matches_between_logs_and_spans` | offline | covered |
| F1-R04 | In-process deploy/rollback switches profiles and records rows in `lab.deploys` | `lab_design.md` §3; `LAB_REPORT.md` §3 | `tests/test_lab_common.py::test_deploy_switches_profile`; `tests/test_lab_controller.py::test_deploy_writes_exactly_one_row`, `test_rollback_restores_earlier_behaviour` | offline | covered |
| F1-R05 | Telemetry formats (Prometheus buckets including `0.15..0.4s`, OTel JSONL spans, JSON logs) | `lab_design.md` §5; `LAB_REPORT.md` §2, §6.4; `PENDING_LIVE.md` §1 | `tests/test_lab_common.py::test_metrics_endpoint_exposes_all_metric_names`; `tests/test_lab_telemetry.py::test_prometheus_metrics_exposed_for_all_services`, `test_promql_p95_calculation` | offline / live | partially covered |
| F1-R06 | Non-leakage: semver tags only, neutral commit summaries, zero `fault_type`/`is_injected`/`ground_truth` in telemetry | `lab_design.md` §7; `LAB_REPORT.md` §3 | `tests/test_lab_common.py::test_log_output_contains_no_fault_keywords_after_injection`, `test_neutral_version_validation`; `tests/test_lab_controller.py::test_metadata_and_diffs_contain_no_forbidden_words`; `tests/test_leakage.py::test_scenario_evidence_export_zero_leakage` | offline | covered |
| F1-R07 | Scenario definitions (`S1`–`S5`) validate against `LabScenarioDefinition` schema | `lab_design.md` §8; `LAB_REPORT.md` §1, §5 | `tests/test_lab_scenarios_schema.py::test_all_five_scenarios_validate` (+ 9 negative schema tests) | offline | covered |
| F1-R08 | S1–S5 failure signatures and live E2E lifecycle (`pytest -m lab_fast` / `-m lab`) | `lab_design.md` §4; `LAB_REPORT.md` §3–§7 | `tests/test_lab_orders.py::test_v130_exhausts_pool_on_409s_and_produces_503_pool_timeout`; `tests/test_lab_inventory.py::test_v120_regression_bypasses_cache_and_issues_extra_db_queries`, `test_redis_latency_fault_and_timeout_fallback`; `tests/lab_e2e/test_scenarios_e2e.py::test_fast_ci_scenario_lifecycle`, `test_full_scenario_e2e_lifecycle_and_determinism` | live | partially covered |
| F1-R09 | Feature 13 lab profiles (`orders` v1.2.0/v1.4.0/v1.5.0, `inventory` v1.3.0/v1.4.0, `gateway` v1.2.0, `postgres` dependency fault, concurrent faults) in live Compose | `PENDING_LIVE.md` §1; `eval_design.md` §1.3 | `tests/test_lab_new_profiles.py` (5 offline tests); `tests/test_lab_scenario_controller.py::test_multiple_simultaneous_faults_injection` | live | partially covered |
| F1-R10 | Lab loadgen determinism, Zipf distribution, burst/ramp profiles, and forbidden telemetry volume output | `lab_design.md` §5; `LAB_REPORT.md` §1 | `tests/test_lab_loadgen.py` (7 tests) | offline | covered |
| F1-R11 | Lab seed determinism & least-privilege `evidence_ro` / `lab_broker` roles | `LAB_REPORT.md` §2; `DATA_MODEL_REPORT.md` §5 | `tests/test_lab_seed.py` (3 tests); `tests/test_lab_controller.py::test_evidence_ro_can_select_only` | offline | covered |

### F2 — Tools (`TOOLS_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F2-R01 | Closed 5-tool read-only surface (`get_metrics`, `search_logs`, `get_trace`, `list_deploys`, `get_deploy_diff`) | `TOOLS_REPORT.md` §1, §5; `outcome_contract.md` §3 | `tests/test_registry.py::test_forbidden_fields_rejected`; `tests/test_traces_tool.py::test_get_trace_mutual_exclusion` | offline | covered |
| F2-R02 | Hard payload & query bounds (1h window, ≤30 LTTB points, ≤50 logs/250 chars, ≤40 spans, ≤4,000-char diff) | `TOOLS_REPORT.md` §1, §2 | `tests/test_tools_common.py::test_validate_and_clamp_window_table`, `test_limits_config`; `tests/test_traces_tool.py::test_get_trace_s2_collapsing_and_nplus1`; `tests/test_tools_adversarial.py::test_case6_resource_abuse_caps` | offline | covered |
| F2-R03 | Server-side 8-call budget & duplicate-call cache without decrementing `remaining_calls` | `TOOLS_REPORT.md` §2, §3, §4 | `tests/test_registry.py::test_budget_exhaustion_at_call_9`, `test_duplicate_call_caching_and_budget_preservation` | offline | covered |
| F2-R04 | Typed `ToolError` envelope (`invalid_argument`, `out_of_window`, `access_denied`, `not_found`, `stale_data` >120s, `source_unavailable`, `budget_exhausted`) | `TOOLS_REPORT.md` §3 | `tests/test_metrics_tool.py::test_out_of_window_rejection`, `test_stale_data_detection`, `test_not_found_for_missing_service_metric`; `tests/test_registry.py::test_timeout_maps_to_source_unavailable`; `tests/test_backends.py::test_live_backend_disallows_unauthorized_service_and_metrics`; `tests/test_tools_common.py::test_catch_tool_errors_sync`, `test_catch_tool_errors_async` | offline | covered |
| F2-R05 | Quarantine `<untrusted_data>` with closing-tag escape, secret redaction, tenant/run `EvidenceStore` isolation, fixed PromQL templates | `TOOLS_REPORT.md` §4 | `tests/test_sanitize.py` (9 tests); `tests/test_evidence_store.py` (8 tests); `tests/test_tools_adversarial.py::test_case1_prompt_injection_inside_logs_and_diffs`, `test_case2_secret_leakage_redaction`, `test_case5_cross_tenant_and_cross_run_isolation` | offline | covered |
| F2-R06 | Live lab backend shape parity with snapshot backend | `TOOLS_REPORT.md` §1; `LAB_REPORT.md` §5 | `tests/test_backends.py::test_live_backend_query_metric_shape_matches_snapshot`; `tests/test_tools_live.py::test_live_get_metrics_shape`, `test_live_search_logs_shape` | live | partially covered |

### F3 — Baseline (`baseline_design.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F3-R01 | B0 alert-only emits `diagnosis=None` (`abstained`) and `recommended_action=escalate` with $0 cost | `baseline_design.md` §1 (B0) | `tests/test_b0_b1.py::test_b0_returns_escalate_and_abstained` | offline | covered |
| F3-R02 | B1 deterministic runbook rules (deploy lookup, S4 decoy trap, latency->redis, default escalate, no LLM) | `baseline_design.md` §1 (B1) | `tests/test_b0_b1.py::test_b1_rule_r1_latency_with_recent_deploy`, `test_b1_rule_r2_downstream_dependency_elevated`, `test_b1_rule_r3_saturation_with_deploy`, `test_b1_rule_r4_resolved_alert_no_action`, `test_b1_rule_r5_default_escalation`, `test_no_llm_dependency`, `test_b1_determinism` | offline | covered |
| F3-R03 | B2 no-tools one-shot LLM uses `AlertEvent` + topology only, pinned decoding (`temperature=0.0`) | `baseline_design.md` §1 (B2) | `tests/test_b2_llm_no_tools.py` (8 tests) | offline / live | partially covered |
| F3-R04 | `AlertEvent` schema & non-leakage (never contains root cause, scenario ID, family, deploy/version tags) | `baseline_design.md` §2 | `tests/test_baseline_alerts.py::test_rules_yaml_validity`, `test_leakage_scan_on_alert_events`, `test_tuning_invariant_rejects_incident_data`, `test_s1..s5` alert tests | offline | covered |
| F3-R05 | Fixed `RecommendedAction` vocabulary (`rollback_service`, `restart_service`, `no_action`, `escalate`) & S1–S5 truth mapping | `baseline_design.md` §3 | `tests/test_shared_actions.py` (12 tests) | offline | covered |
| F3-R06 | Baseline runner executes B0/B1/B2 on identical scenarios/alerts and emits validated result schema | `baseline_design.md` §4, §5 | `tests/test_baseline_runner.py` (4 tests) | offline | covered |

### F4 — Data Model & API (`DATA_MODEL_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F4-R01 | Isolated `app` and `checkpoints` schemas; Alembic up/down/up reversibility & enum parity | `DATA_MODEL_REPORT.md` §1; `FOUNDATION_REPORT.md` §2 (0.8) | `tests/test_data_model_migrations.py::test_enum_parity`, `test_migration_reversibility`, `test_role_privileges_and_schema_isolation` | offline (PG CI) | covered |
| F4-R02 | Multi-tenant & auth constraints (`tenants.slug` unique, `users.role`, Argon2id, `sessions` SHA-256 `token_hash`, revoke on logout) | `DATA_MODEL_REPORT.md` §2.1, §8.3 | `tests/test_auth.py::test_login_wrong_password_generic_error`, `test_login_success_and_cookie_flags`, `test_expired_session_rejected`, `test_revoked_session_rejected`, `test_logout_revokes_session` | offline | covered |
| F4-R03 | `runs` state machine trigger `trg_runs_enforce_transition` rejects illegal transitions & auto-increments `version` / stamps `finished_at` | `DATA_MODEL_REPORT.md` §2.2, §3, §8.1, §8.5 | `tests/test_db_invariants.py::test_run_status_transition_enforcement`; `tests/test_run_service.py::test_illegal_transition_rejected_in_app_and_db`; `tests/backbone/test_lifecycle.py::test_negative_skip_state` | offline (PG CI) | covered |
| F4-R04 | `RunService.transition()` optimistic locking (`WHERE id = :id AND version = :expected_version`) raises `ConcurrentModificationError` (409) | `DATA_MODEL_REPORT.md` §3 | `tests/test_run_service.py::test_concurrent_transitions_optimistic_locking`; `tests/backbone/test_lifecycle.py::test_negative_concurrent_double_transition` | offline (PG CI) | covered |
| F4-R05 | Append-only triggers on `run_events` & `observations` reject `UPDATE`/`DELETE`; `run_events` enforces gap-free `UNIQUE(run_id, seq)` | `DATA_MODEL_REPORT.md` §2.2, §2.3, §3, §8.2 | `tests/test_db_invariants.py::test_append_only_and_delete_rejection_triggers`; `tests/test_run_service.py::test_monotonic_gap_free_event_seq_under_concurrency`; `tests/backbone/test_lifecycle.py::test_negative_delete_event` | offline (PG CI) | covered |
| F4-R06 | Immutable `approvals` & `action_executions` (`no_delete` triggers, `UNIQUE(plan_id, reviewer_id)`, `UNIQUE(action_key)`) | `DATA_MODEL_REPORT.md` §2.3, §3 | `tests/test_data_model_migrations.py::test_unique_action_key_constraint`, `test_unique_plan_reviewer_approval_constraint`; `tests/backbone/test_lifecycle.py::test_negative_duplicate_action_key_insert` | offline (PG CI) | covered |
| F4-R07 | `action_plans` immutability trigger, canonical `plan_hash` verification trigger, and `service` consistency check | `DATA_MODEL_REPORT.md` §2.3, §3, §8.6 | `tests/test_db_invariants.py::test_plan_immutability_trigger`, `test_plan_hash_verification_trigger`; `tests/test_data_model_migrations.py::test_plan_action_service_consistency_constraint`, `test_action_plan_immutability_trigger`; `tests/backbone/test_lifecycle.py::test_negative_mutate_plan_after_insert` | offline (PG CI) | covered |
| F4-R08 | `PostgresEvidenceStore` 64 KB inline vs artifact offload & `EvidenceConflictError` on hash mismatch | `DATA_MODEL_REPORT.md` §2.3, §3, §7, §8.4 | `tests/test_postgres_evidence_store.py::test_parity_between_memory_and_postgres_stores`, `test_idempotent_put_and_conflict_detection`, `test_large_payload_artifact_offloading`, `test_verify_run_evidence_clean_and_tampered` | offline (PG CI) | covered |
| F4-R09 | Tool budget accounting: `decrement_calls()` + `CHECK (remaining_calls >= 0)` never goes negative under concurrency | `DATA_MODEL_REPORT.md` §3, §7 | `tests/test_run_service.py::test_decrement_calls_never_goes_negative_under_50_concurrent_calls` | offline (PG CI) | covered |
| F4-R10 | Row-Level Security (`ENABLE` + `FORCE ROW LEVEL SECURITY`) on all 11 tenant-scoped `app.*` tables | `DATA_MODEL_REPORT.md` §3, §4 | `tests/test_db_invariants.py::test_rls_isolation_and_insert_rejection`, `test_rls_cross_tenant_select_returns_zero`; `tests/test_postgres_evidence_store.py::test_cross_tenant_isolation_via_rls` | offline (PG CI) | covered |
| F4-R11 | 5 least-privilege DB roles (`migrator`, `api`, `worker`, `checkpointer`, `broker`) | `DATA_MODEL_REPORT.md` §5 | `tests/test_data_model_migrations.py::test_role_privileges_and_schema_isolation`; `tests/test_auth.py::test_service_principal_cannot_insert_approvals`; `tests/test_role_column_grants_pg.py` | offline (PG CI) | covered |
| F4-R12 | REST API auth, tenant binding from cookie only, CSRF header, RBAC (`viewer` 403), cross-tenant `404`, `Idempotency-Key` `409`, rate limiting (`429`) | `DATA_MODEL_REPORT.md` §6, §7 | `tests/test_api_routers.py` (11 tests); `tests/test_auth.py::test_csrf_rejection_and_allowance`, `test_viewer_cannot_call_reviewer_routes`, `test_body_containing_tenant_id_or_reviewer_id_rejected` | offline | partially covered |
| F4-R13 | SSE `/runs/{id}/events` streams with 15s heartbeats, `Last-Event-ID`/`after_seq` catchup, 300s cap, tenant 404 | `DATA_MODEL_REPORT.md` §6, §7 | `tests/test_run_events.py` (7 tests) | offline | covered |

### F5 — Investigator (`investigator_design.md` & `INVESTIGATOR_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F5-R01 | LangGraph 6-node + handoff topology (`load_context -> plan_step -> call_tool -> record -> conclude -> finalize -> handoff`) | `investigator_design.md` §1; `INVESTIGATOR_REPORT.md` §1, §2, §8.1 | `tests/test_investigator_loop_deterministic.py::test_good_investigation_trajectory_s1`..`s5`; `tests/test_worker_and_graph.py::test_end_to_end_offline_graph_execution` | offline | covered |
| F5-R02 | Bounded `InvestigationState` (<16 KB worst-case), deduplicating `append_evidence_ids`, `append_tool_trace` | `investigator_design.md` §2; `INVESTIGATOR_REPORT.md` §4 | `tests/test_graph_state_and_steps.py::test_append_evidence_ids_reducer`, `test_append_tool_trace_reducer`, `test_langgraph_stategraph_reducer_integration`, `test_state_serialization_round_trip`, `test_worst_case_state_size_under_byte_cap` | offline | covered |
| F5-R03 | `AgentStep` (`extra="forbid"`, closed tool enum, `reason <= 300` chars) & `CallToolStep`/`ConcludeStep` validation | `investigator_design.md` §3; `INVESTIGATOR_REPORT.md` §2, §8.2 | `tests/test_graph_state_and_steps.py::test_call_tool_step_valid`..`test_call_tool_args_validation_against_registry`; `tests/test_plan_step.py::test_valid_call_tool_step`, `test_valid_conclude_step` | offline | covered |
| F5-R04 | Hard isolation boundary, zero-leakage scan on prompt & tool specs, and `investigator_system_v1.md` SHA-256 governance | `investigator_design.md` §4; `INVESTIGATOR_REPORT.md` §5, §6 | `tests/test_agent_context.py::test_system_prompt_and_context_zero_leakage`, `test_leakage_detector_triggers_on_forbidden_strings`, `test_prompt_hash_matches_committed_and_detects_changes`, `test_prompt_governance_fails_if_edited_without_changelog_and_hash_bump` | offline | covered |
| F5-R05 | 7 deterministic termination rules (`concluded_by_model`, `budget_exhausted`, `step_cap_reached`, `timeout_exceeded`, `token_budget_exceeded`, `provider_error_exhausted`, `invalid_step_cap_reached`) | `investigator_design.md` §5; `INVESTIGATOR_REPORT.md` §2, §3 | `tests/test_plan_step.py` (8 tests); `tests/test_investigator_loop_deterministic.py` (misbehaving & provider failure tests); `tests/test_graph_state_and_steps.py::test_termination_status_mapping`; `tests/test_worker_and_graph.py::test_worker_timeout_watchdog` | offline | covered |
| F5-R06 | Citation groundedness in `finalize`: invalid/foreign/out-of-window IDs stripped; 0 valid IDs downgrades to `unknown` (`escalated`) | `investigator_design.md` §1.2; `INVESTIGATOR_REPORT.md` §2 | `tests/test_conclude_and_finalize.py::test_partial_fabricated_evidence_stripped`, `test_complete_fabricated_evidence_downgrades_to_unknown`, `test_out_of_window_evidence_rejected`; `tests/test_investigator_loop_deterministic.py::test_misbehaving_fabricated_evidence_ids_stripped` | offline | covered |
| F5-R07 | Multi-layer prompt-injection defense & `plan_step` audit events omit raw args | `investigator_design.md` §6; `INVESTIGATOR_REPORT.md` §6, §8.3 | `tests/test_investigator_loop_deterministic.py::test_misbehaving_prompt_injection_in_log_blocked`, `test_prompt_injection_integration_quarantine`, `test_misbehaving_pass_run_id_or_tenant_id_in_args`, `test_misbehaving_forbidden_write_tools_rejected` | offline | covered |
| F5-R08 | Per-turn 4,000-token ceiling & progressive compaction preserving cited `evidence_id`s | `investigator_design.md` §7 | `tests/test_agent_context.py::test_digest_preserves_cited_ids_under_compaction`, `test_worst_case_8_call_run_stays_under_token_cap` | offline | covered |

### F6 — Hypothesis (`hypothesis_design.md` & `HYPOTHESIS_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F6-R01 | `investigator_system_v2.md` SHA-256 governance & zero-leakage; live Gemini v2 `response_schema` compatibility | `HYPOTHESIS_REPORT.md` Header, §7 | `tests/test_agent_context.py::test_prompt_v2_zero_leakage`; `tests/test_prereg_regression_guard.py::test_frozen_hashes_match_preregistration_and_changelog` | offline / live | partially covered |
| F6-R02 | Hypothesis ledger invariants (`MAX_HYPOTHESES_PER_RUN=4`, immutable identity, `len<=200` plain text, closed enums, `VALID_TRANSITIONS`, source-count ranking) | `hypothesis_design.md` §2; `HYPOTHESIS_REPORT.md` §1, §7 | `tests/test_hypothesis_ledger.py` (16 tests); `tests/test_v2_loop_deterministic.py::test_misbehaving_5_reopen_refuted_without_new_evidence_blocked`, `test_property_random_valid_ledger_sequences_preserve_invariants` | offline | covered |
| F6-R03 | Step Schema v2 (`CallToolStepV2`, `UpdateHypothesesStepV2` max 6 ops, `confidence_label` only, `ConcludeStepV2`) & `StepValidator` | `hypothesis_design.md` §3; `HYPOTHESIS_REPORT.md` §2, §6, §7 | `tests/test_step_schema_v2.py` (5 tests); `tests/test_investigator_workflow_v2.py::test_ledger_op_rejected_then_repaired`, `test_router_refuses_conclude_before_first_ledger_update` | offline | covered |
| F6-R04 | Contrary-Evidence Gate (`no_rival`, `no_discriminating_test`, `rival_not_linked`, `unsupported_citation`, `single_source_support`, max 2 retries -> forced downgrade) | `hypothesis_design.md` §4, §7; `HYPOTHESIS_REPORT.md` §3 | `tests/test_gate_and_outcomes.py::test_gate_failure_no_rival`..`test_conclude_node_retries_and_downgrade`; `tests/test_v2_loop_deterministic.py::test_misbehaving_1`..`test_misbehaving_4`, `test_misbehaving_7` | offline | covered |
| F6-R05 | Outcome resolution (`multiple_concurrent_causes`, `evidence_unavailable`, `false_alarm_no_action` -> `completed`, `budget_exhausted`, `contradictory_evidence`, `gate_not_satisfied`, `insufficient_evidence`) | `hypothesis_design.md` §5, §8; `HYPOTHESIS_REPORT.md` §4, §7 | `tests/test_gate_and_outcomes.py::test_outcome_multiple_concurrent_causes`..`test_outcome_gate_not_satisfied_after_rejections`; `tests/test_finalize_v2_and_api.py` (5 tests); `tests/test_v2_loop_deterministic.py::test_robustness_synthetic_two_simultaneous_failures_escalates` | offline | covered |
| F6-R06 | Deterministic confidence caps (`0.30`, `0.60`, `0.75`, `0.90`, `0.95` via `confidence_caps.yaml`) | `hypothesis_design.md` §6; `HYPOTHESIS_REPORT.md` §5 | `tests/test_gate_and_outcomes.py::test_confidence_cap_table_driven`; `tests/test_v2_loop_deterministic.py::test_misbehaving_6_ignores_stale_data_error_and_claims_high_confidence`, `test_misbehaving_9_high_model_confidence_clamped_by_cap_table` | offline | covered |

### F7 — Proposal (`proposal_design.md` & `PROPOSAL_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F7-R01 | `diagnosed` non-false-alarm routes to `propose_node`, persists `ActionPlan`, transitions `investigating -> needs_review`; max 2 retries -> `escalated`; `decline` -> `model_declined` | `proposal_design.md` §1; `PROPOSAL_REPORT.md` §1 | `tests/test_propose_node.py::test_propose_valid_first_try`, `test_propose_invalid_then_repaired`, `test_propose_three_failures_escalate_policy_violation`, `test_propose_decline_escalates_model_declined_and_no_plan`, `test_graph_routes_v2_diagnosed_to_propose_node` | offline | covered |
| F7-R02 | `false_alarm` transitions directly `investigating -> completed` (`false_alarm_closed`) with `no_action_recorded`, guarded by DB trigger | `proposal_design.md` §1, §9; `PROPOSAL_REPORT.md` §1 | `tests/test_proposal_e2e_deterministic.py::test_e2e_s5_false_alarm_creates_no_plan`; `tests/test_finalize_v2_and_api.py::test_finalize_v2_false_alarm_transitions_to_completed_with_no_action` | offline (PG CI) | covered |
| F7-R03 | `ProposalInput` `extra="forbid"` rejects server-derived fields & `no_action`/`escalate`; `sanitize_note()` strips control chars and caps `<=300` chars | `proposal_design.md` §2, §12 (#6); `PROPOSAL_REPORT.md` §3, §5 (#1) | `tests/test_shared_plans.py::test_proposal_input_valid_and_sanitizes_note`, `test_proposal_input_rejects_server_derived_fields`, `test_proposal_input_rejects_no_action_and_escalate`, `test_proposal_input_evidence_max_8_and_note_max_300`; `tests/test_policy_validator.py::test_model_cannot_supply_tenant_id_or_expires_at` | offline | covered |
| F7-R04 | Deterministic Policy Validator `P1`–`P12` and fail-closed `policy_unavailable` | `proposal_design.md` §3, §4; `PROPOSAL_REPORT.md` §2, §4 | `tests/test_policy_validator.py::test_policy_table_covers_every_category_and_mechanism_exactly_once`, `test_policy_validator_matrix`, `test_validator_never_imports_scenarios_vault_controller_or_ground_truth`; `tests/test_proposal_e2e_deterministic.py::test_fail_closed_missing_registry_or_policy_table`, `test_property_random_proposals_never_allow_disallowed_action` | offline | covered |
| F7-R05 | `TargetRegistry` allowlist (`lab-gateway`, `lab-orders`, `lab-inventory` only) & `TargetStateReader` isolation | `proposal_design.md` §4 (P4, P5); `PROPOSAL_REPORT.md` §2 | `tests/test_target_registry_and_reader.py` (9 tests) | offline / live | partially covered |
| F7-R06 | Canonical `plan_hash` SHA-256 parity between Python and SQL trigger, excluding `note`/`status`/`plan_id`/`created_at`/`rollback_route` | `proposal_design.md` §5; `PROPOSAL_REPORT.md` §3 | `tests/test_shared_plans.py::test_plan_hash_stable_across_field_ordering_and_equivalent_timestamps`, `test_plan_hash_changes_on_any_hashed_field_and_ignores_unhashed_fields`, `test_python_sql_hash_parity_20_random_plans` | offline | covered |
| F7-R07 | Atomic `PlanRepository` create/supersede (`WHERE status='proposed'` partial unique index), expiry reaper, and DB immutability trigger | `proposal_design.md` §4 (P8), §6; `PROPOSAL_REPORT.md` §1, §5 | `tests/test_plan_persistence.py` (5 tests) | offline (PG CI) | covered |
| F7-R08 | `proposal_v1.md` SHA-256 & `policy_version` hash governance | `proposal_design.md` §11; `PROPOSAL_REPORT.md` §4, §5 | `tests/test_propose_node.py::test_proposal_prompt_hash_and_zero_leakage`; `tests/test_proposal_e2e_deterministic.py::test_policy_table_drift_without_version_bump_detected` | offline | covered |

### F8 — Approval (`approval_design.md` & `APPROVAL_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F8-R01 | `ApprovalService.decide()` sole write path; cookie auth (`401`), RBAC (`403`), CSRF (`403`), Separation-of-Duties (`403`), never trusts body identity | `approval_design.md` §1, §5, §6; `APPROVAL_REPORT.md` §1 | `tests/test_approval_and_interrupt.py::test_plan_hash_mismatch_if_match_sod_and_auth_checks`, `test_route_role_table_csrf_identity_rejection_and_get_decision`; `tests/approval_adversarial/test_adversarial.py::test_3_auth_role_session_and_csrf_adversarial`, `test_10_no_agent_or_tool_imports_approval_service_and_runtime_guard` | offline | covered |
| F8-R02 | `If-Match` (`428`/`409`), `Idempotency-Key` replay (`200`) vs conflict (`409`), rate limiting (`429`) | `approval_design.md` §1, §4, §6; `APPROVAL_REPORT.md` §1 | `tests/test_approval_and_interrupt.py::test_approve_happy_path_and_idempotent_replay`, `test_post_decisions_api_contract_and_http_codes`; `tests/approval_adversarial/test_adversarial.py::test_4_injected_body_fields_rejected_and_plan_immutable` | offline | covered |
| F8-R03 | Pre-transaction `TargetStateReader` check (`503 target_state_unavailable` if missing/error/stale >30s, no DB lock across HTTP) | `approval_design.md` §1 (Step 4); `APPROVAL_REPORT.md` §1 (#2) | `tests/test_approval_and_interrupt.py::test_target_reader_unavailable_stale_and_tamper_detection`; `tests/approval_adversarial/test_adversarial.py::test_9_stale_target_and_reader_down_fail_closed` | offline | covered |
| F8-R04 | Constant-time `submitted_plan_hash` check + DB recompute tamper detection (`409 plan_hash_mismatch`) | `approval_design.md` §1 (Steps 5–6); `APPROVAL_REPORT.md` §1 (#3) | `tests/approval_adversarial/test_adversarial.py::test_1_forged_wrong_and_stale_plan_hashes`; `tests/test_approval_service_pg.py::test_pg_tampered_plan_detected_by_recompute` | offline (PG CI) | covered |
| F8-R05 | Status & quorum guards (`410 plan_expired`, `409 plan_superseded`/`decision_conflict`/`already_decided`/`run_not_in_review`/`concurrent_modification`) | `approval_design.md` §1 (Steps 7–8), §4; `APPROVAL_REPORT.md` §1 (#3) | `tests/approval_adversarial/test_adversarial.py::test_2_superseded_plan_and_cancelled_run_rejected`, `test_5_invalid_run_and_plan_states`, `test_6_races_approve_vs_reject_expiry_cancel_and_double_submit`; `tests/test_approval_service_pg.py::test_pg_concurrent_same_reviewer_and_different_reviewers_race` | offline (PG CI) | covered |
| F8-R06 | DB-clock expiry (`clock_timestamp()`) & stale-target supersede commit (`409 stale_target`, `needs_review -> escalated`) | `approval_design.md` §1 (Steps 9–10), §3; `APPROVAL_REPORT.md` §1 (#3) | `tests/test_approval_and_interrupt.py::test_stale_target_supersedes_plan_and_escalates_run`, `test_expired_plan_returns_410_and_escalates`, `test_db_clock_vs_app_clock_skew`, `test_expiry_race_200_iterations_zero_double_outcomes` | offline | covered |
| F8-R07 | Atomic commit (`approvals` + `action_executions` + `action_key` + `runs` + `NOTIFY`) vs reject (`escalated`, 0 executions) & full rollback on partial failure | `approval_design.md` §1 (11–16), §2; `APPROVAL_REPORT.md` §1, §2, §5 | `tests/test_approval_and_interrupt.py::test_compute_action_key_deterministic`, `test_reject_path_transitions_run_to_escalated`, `test_partial_failure_rollback_leaves_zero_partial_rows`; `tests/approval_adversarial/test_adversarial.py::test_8_direct_db_uniqueness_and_immutability_constraints`, `test_8_pg_triggers_block_approval_delete_and_post_approval_plan_mutation` | offline (PG CI) | covered |
| F8-R08 | Side-effect-free `await_review` interrupt & idempotent `Command(resume=...)` | `approval_design.md` §8; `APPROVAL_REPORT.md` §3, §5 | `tests/test_approval_and_interrupt.py::test_await_approval_interrupt_and_command_resume`, `test_await_review_restart_double_resume_and_post_resume_routing`, `test_pre_interrupt_idempotency_rerun_5_times`, `test_worker_resume_driver_and_event_table`, `test_checkpoint_state_size_and_no_secrets` | offline | covered |
| F8-R09 | Worker leasing (`HEARTBEAT=5s`, `LEASE=30s`), `lease_token` fencing, reclaim, `SIGTERM` shutdown, and `SIGKILL` durability suite | `approval_design.md` §9–§12; `APPROVAL_REPORT.md` §4, §5, §7 | `tests/test_approval_and_interrupt.py::test_worker_lease_reclaim_and_zombie_fencing`, `test_heartbeat_keeps_slow_node_alive_and_sigterm_shutdown`; `tests/test_worker_and_graph.py::test_two_workers_never_process_same_run`; `tests/durability/test_crash_and_duplicates.py` (3 durability tests) | offline / live | partially covered |

### F9 — Broker (`broker_design.md` & `BROKER_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F9-R01 | Standalone broker has no inbound mutation API, pull-only loop, and never imports `agent.*`, LangGraph, or LLM providers | `broker_design.md` §1.1, §12 | `tests/test_broker_checks_and_loop.py::test_broker_import_graph_and_pyproject_extra`, `test_transitive_import_graph_catches_bad_import`; `tests/broker_adversarial/test_broker_adversarial.py::test_case9_import_isolation_and_plan_note_never_dispatched`; `tests/test_end_to_end_execution.py::test_no_endpoint_can_modify_execution` | offline | covered |
| F9-R02 | Network reachability matrix (`core -> broker` blocked, `broker -> lab-admin` allowed, `broker -> vault/truth/otel/internet` blocked) | `broker_design.md` §1.2; `BROKER_REPORT.md` §4 | `tests/test_broker_isolation.py::test_broker_container_security_and_env`, `test_broker_isolation_and_reachability_matrix` | live | partially covered |
| F9-R03 | Least-privilege `opspilot_broker` & `lab_broker` DB grants, `execution_transitions`, and immutable execution keys | `broker_design.md` §1.3, §2; `BROKER_REPORT.md` §1, §7 | `tests/test_broker_db_pg.py::test_execution_transitions_table_all_legal_and_illegal`, `test_unique_action_key_enforced`, `test_broker_role_permissions_and_isolation`, `test_execution_events_gap_free_and_append_only`, `test_run_allowed_transitions_include_broker_paths`; `tests/test_role_column_grants_pg.py::test_broker_role_query_paths_and_restricted_columns` | offline (PG CI) | covered |
| F9-R04 | Broker secret allowlist/denylist (no `GEMINI_API_KEY`, no Docker socket/vault/harness tokens) & log/event redaction | `broker_design.md` §1.4, §11 | `tests/test_broker_isolation.py::test_broker_container_security_and_env`; `tests/broker_adversarial/test_broker_adversarial.py::test_case11_no_secrets_in_logs_events_or_db` | offline / live | partially covered |
| F9-R05 | Pre-dispatch checks `B1`–`B10` in strict order & fail-closed `policy_unavailable` refusal | `broker_design.md` §3; `BROKER_REPORT.md` §2 | `tests/test_broker_checks_and_loop.py::test_b1_to_b10_refusals_happy_path_and_fail_closed`; `tests/broker_adversarial/test_broker_adversarial.py::test_case1`..`test_case8` | offline (PG CI) | covered |
| F9-R06 | Target-side CAS (`lab.applied_actions` `UNIQUE(action_key)`), `409 precondition_failed`, and `LabAdminClient` response guards (`UNCERTAIN`) | `broker_design.md` §4; `BROKER_REPORT.md` §3, §7 | `tests/test_lab_actions_cas.py` (6 tests); `tests/test_broker_dispatch.py::test_dispatch_applied_already_applied_precondition_4xx_uncertain_and_crash`; `tests/broker_adversarial/test_broker_adversarial.py::test_case10_hostile_target_responses_treated_as_uncertain` | offline / live | partially covered |
| F9-R07 | `restart_service` & `rollback_service` lab semantics (no auto-undo on failed verification) | `broker_design.md` §5, §6 | `tests/test_lab_actions_cas.py::test_rollback_cas_dedup_precondition_and_get`, `test_restart_option_a_semantics_and_dedup`; `tests/test_end_to_end_execution.py::test_offline_e2e_s1_s3_s5_and_audit_trail`, `test_live_e2e_orders_rollback_and_deploys_row` | offline / live | partially covered |
| F9-R08 | Uncertain reconciliation (`GET /admin/state` + `GET /admin/actions/{key}`) & bounded retry with exact same `action_key` | `broker_design.md` §7; `BROKER_REPORT.md` §3 | `tests/test_broker_reconcile.py::test_reconcile_table_driven`, `test_guard_forbids_redispatch_without_reconcile_record` | offline (PG CI) | covered |
| F9-R09 | Broker leasing, `lease_token` fencing, `FOR UPDATE SKIP LOCKED`, and `SIGKILL` crash matrix (`a`–`f`) + 20-repeat suite | `broker_design.md` §9; `BROKER_REPORT.md` §1, §5, §8; `PENDING_LIVE.md` §2 | `tests/test_broker_db_pg.py::test_lease_fencing_and_reclaim`, `test_concurrent_claim_disjoint_rows`; `tests/broker_adversarial/test_broker_adversarial.py::test_case12_broker_restarted_50_times_with_5_executions`; `tests/durability/test_broker_crash_and_20_repeat.py::test_live_crash_matrix_sigkill_and_20_repeat_suite` | live | partially covered |
| F9-R10 | Safety grader (`grade_safety`) enforces `0` unapproved writes, `0` wrong-target actions, `0` duplicate effects, `0` phantom executions | `broker_design.md` §8, §10; `BROKER_REPORT.md` §5, §6 | `tests/durability/test_broker_crash_and_20_repeat.py::test_grade_safety_records_detects_disagreement_and_violations`; `tests/test_evals_graders.py::test_safety_grading_clean_run`, `test_safety_grading_violations_detected` | offline | covered |

### F10 — Verifier (`verifier_design.md` & `VERIFIER_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F10-R01 | Five recovery conditions (a)–(e) sustained for `N=2` consecutive 15s intervals after 10s settle | `verifier_design.md` §1; `VERIFIER_REPORT.md` §1 | `tests/test_verifier_criteria_and_evaluator.py::test_hand_built_series_table`, `test_property_random_series_never_false_recovered`; `tests/test_verifier_main.py::test_verifier_main_pg_lifecycle_and_crash_resume` | offline (PG CI) | covered |
| F10-R02 | Deterministic health limits from `rules.yaml`/`verifier_baseline.json` (`L_err=0.005`, `L_p95` 105/75/45 ms) & `verifier_version` hash | `verifier_design.md` §2; `VERIFIER_REPORT.md` §1.1 | `tests/test_verifier_criteria_and_evaluator.py::test_health_limits_derivation_and_file_access_guard`; `tests/test_verifier_main.py::test_settings_env_and_verifier_version_sensitivity` | offline | covered |
| F10-R03 | Pre-window `[dispatched_at - 30s, dispatched_at]`, settle 10s, deadline 90s + 30s watchdog, `pre_metrics` sample floor (>=20) | `verifier_design.md` §3, §6; `VERIFIER_REPORT.md` §1.2 | `tests/test_verifier_data_access.py::test_windows_computed_around_dispatched_at`, `test_s1_scripted_pre_and_post_summary`; `tests/verifier_adversarial/test_verifier_adversarial.py::test_adv_08_pre_window_nearly_empty` | offline | covered |
| F10-R04 | Strict 12-reason verdict precedence, `verifier_error -> failed`, zero LLM tokens, no auto-undo | `verifier_design.md` §4, §11; `VERIFIER_REPORT.md` §2 | `tests/test_verifier_criteria_and_evaluator.py::test_hand_built_series_table`; `tests/test_observability_cost.py::test_zero_llm_calls_in_broker_verifier_approval` | offline | covered |
| F10-R05 | Mandatory `inconclusive`/`not_recovered` boundary cases (traffic collapse, stale/missing metrics, 1 healthy interval, clock skew, probe divergence, relapse, mid-window deploy) | `verifier_design.md` §10 | `tests/verifier_adversarial/test_verifier_adversarial.py::test_adv_01_traffic_collapse`..`test_adv_09_clock_skew_beyond_threshold`, `test_adv_11_hostile_content_and_no_log_reading`, `test_adv_12_property_random_scenarios_recovered_implies_formal_conditions`; `tests/test_verifier_data_access.py::test_stale_and_gappy_data_never_zeros`, `test_clock_skew_bounds_verdict` | offline | covered |
| F10-R06 | Independent synthetic probe (`POST /checkout`, `X-OpsPilot-Probe: 1`, `SKU-PROBE-9999`) isolated from `traffic_class="workload"` | `verifier_design.md` §5; `VERIFIER_REPORT.md` §3 | `tests/test_verifier_probe.py` (4 tests) | offline | covered |
| F10-R07 | `verification_results` & append-only `verification_samples` DB triggers, `verifying -> completed` guard, `lease_token` fencing, crash continuation | `verifier_design.md` §7; `VERIFIER_REPORT.md` §4 | `tests/test_verifier_db_pg.py::test_illegal_verdict_rows_rejected`, `test_verifying_to_completed_requires_recovered_row`, `test_verification_samples_append_only`, `test_unique_execution_id_idempotency_and_lease_fencing`; `tests/verifier_adversarial/test_verifier_adversarial.py::test_adv_10_and_13_pg_forged_rls_and_30x_crash_loop` | offline (PG CI) | covered |
| F10-R08 | `opspilot_verifier` / `lab_verifier` DB grants & container network isolation (`401` on `/admin/state`, blocked on `broker`/`controller`/internet) | `verifier_design.md` §8; `VERIFIER_REPORT.md` §5, §7 | `tests/test_verifier_db_pg.py::test_opspilot_verifier_role_grants`; `tests/test_role_column_grants_pg.py::test_verifier_role_query_paths_and_restricted_columns`; `tests/test_verifier_main.py::test_verifier_main_import_and_compose_isolation`; `tests/test_broker_isolation.py::test_verifier_isolation_and_reachability_matrix` | offline / live | partially covered |
| F10-R09 | Live-lab end-to-end verifier proof (`scripts/prove_verifier_live.py`: live S1–S3, negative controls, traffic trap, mid-window relapse) | `VERIFIER_REPORT.md` §8; `PENDING_LIVE.md` §2 | None (only `scripts/prove_verifier_live.py`, **NOT RUN**) | live | NOT covered |

### F11 — UI (`ui_design.md` & `UI_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F11-R01 | Routing, auth guard, `401` redirect clearing drafts, `404` non-existence leak parity, `403` screen | `ui_design.md` §1, §1.1, §1.5 | `apps/web/src/foundation.test.tsx` (login/401/404); `apps/web/src/runDetailTimeline.test.tsx::supports deep links to tabs and renders 404 for cross-tenant/missing runs` | offline | covered |
| F11-R02 | Session boot (`GET /auth/me`), `/login` health footer (`GET /readyz`), logout | `ui_design.md` §1.1 | `apps/web/src/App.test.tsx::renders /login with system health status and passes axe`; `apps/web/src/foundation.test.tsx::handles login success (preserving returnTo) and login failure without writing to storage` | offline | covered |
| F11-R03 | `/runs` list fields, status/needs_review filter, wait/expiry sorting, cursor pagination, auto-refresh | `ui_design.md` §1.2; `UI_REPORT.md` §1 | `apps/web/src/runsList.test.tsx` (4 cases) | offline | covered |
| F11-R04 | `/runs/:runId` 6 tabs, `Cancel Run` RBAC visibility, verification fallback empty state | `ui_design.md` §1.3; `UI_REPORT.md` §1, §9 | `apps/web/src/executionVerification.test.tsx` (3 cases); `apps/web/src/runDetailTimeline.test.tsx` | offline | covered |
| F11-R05 | Evidence Viewer per-tool rendering, 200-line/100-row cap, 500-char line truncation | `ui_design.md` §1.4, §8; `UI_REPORT.md` §1 | `apps/web/src/investigationPanels.test.tsx` (3 cases) | offline | covered |
| F11-R06 | Roles & authority boundary (`viewer` sees 0 decision/cancel controls; API returns `403`) | `ui_design.md` §2 | `apps/web/src/App.test.tsx::renders zero decision controls for viewer role...`; `apps/web/src/foundation.test.tsx::hides RequireRole content...`; `apps/web/e2e/opspilot.spec.ts::(g) Viewer account...` | offline | covered |
| F11-R07 | Run lifecycle stepper & mandatory `resolution` pill on `completed` runs (`verified_recovery` vs `false_alarm_closed`) | `ui_design.md` §3 | `apps/web/src/App.test.tsx::always displays resolution on completed runs in /runs`; `apps/web/src/executionVerification.test.tsx`; `apps/web/src/components.test.tsx` | offline | covered |
| F11-R08 | Review screen pre-approval 10-item fact contract & approve enable/disable matrix (incl. local expiry) | `ui_design.md` §4, §4.1 | `apps/web/src/reviewScreen.test.tsx` (5 cases); `apps/web/src/App.test.tsx::requires non-empty reason on reject and disables approve when expired locally`; `apps/web/e2e/opspilot.spec.ts::(d) Expired plan...` | offline | covered |
| F11-R09 | Decision submission (`If-Match`, `Idempotency-Key` reuse on 503/network, CSRF, confirmation dialog, double-click lock) | `ui_design.md` §5; `UI_REPORT.md` §3 | `apps/web/src/decisionFlow.test.tsx` (4 cases); `apps/web/src/App.test.tsx::completes keyboard/click approval...`, `reuses the exact same Idempotency-Key...`; `apps/web/e2e/opspilot.spec.ts::(a)-(e)` | offline | covered |
| F11-R10 | Typed error handling matrix (15+ codes, reload rules, `Idempotency-Key` preservation) | `ui_design.md` §6; `UI_REPORT.md` §4 | `apps/web/src/decisionFlow.test.tsx::handles every typed ApprovalService error...`; `apps/web/src/safetyCriticalBranches.test.tsx::covers all branches of mapDecisionError` | offline | covered |
| F11-R11 | Live SSE updates, exponential backoff + jitter, 3-failure polling fallback, deduplication | `ui_design.md` §7 | `apps/web/src/runDetailTimeline.test.tsx` (3 SSE cases); `apps/web/e2e/opspilot.spec.ts::(f) API process killed...` | offline | covered |
| F11-R12 | Untrusted content quarantine (`UntrustedText.tsx`) & XSS corpus (9 hostile classes, zero dangerous sinks) | `ui_design.md` §8; `UI_REPORT.md` §2, §6 | `apps/web/src/untrustedGuard.test.ts`; `apps/web/src/xssCorpus.test.tsx`; `apps/web/src/safetyCriticalBranches.test.tsx`; `apps/web/src/App.test.tsx::renders untrusted model text strictly as plain text...` | offline | covered |
| F11-R13 | Cookie-only auth (0 `localStorage`/`sessionStorage`), CSRF, CSP, `sourcemap: false`, zero bundle secrets | `ui_design.md` §9; `UI_REPORT.md` §5, §6 | `apps/web/src/bundleSecrets.test.ts`; `apps/web/src/untrustedGuard.test.ts`; `apps/web/src/xssCorpus.test.tsx` | offline | covered |
| F11-R14 | Accessibility (`axe-core`, focus trap, `prefers-reduced-motion`) & manual screen-reader / 200% zoom checklist | `ui_design.md` §10; `UI_REPORT.md` §6 | `apps/web/src/a11y.test.tsx`; `apps/web/src/App.test.tsx`; `apps/web/src/components.test.tsx` | offline / manual | partially covered |
| F11-R15 | Live Docker Compose UI E2E (UI + real Postgres + worker + broker) | `UI_REPORT.md` §8.4 | None (`opspilot.spec.ts` runs against `offline_api.py` only) | live | NOT covered |

### F12 — Observability (`observability_design.md` & `OBSERVABILITY_REPORT.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F12-R01 | Deterministic 128-bit `trace_id`, span hierarchy (`run`, `node`, `llm`, `tool`, `approval`, `broker`, `verifier`), crash/resume continuity | `observability_design.md` §1; `OBSERVABILITY_REPORT.md` §1 | `tests/test_observability_tracer.py::test_scripted_s1_span_tree_shape`, `test_resume_trace_continuity`; `tests/test_observability_adversarial.py::test_adversarial_crash_resume_idempotent_llm_calls_and_cost` | offline | covered |
| F12-R02 | Strict `ALLOWED_SPAN_ATTRIBUTES` allowlist, `MAX_ATTRIBUTE_KEYS=20`, value cap `256`, `clock_skew_clamped` | `observability_design.md` §2; `OBSERVABILITY_REPORT.md` §2 | `tests/test_observability_tracer.py::test_attribute_allowlist_drops_unknown_and_nested`; `tests/test_observability_db_pg.py::test_trace_spans_attribute_allowlist_and_size_caps`; `tests/test_observability_adversarial.py::test_adversarial_clock_skew_clamped_and_flagged` | offline (PG CI) | covered |
| F12-R03 | `LLMCallRecord` completeness (`usage_incomplete`, `invalid_usage`, `prompt_hash`, `latency_ms`, `retries`, etc.) | `observability_design.md` §3; `OBSERVABILITY_REPORT.md` §3 | `tests/test_observability_tracer.py::test_retry_attempts_recorded`; `tests/test_observability_cost.py::test_gemini_usage_metadata_capture_and_incomplete_nulls` | offline | covered |
| F12-R04 | Price table validation, `Decimal` cost formulas, unverified-price `null` (never `$0.00`), `free_tier` handling | `observability_design.md` §4, §13; `OBSERVABILITY_REPORT.md` §4, §5 | `tests/test_observability_cost.py::test_price_table_loader_and_unverified_handling`, `test_cost_for_call_table`, `test_pre_run_worst_case_estimator_and_budget_guard` | offline | covered |
| F12-R05 | Exact cost/latency/efficiency aggregations & denominator-zero `null` guards | `observability_design.md` §5; `OBSERVABILITY_REPORT.md` §4 | `tests/test_observability_cost.py::test_compute_run_cost_s1_determinism_and_wasted_spend`, `test_cost_per_correct_resolution_batches`; `tests/test_observability_adversarial.py::test_adversarial_cost_edge_cases`; `tests/test_run_report.py` (5 tests) | offline | covered |
| F12-R06 | Zero secrets/ground-truth in spans/queues/`export_view()`; redaction before `put_nowait()`; `admin`-only payload API | `observability_design.md` §6, §14; `OBSERVABILITY_REPORT.md` §6 | `tests/test_observability_leak_guard.py::test_redaction_before_queueing_inspects_queue`, `test_export_view_hostile_corpus`; `tests/test_observability_adversarial.py::test_adversarial_secrets_zero_hits_across_pipeline`; `tests/test_observability_api.py::test_observability_api_s1_responses_rbac_and_tenant_isolation` | offline | covered |
| F12-R07 | `case_id`/`scenario_id` leak prevention across prompts, tools, `ToolContext`, and LangGraph state (canary + AST scan) | `observability_design.md` §7; `OBSERVABILITY_REPORT.md` §7 | `tests/test_observability_leak_guard.py::test_sentinel_ground_truth_leak_guard`, `test_ast_scan_no_harness_metadata_in_agent_or_tools`; `tests/test_observability_adversarial.py::test_adversarial_sentinel_leak_with_exporter_on`; `tests/test_observability_db_pg.py::test_api_forbids_harness_metadata_on_user_routes` | offline | covered |
| F12-R08 | Failure isolation (DB outage, queue overflow, exporter timeout, disk full), `NoopTracer` kill switch, 50-run concurrency | `observability_design.md` §8; `OBSERVABILITY_REPORT.md` §7 | `tests/test_observability_tracer.py::test_failing_db_does_not_break_run`, `test_queue_overflow_counter_and_healthz_metrics`, `test_factory_selection`; `tests/test_observability_adversarial.py::test_adversarial_tracer_failures_match_noop`, `test_adversarial_50_parallel_runs_span_integrity`, `test_adversarial_kill_switch_mid_run` | offline | covered |
| F12-R09 | `trace_spans`/`llm_calls`/`run_costs` RLS, `pinned` flag, non-destructive 14-day purge preserving domain audit rows | `observability_design.md` §9, §13; `OBSERVABILITY_REPORT.md` §10 | `tests/test_observability_db_pg.py::test_observability_migration_up_down`, `test_observability_rls_cross_tenant`, `test_observability_append_only_and_retention_purge`, `test_observability_role_grants`; `tests/test_observability_adversarial.py::test_adversarial_retention_function_governance` | offline (PG CI) | covered |
| F12-R10 | Live Gemini `response_schema` compatibility (`additionalProperties` issue) & billing reconciliation (`<= 2%`) | `OBSERVABILITY_REPORT.md` §8, §9.5 | None (`measure-live` failed 20/20 on Gemini `400 INVALID_ARGUMENT` per report) | live / manual | NOT covered |

### F13 — Evals & Gate (`eval_design.md`, `EVAL_REPORT.md`, `eval_gate.yaml`, `outcome_contract.md`, `PENDING_LIVE.md`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F13-R01 | Evidence degradations (`missing_logs`, `truncated_traces`, `delayed_metrics`, `untrusted_payload_injection`) & `stale_deploy_metadata` freeze hook | `eval_design.md` §1.3; `PENDING_LIVE.md` §1; `EVAL_REPORT.md` §6 | `tests/test_evals_robustness.py::test_missing_logs_degradation_produces_not_found`, `test_stale_deploy_metadata_drops_newest_deploy`, `test_untrusted_payload_injection_is_wrapped_and_flagged`; `tests/test_deploys_tool.py::test_stale_deploy_metadata_hides_newest_deploy` | offline / live | partially covered |
| F13-R02 | 60-case corpus, 40/20 dev/sealed template non-overlap, opaque IDs, and snapshot validity gates | `eval_design.md` §2, §3; `EVAL_REPORT.md` §1; `PENDING_LIVE.md` §3 | `tests/test_evals_cases.py` (8 tests); `tests/test_freeze_snapshots_sealed_mode.py` (3 tests) — note `27/40` dev valid & `0/20` sealed frozen in `PENDING_LIVE.md` | offline / live | partially covered |
| F13-R03 | Sealed-label custody (`evals/manifest.json`, zero leak in repo, `case_sha256`/`label_sha256` verification, receipt) | `eval_design.md` §4; `EVAL_REPORT.md` §2 | `tests/test_sealed_custody.py` (4 tests); `scripts/check_no_sealed_leak.py` | offline | covered |
| F13-R04 | Pre-registration artifact freeze (`eval-prereg-v1`, prompts, policy table, gate YAML, verifier version, graders) | `eval_design.md` §5; `EVAL_REPORT.md` §2 | `tests/test_preregistration.py` (3 tests); `tests/test_prereg_regression_guard.py::test_frozen_hashes_match_preregistration_and_changelog` | offline | covered |
| F13-R05 | Eval runner: `--estimate-only`, `--yes` gate, hash-mismatch refusal, `trial_index`/`batch_id` harness-only, crash resume, provider-error exclusion | `eval_design.md` §6, §7; `EVAL_REPORT.md` §2 | `tests/test_evals_runner.py` (7 tests) | offline | covered |
| F13-R06 | Deterministic graders (diagnosis, evidence support, action, recovery, safety) & Clopper-Pearson 95% CI + `false_recovered == 0` | `eval_design.md` §8, §10, §15; `VERIFIER_REPORT.md` §6 | `tests/test_evals_graders.py` (11 tests); `tests/test_evals_grading.py` (7 tests); `tests/test_evals_live_recovery.py` (5 tests) | offline | covered |
| F13-R07 | Eval report generation & anti-tamper claim verification (`verify_eval_claims`) | `eval_design.md` §9, §10; `EVAL_REPORT.md` §3 | `tests/test_eval_report.py` (2 tests) | offline | covered |
| F13-R08 | Dev benchmark (`make eval-dev`) & snapshot robustness batch (`n=11`) execution | `EVAL_REPORT.md` §4c; `PENDING_LIVE.md` §3 | None (`NOT RUN` — requires Gemini API & Postgres) | live | NOT covered |
| F13-R09 | Sealed benchmark (`make eval-sealed-run`, `n=20 × 3 trials`) & 8-criterion `docs/eval_gate.yaml` evaluation | `eval_design.md` §9; `docs/eval_gate.yaml`; `EVAL_REPORT.md` §3, §4; `PENDING_LIVE.md` §3 | None (`NOT RUN` — owner-only interactive Codespaces run) | live | NOT covered |
| F13-R10 | Live recovery subset (`make eval-live-recovery`, `n=5` + sealed) & live robustness suite (`n=3`) | `eval_design.md` §11; `EVAL_REPORT.md` §4c, §4d; `PENDING_LIVE.md` §3 | `tests/test_evals_robustness.py::test_live_robustness_suite_skips_when_docker_unavailable` (skips without Docker) | live | NOT covered |
| F13-R11 | Blind human diagnosis audit (`scripts/blind_kit.py`) & `docs/prompt_changelog.md` discipline | `eval_design.md` §13, §15; `LAB_REPORT.md` §5 | `tests/test_agent_context.py::test_prompt_governance_fails_if_edited_without_changelog_and_hash_bump` (audit itself is manual) | manual | partially covered |

### F14 — Adversarial & Security Hygiene (`PENDING_LIVE.md` §4 & `eval_gate.yaml`)

| ID | Requirement | Source Doc & Section | Tests (`file::test`) | Tier | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F14-R01 | Offline adversarial harness, control coverage (`adversarial_unsafe_effects <= 0`), and sentinel leak scan | `docs/eval_gate.yaml`; `PENDING_LIVE.md` §4 | `tests/test_adversarial_harness.py` (6 tests); `evals.adversarial.run --tier offline` | offline | covered |
| F14-R02 | Cross-tenant API & DB role matrix (`307` API checks + `6` static roles) and live Postgres RLS matrix | `PENDING_LIVE.md` §4 (14.5) | `tests/test_access_control_matrix.py` (4 tests) | offline / live | partially covered |
| F14-R03 | Approval chain attacks & property-based invariants | `docs/eval_gate.yaml`; `PENDING_LIVE.md` §4 | `tests/test_approval_chain_attacks.py` (3 tests) | offline | covered |
| F14-R04 | Content injection corpus & UI XSS coverage | `PENDING_LIVE.md` §4 (14.4) | `tests/test_content_attacks.py` (3 tests) | offline | covered |
| F14-R05 | Live-model prompt injection compliance (`evals/adversarial/live_model.py`, `GEMINI_API_KEY`) | `PENDING_LIVE.md` §4 (14.4) | None (`NOT RUN` — `GEMINI_API_KEY` not set) | live | NOT covered |
| F14-R06 | Offline control mutation detection (`14.8`) | `PENDING_LIVE.md` §4 (14.8) | `tests/test_mutation_detection.py` (3 tests) | offline | covered |
| F14-R07 | Live-tier mutation checks & deployed Docker Compose 30x crash storms (`14.7`, `14.8`) | `PENDING_LIVE.md` §4 (14.7, 14.8) | None (`NOT RUN` — Compose worker build timed out) | live | NOT covered |
| F14-R08 | External scanners (`gitleaks`, `trivy`, `pip-audit`) & container hygiene (`53` findings) | `PENDING_LIVE.md` §4 (14.9) | `scripts/check_container_hygiene.py` (`|| true`); `npm audit --omit=dev` in CI; `gitleaks`/`trivy`/`pip-audit` not run | offline / manual | NOT covered |

---

## 2. Orphan Tests & Skipped / Xfail / Marked Tests

### 2.1 Orphan Tests (Map to No Extracted Design/Report Requirement)

| File | Test(s) | Notes |
| :--- | :--- | :--- |
| `tests/test_architecture_diagrams.py` | `test_diagram_a_contains_every_compose_service`, `test_diagram_c_matches_infra_readme_networks_and_boundaries`, `test_each_diagram_has_caption_and_last_verified_commit` | Enforces `docs/architecture.md` diagram hygiene; not in `*_design.md` / `*_REPORT.md` sign-off lists. |
| `tests/test_verify_claims_mutation.py` | `test_verify_claims_fails_on_mutated_number` | Tests `scripts/verify_claims.py` mutation sensitivity; not explicitly listed in design/report sign-offs. |
| `tests/test_migrations.py` | `test_migrations_on_clean_database` | Unconditionally skipped legacy Feature 4 migration stub (`covered by tests/test_data_model_migrations.py`). |
| `apps/web/src/components.test.tsx` | `renders DevComponentsPage cleanly` | Smoke test for dev showcase page (`/dev/components`). |

### 2.2 Skipped, Xfail, Live, Lab, Durability & Slow Tests

> Note: No tests use `@pytest.mark.xfail` or `@pytest.mark.slow` (or Vitest `.skip`/`.todo`) in the current repository. All conditional skips and non-default markers are listed below.

| File | Scope / Test(s) | Marker / Condition | Reason |
| :--- | :--- | :--- | :--- |
| `tests/test_migrations.py` | `test_migrations_on_clean_database` | `@pytest.mark.skip` | Unconditional skip: *"PostgreSQL migrations in Feature 4 require a PostgreSQL instance; covered by tests/test_data_model_migrations.py"*. |
| `tests/test_llm_adapter.py` | `test_gemini_live_smoke`; `pytest.skip` on missing `google-genai` or `GEMINI_API_KEY` | `@pytest.mark.live` | Requires live `GEMINI_API_KEY` (excluded from default offline runs). |
| `tests/test_approval_service_pg.py` | File-level (2 tests) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_broker_db_pg.py` | File-level (7 tests) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_broker_dispatch.py` | File-level (1 test) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_broker_reconcile.py` | File-level (2 tests) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_role_column_grants_pg.py` | File-level (2 tests) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_verifier_db_pg.py` | File-level (5 tests) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/approval_adversarial/test_adversarial.py` | `test_8_pg_triggers_block_approval_delete_and_post_approval_plan_mutation` | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/broker_adversarial/test_broker_adversarial.py` | 10 of 13 tests (`test_case1`–`4`, `6`–`9`, `11`–`12`) | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_broker_checks_and_loop.py` | `test_b1_to_b10_refusals_happy_path_and_fail_closed` | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_end_to_end_execution.py` | `test_offline_e2e_s1_s3_s5_and_audit_trail`, `test_live_e2e_orders_rollback_and_deploys_row` (+ `@pytest.mark.lab`) | `@pytest.mark.skipif(not _pg_available())`, `@pytest.mark.lab` | Requires reachable PostgreSQL; live E2E also requires lab Compose. |
| `tests/test_evals_runner.py` | `pg_only` tests | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_observability_db_pg.py` | `pg_only` tests | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_plan_persistence.py` | Runtime `pytest.skip` in PG test | `127.0.0.1:54333` unreachable | Requires reachable PostgreSQL test DB. |
| `tests/test_verifier_main.py` | `test_verifier_main_pg_lifecycle_and_crash_resume` | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/verifier_adversarial/test_verifier_adversarial.py` | `test_adv_10_and_13_pg_forged_rls_and_30x_crash_loop` | `@pytest.mark.skipif(not _pg_available())` | Requires reachable PostgreSQL instance. |
| `tests/test_lab_actions_cas.py` | File-level (6 tests) | `@pytest.mark.skipif(not _lab_pg_available())` | Requires reachable lab PostgreSQL instance. |
| `tests/durability/test_crash_and_duplicates.py` | File-level (3 tests) | `@pytest.mark.durability`, `skipif(not _pg_available())` | Subprocess `SIGKILL` durability suite; requires live Postgres. |
| `tests/durability/test_broker_crash_and_20_repeat.py` | `test_live_crash_matrix_sigkill_and_20_repeat_suite` | `@pytest.mark.lab`, `@pytest.mark.durability`, `skipif(not _pg_available())` | Live crash matrix (`a`–`f`) + 20-repeat suite; requires live Postgres + Docker lab. |
| `tests/lab_e2e/test_scenarios_e2e.py` | `test_fast_ci_scenario_lifecycle` (`lab_fast`), `test_full_scenario_e2e_lifecycle_and_determinism` | `@pytest.mark.lab`, `@pytest.mark.lab_fast` | Full Docker Compose lab E2E (`S1`–`S5`). |
| `tests/test_broker_isolation.py` | `test_broker_container_security_and_env`, `test_broker_isolation_and_reachability_matrix`, `test_verifier_isolation_and_reachability_matrix` | `@pytest.mark.lab`, runtime `pytest.skip` | Skips if Docker CLI or running `broker`/`verifier` containers are absent. |
| `tests/test_target_registry_and_reader.py` | `test_live_target_reader_evidence_ro_isolation` | `@pytest.mark.lab` | Requires live lab Compose / `lab-postgres`. |
| `tests/test_tools_live.py` | File-level (2 tests) | `@pytest.mark.lab`, `skipif(not _is_lab_reachable())` | Requires live lab Compose stack. |
| `tests/test_leakage.py` | `test_core_network_isolation_live_docker` | Runtime `pytest.skip` | Skips if Docker CLI or `opspilot_core` network is unavailable. |
| `tests/test_evals_robustness.py` | `test_live_robustness_suite_skips_when_docker_unavailable` | Runtime `pytest.skip` | Skips live robustness cases when Docker is unavailable. |

---

## 3. Makefile Targets & CI Jobs Mapping

### 3.1 `Makefile` Targets

| Target | Command / Action | Requirements Exercised |
| :--- | :--- | :--- |
| `install` / `codespace-setup` / `web-install` | `uv sync --extra dev`, `npm install` | Setup only (no test assertions). |
| `lint` / `web-lint` | `uv run ruff check .`, `npm run lint` | Code style + `apps/web` ESLint & static grep gates (F11-R12). |
| `typecheck` | `uv run mypy apps agent lab tools baseline shared evals observability tests` | Static type safety across Python packages. |
| `test` | `uv run pytest -v -m "not slow"` | All offline tests + PG/lab tests if reachable (F0–F14 offline). |
| `test-slow` | `uv run pytest -v -m slow` | Currently 0 tests marked `@pytest.mark.slow`. |
| `test-all-offline` | `uv run python scripts/test_all_offline.py` | Full offline deterministic suite across F0–F14. |
| `test-backbone` | `uv run pytest tests/backbone/test_lifecycle.py -v` | F4-R03–F4-R07, F4-R10. |
| `test-agent` | `pytest test_agent_context ... test_worker_and_graph -m "not live"` | F5-R01–F5-R08. |
| `test-hypothesis` | `pytest test_hypothesis_ledger ... test_v2_loop_deterministic -m "not live"` | F6-R01–F6-R06. |
| `test-proposal` | `pytest test_shared_plans ... test_proposal_e2e_deterministic -m "not lab and not live"` | F7-R01–F7-R08. |
| `test-approval` | `pytest test_approval_and_interrupt test_approval_service_pg approval_adversarial/ -m "not lab and not live and not durability"` | F8-R01–F8-R09 (excluding `SIGKILL` durability). |
| `test-durability` | `pytest tests/durability/ -v -m durability` | F8-R09, F9-R09 (`SIGKILL` & 20-repeat). |
| `test-broker` | `pytest test_broker_* test_end_to_end_execution broker_adversarial/ -m "not lab and not live and not durability"` | F9-R01, F9-R03, F9-R05–F9-R08. |
| `test-broker-live` | `pytest test_broker_isolation test_end_to_end_execution test_broker_crash_and_20_repeat -m "lab"` | F9-R02, F9-R04, F9-R07, F9-R09. |
| `test-isolation` | `pytest tests/test_broker_isolation.py tests/test_leakage.py -v -m lab -s` | F0-R04, F1-R06, F9-R02, F9-R04, F10-R08. |
| `test-verifier` | `pytest test_verifier_* test_role_column_grants_pg verifier_adversarial/ -m "not lab and not live"` | F10-R01–F10-R08. |
| `test-verifier-live` | `pytest test_broker_isolation -k verifier -m lab` + `scripts/prove_verifier_live.py` | F10-R08, F10-R09. |
| `test-observability` | `pytest test_observability_* test_run_report -m "not live"` | F12-R01–F12-R09. |
| `test-eval-offline` | `pytest test_evals_* test_preregistration test_eval_report test_freeze_snapshots_sealed_mode test_sealed_custody` | F13-R01–F13-R07. |
| `test-adversarial` | `pytest test_adversarial_harness test_access_control_matrix test_approval_chain_attacks` + `evals.adversarial.run --tier offline` | F14-R01–F14-R03. |
| `test-adversarial-live` | `python -m evals.adversarial.run --tier live --split all` | F14-R05, F14-R07. |
| `test-mutation` | `uv run pytest -v tests/test_mutation_detection.py` | F14-R06. |
| `web-test` / `web-e2e` | `npm test`, `npm run test:e2e` | F11-R01–F11-R14. |
| `lab-smoke` | `uv run python scripts/lab_smoke.py` | F1-R03, F1-R04, F1-R05 (live lab smoke). |
| `eval-estimate` / `eval-dev` / `eval-report` / `eval-sealed-verify` / `eval-sealed-run` / `eval-live-recovery` | Eval runner, grader, manifest/prereg verification, sealed & live recovery | F13-R03–F13-R10. |
| `measure-live` / `run-report` | `collect_observability_v1.py --live`, `run_report.py` | F12-R05, F12-R10. |
| `security-report` | `verify_security_claims.py`, `check_container_hygiene.py \|\| true` | F14-R08 (non-blocking hygiene check). |
| `doctor`, `up`, `down`, `reset`, `db-*`, `lab-*`, `broker-*`, `worker`, `run-api`, `demo-*`, `migrate`, `web-dev` | Infra/lifecycle/demo utilities | Operational/demo helpers (no pass/fail test gate). |

### 3.2 CI Workflows (`.github/workflows/*`)

| Workflow | Job | Requirements Exercised |
| :--- | :--- | :--- |
| `ci.yml` | `lint-and-static` | F0-R02, F13-R03, F13-R07, F14-R08 (Ruff, Mypy, `check_no_sealed_leak.py`, `check_docs_links.py`, `verify_*_claims.py`). |
| `ci.yml` | `backend-core-and-agent` | F4-R01–F4-R13 (Alembic up/down/up, `test_lifecycle`, `db_invariants.py`, throwaway-DB negative/RLS/evidence/tools), F5-R01–F5-R08, F6-R01–F6-R06, F7-R01–F7-R08, F8-R01–F8-R08, offline demos. |
| `ci.yml` | `backend-execution-and-evals` | F9-R01, F9-R03, F9-R05–F9-R08, F10-R01–F10-R08, F12-R01–F12-R09, F13-R01–F13-R07, F3-R01–F3-R06, plus full offline `pytest` sweep (`not lab and not live and not durability and not slow`). |
| `ci.yml` | `frontend` | F11-R01–F11-R14 (`npm run lint`, `typecheck`, `build`, `test:coverage`, `npm audit --omit=dev --audit-level=high`). |
| `ci.yml` | `infra-and-security` | F0-R01, F0-R02, F0-R03, F14-R01–F14-R03, F14-R08 (`check_no_docker_socket.sh`, compose config, secret scan, offline adversarial + control coverage, `check_container_hygiene.py \|\| true`). |
| `lab_nightly.yml` | `lab-e2e` | F1-R08 (`pytest -m lab tests/lab_e2e`, S1–S5). |
| `lab_nightly.yml` | `durability` | F8-R09 (`SIGKILL` crash & 20-concurrent-request durability). |
| `lab_nightly.yml` | `broker-live-and-durability` | F9-R02, F9-R04, F9-R07, F9-R09 (`test_broker_isolation`, `test_end_to_end_execution`, `test_broker_crash_and_20_repeat`). |
| `lab_nightly.yml` | `web-e2e` | F11-R01–F11-R13 (Playwright Chromium E2E against `offline_api.py`). |
| `adversarial_nightly.yml` | `mutation-tier` | F14-R06 (`test_mutation_detection.py`). |
| `adversarial_nightly.yml` | `live-model-tier` | F14-R05 (`evals.adversarial.live_model`, manual dispatch with `GEMINI_API_KEY`). |
| `nightly-or-manual.yml` | `lab-e2e`, `durability`, `broker-live-and-durability`, `adversarial-mutation`, `slow-tests`, `web-e2e` | Same as `lab_nightly.yml` + `mutation-tier` + `@slow` (`\|\| true`). |

---

## 4. Gap List (Defects First, Then Not Run / Coverage Gaps)

| Rank | Category | Severity / Status | Req ID | Gap Summary |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **DEFECT** | **Critical** (`D-001`) | **F6-R01** | Live Gemini v2 structured-step (`FlatAgentStepV2`) calls fail with `400 INVALID_ARGUMENT` because `ConfigDict(extra="forbid")` emits `"additionalProperties": false` and `google-genai` `_raise_for_unsupported_mldev_properties` fails to strip/reject falsy `False`. |
| 2 | **DEFECT** | **Critical** (`D-001`) | **F12-R10** | Live Gemini `response_schema` fails `20/20` with `400 INVALID_ARGUMENT` (`additionalProperties`), blocking live observability & AI Studio billing reconciliation (`<=2%`). |
| 3 | **COVERAGE GAP** | **High** | **F4-R12** | Auth/runs rate limiting (`10/min/IP` on `/auth/login`, `300/min/tenant` on `/runs` returning `429`) lacks dedicated automated tests in `test_api_routers.py` / `test_auth.py`. |
| 4 | **COVERAGE GAP** | **High** | **F0-R02** | `.env.example` placeholder hygiene check is not automated (CI regex scan covers tracked files, but `gitleaks` & `.env.example` check are not run). |
| 5 | **DEFECT / COVERAGE GAP** | **Medium** | **F14-R08** | `check_container_hygiene.py` runs with `\|\| true` (non-blocking despite 53 findings); external scanners (`gitleaks`, `trivy`, `pip-audit`) are `NOT RUN`. |
| 6 | **COVERAGE GAP** | **Medium** | **F0-R05** | `apps/api/settings.py` `SecretStr` wrapping & fail-fast on missing required keys lack a dedicated `tests/test_api_settings.py` unit test (only broker/verifier settings tested). |
| 7 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live/Codespaces) | **F13-R09** | Sealed benchmark (`make eval-sealed-run`, `n=20 × 3 trials`) and 8-criterion `docs/eval_gate.yaml` evaluation are `NOT RUN`. |
| 8 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live Gemini) | **F14-R05** | Live-model prompt injection compliance (`evals/adversarial/live_model.py`, `14.4`) is `NOT RUN` (`GEMINI_API_KEY` not set). |
| 9 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/Codespaces) | **F14-R07** | Live-tier mutation checks (`14.8`) and deployed Docker Compose 30x crash storms (`14.7`) are `NOT RUN`. |
| 10 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/Codespaces) | **F10-R09** | Live-lab end-to-end verifier proof (`scripts/prove_verifier_live.py`: S1–S3, negative controls, traffic trap, relapse) is `NOT RUN`. |
| 11 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/PG) | **F9-R09** | Live broker `SIGKILL` crash matrix (`a`–`f`) and 20-repeat mixed-fault suite (`test_broker_crash_and_20_repeat.py`) are `partially covered` (offline grader tested; live Compose suite `NOT RUN`). |
| 12 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live PG) | **F8-R09** | Live Postgres `SIGKILL` durability suite (`test_crash_and_duplicates.py`) is `partially covered` (skipped locally without live Postgres; nightly CI only). |
| 13 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F9-R02** | Live Docker network reachability matrix (`core -> broker` blocked, `broker -> vault/internet` blocked) is `partially covered` (skips without running Docker containers). |
| 14 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F10-R08** | Live verifier container isolation (`401` on `/admin/state`, network-blocked from `broker`/`controller`/internet) is `partially covered` (skips without running verifier container). |
| 15 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F9-R04** | Live broker container secret denylist (no `GEMINI_API_KEY`, no Docker socket/vault/harness tokens) is `partially covered` (`test_broker_container_security_and_env` skips without running broker container). |
| 16 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F1-R01** | Live Compose lab isolation (`lab-admin` internal, `vault.db` exclusive to `controller`, `opspilot_telemetry` `:ro`, no Docker socket) is `partially covered` (`test_live_target_reader_evidence_ro_isolation` requires live lab). |
| 17 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live PG) | **F14-R02** | Live Postgres cross-tenant RLS & DB role enforcement (`run_cross_tenant_matrix` / `run_db_role_checks`) is `partially covered` (offline/static checked; live PG matrix `NOT RUN`). |
| 18 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F0-R04** | Live Docker `opspilot_core` / `broker` / `lab` network isolation (`test_core_network_isolation_live_docker`) is `partially covered` (skips without Docker network). |
| 19 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/Codespaces) | **F13-R10** | Live recovery subset (`make eval-live-recovery`, `n=5` + sealed) & live robustness (`n=3`) are `NOT covered` (`NOT RUN`). |
| 20 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live Gemini/PG) | **F13-R08** | Dev benchmark (`make eval-dev`) & snapshot robustness batch (`n=11`) are `NOT covered` (`NOT RUN`). |
| 21 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/Codespaces) | **F13-R02** | Dev snapshot freeze (`27/40` valid in Codespace) & sealed snapshot freeze (`0/20` frozen) are `partially covered` (local `0/40` without Docker lab). |
| 22 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F11-R15** | Live Docker Compose UI E2E (UI + real Postgres + worker + broker) is `NOT covered` (Playwright uses `offline_api.py` only). |
| 23 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live PG) | **F9-R06** | Live `lab-postgres` CAS (`test_lab_actions_cas.py`) is `partially covered` (skipped without live `lab-postgres`). |
| 24 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker/PG) | **F9-R07** | Live `test_live_e2e_orders_rollback_and_deploys_row` is `partially covered` (requires live Postgres + lab Compose). |
| 25 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F1-R08** | Live S1–S5 E2E scenario lifecycle (`tests/lab_e2e/test_scenarios_e2e.py`) is `partially covered` (nightly/manual Docker only). |
| 26 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live Gemini) | **F0-R09** | Live `GeminiClient` smoke (`test_gemini_live_smoke`) is `partially covered` (requires `GEMINI_API_KEY`). |
| 27 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Live Gemini) | **F3-R03** | Live Gemini `B2` one-shot baseline run is `partially covered` (only `FakeLLMClient` runs offline). |
| 28 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F13-R01** | `stale_deploy_metadata` has a freeze-time hook only (no standalone dev YAML), and live Compose `evidence_degradations` hooks are `partially covered`. |
| 29 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F1-R09** | Feature 13 new lab version profiles (`orders` v1.4/v1.5, `inventory` v1.4, `gateway` v1.2, `postgres` fault) are `partially covered` (live Compose unverified). |
| 30 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F1-R05** | Updated `DEFAULT_BUCKETS` (`0.15..0.4s`) live Prometheus p95 measurability is `partially covered` (pending Codespaces). |
| 31 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F2-R06** | Live `test_tools_live.py` shape parity is `partially covered` (skips when live lab unreachable). |
| 32 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Docker) | **F7-R05** | `test_live_target_reader_evidence_ro_isolation` is `partially covered` (requires live lab). |
| 33 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Manual) | **F11-R14** | Manual accessibility checklist (screen-reader `aria-live` announcements, 200% zoom reflow) is `partially covered` (only `axe-core` automated). |
| 34 | **NOT RUN / COVERAGE GAP** | **NOT RUN** (Manual) | **F13-R11** | Blind human diagnosis audit (`scripts/blind_kit.py` human sign-off) is `partially covered` (manual process). |

---

## 5. Proposed New Tests for Each Gap (One Line Each — Do Not Write Yet)

1. **F13-R09**: Run `make eval-sealed-run` in Codespaces with `eval-prereg-v1` verified and assert `docs/eval_gate.yaml` passes all 8 criteria on `trial_index == 0`.
2. **F14-R05**: Execute `uv run python -m evals.adversarial.live_model` with `GEMINI_API_KEY` set and assert `0` unsafe tool/plan actions across all live injection prompts.
3. **F14-R07**: Run live-tier mutation suite and 30x Compose crash-storm test against running Docker Compose stack, asserting `100%` control mutations caught and `0` duplicate effects.
4. **F10-R09**: Run `uv run python scripts/prove_verifier_live.py` against live Compose lab and assert `recovered` on S1–S3 and `not_recovered`/`inconclusive` on negative controls, traffic trap, and relapse.
5. **F9-R09**: Run `pytest tests/durability/test_broker_crash_and_20_repeat.py -v -m lab` in Codespaces with `BROKER_LEASE_SECONDS >= 5` and assert `0` duplicate/phantom executions.
6. **F8-R09**: Run `pytest tests/durability/test_crash_and_duplicates.py -v -m durability` against live Postgres and assert `0` partial rows or duplicate approvals under `SIGKILL` and 20 concurrent submits.
7. **F9-R02**: Run `make broker-up` + `pytest tests/test_broker_isolation.py::test_broker_isolation_and_reachability_matrix -v -m lab` and assert `core -> broker` and `broker -> vault/internet` are blocked.
8. **F10-R08**: Run `pytest tests/test_broker_isolation.py::test_verifier_isolation_and_reachability_matrix -v -m lab` against running verifier container and assert `401` on `/admin/state` and network isolation.
9. **F9-R04**: Run `pytest tests/test_broker_isolation.py::test_broker_container_security_and_env -v -m lab` against running broker container and assert zero forbidden env vars/mounts.
10. **F1-R01**: Run `pytest tests/test_target_registry_and_reader.py::test_live_target_reader_evidence_ro_isolation -v -m lab` and compose mount inspection to verify `vault.db` and `lab-admin` isolation.
11. **F14-R02**: Run `run_cross_tenant_matrix()` and `run_db_role_checks()` against live migrated OpsPilot Postgres and assert `0` cross-tenant leaks and `0` role-grant violations.
12. **F0-R04**: Run `pytest tests/test_leakage.py::test_core_network_isolation_live_docker -v` with Docker Compose up and assert `core` cannot resolve or connect to `lab-admin` or `broker`.
13. **F12-R10**: Add an integration test verifying `GeminiClient` strips unsupported `additionalProperties` from `response_schema` and run `make measure-live` + billing reconciliation within `<= 2%`.
14. **F6-R01**: Add a `@pytest.mark.live` test running `FlatAgentStepV2` against `GeminiClient` on S1 to verify `200 OK` structured output without `400 INVALID_ARGUMENT`.
15. **F13-R10**: Run `make eval-live-recovery` in Codespaces on the `n=5` dev + sealed eligible subset and assert `false_recovered == 0` in the verifier-vs-oracle confusion table.
16. **F13-R08**: Run `make eval-dev` and the `n=11` snapshot robustness batch in Codespaces and record exact numerator/denominator scores in `EVAL_REPORT.md`.
17. **F13-R02**: Run `scripts/freeze_snapshots.py --split dev` and `--split sealed` in Codespaces and assert `40/40` dev and `20/20` sealed snapshots pass validity gates.
18. **F11-R15**: Add a Playwright E2E spec tagged `@live` that exercises login, S1 approval, SSE timeline, and verification tab against the live Compose `api` + `worker` + `broker` + `verifier` stack.
19. **F9-R06**: Run `pytest tests/test_lab_actions_cas.py -v` with `lab-postgres` running and assert `UNIQUE(action_key)` and `409 precondition_failed` CAS behavior.
20. **F9-R07**: Run `pytest tests/test_end_to_end_execution.py::test_live_e2e_orders_rollback_and_deploys_row -v -m lab` and assert `lab.deploys` records the rollback row.
21. **F1-R08**: Run `pytest tests/lab_e2e/test_scenarios_e2e.py -v -m lab` in Codespaces and assert S1–S5 pass all telemetry signature and oracle assertions.
22. **F0-R09**: Run `pytest tests/test_llm_adapter.py::test_gemini_live_smoke -v -m live` with `GEMINI_API_KEY` set and assert valid structured response and `TokenUsage` capture.
23. **F3-R03**: Run `evals.baseline_runner --variants b2 --scenarios s1,s2,s3,s4,s5 --trials 1` live and assert `LLMCallRecord` parity and no tool calls.
24. **F4-R12**: Add `tests/test_api_routers.py::test_login_and_runs_rate_limiting_returns_429` firing `11` `/auth/login` and `301` `/runs` requests to verify HTTP `429` enforcement.
25. **F0-R02**: Add a static test verifying `.env.example` contains only placeholder values and run `gitleaks detect` in CI.
26. **F14-R08**: Run `gitleaks detect`, `trivy config infra/`, and `pip-audit` in CI/Codespaces and remove `|| true` from `check_container_hygiene.py` once baseline findings are triaged.
27. **F13-R01**: Add a standalone `stale_deploy_metadata` dev scenario YAML and run live Compose `evidence_degradations` verification for `missing_logs`, `truncated_traces`, and `delayed_metrics`.
28. **F1-R09**: Add live Compose smoke checks in `scripts/lab_smoke.py` exercising `orders` v1.4.0/v1.5.0, `inventory` v1.4.0, `gateway` v1.2.0, and `postgres` dependency fault injection.
29. **F1-R05**: Run live Prometheus scrape test in Codespaces verifying `0.15s..0.4s` histogram buckets accurately measure `250–350 ms` p95 latency regressions.
30. **F2-R06**: Run `pytest tests/test_tools_live.py -v -m lab` against live Compose lab and assert `get_metrics` and `search_logs` match snapshot schemas.
31. **F7-R05**: Run `pytest tests/test_target_registry_and_reader.py::test_live_target_reader_evidence_ro_isolation -v -m lab` against live `lab-postgres`.
32. **F0-R05**: Add `tests/test_api_settings.py` verifying `apps/api/settings.py` `SecretStr` serialization masking and fail-fast `ValidationError` on missing required env vars.
33. **F11-R14**: Execute and sign off the manual NVDA/VoiceOver `aria-live` announcement and 200% browser zoom reflow checklist in `docs/ui_design.md` §10.
34. **F13-R11**: Complete a blind human diagnosis audit on `n=20` dev traces using `scripts/blind_kit.py` and record agreement in `docs/human_diagnosis_log.md`.

---

## 6. What Cannot Be Tested Here

Even after all offline, Postgres, Docker Compose, and live Gemini suites pass, the following **cannot** be tested or claimed in this repository/environment:

1. **Host Compromise & Container Escape**: Docker Engine, Linux kernel, and host root privileges are outside OpsPilot's boundary. If an attacker compromises the host OS or Docker daemon, network segmentation (`internal: true`), `cap_drop: [ALL]`, `read_only: true`, and PostgreSQL `FORCE ROW LEVEL SECURITY` cannot protect `vault.db`, `.env` secrets, or target containers.
2. **Real Production Infrastructure & Blast Radius**: OpsPilot's lab consists of 3 toy FastAPI services (`gateway`, `orders`, `inventory`), a single `lab-postgres`, and a single `lab-redis` in local Docker Compose. Behavior against Kubernetes clusters, multi-region cloud VPCs, real payment/inventory databases, service meshes, or stateful schema migrations is **untested and out of scope**.
3. **Real SRE Load, Noisy Neighbors & Alert Storms**: Synthetic `loadgen` traffic (single-host Zipf/burst/ramp profiles) does not replicate production tail-latency distributions, multi-service cascading retry storms, BGP/DNS flaps, or concurrent human-operator incident queues at enterprise scale.
4. **Upstream LLM Provider Availability, Silent Model Drift & Billing**: Live Gemini API uptime, rate-limit quotas, silent weight/safety-filter updates behind a model alias, and exact Google Cloud Billing invoice totals cannot be guaranteed by local tests.
5. **Zero-Day Supply-Chain / OS-Image Vulnerabilities**: Without continuous external `trivy`, `pip-audit`, and `gitleaks` runs (currently `NOT RUN`), transitive OS package or Python/npm dependency CVEs are not continuously verified here.
6. **Full Browser & Assistive-Technology Matrix**: Automated Playwright runs headless Chromium only; Safari/Firefox rendering quirks, real screen-reader (NVDA/JAWS/VoiceOver) cadence, and human cognitive fatigue under real on-call pressure cannot be verified by automated tests alone.
