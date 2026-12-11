"""Reproducible end-to-end scenario evaluation using isolated on-disk databases."""
import argparse
import json
import math
import platform
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from hydrotrace.store import Store
from hydrotrace.dialogue import Bot

C = 'Create batch HB-001 crop=lettuce planted=2026-11-01 zone=Z1'
O = 'Record observation ph=6.1 ec=1.4 temp=22 date=2026-11-10'
H = 'Harvest 2.5 kg on 2026-11-20 lot H-001'

# Test oracles examine persisted state as well as dialogue statuses.
SCENARIOS = [
    dict(id='UC1', title='Register batch through clarification', category='core',
         turns=['Create batch HB-001', 'lettuce', '2026-11-01', 'Z1'],
         statuses=['clarification'] * 3 + ['success'],
         sql="SELECT count(*) FROM batches WHERE id='HB-001' AND crop='lettuce' AND zone='Z1'", expected=1),
    dict(id='UC2', title='Record conditions using remembered batch', category='context',
         setup=[C], turns=[O, 'Show it'], statuses=['success', 'read_only'],
         sql="SELECT count(*) FROM observations WHERE batch_id='HB-001' AND ph=6.1 AND ec=1.4 AND temp=22", expected=1),
    dict(id='UC3', title='Preserve harvest-to-batch lineage', category='core',
         setup=[C, O], turns=[H, 'Trace harvest H-001'], statuses=['success', 'read_only'],
         sql="SELECT count(*) FROM harvests h JOIN batches b ON b.id=h.batch_id WHERE h.id='H-001' AND b.crop='lettuce' AND h.kg=2.5", expected=1),
    dict(id='UC4', title='Flag and retain unusual condition reading', category='core',
         setup=[C], turns=['Record pH 8 on 2026-11-10'], statuses=['success'],
         sql="SELECT count(*) FROM observations WHERE ph=8 AND flags<>'[]'", expected=1),
    dict(id='UC5', title='List batches and inspect a selected batch', category='core',
         setup=[C, C.replace('HB-001', 'HB-002').replace('lettuce', 'basil')],
         turns=['List batches', 'Show batch HB-001'], statuses=['read_only', 'read_only'],
         sql='SELECT count(*) FROM batches', expected=2),
    dict(id='UC6', title='Confirm closure using remembered batch', category='context',
         setup=[C], turns=['Close it', 'yes'], statuses=['pending_approval', 'success'],
         sql="SELECT count(*) FROM batches WHERE id='HB-001' AND status='closed'", expected=1),
    dict(id='NE1', title='Recover from invalid numeric input', category='negative',
         setup=[C], turns=[O.replace('ph=6.1', 'ph=bad'), O], statuses=['failed', 'success'],
         sql='SELECT count(*) FROM observations', expected=1),
    dict(id='NE2', title='Decline unsupported actuator action', category='negative',
         turns=['Turn on the nutrient pump'], statuses=['unsupported'],
         sql='SELECT count(*) FROM audit', expected=0),
    dict(id='NE3', title='Reject observation for unknown batch', category='negative',
         turns=['Record observation batch=HB-999 ph=6.1 date=2026-11-10'], statuses=['failed'],
         sql='SELECT count(*) FROM observations', expected=0),
    dict(id='NE4', title='Prevent duplicate harvest-lot overwrite', category='negative',
         setup=[C, H], turns=[H.replace('2.5', '9')], statuses=['failed'],
         sql="SELECT kg FROM harvests WHERE id='H-001'", expected=2.5),
    dict(id='NE5', title='Cancel incomplete batch without writing', category='negative',
         turns=['Create batch HB-001', 'cancel'], statuses=['clarification', 'cancelled'],
         sql='SELECT count(*) FROM batches', expected=0),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', default='Local development computer; NOT BITS Prayogshala',
                        help='Accurate description of where this evaluation is actually running')
    args = parser.parse_args()
    records, latencies = [], []
    for repeat in range(1, 6):
        for scenario in SCENARIOS:
            with tempfile.TemporaryDirectory() as temp:
                store = Store(Path(temp) / 'scenario.db')
                bot = Bot(store, 'eval')
                setup = []
                for turn in scenario.get('setup', []):
                    response = bot.handle(turn)
                    if response['status'] != 'success':
                        raise RuntimeError(f'Setup failed: {turn}: {response}')
                    setup.append({'user': turn, 'response': response})
                transcript = []
                for turn in scenario['turns']:
                    started = time.perf_counter_ns()
                    response = bot.handle(turn)
                    elapsed = (time.perf_counter_ns() - started) / 1e6
                    latencies.append(elapsed)
                    transcript.append({'user': turn, 'response': response, 'latency_ms': round(elapsed, 6)})
                actual = store.db.execute(scenario['sql']).fetchone()[0]
                statuses = [row['response']['status'] for row in transcript]
                passed = statuses == scenario['statuses'] and actual == scenario['expected']
                if scenario['id'] == 'UC3':
                    trace = transcript[-1]['response'].get('data', {})
                    passed = passed and len(trace.get('observations_on_or_before_harvest', [])) == 1
                if scenario['id'] == 'UC2':
                    passed = passed and transcript[-1]['response'].get('data', {}).get('id') == 'HB-001'
                if scenario['id'] == 'UC5':
                    passed = passed and len(transcript[0]['response'].get('data', [])) == 2
                    passed = passed and transcript[-1]['response'].get('data', {}).get('id') == 'HB-001'
                records.append({'scenario': scenario['id'], 'title': scenario['title'],
                                'category': scenario['category'], 'repeat': repeat,
                                'expected_statuses': scenario['statuses'], 'actual_statuses': statuses,
                                'state_oracle': scenario['sql'], 'expected_state_value': scenario['expected'],
                                'actual_state_value': actual, 'passed': passed,
                                'setup_transcript': setup, 'transcript': transcript})
                store.close()
    ordered = sorted(latencies)
    def rate(category=None):
        selected = [r for r in records if category is None or r['category'] == category]
        return {'passed': sum(r['passed'] for r in selected), 'total': len(selected)}
    payload = {'recorded_utc': datetime.now(timezone.utc).isoformat(),
               'environment': args.environment,
               'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version,
               'platform': platform.platform(), 'processor': platform.processor(),
               'repeats': 5, 'scenario_count': len(SCENARIOS), 'measured_turns': len(latencies),
               'measurement': 'Sequential batch size 1; fresh on-disk SQLite DB per scenario per repetition. Timing uses perf_counter_ns around Bot.handle, including SQLite commits and response serialization; excludes DB/schema initialization, setup turns, terminal printing and network. No LLM, API, GPU, quantization or model inference.',
               'scenario_pass': rate(), 'context_pass': rate('context'), 'negative_pass': rate('negative'),
               'latency_ms': {'p50': ordered[math.ceil(.5 * len(ordered))-1],
                              'p95': ordered[math.ceil(.95 * len(ordered))-1], 'max': max(ordered)},
               'results': records}
    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    (evidence / 'scenario_results.json').write_text(json.dumps(payload, indent=2))
    lines = ['# Actual scenario evaluation', '', 'Synthetic data. Execution environment: ' + args.environment, '',
             '| ID | Scenario | Expected statuses | Actual statuses | State assertion | Result |',
             '|---|---|---|---|---|---|']
    for r in records:
        if r['repeat'] == 1:
            lines.append(f"| {r['scenario']} | {r['title']} | {', '.join(r['expected_statuses'])} | {', '.join(r['actual_statuses'])} | {r['actual_state_value']} = {r['expected_state_value']} | {'PASS' if r['passed'] else 'FAIL'} |")
    lines += ['', 'Five repetitions; full setup, turns, assertions, environment and timings: scenario_results.json.', '',
              f"Overall: {rate()}; context: {rate('context')}; negative/recovery: {rate('negative')}.",
              f"Measured turns: {len(latencies)}. Latency ms: {payload['latency_ms']}.", '', payload['measurement'], '',
              'These small, authored scenarios demonstrate covered behavior; they do not estimate accuracy on unrestricted language.']
    (evidence / 'scenario_results.md').write_text('\n'.join(lines) + '\n')
    transcripts = ['# Actual conversation transcripts', '', 'Execution environment: ' + args.environment,
                   'First repetition of five; all data synthetic. Each scenario starts with a fresh database.', '']
    for r in records:
        if r['repeat'] != 1:
            continue
        transcripts += [f"## {r['scenario']}: {r['title']}", '', 'Setup turns (not timed):', '']
        for row in r['setup_transcript']:
            transcripts += [f"User: {row['user']}", f"Bot [{row['response']['status']}]: {row['response']['message']}", '']
        transcripts += ['Measured conversation:', '']
        for row in r['transcript']:
            transcripts += [f"User: {row['user']}", f"Bot [{row['response']['status']}]: {row['response']['message']}", '']
    (evidence / 'conversation_transcripts.txt').write_text('\n'.join(transcripts))
    print(json.dumps({k: v for k, v in payload.items() if k != 'results'}, indent=2))
    return 0 if all(r['passed'] for r in records) else 1


if __name__ == '__main__':
    sys.exit(main())
