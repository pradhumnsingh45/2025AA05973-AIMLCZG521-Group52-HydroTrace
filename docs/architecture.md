# Architecture, data flow and module contracts

## Pipeline

1. CLI reads one user turn, strips surrounding whitespace, and passes it to `Bot.handle`.
2. The dialogue manager opens a SQLite transaction and loads state for the selected session.
3. Global cancel/reset and pending closure confirmation are handled before ordinary intent routing.
4. Regex patterns identify a supported intent; `shlex.split` extracts quoted key/value slots. Neither text nor parsed tokens are executed as a shell command.
5. If an action is incomplete, new slots are merged into it. A different action is blocked until cancellation. The most recent batch is reused only for show/observe/harvest/close, never for creating a new batch.
6. Missing fields produce targeted questions. No domain write occurs while information is incomplete.
7. The domain repository checks identifiers, finite numeric bounds, real dates, existing/active batches and event chronology; SQL uses parameter placeholders.
8. On success, domain data, audit event and session state commit together. Exceptions roll back and return `failed`.
9. Responses are composed from actual return values or stored data. Closing requires a yes/no user decision before mutation.

## State transitions

```text
Idle -> parsed request -> missing slots -> collecting slots
Collecting slots -> more missing slots -> collecting slots
Collecting slots -> cancel -> idle (no domain mutation)
Complete create/observe/harvest -> validate -> commit -> idle
Complete close -> awaiting confirmation -> yes -> validate/commit -> idle
                                      -> no/cancel -> idle
Any failed domain validation/write -> rollback -> previous saved state
Query -> load actual rows -> read-only response
```

`state = {"batch": "HB-001" or null, "pending": {"intent": ..., "slots": ..., "confirm": true?} or null}`.

Persistence allows a process restart to recover session context. A different `--session` gets a separate context; the underlying farm data remains shared. This is session separation, not user authentication or authorization.

## Entity relationships

```text
batches(id PK, crop, planted, zone, status)
  1 --- many observations(id PK, batch_id FK, observed, ph?, ec?, temp?, flags)
  1 --- many harvests(id PK, batch_id FK, harvested, kg)
sessions(id PK, state JSON)
audit(id PK, at, action, entity, payload JSON)
```

`PRAGMA foreign_keys=ON` is set for the connection. Primary keys reject duplicate identities. Schema checks constrain status and positive harvest weight. Application validation adds chronology, finite values and active-batch checks. `trace(lot)` follows lot -> batch -> observations with event date <= harvest date. It never infers batch identity from crop name or zone. Multiple lots can point to one batch; lots cannot be reassigned through the application.

## Interfaces

| Module/interface | Input | Output / responsibility |
|---|---|---|
| `parse(text)` | One bounded-language turn | Intent and slot dict, or validation error |
| `Bot.handle(text)` | One turn and configured session | Structured status/message; optional actual data |
| `Store.create(p)` | Batch, crop, planted, zone | New normalized batch ID |
| `Store.observe(p)` | Batch, date, one or more readings | Observation ID and illustrative flags |
| `Store.harvest(p)` | Batch, lot, date, kg | New immutable application-level lot ID |
| `Store.trace(lot)` | Harvest ID | Harvest, parent batch and date-filtered observations |
| `Store.close_batch(id)` | Confirmed active batch ID | Closed ID; writes blocked afterward |
| `Store.state/save_state` | Session ID and JSON state | Persisted most recent batch/pending action |

## Technology choices and trade-offs

| Decision | Reason | Trade-off |
|---|---|---|
| Python standard library | Minimal setup and readable code | No learned semantic parser |
| Regex + explicit slots | Deterministic, inspectable domain routing | Bounded English; complex paraphrases unsupported |
| SQLite | File-based persistence and transactional linked data | Single-machine prototype, no production roles |
| CLI | Matches Group 52 suggested stack; easy fresh execution | Less discoverable than a graphical interface |
| Template responses | Reflect actual database outcomes | No open-ended question answering |
| No LLM/RAG in Phase I | Core requirement is condition and lineage coordination | Knowledge retrieval deferred to approved Phase II |

## Security boundaries

No credentials or personal records are needed. Domain calls accept data and use parameterized SQL. Unknown operations cannot call tools, execute commands or contact external systems. A local operator with file access can edit SQLite directly; the audit table is not tamper-evident. Session IDs and confirmation prompts do not supply role-based authorization. Authentication, verified data provenance and retention controls are Phase II/production work.
