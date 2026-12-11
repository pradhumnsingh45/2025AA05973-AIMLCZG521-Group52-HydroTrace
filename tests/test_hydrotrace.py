import json
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from hydrotrace.dialogue import Bot
from hydrotrace.store import Store


CREATE = 'Create batch HB-001 crop=lettuce planted=2026-11-01 zone=Z1'
OBSERVE = 'Record observation batch=HB-001 ph=6.1 ec=1.4 temp=22 date=2026-11-10'
HARVEST = 'Harvest 2.5 kg from HB-001 on 2026-11-20 lot H-001'


class HydroTraceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.db'
        self.store = Store(self.path)
        self.bot = Bot(self.store, 'a')

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def send(self, text, status):
        response = self.bot.handle(text)
        self.assertEqual(response['status'], status, response)
        return response

    def seed(self):
        self.send(CREATE, 'success')

    def count(self, table):
        return self.store.db.execute('SELECT count(*) FROM ' + table).fetchone()[0]

    def test_01_create_and_persist(self):
        self.seed()
        self.assertEqual(self.store.batch('hb-001')['crop'], 'lettuce')
        self.assertEqual(self.count('audit'), 1)

    def test_02_multiturn_slot_filling(self):
        for turn in ['Create batch HB-001', 'lettuce', '2026-11-01']:
            self.send(turn, 'clarification')
            self.assertEqual(self.count('batches'), 0)
        self.send('Z1', 'success')
        self.assertEqual(self.store.batch('HB-001')['zone'], 'Z1')

    def test_03_context_reuse(self):
        self.seed()
        self.send('Record pH 6.1 on 2026-11-10', 'success')
        result = self.send('Show it', 'read_only')
        self.assertEqual(result['data']['observations'][0]['batch_id'], 'HB-001')

    def test_04_complete_observation(self):
        self.seed()
        self.assertEqual(self.send(OBSERVE, 'success')['flags'], [])

    def test_05_out_of_band_reading_preserved(self):
        self.seed()
        result = self.send(OBSERVE.replace('ph=6.1', 'ph=8'), 'success')
        self.assertTrue(result['flags'])
        self.assertEqual(self.store.detail('HB-001')['observations'][0]['ph'], 8)

    def test_06_harvest_and_lineage(self):
        self.seed()
        self.send(OBSERVE, 'success')
        self.send(HARVEST, 'success')
        data = self.send('Trace harvest H-001', 'read_only')['data']
        self.assertEqual(data['harvest']['batch_id'], 'HB-001')
        self.assertEqual(len(data['observations_on_or_before_harvest']), 1)

    def test_07_later_observation_excluded_from_trace(self):
        self.seed()
        self.send(HARVEST, 'success')
        self.send(OBSERVE.replace('2026-11-10', '2026-11-21'), 'success')
        data = self.send('Trace H-001', 'read_only')['data']
        self.assertEqual(data['observations_on_or_before_harvest'], [])

    def test_08_duplicate_batch_no_overwrite(self):
        self.seed()
        self.send(CREATE.replace('lettuce', 'basil'), 'failed')
        self.assertEqual(self.count('batches'), 1)
        self.assertEqual(self.store.batch('HB-001')['crop'], 'lettuce')

    def test_09_duplicate_lot_no_extra_event(self):
        self.seed()
        self.send(HARVEST, 'success')
        before = self.count('audit')
        self.send(HARVEST, 'failed')
        self.assertEqual(self.count('harvests'), 1)
        self.assertEqual(self.count('audit'), before)

    def test_10_unknown_batch(self):
        self.send(OBSERVE, 'failed')
        self.assertEqual(self.count('observations'), 0)

    def test_11_invalid_number_recovery(self):
        self.seed()
        self.send(OBSERVE.replace('ph=6.1', 'ph=abc'), 'failed')
        self.send(OBSERVE, 'success')
        self.assertEqual(self.count('observations'), 1)

    def test_12_nonfinite_reading(self):
        self.seed()
        for value in ['nan', 'inf', '-inf']:
            self.send(OBSERVE.replace('ph=6.1', 'ph=' + value), 'failed')
        self.assertEqual(self.count('observations'), 0)

    def test_13_invalid_calendar_date(self):
        self.send(CREATE.replace('2026-11-01', '2026-02-30'), 'failed')
        self.assertEqual(self.count('batches'), 0)

    def test_14_future_date(self):
        future = (date.today() + timedelta(days=1)).isoformat()
        self.send(CREATE.replace('2026-11-01', future), 'failed')

    def test_15_observation_before_planting(self):
        self.seed()
        self.send(OBSERVE.replace('2026-11-10', '2026-10-30'), 'failed')

    def test_16_harvest_before_planting(self):
        self.seed()
        self.send(HARVEST.replace('2026-11-20', '2026-10-30'), 'failed')

    def test_17_negative_weight(self):
        self.seed()
        self.send(HARVEST.replace('2.5', '-2'), 'failed')
        self.assertEqual(self.count('harvests'), 0)

    def test_18_close_requires_confirmation(self):
        self.seed()
        self.send('Close batch HB-001', 'pending_approval')
        self.assertEqual(self.store.batch('HB-001')['status'], 'active')
        self.send('maybe', 'pending_approval')
        self.send('yes', 'success')
        self.assertEqual(self.store.batch('HB-001')['status'], 'closed')

    def test_19_cancel_close(self):
        self.seed()
        self.send('Close batch HB-001', 'pending_approval')
        self.send('no', 'cancelled')
        self.assertEqual(self.store.batch('HB-001')['status'], 'active')

    def test_20_closed_batch_rejects_writes(self):
        self.seed()
        self.send('Close batch HB-001', 'pending_approval')
        self.send('yes', 'success')
        self.send(OBSERVE, 'failed')
        self.send(HARVEST, 'failed')
        self.assertEqual(self.count('observations'), 0)
        self.assertEqual(self.count('harvests'), 0)

    def test_21_session_isolation(self):
        self.seed()
        result = Bot(self.store, 'b').handle('Show it')
        self.assertEqual(result['status'], 'clarification')
        self.assertIn('batch ID', result['message'])

    def test_22_session_survives_restart(self):
        self.seed()
        self.store.close()
        self.store = Store(self.path)
        self.bot = Bot(self.store, 'a')
        self.assertEqual(self.send('Show it', 'read_only')['data']['id'], 'HB-001')

    def test_23_reset_keeps_domain_records(self):
        self.seed()
        self.send('reset context', 'cancelled')
        self.send('Show it', 'clarification')
        self.assertEqual(self.count('batches'), 1)

    def test_24_unsupported_no_action(self):
        self.send('Turn on the nutrient pump', 'unsupported')
        self.assertEqual(self.count('audit'), 0)

    def test_25_ambiguous_request_no_write(self):
        self.send('Record observation ph=6.2 date=2026-11-10', 'clarification')
        self.assertEqual(self.count('observations'), 0)

    def test_26_missing_reading_asks_question(self):
        self.seed()
        self.send('Record observation date=2026-11-10', 'clarification')
        self.send('ph=6.2', 'success')

    def test_27_storage_failure_no_success(self):
        self.store.close()
        self.send(CREATE, 'failed')

    def test_28_atomic_rollback_on_audit_failure(self):
        self.store.db.execute('DROP TABLE audit')
        self.send(CREATE, 'failed')
        self.assertEqual(self.count('batches'), 0)

    def test_29_sql_injection_stays_data(self):
        self.send('Create batch HB-001 crop="lettuce; DROP TABLE batches;" planted=2026-11-01 zone=Z1', 'success')
        self.assertEqual(self.count('batches'), 1)

    def test_30_foreign_key_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("INSERT INTO harvests VALUES('H-X','missing','2026-11-20',2)")

    def test_31_unmatched_quote(self):
        self.send('Create batch "HB-001', 'failed')

    def test_32_empty_and_long_input(self):
        self.send('   ', 'clarification')
        self.send('a' * 2001, 'failed')

    def test_33_list_batches(self):
        self.assertEqual(self.send('List batches', 'read_only')['data'], [])
        self.seed()
        self.assertEqual(len(self.send('List batches', 'read_only')['data']), 1)

    def test_34_pending_intent_not_silently_replaced(self):
        self.send('Create batch HB-001', 'clarification')
        self.send('Harvest 2 kg lot H-001', 'clarification')
        self.assertEqual(self.count('harvests'), 0)
        self.send('cancel', 'cancelled')
        self.seed()

    def test_35_unknown_or_conflicting_keys(self):
        self.send(CREATE + ' unknown=1', 'failed')
        self.send(CREATE + ' batch=HB-002', 'failed')

    def test_36_multibatch_lineage_no_cross_contamination(self):
        self.seed()
        self.send(CREATE.replace('HB-001', 'HB-002'), 'success')
        self.send(OBSERVE, 'success')
        self.send(HARVEST.replace('HB-001', 'HB-002'), 'success')
        data = self.send('Trace H-001', 'read_only')['data']
        self.assertEqual(data['batch']['id'], 'HB-002')
        self.assertEqual(data['observations_on_or_before_harvest'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
