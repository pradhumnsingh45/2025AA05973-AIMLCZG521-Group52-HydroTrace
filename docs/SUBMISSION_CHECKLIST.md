# Finish these items before uploading to Taxila

The code, AI-assisted Prayogshala execution, test logs and nine screenshots are prepared. See evidence/PRAYOGSHALA_RUN.md. Pradhumn Singh identity and the public GitHub link are included. Personal contribution/declaration and group status require student verification. Video is not provided, and Taxila submission will be performed by the student. The sequence below also explains how members can reproduce the run themselves.

1. Confirm the Group 52 topic/scope through the prescribed Taxila process; record approval status accurately. Include the proposed Phase II extension; obtain faculty approval before starting Phase II implementation.
2. Enter exactly four names and registration numbers, coordinator, actual source ownership and commit evidence in `submission_details.json` and `CONTRIBUTIONS.md`. Make genuine member contributions; do not relabel the AI scaffold as individual work.
3. Run the application, `python3 run_tests.py`, `python3 evaluate.py`, and a live multi-turn conversation in **BITS Prayogshala**. Save genuine screenshots of the environment, startup, normal workflow, trace output, failed input/recovery and test results. Screenshot placeholder boxes in the initial report are not evidence.
4. Put real institutional screenshots in `evidence/prayogshala/`. List each relative image path and caption (including operator/date) in `submission_details.json` under `screenshots`, e.g. `{"path":"evidence/prayogshala/startup.png","caption":"P1: actual operator/date and startup"}`. Use PNG or JPEG. Update `institutional_execution_notes` with genuine run details. When actually running in Prayogshala, use `python3 run_tests.py --environment "BITS Prayogshala; actual operator/date"` and the same flag for `evaluate.py`. Do not use that label on another computer. Preserve the original local snapshot separately if useful.
5. The public GitHub repository is linked in GITHUB_LINK.txt and the report. Read access without authentication has been verified. The current upload is preserved by assignment-1; initial-ai-scaffold and prayogshala-evidence preserve earlier snapshots. Use the same repository for both phases. Preserve published tags and follow docs/GITHUB_HANDOFF.md for later updates.
6. Record a 12-20 minute screen-and-voice demonstration in which each member identifies themselves, explains their real files/functions and design decisions, runs their own module, and describes a genuine challenge/resolution. Use VIDEO_GUIDE.md; record actual timestamps.
7. Upload to Microsoft Stream, verify institutional/faculty playback permissions, and update `STREAM_LINK.txt` and `submission_details.json` with the real URL and timestamps.
8. Retain and review `AI_DISCLOSURE.md`. Fill in the signed contribution declaration only after verification. Add any sources actually used by the team.
9. Rebuild the report with `python3 build_report.py` in an environment with `requirements-report.txt` installed. Inspect every page, all screenshot captions, links, names, test counts, dates and final ownership. Add signed declarations/approval evidence as required by your submission process.
10. Submit `Group_52_A1_PhaseI_Report.pdf`, GitHub URL, Microsoft Stream URL, contribution matrix and required supporting evidence through Taxila. Verify the actual deadline and upload procedure in Taxila; the supplied brief gives no specific submission date.

## Screenshot list to capture

- P1: BITS Prayogshala environment and Python version, with no passwords or private information visible.
- P2: Repository structure and successful application startup.
- P3: Batch registration through missing-slot clarification and context-based observation.
- P4: Harvest creation and trace output linking the same lot to the correct batch.
- P5: Invalid input rejected followed by corrected input succeeding.
- P6: Automated tests and scenario evaluation output.

All screenshots should be readable, captioned and mapped to a requirement. Screenshots supplement executable code and logs; they do not replace them.
