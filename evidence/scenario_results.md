# Actual scenario evaluation

Synthetic data. Execution environment: BITS Prayogshala JupyterLab; AI-assisted execution

| ID | Scenario | Expected statuses | Actual statuses | State assertion | Result |
|---|---|---|---|---|---|
| UC1 | Register batch through clarification | clarification, clarification, clarification, success | clarification, clarification, clarification, success | 1 = 1 | PASS |
| UC2 | Record conditions using remembered batch | success, read_only | success, read_only | 1 = 1 | PASS |
| UC3 | Preserve harvest-to-batch lineage | success, read_only | success, read_only | 1 = 1 | PASS |
| UC4 | Flag and retain unusual condition reading | success | success | 1 = 1 | PASS |
| UC5 | List batches and inspect a selected batch | read_only, read_only | read_only, read_only | 2 = 2 | PASS |
| UC6 | Confirm closure using remembered batch | pending_approval, success | pending_approval, success | 1 = 1 | PASS |
| NE1 | Recover from invalid numeric input | failed, success | failed, success | 1 = 1 | PASS |
| NE2 | Decline unsupported actuator action | unsupported | unsupported | 0 = 0 | PASS |
| NE3 | Reject observation for unknown batch | failed | failed | 0 = 0 | PASS |
| NE4 | Prevent duplicate harvest-lot overwrite | failed | failed | 2.5 = 2.5 | PASS |
| NE5 | Cancel incomplete batch without writing | clarification, cancelled | clarification, cancelled | 0 = 0 | PASS |

Five repetitions; full setup, turns, assertions, environment and timings: scenario_results.json.

Overall: {'passed': 55, 'total': 55}; context: {'passed': 10, 'total': 10}; negative/recovery: {'passed': 25, 'total': 25}.
Measured turns: 100. Latency ms: {'p50': 0.535852, 'p95': 0.871608, 'max': 3.00175}.

Sequential batch size 1; fresh on-disk SQLite DB per scenario per repetition. Timing uses perf_counter_ns around Bot.handle, including SQLite commits and response serialization; excludes DB/schema initialization, setup turns, terminal printing and network. No LLM, API, GPU, quantization or model inference.

These small, authored scenarios demonstrate covered behavior; they do not estimate accuracy on unrestricted language.
