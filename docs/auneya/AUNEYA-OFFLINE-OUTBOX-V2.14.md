# AUNEYA v2.14.0 - Persistent Offline Outbox

Vision 2226 - Engineering Now.

## Implemented capability

API: initialize, put, get, peek, acknowledge.

Private SQLite outbox with full synchronous transactions,
bounded message count, bounded logical bytes, a database
page budget and content-addressed duplicate detection.

Queue operations survive reopening the database.
Acknowledgement is a trusted local application operation,
not cryptographic proof of remote delivery. Retrying an item
after acknowledgement is possible; exactly-once effects
are not claimed.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v214.py -v

Source: `tools/auneya/auneya_offline_outbox_v214.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
