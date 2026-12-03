#!/usr/bin/env python3
"""Cryptographic equivocation evidence and WVP source bridge."""

import argparse
import sys

from pathlib import Path

import auneya_proof_v20 as proof

VERSION = "2.2"


def equivocation(body_a, vote_a, body_b, vote_b, policy, pin):
    keys = proof.validate_policy(policy, pin)

    proof.validate_statement(body_a, pin)
    proof.validate_statement(body_b, pin)

    proof.need(
        body_a["sequence"] == body_b["sequence"],
        "Different checkpoint slots",
    )

    proof.need(
        proof.checkpoint_id(body_a) != proof.checkpoint_id(body_b),
        "Statements do not conflict",
    )

    signer_a = proof.verify_vote(body_a, vote_a, keys)
    signer_b = proof.verify_vote(body_b, vote_b, keys)

    proof.need(
        signer_a == signer_b,
        "Different witness identities",
    )

    pair = sorted(
        [
            {"statement": body_a, "vote": vote_a},
            {"statement": body_b, "vote": vote_b},
        ],
        key=lambda item: proof.checkpoint_id(item["statement"]),
    )

    return {
        "format": "auneya-equivocation-v2",
        "policy": pin,
        "sequence": body_a["sequence"],
        "signer": signer_a,
        "conflicting_votes": pair,
    }


def verify_equivocation(evidence, policy, pin):
    proof.exact(
        evidence,
        (
            "format", "policy", "sequence",
            "signer", "conflicting_votes",
        ),
    )

    pair = evidence["conflicting_votes"]

    proof.need(
        type(pair) is list and len(pair) == 2,
        "Invalid equivocation evidence",
    )

    for item in pair:
        proof.exact(item, ("statement", "vote"))

    rebuilt = equivocation(
        pair[0]["statement"],
        pair[0]["vote"],
        pair[1]["statement"],
        pair[1]["vote"],
        policy,
        pin,
    )

    proof.need(
        proof.canon(rebuilt) == proof.canon(evidence),
        "Invalid equivocation commitment",
    )

    return {
        "status": "SIGNED_EQUIVOCATION_VERIFIED",
        "signer": evidence["signer"],
        "sequence": evidence["sequence"],
        "proof_sha256": proof.digest(
            "AUNEYA-EQUIVOCATION-V2", evidence
        ),
        "human_identity_proven": False,
    }


def fork(cert_a, cert_b, policy, pin):
    report_a = proof.verify_certificate(cert_a, policy, pin)
    report_b = proof.verify_certificate(cert_b, policy, pin)

    proof.need(
        report_a["sequence"] == report_b["sequence"],
        "Certificates occupy different slots",
    )

    proof.need(
        report_a["checkpoint"] != report_b["checkpoint"],
        "Certificates commit to the same statement",
    )

    votes_a = {
        vote["signer"]: vote for vote in cert_a["votes"]
    }

    votes_b = {
        vote["signer"]: vote for vote in cert_b["votes"]
    }

    intersection = sorted(set(votes_a) & set(votes_b))

    minimum = (
        2 * policy["threshold"] - len(policy["signers"])
    )

    proof.need(
        len(intersection) >= minimum,
        "Invalid quorum intersection",
    )

    evidence = [
        equivocation(
            cert_a["statement"], votes_a[signer],
            cert_b["statement"], votes_b[signer],
            policy, pin,
        )
        for signer in intersection
    ]

    return {
        "status": "CONFLICTING_QUORUM_CERTIFICATES",
        "policy": pin,
        "sequence": report_a["sequence"],
        "minimum_intersection": minimum,
        "equivocating_signers": intersection,
        "proofs": evidence,
        "automatic_slashing": False,
        "economic_activation": False,
    }


def wvp_statement(repo, commit, tag, artifact, pin, sequence, previous):
    tools = Path(__file__).resolve().parents[1]

    sys.path.insert(0, str(tools))

    import wvp_source_verify

    report = wvp_source_verify.verify(
        Path(repo),
        commit,
        tag,
        Path(artifact),
    )

    proof.need(
        report["status"] == "verified-source-content",
        "WVP verification did not succeed",
    )

    evidence = proof.digest(
        "AUNEYA-WVP-SOURCE-EVIDENCE-V2", report
    )

    return {
        "format": "auneya-wvp-bridge-v2",
        "statement": proof.statement(
            pin, sequence, previous, evidence
        ),
        "wvp_report": report,
        "independent_audit_proven": False,
        "binary_safety_proven": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("fork")
    p.add_argument("policy")
    p.add_argument("pin")
    p.add_argument("certificate_a")
    p.add_argument("certificate_b")

    p = sub.add_parser("verify-equivocation")
    p.add_argument("policy")
    p.add_argument("pin")
    p.add_argument("evidence")

    p = sub.add_parser("wvp")
    p.add_argument("repo")
    p.add_argument("commit")
    p.add_argument("tag")
    p.add_argument("artifact")
    p.add_argument("pin")
    p.add_argument("sequence", type=int)
    p.add_argument("previous")

    args = parser.parse_args()

    if args.command == "fork":
        result = fork(
            proof.load(args.certificate_a),
            proof.load(args.certificate_b),
            proof.load(args.policy),
            args.pin,
        )

    elif args.command == "verify-equivocation":
        result = verify_equivocation(
            proof.load(args.evidence),
            proof.load(args.policy),
            args.pin,
        )

    else:
        result = wvp_statement(
            args.repo, args.commit, args.tag,
            args.artifact, args.pin, args.sequence,
            args.previous,
        )

    proof.output(result)


if __name__ == "__main__":
    main()
