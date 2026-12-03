#!/usr/bin/env python3
"""Reproduce the complete non-value v2 checkpoint lifecycle."""

import tempfile

from pathlib import Path

import auneya_proof_v20 as p
import auneya_state_v21 as s
import auneya_accountability_v22 as f


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        keys = []
        public = []
        databases = []

        for i in range(4):
            key = root / ("witness%d.pem" % i)
            der = root / ("witness%d.der" % i)

            p.keygen(key, der)

            keys.append(key)
            public.append(der.read_bytes().hex())

        network = p.sha(b"AUNEYA-LOCAL-DEMO-NETWORK")

        policy = p.make_policy(network, public)
        pin = p.policy_id(policy)

        for i, key in enumerate(keys):
            db = root / ("witness%d.sqlite" % i)

            s.initialize(db, policy, pin, key)
            databases.append(db)

        previous = p.ZERO
        parent = None
        reports = []

        for sequence in range(1, 6):
            evidence = p.sha(
                ("local-test-evidence-%d" % sequence).encode()
            )

            body = p.statement(
                pin, sequence, previous, evidence
            )

            votes = []

            for key, db in zip(keys, databases):
                state = s.status(
                    db, policy, pin, key
                )["state"]

                votes.append(s.sign_once(
                    db, policy, pin, key,
                    body, state, parent,
                ))

            parent = p.certificate(
                body, votes, policy, pin
            )

            report = p.verify_certificate(
                parent, policy, pin
            )

            previous = report["checkpoint"]
            reports.append(report)

        malicious = p.statement(
            pin, 5,
            parent["statement"]["previous"],
            p.sha(b"deliberately-conflicting-test-evidence"),
        )

        blocked = 0

        for key, db in zip(keys, databases):
            try:
                s.sign_once(
                    db, policy, pin, key,
                    malicious,
                    s.status(db, policy, pin, key)["state"],
                    None,
                )
            except ValueError:
                blocked += 1

        p.need(blocked == 4, "Invalid signing request accepted")

        # Deliberately bypass the state machine only
        # with disposable test keys to model compromise.
        malicious_certificate = p.certificate(
            malicious,
            [
                p.sign_raw(malicious, key)
                for key in keys[:3]
            ],
            policy,
            pin,
        )

        accountability = f.fork(
            parent,
            malicious_certificate,
            policy,
            pin,
        )

        for evidence in accountability["proofs"]:
            f.verify_equivocation(evidence, policy, pin)

        return {
            "status": "AUNEYA_V2_LOCAL_DEMO_PASSED",
            "checkpoints": reports,
            "witness_identities": 4,
            "verified_equivocation_proofs":
                len(accountability["proofs"]),
            "invalid_signing_requests_rejected": blocked,
            "independent_devices_proven": False,
            "independent_retention_proven": False,
            "global_consensus_proven": False,
            "economic_activation": False,
        }


if __name__ == "__main__":
    p.output(main())
