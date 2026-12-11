"""Build an evidence-grounded PDF and editable HTML report.

Run the tests/evaluation first. Edit submission_details.json for verified team details.
Optional dependency: pip install -r requirements-report.txt
"""
import html
import json
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import Version as REPORTLAB_VERSION
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                               PageBreak, Preformatted, Image, KeepTogether)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'report'
OUT.mkdir(exist_ok=True)
details = json.loads((ROOT / 'submission_details.json').read_text())
unit = json.loads((ROOT / 'evidence/unit_results.json').read_text())
evaluation = json.loads((ROOT / 'evidence/scenario_results.json').read_text())
first = {r['scenario']: r for r in evaluation['results'] if r['repeat'] == 1}
members = details['members']
if not 1 <= len(members) <= 4:
    raise ValueError('Provide one to four known member records; incomplete rosters must be disclosed.')

NAVY = colors.HexColor('#153347')
TEAL = colors.HexColor('#087e83')
LIGHT = colors.HexColor('#eaf4f3')
GRAY = colors.HexColor('#52616b')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='ReportTitle', fontName='Helvetica-Bold', fontSize=31, leading=35,
                          textColor=NAVY, spaceAfter=16))
styles.add(ParagraphStyle(name='ReportH1', fontName='Helvetica-Bold', fontSize=21, leading=25,
                          textColor=NAVY, spaceAfter=13))
styles.add(ParagraphStyle(name='ReportH2', fontName='Helvetica-Bold', fontSize=12, leading=16,
                          textColor=TEAL, spaceBefore=10, spaceAfter=5))
styles.add(ParagraphStyle(name='ReportBody', fontName='Helvetica', fontSize=9.5, leading=13.2,
                          spaceAfter=8, textColor=NAVY))
styles.add(ParagraphStyle(name='SmallBody', fontName='Helvetica', fontSize=8, leading=10.6,
                          textColor=NAVY, spaceAfter=5))
styles.add(ParagraphStyle(name='Cell', fontName='Helvetica', fontSize=8, leading=10.5, textColor=NAVY))
styles.add(ParagraphStyle(name='CellHead', fontName='Helvetica-Bold', fontSize=8, leading=10.5,
                          textColor=colors.white))
styles.add(ParagraphStyle(name='CodeSmall', fontName='Courier', fontSize=7.5, leading=10,
                          backColor=colors.HexColor('#f3f6f8'), borderPadding=8, spaceAfter=9))

pages = []
def page(title, *blocks):
    pages.append((title, list(blocks)))
def p(text): return ('p', text)
def sub(text): return ('h2', text)
def table(headers, rows, widths): return ('table', headers, rows, widths)
def code(text): return ('code', text.strip())
def note(text): return ('note', text)
def fmt_rate(metric): return f"{metric['passed']}/{metric['total']}"


page('HydroTrace',
     p('GROUP 52  |  ASSIGNMENT 1 - PHASE I'),
     sub('Hydroponic crop-batch traceability coordinator'),
     p('BITS Pilani WILP | Conversational AI | S1-26_AIMLCZG521'),
     p('System design and core implementation | Python + CLI + SQLite | 10-mark group assessment'),
     note('PREPARED TECHNICAL REPORT - AI-assisted Prayogshala execution logs and nine screenshots are included. Pradhumn Singh identification is included. The remaining group roster and authentic personal contribution evidence require student verification. Video recording is not provided with this submission.'),
     table(['Name', 'Registration number'],
           [[m['name'], m['registration']] for m in members], [270, 215]),
     p('Email: ' + ', '.join(m.get('email', '') for m in members if m.get('email'))),
     p(details.get('roster_status', 'Roster supplied by the team.')),
     sub('Abstract'),
     p('HydroTrace is a bounded conversational application for recording crop batches, linking condition observations to the correct batch, recording harvest lots and retrieving harvest-to-batch lineage. A deterministic intent parser and multi-turn dialogue manager collect required fields and retain the current batch per session. SQLite persists batches, observations, harvests, session context and audit records. Actual database results determine all responses. Synthetic scenarios demonstrate clarification, context reuse, transactional integrity and graceful error recovery.'),
     p(f"Execution verification: {unit['tests_run']} automated tests; {evaluation['scenario_count']} scenario types repeated {evaluation['repeats']} times. All supplied farm inputs and demonstration bands are synthetic. No runtime LLM or external farm system is used."),
     p('Scope/approval status: ' + details['faculty_scope_status']))

page('1. Problem, users and use cases',
     p('Manual condition notes and harvest logs can lose the connection between a growing batch and the resulting harvest. Group 52 requires observations to remain attached to crop batches and harvest-to-batch lineage to be preserved. The proposed users are hydroponic farm operators, supervisors and traceability reviewers.'),
     p('Expected benefit: a conversational entry point that reduces repeated batch-ID entry while making records inspectable. This prototype demonstrates record integrity; reduced operator effort or farm productivity has not been measured.'),
     table(['ID / scenario', 'Example user input', 'Expected behavior and success criterion'], [
       ['UC1 Register batch', 'Create batch HB-001', 'Ask for crop, planting date and zone; create exactly one batch after all fields arrive.'],
       ['UC2 Log conditions', 'Record observation ph=6.1 ec=1.4 temp=22 date=2026-11-10', 'Reuse the selected batch; persist its reading values and event date.'],
       ['UC3 Record harvest / trace', 'Harvest 2.5 kg on 2026-11-20 lot H-001; Trace H-001', 'Persist H-001 linked to the correct batch; retrieve crop, zone and earlier observations.'],
       ['UC4 Flag reading', 'Record pH 8 on 2026-11-10', 'Retain the submitted value and show an illustrative demo-band flag.'],
       ['UC5 Inspect records', 'List batches; Show batch HB-001', 'Return stored batches and the selected batch details without mutation.'],
       ['UC6 Close batch', 'Close it; yes', 'Wait for confirmation, then close; reject new observations and harvests afterward.']
     ], [100, 175, 210]),
     sub('Scope boundaries'),
     p('Included: synthetic batch registration, observations, harvest records, lineage queries, basic context, validation and closure. Excluded: real sensors, physical crop control, automatic agronomic decisions, yield prediction, external notifications and live production deployment. Inputs use normalized dates and fixed units.'),
     p('The system must not claim success for a failed write. Missing information must trigger a targeted question. Unknown operations must not trigger an external action.'))

page('2. Architecture and data flow',
     ('diagram',),
     p('Figure 1. User-to-response pipeline. The CLI passes one turn to the dialogue manager. Parsed intent/slots and stored session state determine clarification or a domain call. All domain writes, audit entries and session updates commit in one transaction. A failure rolls back and yields a failed status.'),
     table(['Component', 'Interface / responsibility', 'Implementation'], [
       ['CLI', 'Interactive/script input, startup errors, formatted output', 'src/hydrotrace/cli.py'],
       ['Intent/slot parser', 'parse(text) -> intent + slots; regex and quoted key/value fields', 'dialogue.py: parse'],
       ['Dialogue manager', 'Bot.handle(text) -> structured status/message; clarify, remember, confirm', 'dialogue.py: Bot'],
       ['Domain/repository', 'Validate identifiers, dates, readings and batch state; execute parameterized SQL', 'store.py: Store'],
       ['Persistence', 'Batch/observation/harvest lineage, session state and audit events', 'SQLite file selected by --db']
     ], [95, 265, 125]),
     sub('Response grounding'),
     p('Templates use actual method results and database rows. There is no generated statement that a sensor was changed, a notification sent or a crop treatment performed. A successful action means a local SQLite write of a synthetic record.'))

page('3. Data model and technical decisions',
     table(['Entity', 'Key fields and relationships'], [
       ['batches', 'id (PK), crop, planted, zone, status active/closed'],
       ['observations', 'id (PK), batch_id (FK), observed date, optional ph/ec/temp, flags JSON'],
       ['harvests', 'id (PK), batch_id (FK), harvested date, kg > 0'],
       ['sessions', 'id (PK), state JSON containing most recent batch and pending action'],
       ['audit', 'id (PK), timestamp, action, entity ID and payload JSON']
     ], [100, 385]),
     p('Figure 2. Logical relationships: batches 1-to-many observations; batches 1-to-many harvests. Harvest lookup follows lot ID -> batch ID -> batch details and event-date-filtered observations. Session state does not replace domain data.'),
     sub('Integrity rules'),
     p('Batch and lot IDs are normalized and unique. Foreign keys are enabled. The application rejects missing/closed batches, invalid calendar dates, future actual-event dates, non-finite numbers and events preceding planting. Duplicate IDs cannot overwrite stored records. A harvested lot cannot be reassigned through the application. Multiple harvest lots may belong to one batch.'),
     table(['Choice', 'Why appropriate', 'Trade-off'], [
       ['Python standard library', 'Low setup cost; inspectable implementation', 'No semantic language model'],
       ['Regex and slot filling', 'Predictable domain actions and clarification', 'Limited paraphrase coverage'],
       ['SQLite', 'Local persistence, joins, constraints, transactions', 'No production access-control layer'],
       ['CLI', 'Matches Group 52 suggested stack; simple lab execution', 'Less discoverable than a GUI'],
       ['Template responses', 'Easy to verify against actual results', 'No open-ended agronomy answers']
     ], [105, 190, 190]),
     p('No pre-trained model, hosted chatbot, agent framework or RAG pipeline is configured. The core implements project-appropriate intent handling, backend logic and multi-turn memory directly.'))

page('4. Conversation design and core logic',
     sub('Intent recognition and slot collection'),
     p('Supported intents are create, observe, harvest, trace, show, list and close. Regex patterns recognize bounded English requests; shlex extracts explicit fields including quoted crop names. Missing slots are requested one at a time. Unknown fields, conflicting values and malformed quotes are rejected. Unsupported requests return a fallback without mutation.'),
     code('''User: Create batch HB-001
Bot:  Which crop is this batch growing? Example: lettuce.
User: lettuce
Bot:  What was the planting date? Use YYYY-MM-DD.
User: 2026-11-01
Bot:  Which growing zone? Example: Z1.
User: Z1
Bot:  Created synthetic batch HB-001 in the local database.'''),
     sub('Context and lifecycle'),
     p('Each session stores the most recent batch and an incomplete action. Observe, harvest, show and close can reuse that batch. A new batch registration never silently reuses the previous ID. A different action cannot replace an incomplete one without cancellation. reset context removes conversational state while retaining farm records. Closure has a separate yes/no confirmation state.'),
     table(['Status', 'Meaning'], [
       ['success', 'Actual local synthetic-record mutation completed'],
       ['read_only', 'Stored data/help returned; no domain mutation'],
       ['clarification', 'Required information missing; action not yet completed'],
       ['pending_approval', 'Closure awaiting user confirmation; no closure yet'],
       ['failed', 'Validation/storage failure; no successful mutation claimed'],
       ['unsupported / cancelled', 'No supported action / pending request abandoned']
     ], [125, 360]),
     p('These statuses distinguish completed, failed and pending actions. No external action simulation is represented as a real action. Full natural-language understanding and full conversation-history memory are outside Phase I scope.'))

page('5. Reproduction and deployment',
     p('Deploy as a local Python process in a BITS Prayogshala terminal. A writable directory is required for persistent SQLite files. There is no server endpoint or external service to provision. The application and tests have no third-party Python dependencies; report generation is optional tooling.'),
     code('''# From the project folder:
python3 --version
python3 run.py --db data/demo.db --session demo
python3 run_tests.py
python3 evaluate.py
python3 run.py --db :memory: --script docs/demo_inputs.txt'''),
     p('Use a fresh database name for a repeated creation demo. On Windows, py can replace python3 if that is the installed launcher. Python 3.10+ is the intended baseline; only the exact runtime below was verified in this preparation run.'),
     table(['Reproduction item', 'Recorded value'], [
       ['Unit-test environment', unit['execution_environment']],
       ['Scenario environment', evaluation['environment']],
       ['Python / SQLite', evaluation['python'] + ' / ' + evaluation['sqlite']],
       ['Platform / processor', evaluation['platform'] + ' / ' + evaluation['processor']],
       ['Evaluation recorded UTC', evaluation['recorded_utc']],
       ['Test workload', f"{evaluation['scenario_count']} scenarios x {evaluation['repeats']} repeats; {evaluation['measured_turns']} timed turns; sequential batch size 1"],
       ['Model / quantization / inference', 'Not applicable; deterministic parser and domain rules; CPU-only standard Python'],
       ['Report renderer', 'ReportLab ' + REPORTLAB_VERSION + '; pinned in requirements-report.txt']
     ], [145, 340]),
     sub('Measurement and deployment trade-offs'),
     p(evaluation['measurement']),
     p('Local deployment avoids model/API setup and supports reproducible offline use. It trades away shared production access, authentication, monitoring and broad language coverage. Dates use the runtime host date when rejecting future actual-event records; the lab clock must be correct.'))

scenario_rows = [[r['scenario'], r['title'], '/'.join(r['actual_statuses']), 'PASS' if r['passed'] else 'FAIL']
                 for r in first.values()]
page('6. Initial testing and measured results',
     p(f"Automated verification: {unit['tests_run']} tests executed, {unit['failures']} failures, {unit['errors']} errors. Checks include multi-turn registration, context reuse, restart persistence, session isolation, lineage integrity, chronology, invalid numbers, closure, rollback and database failure. Full actual output: evidence/unit_tests.txt and unit_results.json."),
     table(['ID', 'Scenario', 'Actual statuses (repeat 1)', 'Result'], scenario_rows, [35, 200, 205, 45]),
     sub('Metrics and interpretation'),
     p(f"Scenario completion: {fmt_rate(evaluation['scenario_pass'])} repeated scenario runs passed expected-status and stored-state assertions. Context use: {fmt_rate(evaluation['context_pass'])} across UC2 and UC6. Negative/recovery: {fmt_rate(evaluation['negative_pass'])} across NE1-NE5. Targets for this fixed acceptance suite were 100% on each measure, because each covers a required deterministic behavior."),
     p(f"Per-turn latency: p50 {evaluation['latency_ms']['p50']:.3f} ms; p95 {evaluation['latency_ms']['p95']:.3f} ms; maximum {evaluation['latency_ms']['max']:.3f} ms across {evaluation['measured_turns']} timed turns. The local responsiveness objective was p95 below 1000 ms for these small synthetic records. These values exclude initialization and terminal printing and do not predict production performance."),
     p('Expected statuses, actual responses, SQL state oracles and all five repetitions are recorded in evidence/scenario_results.json. These are small authored acceptance tests, not independent estimates of unrestricted language accuracy or real-farm safety. No unmeasured accuracy claim is made.'))

def excerpt(scenario, turn_indexes=None):
    r = first[scenario]
    rows = r['transcript']
    if turn_indexes is not None:
        rows = [rows[i] for i in turn_indexes]
    lines = []
    for row in rows:
        lines.append('User: ' + row['user'])
        response = row['response']
        if 'data' in response:
            # An exact JSON data excerpt is labelled; full response is in evidence.
            data = response['data']
            if scenario == 'UC3':
                selected = data['harvest']
            elif scenario == 'UC5':
                selected = {'id': data['id'], 'crop': data['crop'], 'zone': data['zone']}
            else:
                selected = {'id': data['id']}
            lines.append('Bot [' + response['status'] + '] data excerpt:')
            lines += json.dumps(selected, indent=2).splitlines()
        else:
            lines.append('Bot [' + response['status'] + ']: ' + response['message'])
    return '\n'.join(lines)

page('7. Working conversation evidence',
     p('The following are actual first-repetition turns from the recorded Prayogshala scenario run using synthetic data. Each scenario has its own fresh database. Setup turns are included in the complete evidence file. Long JSON responses are explicitly excerpted here; full transcripts are in evidence/conversation_transcripts.txt.'),
     sub('UC1 - Clarification completes registration'), code(excerpt('UC1')),
     sub('UC2 - An earlier batch is used without repeating its ID'),
     p('Setup: HB-001 was created in the same session. The following observation request omits the batch ID, and the stored-state assertion verifies batch_id=HB-001.'),
     code(excerpt('UC2', [0])),
     sub('UC3 - Harvest is linked to the correct batch'),
     p('Setup: HB-001 and its November 10 observation exist. The harvest request reuses session context; trace follows its stored foreign key.'),
     code(excerpt('UC3')))

page('8. Inspection, negative tests and recovery',
     sub('UC4 - Preserve and flag an unusual reading'), code(excerpt('UC4')),
     sub('UC5 - Inspect a selected record'),
     p('Setup: HB-001 (lettuce) and HB-002 (basil) exist. List batches returned two records; the selected detail response is excerpted below.'),
     code(excerpt('UC5', [1])),
     sub('NE1 - Invalid input does not crash the application'), code(excerpt('NE1')),
     sub('NE2 - Unsupported action cannot become a false success'), code(excerpt('NE2')),
     p('Additional safeguards verified by automated tests: failed audit insertion rolls back the corresponding domain write; a closed database returns failed; duplicate harvest lots cannot overwrite weights; observations after a harvest date are excluded from that harvest trace. Closure remains pending until an explicit yes.'))

page('9. Limitations, governance and Phase II',
     sub('Current limitations and known constraints'),
     p('The parser supports a bounded command language, not arbitrary English. Ambiguous requests usually trigger slot questions or fallback; there is no confidence-calibrated semantic interpretation. Each session remembers only one most recent batch and one pending action, not a complete conversation. Unsupported wording may need rephrasing using help.'),
     p('Observation flags use synthetic demo bands: pH 5.5-6.5, EC 1.0-2.5 mS/cm and temperature 18-26 C. They exercise validation/flagging logic only. They are not crop-specific, experimentally validated or authoritative horticultural recommendations. A normal-band response is not a crop-health assessment.'),
     p('There is no harvest mass balance, yield forecasting, sensor calibration check or automatic agronomic intervention. Batches can have multiple harvests and are closed manually. Event-date filtering excludes later observations, but backdated records added later can appear in a trace; this is not a historical as-known-at-the-time view.'),
     p('SQLite constraints protect relational links through the application, but anyone with file access can modify the database. Audit records are not tamper-proof. Session IDs are not access control. Role-based approval, authentication, migrations, concurrent-load validation, retention controls and production observability are not implemented.'),
     sub('Data and action boundaries'),
     p('Only synthetic farm data is supplied; no credentials or private personal records are needed. SQL is parameterized. The application cannot invoke a pump, send a message or call an external API. User confirmation is required for closure, but it is not a supervisor-authorization system.'),
     sub('Proposed Phase II extension - approval required'),
     table(['Extension', 'Proposed implementation and evaluation'], [
       ['Sensor ingestion', 'Import authorized readings with batch/device mapping, timestamps, duplicate detection and quality flags.'],
       ['Batch analytics', 'Visualize event-date trends and harvest summaries; validate aggregation and lineage.'],
       ['Knowledge retrieval', 'Retrieve approved crop-protocol passages with citations; evaluate groundedness and abstention.'],
       ['Notifications', 'Add explicitly simulated or authorized tools with clear outcome states and retry/idempotency tests.']
     ], [115, 370]),
     p('Maintain the same repository and preserve the submitted Phase I snapshot. Submit the intended extension through the prescribed process and obtain faculty approval before implementing Phase II.'))

contribution_rows = [[m['name'], m['module'], m['actual_contribution'], m['commits'], m['video_timestamp']]
                     for m in members]
page('10. Personal contribution and demonstration',
     note('The initial application, tests, docs and report were AI-assisted/generated. Only the supplied student identity is listed below. Personal ownership must be supported by actual work, commits and demonstration evidence.'),
     table(['Name', 'Technical scope', 'Actual contribution', 'Commit IDs', 'Video time'], contribution_rows,
           [85, 125, 135, 70, 70]),
     sub('Pradhumn Singh - walkthrough preparation'),
     table(['Item', 'What to prepare and demonstrate'], [
       ['Identity and scope', 'Introduce Pradhumn Singh, registration 2025aa05973, the Group 52 topic and the personal technical scope actually completed.'],
       ['Code explanation', 'Identify the actual files/functions reviewed and changed; explain the design and a real challenge/resolution.'],
       ['Live execution', 'Run the owned module and relevant conversation scenario in Prayogshala; show actual outcomes.'],
       ['Tests and evidence', 'Explain relevant assertions and saved results; connect personal work to real commits and video timestamps.'],
       ['Links and disclosure', 'Verify repository and Stream playback links; retain accurate AI-assistance disclosure.']
     ], [110, 375]),
     p('The assignment specifies a four-member group and a 12-20 minute group recording. Other identities are omitted because they were not supplied. This personal-details version does not establish approval for an individual submission. Resolve the group roster or obtain an explicit faculty-approved exception before final submission.'),
     sub('Personal challenge and resolution'),
     p(' | '.join(m['name'] + ': ' + m['challenge_resolution'] for m in members)),
     p('Complete the personal declaration in CONTRIBUTIONS.md after verification. Keep the report, source commits and recording consistent.'))

screens = details.get('screenshots', [])
evidence_blocks = [p(details['institutional_execution_notes']),
                   p('The supplied lab logs and screenshots document actual AI-assisted execution. Each member must still explain and demonstrate their own genuine technical work in the recording.')]
if not screens:
    evidence_blocks += [table(['Required institutional capture', 'Current evidence status'], [
        ['P1 Environment / version', 'Pending actual BITS Prayogshala screenshot'],
        ['P2 Code structure / startup', 'Pending actual BITS Prayogshala screenshot'],
        ['P3 Multi-turn batch / observation', 'Pending actual BITS Prayogshala screenshot'],
        ['P4 Harvest / lineage query', 'Pending actual BITS Prayogshala screenshot'],
        ['P5 Invalid input / recovery', 'Pending actual BITS Prayogshala screenshot'],
        ['P6 Automated tests / evaluation', 'Pending actual BITS Prayogshala screenshot']
    ], [230, 255]), note('No institutional screenshots, student execution or completed video have been fabricated. Add actual images with captions to submission_details.json and rebuild this report.')]
else:
    evidence_blocks += [p('The following images are supplied through submission_details.json. The team must verify the provenance, caption, operator and date of each image before submission.')]
page('11. Institutional evidence and submission links', *evidence_blocks,
     sub('Submission links and approval status'),
     p('GitHub repository: ' + details['github_url']),
     p('Repository visibility: ' + details.get('repository_visibility', 'Not recorded') + '. ' + details.get('faculty_repository_access', 'Verify faculty access before submission.')),
     p('Microsoft Stream: ' + details['stream_url']),
     p('Scope/approval record: ' + details['faculty_scope_status']),
     p('The assignment-1 tag identifies the uploaded Phase I snapshot. The initial AI-assisted scaffold is preserved as initial-ai-scaffold and the lab run as prayogshala-evidence. Personal contribution evidence requires student verification; video recording is not provided.'))
for i, shot in enumerate(screens):
    path = (ROOT / shot['path']).resolve()
    path.relative_to(ROOT.resolve())
    if not path.is_file():
        raise FileNotFoundError(path)
    page(f"11.{i+1} Institutional evidence", ('image', str(path), shot['caption']))

page('12. References, AI disclosure and final checks',
     sub('Sources'),
     p('[1] BITS Pilani WILP, Conversational AI, S1-26_AIMLCZG521, Assignment 1 - Phase I brief supplied by the user. Appendix A, Group 52 defines the hydroponic crop-batch traceability topic. Pages 1-4 define D1-D5, reproducibility, team evidence and submission requirements. No due date is specified in the supplied brief.'),
     p('[2] Python documentation, sqlite3 - DB-API 2.0 interface for SQLite databases. https://docs.python.org/3/library/sqlite3.html'),
     p('[3] Python documentation, unittest - Unit testing framework. https://docs.python.org/3/library/unittest.html'),
     p('[4] Python documentation, shlex - Simple lexical analysis. https://docs.python.org/3/library/shlex.html'),
     p('[5] SQLite, Foreign Key Support. https://www.sqlite.org/foreignkeys.html'),
     p('Official technical sources were consulted on 11 December 2026. They support storage, parameterized queries, testing and lexical parsing. No external farm dataset, crop protocol or agronomic threshold source was used.'),
     sub('AI assistance'),
     p('OpenAI Codex interpreted the brief and generated the initial architecture, application/test/evaluation code, synthetic inputs, documentation and report, ran local validation, and operated the user-opened Prayogshala JupyterLab to run tests and capture screenshots. The request was to prepare a Group 52 Phase I assignment package. No LLM is used at runtime. The extent of assistance is substantial and is recorded in AI_DISCLOSURE.md. All credited students must independently review, understand, test, contribute to and be able to defend the submitted implementation under the applicable course rules.'),
     sub('Required before submission'),
     p('Complete four-member identity and authentic contribution evidence; review the included Prayogshala results and screenshots; review the public GitHub repository and the assignment-1 snapshot; the required video recording is not included in this submission; complete the declaration; review AI disclosure; regenerate and inspect this PDF; verify the Taxila deadline and upload process.'),
     p('Submit the report as Group_52_A1_PhaseI_Report.pdf with the required repository/video links and supporting evidence. docs/SUBMISSION_CHECKLIST.md contains the detailed completion sequence.'))


def architecture():
    d = Drawing(485, 245)
    boxes = [(130, 207, 225, 30, 'User / CLI: one turn'),
             (130, 160, 225, 30, 'Intent + slot parser'),
             (130, 113, 225, 30, 'Dialogue manager + context'),
             (130, 66, 225, 30, 'Validation + domain repository'),
             (130, 12, 225, 37, 'SQLite: domain + sessions + audit')]
    for x, y, w, h, label in boxes:
        d.add(Rect(x, y, w, h, rx=5, fillColor=LIGHT, strokeColor=TEAL, strokeWidth=.8))
        d.add(String(x+w/2, y+h/2-3, label, textAnchor='middle', fontName='Helvetica-Bold',
                     fontSize=9, fillColor=NAVY))
    for top, bottom in [(207, 190), (160, 143), (113, 96), (66, 49)]:
        d.add(Line(242, top, 242, bottom+3, strokeColor=TEAL))
        d.add(Polygon([239, bottom+6, 245, bottom+6, 242, bottom], fillColor=TEAL, strokeColor=TEAL))
    d.add(String(0, 133, 'Missing slots:', fontSize=8, fillColor=GRAY))
    d.add(String(0, 120, 'ask a question', fontSize=8, fillColor=GRAY))
    d.add(Line(130, 128, 95, 128, strokeColor=GRAY))
    d.add(String(365, 83, 'Failure:', fontSize=8, fillColor=GRAY))
    d.add(String(365, 70, 'rollback', fontSize=8, fillColor=GRAY))
    d.add(Line(355, 81, 390, 81, strokeColor=GRAY))
    d.add(String(0, 36, 'Response uses actual', fontSize=8, fillColor=GRAY))
    d.add(String(0, 23, 'result / stored data', fontSize=8, fillColor=GRAY))
    return d


def para(text, style='ReportBody'):
    value = escape(str(text)).replace('\n', '<br/>')
    url = details.get('github_url', '')
    if url.startswith('https://github.com/') and url in str(text):
        safe_url = escape(url, {'\"': '&quot;'})
        value = value.replace(escape(url), '<link href=\"' + safe_url + '\" color=\"#087e83\">' + escape(url) + '</link>')
    return Paragraph(value, styles[style])


def pdf_table(block):
    _, headers, rows, widths = block
    converted = [[para(cell, 'CellHead') for cell in headers]]
    converted += [[para(cell, 'Cell') for cell in row] for row in rows]
    t = Table(converted, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY), ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f0f5f7')]),
        ('LINEBELOW', (0,0), (-1,0), .7, NAVY),
        ('LINEBELOW', (0,1), (-1,-1), .25, colors.HexColor('#d8e1e5')),
        ('LEFTPADDING', (0,0), (-1,-1), 7), ('RIGHTPADDING', (0,0), (-1,-1), 7),
        ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7)]))
    return [t, Spacer(1, 8)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor('#d8e1e5'))
    canvas.line(54, 50, A4[0]-54, 50)
    canvas.setFont('Helvetica', 7)
    canvas.setFillColor(GRAY)
    canvas.drawString(54, 36, 'GROUP 52  |  HYDROTRACE  |  PHASE I')
    canvas.drawRightString(A4[0]-54, 36, f'{doc.page}')
    canvas.setFont('Helvetica', 7)
    canvas.drawString(54, A4[1]-32, 'BITS PILANI WILP  /  CONVERSATIONAL AI  /  S1-26_AIMLCZG521')
    canvas.restoreState()


story = []
html_pages = []
for index, (title, blocks) in enumerate(pages):
    if index:
        story.append(PageBreak())
    story.append(para(title, 'ReportTitle' if index == 0 else 'ReportH1'))
    hs = ['<section class="page"><h1>' + html.escape(title) + '</h1>']
    for block in blocks:
        kind = block[0]
        if kind in ('p', 'h2'):
            story.append(para(block[1], 'ReportH2' if kind == 'h2' else 'ReportBody'))
            tag = 'h2' if kind == 'h2' else 'p'
            body = html.escape(block[1])
            url = details.get('github_url', '')
            if url.startswith('https://github.com/') and url in block[1]:
                body = body.replace(html.escape(url), '<a href=\"' + html.escape(url, quote=True) + '\">' + html.escape(url) + '</a>')
            hs.append(f'<{tag}>' + body + f'</{tag}>')
        elif kind == 'note':
            t = Table([[para(block[1], 'SmallBody')]], colWidths=[485])
            t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), LIGHT),
                                   ('BOX', (0,0), (-1,-1), .5, TEAL),
                                   ('TOPPADDING', (0,0), (-1,-1), 10),
                                   ('BOTTOMPADDING', (0,0), (-1,-1), 8)]))
            story += [t, Spacer(1, 10)]
            hs.append('<aside>' + html.escape(block[1]) + '</aside>')
        elif kind == 'code':
            wrapped = '\n'.join('\n'.join(textwrap.wrap(line, width=97, subsequent_indent='  ',
                                                    replace_whitespace=False) or [''])
                                for line in block[1].splitlines())
            story.append(Preformatted(escape(wrapped), styles['CodeSmall']))
            hs.append('<pre>' + html.escape(block[1]) + '</pre>')
        elif kind == 'table':
            story.extend(pdf_table(block))
            hs.append('<table><thead><tr>' + ''.join('<th>'+html.escape(str(c))+'</th>' for c in block[1]) + '</tr></thead><tbody>')
            for row in block[2]:
                hs.append('<tr>' + ''.join('<td>'+html.escape(str(c))+'</td>' for c in row) + '</tr>')
            hs.append('</tbody></table>')
        elif kind == 'diagram':
            story += [architecture(), Spacer(1, 8)]
            hs.append('''<div class="diagram">User / CLI: one turn<br/>&#8595;<br/>Intent + slot parser<br/>&#8595;<br/>Dialogue manager + context<br/>&#8595;<br/>Validation + domain repository<br/>&#8595;<br/>SQLite: batches, observations, harvests, sessions, audit<br/><small>Missing fields: ask a question. Failure: rollback. Response: actual result.</small></div>''')
        elif kind == 'image':
            image_path, caption = block[1:]
            iw, ih = ImageReader(image_path).getSize()
            scale = min(485/iw, 550/ih)
            story += [Image(image_path, width=iw*scale, height=ih*scale), Spacer(1, 10), para(caption)]
            rel = Path(image_path).relative_to(ROOT).as_posix()
            hs.append('<img src="../' + html.escape(rel, quote=True) + '"/><p>' + html.escape(caption) + '</p>')
    hs.append('</section>')
    html_pages.append('\n'.join(hs))

pdf_path = OUT / 'Group_52_A1_PhaseI_Report.pdf'
doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=54, rightMargin=54,
                        topMargin=58, bottomMargin=64,
                        title='HydroTrace - Group 52 - Assignment 1 Phase I',
                        author='Group 52; AI-assisted prepared package; member details pending')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
css = '''body{margin:0;background:#e8eef1;color:#153347;font:14px/1.5 Arial,sans-serif}.page{box-sizing:border-box;width:210mm;min-height:297mm;margin:20px auto;padding:18mm;background:white;box-shadow:0 2px 12px #bccad1}h1{font-size:29px;line-height:1.15}h2{color:#087e83;font-size:17px;margin:20px 0 8px}p{margin:10px 0}table{width:100%;border-collapse:collapse;font-size:12px;margin:14px 0}th{background:#153347;color:white;text-align:left}td,th{padding:9px;vertical-align:top;border-bottom:1px solid #d8e1e5}tr:nth-child(even){background:#f0f5f7}pre{background:#f3f6f8;padding:12px;font-size:11px;white-space:pre-wrap;overflow-wrap:anywhere}aside,.diagram{padding:15px;background:#eaf4f3;border:1px solid #087e83}.diagram{text-align:center;line-height:1.8}img{max-width:100%;height:auto}@media print{body{background:white}.page{margin:0;width:auto;min-height:0;box-shadow:none;padding:0;break-after:page}table,pre,aside{break-inside:avoid}@page{size:A4;margin:18mm}}'''
html_path = OUT / 'Group_52_A1_PhaseI_Report.html'
html_path.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>HydroTrace Group 52 Phase I</title><style>' + css + '</style></head><body>\n' + '\n'.join(html_pages) + '\n</body></html>')
print(f'Wrote {pdf_path.name} and {html_path.name}; {len(pages)} designed sections.')
