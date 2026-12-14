# AUNEYA v2.12.0 - Bounded Wire Framing

Vision 2226 - Engineering Now.

## Implemented capability

API: encode, decode, send, receive.

Wire: four ASCII magic bytes AUV2 followed by an unsigned
32-bit network-order payload length and exactly that many
payload bytes. Maximum payload: 16 MiB.

Single-frame decoding rejects trailing data. Stream decoding
consumes one frame at a time, permitting successive frames.
Absolute monotonic deadlines prevent indefinite partial reads.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v212.py -v

Source: `tools/auneya/auneya_wire_framing_v212.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
