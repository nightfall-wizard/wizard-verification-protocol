# AUNEYA v2.26.0 - Signed Action Receipts

Vision 2226 - Engineering Now.

## Implemented capability


Domain-separated Ed25519 actor receipts bind the original grant,
action, mission, actor and before/after evidence commitments.

Receipt signatures do not by themselves establish that the
reported external event really occurred.


## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_action_v226.py -v

Source: `tools/auneya/auneya_signed_receipt_v226.py`.

## Assurance boundary

Controlled local research software.

No independent security audit, production network,
physical device independence, unrestricted autonomous
execution or economic activation is established.

NO CLAIM WITHOUT PROOF.
