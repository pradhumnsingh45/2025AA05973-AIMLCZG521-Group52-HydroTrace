"""SQLite repository and domain invariants; no model controls database writes."""
import json
import math
import re
import sqlite3
from datetime import date


class DomainError(ValueError):
    pass


def identifier(value):
    value = str(value).upper().strip()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,39}", value):
        raise DomainError("IDs must contain 1-40 letters, digits, underscores or hyphens.")
    return value


def day(value):
    try:
        parsed = date.fromisoformat(str(value))
        if parsed.isoformat() != value:
            raise ValueError()
    except (ValueError, TypeError):
        raise DomainError("Use a real date in YYYY-MM-DD format.") from None
    if parsed > date.today():
        raise DomainError("Actual records cannot have future dates.")
    return parsed.isoformat()


def number(value, label, low, high):
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise DomainError(f"{label} must be a number.") from None
    if not math.isfinite(result) or not low <= result <= high:
        raise DomainError(f"{label} must be finite and between {low} and {high}.")
    return result


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS batches(
          id TEXT PRIMARY KEY, crop TEXT NOT NULL, planted TEXT NOT NULL,
          zone TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active'
          CHECK(status IN ('active','closed')));
        CREATE TABLE IF NOT EXISTS observations(
          id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES batches(id),
          observed TEXT NOT NULL, ph REAL, ec REAL, temp REAL, flags TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS harvests(
          id TEXT PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES batches(id),
          harvested TEXT NOT NULL, kg REAL NOT NULL CHECK(kg>0));
        CREATE TABLE IF NOT EXISTS audit(
          id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
          action TEXT NOT NULL, entity TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(
          id TEXT PRIMARY KEY, state TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS observations_batch ON observations(batch_id);
        CREATE INDEX IF NOT EXISTS harvests_batch ON harvests(batch_id);
        ''')

    def close(self):
        self.db.close()

    def state(self, session):
        row = self.db.execute("SELECT state FROM sessions WHERE id=?", (session,)).fetchone()
        return json.loads(row[0]) if row else {"batch": None, "pending": None}

    def save_state(self, session, state):
        self.db.execute("INSERT INTO sessions VALUES(?,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
                        (session, json.dumps(state)))

    def log(self, action, entity, payload):
        self.db.execute("INSERT INTO audit(action,entity,payload) VALUES(?,?,?)",
                        (action, entity, json.dumps(payload, sort_keys=True)))

    def batch(self, batch_id, active=False):
        row = self.db.execute("SELECT * FROM batches WHERE id=?", (identifier(batch_id),)).fetchone()
        if row is None:
            raise DomainError(f"Batch {batch_id} does not exist. Create it first.")
        if active and row['status'] != 'active':
            raise DomainError(f"Batch {row['id']} is closed; no new observations or harvests allowed.")
        return dict(row)

    def create(self, p):
        batch_id = identifier(p['batch'])
        planted = day(p['planted'])
        crop, zone = str(p['crop']).strip(), str(p['zone']).strip()
        if not crop or len(crop) > 80 or not zone or len(zone) > 80:
            raise DomainError("Crop and zone must each contain 1-80 characters.")
        self.db.execute("INSERT INTO batches(id,crop,planted,zone) VALUES(?,?,?,?)",
                        (batch_id, crop, planted, zone))
        self.log('create_batch', batch_id, p)
        return batch_id

    def observe(self, p):
        b = self.batch(p['batch'], active=True)
        observed = day(p['date'])
        if observed < b['planted']:
            raise DomainError("Observation date cannot precede planting.")
        values = {key: number(p[key], key, *bounds) if key in p else None
                  for key, bounds in {'ph': (0, 14), 'ec': (0, 20), 'temp': (-5, 60)}.items()}
        if all(value is None for value in values.values()):
            raise DomainError("Provide at least one reading: ph, ec (mS/cm), or temp (C).")
        # Illustrative software rules ONLY: these are not validated agronomic targets.
        bands = {'ph': (5.5, 6.5), 'ec': (1, 2.5), 'temp': (18, 26)}
        flags = [f'{key} outside DEMO band {lo}-{hi}' for key, (lo, hi) in bands.items()
                 if values[key] is not None and not lo <= values[key] <= hi]
        cur = self.db.execute("INSERT INTO observations(batch_id,observed,ph,ec,temp,flags) VALUES(?,?,?,?,?,?)",
                              (b['id'], observed, values['ph'], values['ec'], values['temp'], json.dumps(flags)))
        self.log('record_observation', b['id'], {'observation': cur.lastrowid, **p})
        return cur.lastrowid, flags

    def harvest(self, p):
        b = self.batch(p['batch'], active=True)
        harvested = day(p['date'])
        if harvested < b['planted']:
            raise DomainError("Harvest date cannot precede planting.")
        kg = number(p['kg'], 'Harvest weight (kg)', 0.001, 100000)
        lot = identifier(p['lot'])
        self.db.execute("INSERT INTO harvests VALUES(?,?,?,?)", (lot, b['id'], harvested, kg))
        self.log('record_harvest', lot, p)
        return lot

    def detail(self, batch_id):
        b = self.batch(batch_id)
        b['observations'] = [dict(r) for r in self.db.execute(
            "SELECT * FROM observations WHERE batch_id=? ORDER BY observed,id", (b['id'],))]
        b['harvests'] = [dict(r) for r in self.db.execute(
            "SELECT * FROM harvests WHERE batch_id=? ORDER BY harvested,id", (b['id'],))]
        return b

    def trace(self, lot):
        h = self.db.execute("SELECT * FROM harvests WHERE id=?", (identifier(lot),)).fetchone()
        if not h:
            raise DomainError(f"Harvest lot {lot} does not exist.")
        b = self.detail(h['batch_id'])
        # A trace shows observations known for dates on/before the harvest, never later events.
        observations = [o for o in b['observations'] if o['observed'] <= h['harvested']]
        return {'harvest': dict(h), 'batch': {k: v for k, v in b.items() if k not in ('observations', 'harvests')},
                'observations_on_or_before_harvest': observations}

    def list_batches(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM batches ORDER BY id")]

    def close_batch(self, batch_id):
        b = self.batch(batch_id, active=True)
        self.db.execute("UPDATE batches SET status='closed' WHERE id=?", (b['id'],))
        self.log('close_batch', b['id'], {'status': 'closed'})
        return b['id']
