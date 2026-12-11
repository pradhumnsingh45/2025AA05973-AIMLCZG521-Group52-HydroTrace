# HydroTrace - Group 52, Assignment 1, Phase I

**Hydroponic crop-batch traceability coordinator** for BITS Pilani WILP Conversational AI (S1-26_AIMLCZG521).

An executable, offline conversational CLI that registers crop batches, records condition observations, saves harvest lots, and retrieves harvest-to-batch lineage. It uses Python, deterministic intent recognition, multi-turn slot filling, session memory, transactional SQLite storage, and explicit result statuses. All supplied farm records are **synthetic**.

## Recorded lab run

The project was run through the user-opened BITS Prayogshala JupyterLab terminal with AI assistance. Python 3.12.3 / SQLite 3.45.1: 36 tests and 55/55 scenario runs passed. Nine original screenshots and execution notes are in `evidence/prayogshala/` and `evidence/PRAYOGSHALA_RUN.md`. Individual member contribution and recording evidence remain pending. The supplied `data/prayogshala_live.db` contains the completed synthetic live demonstration; use a new database filename for a fresh run.

## Start here

1. Open a terminal in this folder. Use Python 3.10 or later with the standard `sqlite3` module. The supplied evidence records the exact runtime used for the recorded run; other Python versions require a fresh test run.
2. Start the chatbot:

   ```bash
   python3 run.py
   ```

   On Windows use `py` in place of `python3` if needed. No API key, model download, paid account or pip package is required for the application.

3. Try a conversation:

   ```text
   Create batch HB-001
   lettuce
   2026-11-01
   Z1
   Record pH 6.1 on 2026-11-10
   Harvest 2.5 kg on 2026-11-20 lot H-001
   Trace harvest H-001
   ```

The chatbot asks only for missing registration fields. The observation and harvest inherit `HB-001` from the conversation. Trace returns the harvest ID, weight, date, batch, crop, planting date, zone, and observations dated on/before harvest.

## Reproduce and inspect evidence

```bash
python3 run_tests.py
python3 evaluate.py
python3 run.py --db :memory: --script docs/demo_inputs.txt
```

The first command produces `evidence/unit_tests.txt` and `unit_results.json`. The second produces `scenario_results.json`, `scenario_results.md`, and `conversation_transcripts.txt`. It runs 11 scenarios five times with fresh on-disk SQLite databases. These commands overwrite their generated evidence with the new run; preserve the supplied snapshot if you need to compare runs. The third command runs the synthetic demonstration without retaining a database.

For a persistent demo use a fresh filename:

```bash
python3 run.py --db data/my-demo.db --session member1 --script docs/demo_inputs.txt
python3 run.py --db data/my-demo.db --session member1
```

Running the creation script again against that same database correctly produces duplicate-ID failures. Session IDs select persistent conversation contexts; they are not authentication credentials. `reset context` clears the current session's remembered batch and incomplete action; domain records remain. `cancel` abandons the current incomplete action. Use `exit` to leave interactive mode.

## Supported language and units

| Intent | Example |
|---|---|
| Register | `Create batch HB-003 crop="red lettuce" planted=2026-11-01 zone=Z3` |
| Observe | `Record observation batch=HB-003 ph=6.1 ec=1.4 temp=22 date=2026-11-10` |
| Observe using context | `Record pH 6.2 on 2026-11-12` |
| Harvest | `Harvest 2.5 kg from HB-003 on 2026-11-20 lot H-003` |
| Trace | `Trace harvest H-003` |
| View | `Show batch HB-003`, `Show it`, `List batches` |
| Close | `Close batch HB-003`, followed by `yes` or `no` |

Dates are actual event dates in YYYY-MM-DD format, not planned dates. EC is mS/cm, temperature is Celsius, harvest weight is kg; there is no unit conversion. At least one of pH, EC or temperature is required for an observation. Unknown words and unrestricted paraphrases may not be understood: type `help` for the bounded command language. Multiword field values must be quoted when using `key=value` syntax.

## Architecture and interfaces

```text
User -> CLI -> intent/slot parser -> session-aware dialogue manager
                                         |
                                 validation/domain actions
                                         |
                      SQLite: batches, observations, harvests,
                              sessions and audit records
                                         |
                         structured status + grounded response
```

- `src/hydrotrace/cli.py`: interactive/script interface; startup errors; exit handling.
- `src/hydrotrace/dialogue.py`: `parse(text)`, `Bot.handle(text)`, slot questions, context reuse, confirmation, response formatting.
- `src/hydrotrace/store.py`: `Store.create/observe/harvest/detail/trace/close_batch`; validation and parameterized SQL.
- `tests/test_hydrotrace.py`: independent behavior and persistence checks.
- `docs/architecture.md`: pipeline, schema relationships, state transitions and trade-offs.

`Bot.handle` returns a dictionary with `status`, `message`, and optional `data`, `flags` or `observation_id`. Statuses distinguish actual local writes (`success`), queries (`read_only`), incomplete requests (`clarification`), pending closure (`pending_approval`), invalid/failed execution (`failed`), unsupported requests and cancellation. No operation is executed against an external farm, sensor or actuator; successful actions are actual writes to a local database containing synthetic records.

SQLite transactions include domain writes, audit insertion and session updates. Any database error rolls back the action and the bot does not claim success. Primary keys prevent batch/lot overwrite; foreign keys preserve lineage. Only the dialogue layer is the supported application write interface; direct manual SQL bypasses application date and state checks.

## Evaluation and current limits

See `evidence/` for actual generated results and the report for measurement definitions. Automated tests cover 36 cases; scenario evaluation covers six normal/context workflows and five negative/recovery workflows, repeated five times. These are authored tests, not a held-out natural-language benchmark. No general NLP accuracy claim is made.

The implementation has no LLM, retrieval pipeline, sensor integration, login/authorization, notifications, crop-specific scientific recommendations, automatic approval roles, immutable external audit store, migration system or multi-user production deployment. The synthetic demo alert bands (pH 5.5-6.5, EC 1.0-2.5, temperature 18-26 C) exist solely to exercise flag logic and are **not validated growing advice**. Physical plausibility bounds are broad input checks. There is no yield forecast or mass-balance accounting. Events can be backdated; trace filters event dates and is not an as-known-at-the-time historical snapshot. The database itself is not tamper-proof. The most recent batch and incomplete action are retained per session; full dialogue history is not persisted by the interactive CLI.

## Deployment and Phase II

Run the same code in a BITS Prayogshala terminal with a writable local directory. Capture the actual startup, test and conversation output there. No network server is exposed. The benefit is a small, inspectable, reproducible system; the trade-off is a bounded language interface and single-machine deployment. Proposed Phase II: sensor ingestion, batch analytics, cited retrieval over approved growing protocols and notification tools. Faculty approval is required before Phase II implementation.

## Report and submission

- `report/Group_52_A1_PhaseI_Report.pdf`: prepared technical report; pending team evidence is explicitly marked.
- `report/Group_52_A1_PhaseI_Report.html`: editable/printable report with the same content.
- `submission_details.json`: enter names, registration numbers, verified links, actual contribution evidence and institutional execution notes, then rebuild the report.
- `docs/SUBMISSION_CHECKLIST.md`: remaining required submission work.
- `docs/VIDEO_GUIDE.md`: 16-minute four-member recording plan.
- `CONTRIBUTIONS.md`: proposed technical work and actual evidence fields; not a completed ownership claim.
- `AI_DISCLOSURE.md`: AI-generated components and required team verification.
- `STREAM_LINK.txt`, `GITHUB_LINK.txt`: replace the pending entries after creating and verifying those resources.

To regenerate the PDF/HTML after editing details and running tests:

```bash
python3 -m venv .venv
# macOS/Linux:
.venv/bin/python -m pip install -r requirements-report.txt
.venv/bin/python build_report.py
# Windows equivalent: .venv\Scripts\python instead of .venv/bin/python
```

The report renderer is optional tooling; the application remains dependency-free. Replace pending evidence sections only with authentic evidence. Every member must make, understand, test and demonstrate their own technical contribution. Do not treat the generated proposed module split as completed member work.

## GitHub repository

Repository: [2025AA05973-AIMLCZG521-Group52-HydroTrace](https://github.com/pradhumnsingh45/2025AA05973-AIMLCZG521-Group52-HydroTrace).

The repository is **private**. The owner can access it; faculty access must be granted and verified before submitting the link. The current prepared Phase I upload is tagged `assignment-1`; `initial-ai-scaffold` preserves the starting code and `prayogshala-evidence` preserves the lab-evidence update. Commit authorship remains explicitly AI-attributed. These commits do not establish student technical contributions.

Use the same repository for Phase II. See `docs/GITHUB_HANDOFF.md` for cloning, updating and handling the preserved tags. The downloadable package also includes a Git bundle for offline recovery.

## References

- Course-provided Assignment 1 Phase I brief, supplied by the user; Appendix A, Group 52, plus D1-D5 and submission requirements.
- Python `sqlite3`: https://docs.python.org/3/library/sqlite3.html
- Python `unittest`: https://docs.python.org/3/library/unittest.html
- Python `shlex`: https://docs.python.org/3/library/shlex.html
- SQLite foreign keys: https://www.sqlite.org/foreignkeys.html

Sources support implementation techniques. No external agronomic dataset or authoritative crop threshold source was used; all example data and flag bands are synthetic.
