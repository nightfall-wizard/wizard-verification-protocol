# AUNEYA v1.29 - Bounded mutual TLS field-evidence transport

Status: research implementation.
## Controlled transport

TLS 1.3 with mutual certificate authentication provides
an encrypted authenticated point-to-point channel.

Both endpoints require an independently configured
SHA-256 pin of the peer DER certificate.

The client also verifies the server certificate hostname.

The receiver accepts one length-prefixed bounded package
per server invocation, verifies the expected package
commitment and admits the evidence transactionally.

Read deadlines, frame-size limits, a single connection
and restricted explicit private IPv4 binding limit the
research transport surface.

The acknowledgement commits to the challenge, package
and resulting store commitment.

A lost acknowledgement does not undo committed admission.
Use independently retained state to reconcile the outcome.

## Operator interface

    python3 tools/auneya/auneya_remote_v129.py serve --help
    python3 tools/auneya/auneya_remote_v129.py send --help

Operators must configure their own CA, separate
certificates, private keys and independently expected pins.

The server requires preconfigured verification commitments.

Tests use real TLS over loopback. Physical LAN trials
and remote outage evidence remain outstanding.

This is not public peer discovery, a production service,
global rate limiting, or a functioning public P2P network.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_remote_v129.py -v

Source: `tools/auneya/auneya_remote_v129.py`.

## Assurance boundaries

Experimental non-value research only.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No physical-device independence, external retention,
independent audit, public network or production readiness
is asserted.

No token issuance, mainnet, value transfer, rewards,
economic activation or legal clearance is authorized.
