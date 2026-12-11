"""Run tests and save actual per-test outcomes and environment metadata."""
import argparse
import io
import json
import platform
import sqlite3
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records.append({'test': test.id(), 'result': 'PASS'})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.records.append({'test': test.id(), 'result': 'FAIL'})

    def addError(self, test, err):
        super().addError(test, err)
        self.records.append({'test': test.id(), 'result': 'ERROR'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', default='Local development computer; NOT BITS Prayogshala',
                        help='Accurate description of the environment where this command is actually running')
    args = parser.parse_args()
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    output = stream.getvalue()
    print(output)
    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    (evidence / 'unit_tests.txt').write_text(output)
    payload = {'execution_environment': args.environment,
               'recorded_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
               'sqlite': sqlite3.sqlite_version, 'platform': platform.platform(),
               'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
               'results': result.records}
    (evidence / 'unit_results.json').write_text(json.dumps(payload, indent=2))
    sys.exit(0 if result.wasSuccessful() else 1)
