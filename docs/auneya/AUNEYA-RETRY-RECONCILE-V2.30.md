# AUNEYA v2.30.0 - Retry and Reconciliation

Vision 2226 - Engineering Now.

## Implemented capability


Persistent retry reservations survive reopening and are bounded
to three attempts per mission/action. An already committed
effect is returned without duplicate execution.

Reconciliation requires an external effect commitment.
Missing local evidence is indeterminate, not proof that no
external effect occurred.


## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_action_v230.py -v

Source: `tools/auneya/auneya_retry_reconcile_v230.py`.

## Assurance boundary

Controlled local research software.

No independent security audit, production network,
physical device independence, unrestricted autonomous
execution or economic activation is established.

NO CLAIM WITHOUT PROOF.
