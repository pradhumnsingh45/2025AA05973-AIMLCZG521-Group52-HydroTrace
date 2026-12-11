# Synthetic data inventory

No real crop, customer, employee or farm records are included. The application starts with an empty database.

`docs/demo_inputs.txt` creates two synthetic batches: HB-001 (lettuce, zone Z1, planted 2026-11-01) and HB-002 (basil, zone Z2, planted 2026-11-02). It records sample observations, harvest lots H-001/H-002, an invalid-number recovery and a confirmed closure. H-003 is intentionally rejected because HB-001 is closed. The pump request is intentionally unsupported.

`evaluate.py` defines independent synthetic use cases in its SCENARIOS list. Each scenario/repetition uses a new temporary on-disk database and cleans it up. `tests/test_hydrotrace.py` creates its own temporary fixtures. No local runtime database is required or included in the source snapshot.

Example flag bands (not scientifically validated): pH 5.5-6.5; EC 1.0-2.5 mS/cm; temperature 18-26 C. These exist only to demonstrate deterministic flags. Sample crop names do not imply crop-specific recommendations.
