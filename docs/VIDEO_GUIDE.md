# Microsoft Stream recording guide - target 16 minutes

Use this as an agenda, not as a claim of completed participation. Replace member numbers with actual names and record the final timestamps after recording. Each presenter must explain and execute their genuine work. The same person must not speak on behalf of all four.

| Time budget | Presenter | Show and explain |
|---|---|---|
| 00:00-01:00 | Coordinator | Identify all four members/registrations; Group 52 problem; synthetic-data scope; Phase I goals |
| 01:00-04:00 | Member 1 | Prayogshala terminal, repository tree and startup; actual input/parser code; quoted fields, valid request and malformed input; real design trade-off/challenge |
| 04:00-07:00 | Member 2 | Actual dialogue module and session JSON; create batch through clarification, then observation without repeating batch ID; cancel/reset and confirmation; real challenge |
| 07:00-10:00 | Member 3 | Actual schema/domain code; save observations and harvest; trace lot to batch; reject duplicate lot or earlier-than-planting event; explain transactions/FKs and real challenge |
| 10:00-13:00 | Member 4 | Actual test/evaluation code and assertions; run tests; show invalid-input recovery and unsupported tool response; explain metric denominators, repeated runs and real challenge |
| 13:00-15:00 | All, with coordinator | Five use cases/evidence recap; current limits; proposed sensor/analytics/retrieval/notification extension; actual contribution commit mapping |
| 15:00-16:00 | Coordinator | Reproduction commands, AI disclosure, GitHub/Stream/report consistency and closing |

Before recording: test microphone and font size; use a fresh database; do not show credentials; ensure every member gets meaningful execution and speaking time. During recording, show the code you actually ran and real results. Avoid reading screenshots or slides as a substitute for execution.

Suggested commands:

```bash
python3 --version
python3 run.py --db data/recording.db --session recording
python3 run_tests.py
python3 evaluate.py
git log --oneline --all --decorate
```

Suggested live flow: register HB-001 through clarification; record pH/EC/temp; record an unusual pH flag; save H-001; trace it; reject ph=bad, then correct it; close HB-001 only after yes; reject another harvest from the closed batch. Do not reuse the recording database from a rehearsal unless you intend to demonstrate duplicate handling.

After recording: upload to Microsoft Stream; test playback using institutional access and faculty permissions; paste the actual link; capture real segment timestamps and update the contribution matrix. The initial package cannot provide a recording or timestamp evidence for the team.
