# OpsPilot Live User Session (`L1`–`L17`)

- **Branch / Commit:** `testing-fixes` (`2d1ffe4`)
- **Environment:** GitHub Codespace `reimagined-enigma-69rwxg76vq7xfw96` (`20G` disk free, `7.8Gi` RAM)
- **Model Calls Made:** `0`

## Timeline

| Time (UTC) | Step | Outcome | Notes |
|---|---|---|---|
| 14:00Z | Build 4 images one at a time via `make demo-lab` (`inventory` 56.0s, `broker` 41.4s, `verifier` 36.4s, `worker` 31.5s) | PASS | All 4 images built under 900s limit |
| 14:03Z | `docker compose ... --profile core --profile lab --profile broker up -d` | FAIL | `container opspilot-inventory-1 is unhealthy`; `demo_lab.py` ran `docker compose down` |
| 14:15Z | Diagnostic start of `lab-postgres`, `lab-redis`, `inventory` + `docker compose logs inventory` | DEFECT `D-024` | `lab/common/settings.py:5` -> `ModuleNotFoundError: No module named 'shared'` (`infra/Dockerfile.lab` omits `COPY shared/ shared/`) |
| 14:16Z | `docker compose ... down` | PASS | All containers and networks torn down cleanly |

## Scenarios (`L1`–`L17`)

- `L1`–`L17`: **NOT RUN** — blocked by `D-024` (`infra/Dockerfile.lab` missing `COPY shared/ shared/`). Awaiting approval to fix `D-024`.
