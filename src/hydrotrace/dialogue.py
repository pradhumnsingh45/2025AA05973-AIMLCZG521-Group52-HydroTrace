"""Deterministic intent recognition, slot filling and session memory.

Known patterns are intentionally bounded. Unknown requests never invoke an action.
"""
import json
import re
import shlex
import sqlite3
from .store import DomainError, identifier

HELP = '''HydroTrace (SYNTHETIC teaching prototype). Examples:
  Create batch HB-001 crop=lettuce planted=2026-11-01 zone=Z1
  Create batch HB-002  (I will ask for missing fields)
  Record pH 6.1 for HB-001 on 2026-11-10
  Record observation batch=HB-001 ph=6.1 ec=1.4 temp=22 date=2026-11-10
  Harvest 2.5 kg from HB-001 on 2026-11-20 lot H-001
  Trace harvest H-001
  Show batch HB-001 / Show it / List batches
  Close batch HB-001  (requires yes/no confirmation)
  help / cancel / reset context / exit
Dates: YYYY-MM-DD; EC: mS/cm; temperature: C; harvest: kg.
Readings are records, not advice. Bands are illustrative software rules.
No physical equipment, sensor or external system is controlled.'''

FIELDS = {
    'create': ['batch', 'crop', 'planted', 'zone'],
    'observe': ['batch', 'date', 'reading'],
    'harvest': ['batch', 'lot', 'date', 'kg'],
    'show': ['batch'], 'close': ['batch'], 'trace': ['lot']}
QUESTIONS = {
    'batch': 'Which batch ID? Example: HB-001.',
    'crop': 'Which crop is this batch growing? Example: lettuce.',
    'planted': 'What was the planting date? Use YYYY-MM-DD.',
    'zone': 'Which growing zone? Example: Z1.',
    'date': 'What is the record date? Use YYYY-MM-DD.',
    'reading': 'Provide at least one reading, e.g. ph=6.1 ec=1.4 temp=22.',
    'lot': 'What is the harvest lot ID? Example: H-001.',
    'kg': 'What is the harvested weight in kg? Example: 2.5.'}
ALLOWED = {'batch', 'crop', 'planted', 'zone', 'date', 'ph', 'ec', 'temp', 'lot', 'kg'}


def parse(text):
    """Return (intent, slots); extract explicit keys before natural phrase slots."""
    lower = text.lower().strip().rstrip('?.!')
    if lower in ('help', 'examples', 'what can you do'):
        return 'help', {}
    if lower in ('list batches', 'show all batches', 'list all batches'):
        return 'list', {}
    intent = None
    for pattern, candidate in [
        (r'^(create|add|register)\s+(a\s+)?batch\b', 'create'),
        (r'^(record|log|add)\s+(an?\s+)?(observation|ph|ec|temp|temperature)\b', 'observe'),
        (r'^(record\s+)?harvest\b', 'harvest'),
        (r'^(trace|traceability)\b', 'trace'),
        (r'^(close|finish)\s+(batch|it|that batch)\b', 'close'),
        (r'^(show|view|status|details|what about)\b', 'show')]:
        if re.search(pattern, lower):
            intent = candidate
            break
    slots = {}
    for token in shlex.split(text):
        if '=' in token:
            key, value = token.split('=', 1)
            key = key.lower()
            if key not in ALLOWED:
                raise DomainError(f"Unknown field '{key}'. Type help for supported fields.")
            if key in slots:
                raise DomainError(f"Field '{key}' was supplied twice; send one value.")
            slots[key] = value
    patterns = {
        'batch': r'\bbatch\s+([A-Za-z0-9_-]+)(?![=\w-])',
        'lot': r'\blot\s+([A-Za-z0-9_-]+)(?![=\w-])',
        'date': r'\bon\s+(\d{4}-\d{2}-\d{2})\b',
        'kg': r'\bharvest\s+(-?\d+(?:\.\d+)?)\s*kg\b',
        'ph': r'\bph\s+(-?\d+(?:\.\d+)?)\b',
        'ec': r'\bec\s+(-?\d+(?:\.\d+)?)\b',
        'temp': r'\b(?:temp|temperature)\s+(-?\d+(?:\.\d+)?)\b'}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.I)
        if match:
            if key in slots and slots[key].lower() != match[1].lower():
                raise DomainError(f"Conflicting values for {key}; send one value.")
            slots[key] = match[1]
    if intent in ('observe', 'harvest') and 'batch' not in slots:
        match = re.search(r'\b(?:for|from)\s+([A-Za-z0-9_-]+)\b', text, re.I)
        if match:
            slots['batch'] = match[1]
    if intent == 'trace' and 'lot' not in slots:
        match = re.search(r'^trace(?:ability)?\s+(?:harvest\s+)?([A-Za-z0-9_-]+)\s*$', text, re.I)
        if match:
            slots['lot'] = match[1]
    # 'that batch' is a contextual reference, not a literal identifier.
    if slots.get('batch', '').lower() in ('it', 'that', 'this'):
        del slots['batch']
    return intent, slots


class Bot:
    def __init__(self, store, session='default'):
        self.store, self.session = store, session

    def handle(self, text):
        try:
            # Domain mutation, audit event and session state commit as a unit.
            with self.store.db:
                return self._handle(text.strip())
        except (DomainError, ValueError) as exc:
            return {'status': 'failed', 'message': f'No action completed: {exc} Correct the input, or type cancel.'}
        except sqlite3.IntegrityError:
            return {'status': 'failed', 'message': 'No action completed: duplicate ID or invalid link. Use a new ID; existing records are unchanged.'}
        except sqlite3.Error:
            return {'status': 'failed', 'message': 'Database unavailable. No success is claimed. Retry when storage is available.'}

    def _handle(self, text):
        if not text:
            return {'status': 'clarification', 'message': 'Please enter a request. Type help for examples.'}
        if len(text) > 2000:
            raise DomainError('Input exceeds the 2000-character limit.')
        state = self.store.state(self.session)
        lower = text.lower().strip().rstrip('?.!')
        if lower in ('cancel', 'reset context'):
            state['pending'] = None
            if lower == 'reset context':
                state['batch'] = None
            self.store.save_state(self.session, state)
            return {'status': 'cancelled', 'message': 'Pending request cancelled.' if lower == 'cancel' else 'Conversation context cleared. Domain records are retained.'}
        if state['pending'] and state['pending'].get('confirm'):
            if lower in ('yes', 'confirm', 'yes close'):
                batch_id = self.store.close_batch(state['pending']['slots']['batch'])
                state.update(batch=batch_id, pending=None)
                self.store.save_state(self.session, state)
                return {'status': 'success', 'message': f'Closed batch {batch_id} in the local synthetic database.'}
            if lower in ('no', 'do not close'):
                state['pending'] = None
                self.store.save_state(self.session, state)
                return {'status': 'cancelled', 'message': 'Closure cancelled; batch unchanged.'}
            return {'status': 'pending_approval', 'message': 'Closure is pending. Reply yes or no, or cancel. No closure has occurred.'}
        intent, slots = parse(text)
        if intent == 'help':
            return {'status': 'read_only', 'message': HELP}
        if intent == 'list':
            data = self.store.list_batches()
            return {'status': 'read_only', 'message': json.dumps(data, indent=2) if data else 'No batches yet.', 'data': data}
        if state['pending']:
            previous = state['pending']
            if intent and intent != previous['intent']:
                return {'status': 'clarification', 'message': 'A request is incomplete. Finish it or type cancel before starting another action.'}
            intent = previous['intent']
            merged = dict(previous['slots'])
            missing = self.missing(intent, merged)
            if not slots and missing:
                if missing[0] == 'reading':
                    return {'status': 'clarification', 'message': QUESTIONS['reading']}
                slots[missing[0]] = text
            merged.update(slots)
            slots = merged
        if intent is None:
            return {'status': 'unsupported', 'message': 'I could not identify a supported action. Try create batch, record observation, harvest, trace, show batch, or help. No action taken.'}
        if 'batch' not in slots and state['batch'] and intent in ('observe', 'harvest', 'show', 'close'):
            slots['batch'] = state['batch']
        if 'batch' in slots:
            slots['batch'] = identifier(slots['batch'])
        missing = self.missing(intent, slots)
        if missing:
            state['pending'] = {'intent': intent, 'slots': slots}
            self.store.save_state(self.session, state)
            return {'status': 'clarification', 'message': QUESTIONS[missing[0]]}
        result = {'status': 'success'}
        if intent == 'create':
            bid = self.store.create(slots)
            result['message'] = f'Created synthetic batch {bid} in the local database.'
        elif intent == 'observe':
            oid, flags = self.store.observe(slots)
            result.update(message=f"Saved observation {oid} for {slots['batch']}. " + ('; '.join(flags) if flags else 'Within illustrative DEMO bands; this is not a crop-health assessment.'),
                          observation_id=oid, flags=flags)
        elif intent == 'harvest':
            lot = self.store.harvest(slots)
            result['message'] = f"Saved synthetic harvest {lot}: {slots['kg']} kg from {slots['batch']}. Lineage preserved."
        elif intent == 'show':
            result.update(status='read_only', data=self.store.detail(slots['batch']))
            result['message'] = json.dumps(result['data'], indent=2)
        elif intent == 'trace':
            result.update(status='read_only', data=self.store.trace(slots['lot']))
            result['message'] = json.dumps(result['data'], indent=2)
            slots['batch'] = result['data']['batch']['id']
        elif intent == 'close':
            self.store.batch(slots['batch'], active=True)
            state['pending'] = {'intent': intent, 'slots': slots, 'confirm': True}
            self.store.save_state(self.session, state)
            return {'status': 'pending_approval', 'message': f"Close batch {slots['batch']}? This prevents new observations and harvests. Reply yes/no. No closure has occurred."}
        state.update(batch=slots.get('batch', state['batch']), pending=None)
        self.store.save_state(self.session, state)
        return result

    @staticmethod
    def missing(intent, slots):
        return [key for key in FIELDS.get(intent, [])
                if (not any(k in slots for k in ('ph', 'ec', 'temp')) if key == 'reading' else not slots.get(key))]
