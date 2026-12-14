#!/usr/bin/env python3

"""
Evidence-first README.

The README is derived from:
- local source files;
- local technical documentation;
- adversarial regression test files;
- the engineering roadmap;
- published GitHub release evidence.

Actions:

--refresh
    Query live GitHub releases and regenerate README.

--check
    Deterministic offline verification.

--check-live
    Compare the recorded releases against GitHub.
"""

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]

REPO = (
    'nightfall-wizard/'
    'wizard-verification-protocol'
)

SNAP = (
    'docs/status/'
    'WVP-AUNEYA-PUBLISHED-RELEASES.json'
)

LATEST = (
    'https://github.com/'
    + REPO
    + '/releases/latest'
)


# Each milestone requires source, documentation,
# and an existing regression test.

MILESTONES = (
    (
        '0.5',
        'Signed challenges',
        'auneya_nightfall_challenge_v05.py',
        'AUNEYA-NIGHTFALL-CHALLENGE-V0.5.md',
        'test_auneya_nightfall_challenge_v05.py'
    ),
    (
        '0.6',
        'Registry checkpoint binding',
        'auneya_registry_checkpoint_v06.py',
        'AUNEYA-REGISTRY-CHECKPOINT-V0.6.md',
        'test_auneya_registry_checkpoint_v06.py'
    ),
    (
        '0.7',
        'Pinned observations',
        'auneya_pinned_observation_v07.py',
        'AUNEYA-PINNED-OBSERVATION-V0.7.md',
        'test_auneya_pinned_observation_v07.py'
    ),
    (
        '0.8',
        'Multi-witness evidence',
        'auneya_wvp_evidence_batch_v08.py',
        'AUNEYA-WVP-EVIDENCE-BATCH-V0.8.md',
        'test_auneya_wvp_evidence_batch_v08.py'
    ),
    (
        '0.9',
        'Canonical evidence archives',
        'auneya_archive_v09.py',
        'AUNEYA-ARCHIVAL-EVIDENCE-V0.9.md',
        'test_auneya_archive_v09.py'
    ),
    (
        '1.0',
        'Transactional archives',
        'auneya_archive_v10.py',
        'AUNEYA-TRANSACTIONAL-ARCHIVE-V1.0.md',
        'test_auneya_archive_v10.py'
    ),
    (
        '1.1',
        'Federated evidence research',
        'auneya_federation_v11.py',
        'AUNEYA-FEDERATED-WITNESS-EVIDENCE-V1.1.md',
        'test_auneya_federation_v11.py'
    ),
    (
        '1.2',
        'Portable offline verification',
        'auneya_portable_v12.py',
        'AUNEYA-PORTABLE-FEDERATION-V1.2.md',
        'test_auneya_portable_v12.py'
    ),
    (
        '1.3',
        'Independent Ed25519 verification',
        'auneya_independent_v13.js',
        'AUNEYA-INDEPENDENT-VERIFICATION-V1.3.md',
        'test_auneya_independent_v13.py'
    ),
    (
        '1.4',
        'Lossless cross-language interop',
        'auneya_independent_v14.js',
        'AUNEYA-LOSSLESS-INTEROPERABILITY-V1.4.md',
        'test_auneya_independent_v14.py'
    ),
    (
        '1.5',
        'Temporal evidence admission',
        'auneya_admission_v15.py',
        'AUNEYA-TEMPORAL-ADMISSION-V1.5.md',
        'test_auneya_admission_v15.py'
    ),
    (
        '1.6',
        'Signed peer-envelope admission',
        'auneya_peer_gate_v16.py',
        'AUNEYA-PEER-EVIDENCE-GATE-V1.6.md',
        'test_auneya_peer_gate_v16.py'
    ),
    (
        '1.7',
        'Bounded local TCP transport',
        'auneya_transport_v17.py',
        'AUNEYA-TRANSPORT-V1.7.md',
        'test_auneya_transport_v17.py'
    ),
    (
        '1.8',
        'Authenticated local receipts',
        'auneya_receipt_v18.py',
        'AUNEYA-AUTHENTICATED-RECEIPTS-V1.8.md',
        'test_auneya_receipt_v18.py'
    ),
    (
        '1.9',
        'Signed offline replay checkpoints',
        'auneya_anchor_v19.py',
        'AUNEYA-EXTERNAL-REPLAY-ANCHORS-V1.9.md',
        'test_auneya_anchor_v19.py'
    ),
    (
        '1.10',
        'Offline independent high-water keeper research',
        'auneya_witness_v110.py',
        'AUNEYA-INDEPENDENT-HIGHWATER-V1.10.md',
        'test_auneya_witness_v110.py'
    ),
    (
        '1.11',
        'Authenticated multi-keeper quorum',
        'auneya_quorum_v111.py',
        'AUNEYA-MULTI-KEEPER-QUORUM-V1.11.md',
        'test_auneya_quorum_v111.py'
    ),
    (
        '1.12',
        'Portable signed quorum capsule and recipient high-water floor',
        'auneya_capsule_v112.py',
        'AUNEYA-PORTABLE-QUORUM-CAPSULE-V1.12.md',
        'test_auneya_capsule_v112.py'
    ),

    (
        '1.13',
        'Recipient-signed Gate 3 acceptance evidence (research)',
        'auneya_gate3_receipt_v113.py',
        'AUNEYA-GATE3-RECIPIENT-RECEIPTS-V1.13.md',
        'test_auneya_gate3_receipt_v113.py'
    ),

    (
        '1.14',
        'Independent offline recipient-history and quorum audit',
        'auneya_gate3_audit_v114.py',
        'AUNEYA-GATE3-OFFLINE-AUDIT-V1.14.md',
        'test_auneya_gate3_audit_v114.py'
    ),

    (
        '1.15',
        'Independent recipient ACK cross-language verification',
        'auneya_gate3_interop_v115.js',
        'AUNEYA-GATE3-CROSS-LANGUAGE-V1.15.md',
        'test_auneya_gate3_interop_v115.py'
    ),

    (
        '1.16',
        'Independent Node.js full-quorum capsule verification (research)',
        'auneya_gate3_full_v116.js',
        'AUNEYA-GATE3-FULL-QUORUM-V1.16.md',
        'test_auneya_gate3_full_v116.py'
    ),

    ('1.17','Offline Python/Node quorum verification','auneya_dual_v117.py','AUNEYA-DUAL-VERIFICATION-V1.17.md','test_auneya_dual_v117.py'),
    ('1.18','Offline schema-bound dual-runtime evidence contract','auneya_gate4_bundle_v118.py','AUNEYA-GATE4-DUAL-EVIDENCE-V1.18.md','test_auneya_gate4_bundle_v118.py'),
    ('1.19','Adversarial dual-runtime capsule conformance','auneya_gate4_adversarial_v119.py','AUNEYA-GATE4-ADVERSARIAL-V1.19.md','test_auneya_gate4_adversarial_v119.py'),
    ('1.20','Bounded capsule wire conformance','auneya_wire_v120.py','AUNEYA-CAPSULE-WIRE-PROFILE-V1.20.md','test_auneya_wire_v120.py'),
    ('1.21','Gate 4 differential cryptographic rejection campaign','auneya_guard_v121.py','AUNEYA-GATE4-DIFFERENTIAL-V1.21.md','test_auneya_guard_v121.py'),
    ('1.22','Offline dual-runtime Gate 3 field-trial verification','auneya_fieldtrial_v122.py','AUNEYA-GATE3-FIELDTRIAL-V1.22.md','test_auneya_fieldtrial_v122.py'),
    ('1.23','Merkle evidence transparency and dual-runtime inclusion','auneya_transparency_v123.py','AUNEYA-TRANSPARENCY-V1.23.md','test_auneya_transparency_v123.py'),
    ('1.24','Compact Merkle consistency with dual-runtime prefix verification','auneya_consistency_v124.py','AUNEYA-CONSISTENCY-V1.24.md','test_auneya_consistency_v124.py'),
    ('1.25','Authenticated rollback and recovery conformance','auneya_recovery_v125.py','AUNEYA-RECOVERY-V1.25.md','test_auneya_recovery_v125.py'),
    ('1.26', 'Challenge-bound signed recovery evidence', 'auneya_anchor_v126.py', 'AUNEYA-ANCHOR-EVIDENCE-V1.26.md', 'test_auneya_anchor_v126.py'),
    ('1.27', 'Transactional challenge consumption and high-water admission', 'auneya_store_v127.py', 'AUNEYA-PERSISTENT-STORE-V1.27.md', 'test_auneya_store_v127.py'),
    ('1.28', 'Portable pinned physical-device field evidence', 'auneya_field_v128.py', 'AUNEYA-PORTABLE-FIELD-V1.28.md', 'test_auneya_field_v128.py'),
    ('1.29', 'Bounded mutual TLS field-evidence transport', 'auneya_remote_v129.py', 'AUNEYA-REMOTE-TRANSPORT-V1.29.md', 'test_auneya_remote_v129.py'),
    ('1.30', 'Pinned multi-witness quorum recovery admission', 'auneya_network_v130.py', 'AUNEYA-WITNESS-QUORUM-V1.30.md', 'test_auneya_network_v130.py'),
    ('2.0', 'Portable signed proof certificates', 'auneya_proof_v20.py', 'AUNEYA-PROOF-CERTIFICATES-V2.0.md', 'test_auneya_proof_v20.py'),
    ('2.1', 'Transactional persistent witness state', 'auneya_state_v21.py', 'AUNEYA-WITNESS-STATE-V2.1.md', 'test_auneya_state_v21.py'),
    ('2.2', 'Cryptographic fork accountability and WVP source bridge', 'auneya_accountability_v22.py', 'AUNEYA-FORK-ACCOUNTABILITY-V2.2.md', 'test_auneya_accountability_v22.py'),
    ('2.3', 'Persistent quorum catch-up and recovery admission', 'auneya_catchup_v23.py', 'AUNEYA-QUORUM-CATCHUP-V2.3.md', 'test_auneya_catchup_v23.py'),
    ('2.4', 'Signed keeper heads and pinned floor verification', 'auneya_keeper_v24.py', 'AUNEYA-SIGNED-KEEPER-HEADS-V2.4.md', 'test_auneya_keeper_v24.py'),
    ('2.5', 'Persistent authenticated keeper retention', 'auneya_keeper_store_v25.py', 'AUNEYA-PERSISTENT-KEEPER-RETENTION-V2.5.md', 'test_auneya_keeper_store_v25.py'),
    ('2.6', 'Authenticated keeper challenge responses', 'auneya_keeper_challenge_v26.py', 'AUNEYA-KEEPER-CHALLENGE-V2.6.md', 'test_auneya_keeper_challenge_v26.py'),
    ('2.7', 'Authenticated keeper quorum', 'auneya_keeper_quorum_v27.py', 'AUNEYA-KEEPER-QUORUM-V2.7.md', 'test_auneya_keeper_quorum_v27.py'),
    ('2.8', 'Authenticated recipient recovery', 'auneya_recipient_recovery_v28.py', 'AUNEYA-RECIPIENT-RECOVERY-V2.8.md', 'test_auneya_recipient_recovery_v28.py'),
    ('2.9', 'Portable recovery bundles', 'auneya_portable_recovery_v29.py', 'AUNEYA-PORTABLE-RECOVERY-V2.9.md', 'test_auneya_portable_recovery_v29.py'),
    ('2.10', 'Policy Transition Authorization', 'auneya_policy_transition_v210.py', 'AUNEYA-POLICY-TRANSITION-V2.10.md', 'test_auneya_accel_v210.py'),
    ('2.11', 'Witness History Audit', 'auneya_witness_history_v211.py', 'AUNEYA-WITNESS-HISTORY-V2.11.md', 'test_auneya_accel_v211.py'),
    ('2.12', 'Bounded Wire Framing', 'auneya_wire_framing_v212.py', 'AUNEYA-WIRE-FRAMING-V2.12.md', 'test_auneya_accel_v212.py'),
    ('2.13', 'Authenticated TLS Transport', 'auneya_authenticated_tls_v213.py', 'AUNEYA-AUTHENTICATED-TLS-V2.13.md', 'test_auneya_accel_v213.py'),
    ('2.14', 'Persistent Offline Outbox', 'auneya_offline_outbox_v214.py', 'AUNEYA-OFFLINE-OUTBOX-V2.14.md', 'test_auneya_accel_v214.py'),
    ('2.15', 'Field-Trial Artifact Commitments', 'auneya_artifact_commitments_v215.py', 'AUNEYA-ARTIFACT-COMMITMENTS-V2.15.md', 'test_auneya_accel_v215.py'),
    ('2.16', 'Independent Runtime Verification', 'auneya_runtime_v216.py', 'AUNEYA-RUNTIME-V2.16.md', 'test_auneya_accel_v216.py'),
    ('2.17', 'Differential Adversarial Testing', 'auneya_differential_v217.py', 'AUNEYA-DIFFERENTIAL-V2.17.md', 'test_auneya_accel_v217.py'),
    ('2.18', 'Phone-First Resource Profiling', 'auneya_resource_profile_v218.py', 'AUNEYA-RESOURCE-PROFILE-V2.18.md', 'test_auneya_accel_v218.py'),
    ('2.19', 'Integrated Retention Conformance', 'auneya_retention_conformance_v219.py', 'AUNEYA-RETENTION-CONFORMANCE-V2.19.md', 'test_auneya_accel_v219.py'),
    ('2.20', 'Machine-Readable Mission Contracts', 'auneya_mission_contract_v220.py', 'AUNEYA-MISSION-CONTRACT-V2.20.md', 'test_auneya_accel_v220.py'),
    ('2.21', 'Cryptographic Action Authorization', 'auneya_action_auth_v221.py', 'AUNEYA-ACTION-AUTH-V2.21.md', 'test_auneya_action_v221.py'),
    ('2.22', 'Bounded Autonomous Planning', 'auneya_bounded_plan_v222.py', 'AUNEYA-BOUNDED-PLAN-V2.22.md', 'test_auneya_action_v222.py'),
    ('2.23', 'Persistent Task Execution', 'auneya_task_store_v223.py', 'AUNEYA-TASK-STORE-V2.23.md', 'test_auneya_action_v223.py'),
    ('2.24', 'Isolated Action Execution', 'auneya_isolated_action_v224.py', 'AUNEYA-ISOLATED-ACTION-V2.24.md', 'test_auneya_action_v224.py'),
    ('2.25', 'Before-and-After Evidence', 'auneya_state_evidence_v225.py', 'AUNEYA-STATE-EVIDENCE-V2.25.md', 'test_auneya_action_v225.py'),
    ('2.26', 'Signed Action Receipts', 'auneya_signed_receipt_v226.py', 'AUNEYA-SIGNED-RECEIPT-V2.26.md', 'test_auneya_action_v226.py'),
    ('2.27', 'Independent Outcome Verification', 'auneya_outcome_verify_v227.py', 'AUNEYA-OUTCOME-VERIFY-V2.27.md', 'test_auneya_action_v227.py'),
    ('2.28', 'Automated Failure Classification', 'auneya_failure_classify_v228.py', 'AUNEYA-FAILURE-CLASSIFY-V2.28.md', 'test_auneya_action_v228.py'),
    ('2.29', 'Controlled Recovery', 'auneya_controlled_recovery_v229.py', 'AUNEYA-CONTROLLED-RECOVERY-V2.29.md', 'test_auneya_action_v229.py'),
    ('2.30', 'Retry and Reconciliation', 'auneya_retry_reconcile_v230.py', 'AUNEYA-RETRY-RECONCILE-V2.30.md', 'test_auneya_action_v230.py'),
    ('2.31', 'Verifiable Agent Coordination', 'auneya_agent_coordination_v231.py', 'AUNEYA-AGENT-COORDINATION-V2.31.md', 'test_auneya_action_v231.py'),
    ('2.32', 'Enforceable Resource Budgets', 'auneya_resource_budget_v232.py', 'AUNEYA-RESOURCE-BUDGET-V2.32.md', 'test_auneya_action_v232.py'),
    ('2.33', 'Evidence-Based Adaptation', 'auneya_evidence_adaptation_v233.py', 'AUNEYA-EVIDENCE-ADAPTATION-V2.33.md', 'test_auneya_action_v233.py'),
    ('2.34', 'Adversarial Autonomy Conformance', 'auneya_autonomy_conformance_v234.py', 'AUNEYA-AUTONOMY-CONFORMANCE-V2.34.md', 'test_auneya_action_v234.py'),
    ('2.35', 'Integrated Mission Conformance', 'auneya_mission_conformance_v235.py', 'AUNEYA-MISSION-CONFORMANCE-V2.35.md', 'test_auneya_action_v235.py'),
)


def require(root, path):

    if not (root / path).is_file():
        raise ValueError(
            'Missing evidence: ' + path
        )


def versions(value):

    return tuple(
        map(
            int,
            value.split('.')
        )
    )


def manifest_version(root):

    path = (
        'reference/rust/'
        'wvp-release-check/Cargo.toml'
    )

    require(root, path)
    require(root, 'Cargo.lock')

    with (root / path).open('rb') as f:
        pkg = tomllib.load(f)['package']

    with (root / 'Cargo.lock').open('rb') as f:
        lock = tomllib.load(f)['package']

    version = pkg['version']

    if not re.fullmatch(
        r'\d+\.\d+\.\d+',
        version
    ):
        raise ValueError(
            'Invalid source semver'
        )

    matches = sum(
        item['name'] == 'wvp-release-check'
        and item['version'] == version
        for item in lock
    )

    if matches != 1:
        raise ValueError(
            'Cargo.toml / Cargo.lock mismatch'
        )

    return version


def live_tags():

    raw = subprocess.check_output(
        [
            'gh',
            'api',
            f'repos/{REPO}/releases?per_page=100'
        ],
        text=True,
        timeout=60
    )

    releases = json.loads(raw)

    if not isinstance(releases, list):
        raise ValueError(
            'GitHub releases response is not a list'
        )

    def pick(pattern, stable_only):

        matches = []

        for release in releases:

            tag = str(
                release.get('tag_name', '')
            )

            found = re.fullmatch(
                pattern,
                tag
            )

            if (
                found
                and not release.get('draft')
                and (
                    not stable_only
                    or not release.get('prerelease')
                )
            ):
                matches.append(
                    (
                        tuple(
                            map(
                                int,
                                found.groups()
                            )
                        ),
                        tag
                    )
                )

        if not matches:
            raise ValueError(
                'No published release for '
                + pattern
            )

        return max(matches)[1]

    return {
        'wvp': pick(
            r'v(\d+)\.(\d+)\.(\d+)',
            True
        ),
        'auneya_preview': pick(
            r'auneya-v(\d+)\.(\d+)\.(\d+)',
            False
        )
    }


def refresh_snapshot(root):

    tags = live_tags()

    target = root / SNAP

    if target.exists():

        current = json.loads(
            target.read_text(
                encoding='utf-8'
            )
        )

        if all(
            current.get(key) == value
            for key, value in tags.items()
        ):
            return

    data = {
        'format':
            'wvp-auneya-published-release-snapshot-v1',

        'observed_utc':
            dt.datetime.now(
                dt.timezone.utc
            ).strftime(
                '%Y-%m-%dT%H:%M:%SZ'
            ),

        **tags
    }

    target.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    target.write_text(
        json.dumps(
            data,
            indent=2,
            sort_keys=True
        ) + '\n',
        encoding='utf-8'
    )


def evidence(root):

    evolution_summary(root)
    paradigm_roadmap(root)

    required = (
        'docs/auneya/AUNEYA-PROTOCOL-CHARTER.md',
        'docs/auneya/AUNEYA-WHITEPAPER-V0.1-DRAFT.md',
        'docs/auneya/AUNEYA-ROADMAP-V1.9.md',
        'docs/auneya/AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md',
        'docs/auneya/AUNEYA-EXTERNAL-REPLAY-ANCHORS-V1.9.md',
        'tools/wvp_source_verify.py',
        'tests/test_wvp_source_verify.py',
        'docs/release/WVP-V060-SOURCE-VERIFICATION.md',
        'tools/wvp_release_truth.py',
        'tests/test_wvp_release_truth.py',
        'reference/rust/wvp-release-check/src/lib.rs',
        'reference/rust/wvp-release-check/tests/adversarial_classification.rs',
        'tools/auneya/auneya_one_command_local_demo.sh',
        'docs/release/WVP-RELEASE-TRUTH-AND-AUNEYA-GATES.md',
        'SECURITY.md',
        'LICENSE',
        SNAP
    )

    for path in required:
        require(root, path)

    for _, _, src, doc, test in MILESTONES:

        require(
            root,
            'tools/auneya/' + src
        )

        require(
            root,
            'docs/auneya/' + doc
        )

        require(
            root,
            'tests/' + test
        )

    roadmap = (
        root
        / 'docs/auneya/AUNEYA-ROADMAP-V1.9.md'
    ).read_text(
        encoding='utf-8'
    )

    for item in (
        'GATE 1',
        'GATE 2',
        'GATE 3',
        'GATE 4',
        'GATE 5',
        'GATE 6',
        'PARTIALLY IMPLEMENTED',
        'BLOCKED',
        'INCOMPLETE'
    ):

        if item not in roadmap:
            raise ValueError(
                'Roadmap status changed; '
                'review required: ' + item
            )

    # Do not silently ignore a newer roadmap.

    for path in (
        root / 'docs/auneya'
    ).glob(
        'AUNEYA-ROADMAP-V*.md'
    ):

        match = re.fullmatch(
            r'AUNEYA-ROADMAP-V(\d+)\.(\d+)\.md',
            path.name
        )

        if (
            match
            and tuple(
                map(
                    int,
                    match.groups()
                )
            ) > (1, 9)
        ):
            raise ValueError(
                'Newer roadmap requires '
                'explicit README generator review: '
                + path.name
            )

    snapshot = json.loads(
        (root / SNAP).read_text(
            encoding='utf-8'
        )
    )

    if snapshot.get('format') != (
        'wvp-auneya-published-release-snapshot-v1'
    ):
        raise ValueError(
            'Unknown release snapshot format'
        )

    try:

        dt.datetime.strptime(
            snapshot['observed_utc'],
            '%Y-%m-%dT%H:%M:%SZ'
        )

    except (KeyError, ValueError) as exc:

        raise ValueError(
            'Invalid release snapshot timestamp'
        ) from exc

    wvp = snapshot.get(
        'wvp',
        ''
    )

    preview = snapshot.get(
        'auneya_preview',
        ''
    )

    if (
        not re.fullmatch(
            r'v\d+\.\d+\.\d+',
            wvp
        )
        or not re.fullmatch(
            r'auneya-v\d+\.\d+\.\d+',
            preview
        )
    ):
        raise ValueError(
            'Invalid published release identities'
        )

    source = manifest_version(root)

    if versions(
        wvp[1:]
    ) > versions(
        source
    ):
        raise ValueError(
            'Published WVP newer than local source'
        )

    if versions(
        preview[len('auneya-v'):]
    ) > versions(MILESTONES[-1][0] + '.0'):
        raise ValueError(
            'AUNEYA preview newer than documented '
            'research capability'
        )

    return source, snapshot


EVOLUTION_ROADMAP = (
    'docs/auneya/AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md'
)


def evolution_summary(root):

    require(root, EVOLUTION_ROADMAP)

    document = (
        root / EVOLUTION_ROADMAP
    ).read_text(encoding='utf-8')

    start = '<!-- EVOLUTION-README:START -->'
    end = '<!-- EVOLUTION-README:END -->'

    if (
        document.count(start) != 1
        or document.count(end) != 1
        or document.index(start) >= document.index(end)
    ):
        raise ValueError(
            'Invalid evolution roadmap markers'
        )

    summary = document.split(start, 1)[1]
    summary = summary.split(end, 1)[0].strip()

    if not summary.startswith(
        '## Strategic roadmap: Vision 2226 - Engineering Now'
    ):
        raise ValueError(
            'Invalid strategic roadmap heading'
        )

    for phrase in (
        '2226 is a strategic analysis horizon, not a development deadline.',
        'Roadmap targets are not implementation evidence.',
        'Existing research gates',
        'economic restrictions',
    ):

        if phrase not in summary:
            raise ValueError(
                'Missing strategic boundary: ' + phrase
            )

    versions = re.findall(
        r'(?m)^\| v(2\.\d+) \|',
        document,
    )

    if versions != [
        '2.' + str(i)
        for i in range(4, 36)
    ]:
        raise ValueError(
            'Invalid planned milestone sequence'
        )

    majors = re.findall(
        r'(?m)^\| v(\d+\.0) \|',
        document,
    )

    if majors != [
        str(i) + '.0'
        for i in range(3, 11)
    ]:
        raise ValueError(
            'Invalid major architecture sequence'
        )

    gates = re.findall(
        r'(?m)^\| Gate (\d+) \|.*\| OPEN \|$',
        document,
    )

    if gates != [
        str(i)
        for i in range(7, 13)
    ]:
        raise ValueError(
            'Invalid initial autonomy gate sequence'
        )

    return summary.splitlines() + [
        '',
        '**[Complete Accelerated Evolution Roadmap and Manifest](docs/auneya/AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md)**',
        '',
    ]


PARADIGM_ROADMAP = (
    'docs/auneya/AUNEYA-PARADIGM-ARCHITECT-ROADMAP.md'
)


def paradigm_roadmap(root):
    """Render the complete strategic extension without duplicating its source."""
    require(root, PARADIGM_ROADMAP)
    document = (root / PARADIGM_ROADMAP).read_text(encoding='utf-8')
    source = document.rstrip().splitlines()

    if source[:2] != [
        '# WVP / AUNEYA',
        '# Paradigm Architect of Autonomous Reality',
    ]:
        raise ValueError('Invalid paradigm roadmap heading')

    # Preserve the full document body, adjusting only heading hierarchy.
    body = [
        re.sub(r'^(#{2,3})(?= )', r'\1#', line)
        for line in source[2:]
    ]

    return [
        '## Paradigm Architect of Autonomous Reality',
        '',
        'Full strategic roadmap for WVP/AUNEYA, synchronized from the '
        '[canonical Paradigm Architect Roadmap](' + PARADIGM_ROADMAP + ').',
        *body,
        '',
    ]


def render(root=ROOT):

    source, snap = evidence(root)
    require(root, 'docs/assets/auneya-readme-hero.svg')
    require(root, 'CONTRIBUTING.md')
    require(root, 'docs/PROJECT-INDEPENDENCE.md')
    require(root, 'docs/auneya/AUNEYA-GATE3-DEVICE-ACCEPTANCE.md')

    research = MILESTONES[-1][0]
    published_capability = (
        versions(snap['auneya_preview'][len('auneya-v'):])
        == versions(research + '.0')
    )
    release_relation = (
        'matching published release recorded'
        if published_capability
        else 'not a published v' + research + ' release'
    )

    p_wvp = (
        f'https://github.com/{REPO}/'
        f'releases/tag/{snap["wvp"]}'
    )

    p_aun = (
        f'https://github.com/{REPO}/'
        f'releases/tag/{snap["auneya_preview"]}'
    )

    lines = [
        '# AUNEYA — Powered by WVP',
        '',
        '![AUNEYA — Powered by WVP; Architecting Autonomous Reality; strategic objective: Paradigm Architect; Vision 2226 — Conscious Evolution](docs/assets/auneya-readme-hero.svg)',
        '',
        '**Independent, open-source protocol research · Vision 2226 — Engineering Now.**',
        '',
        '**Strategic objective:** [Paradigm Architect of Autonomous Reality](#paradigm-architect-of-autonomous-reality) · Toward Conscious Evolution.',
        '',
        '**Built and maintained by [nightfall-wizard](https://github.com/nightfall-wizard).**',
        '',
        '> No claim without proof. No proof without reproduction. No verification without adversarial testing.',
        '',
        f'**[WVP {snap["wvp"]}]({p_wvp})** · **[AUNEYA release {snap["auneya_preview"]}]({p_aun})** · **[AUNEYA research v{research}](docs/auneya/{MILESTONES[-1][3]})**',
        '',
        '*Published identities are from the recorded release snapshot below; source milestones and published releases are tracked independently.*',
        f'[![README truth](https://github.com/{REPO}/actions/workflows/readme-truth.yml/badge.svg)](https://github.com/{REPO}/actions/workflows/readme-truth.yml)',
        '',
        '### Explore · Build · Research · Verify',
        '',
        '| Discover | Develop | Research | Verify |',
        '| --- | --- | --- | --- |',
        '| [Protocol charter](docs/auneya/AUNEYA-PROTOCOL-CHARTER.md) | [Contributor guide](CONTRIBUTING.md) | [Research milestones](#auneya-implemented-research-milestones) | [WVP verification](#wvp-verification-surface) |',
        '| [Vision 2226](docs/auneya/AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md) | [Local reproduction](#start-and-reproduce-locally-termux) | [Research gates](#roadmap-and-research-gates) | [Release evidence](#release-truth--independent-identities) |',
        '| [Governance](docs/PROJECT-INDEPENDENCE.md) | [Security reporting](SECURITY.md) | [Gate 3 device acceptance](docs/auneya/AUNEYA-GATE3-DEVICE-ACCEPTANCE.md) | [Source verifier](tools/wvp_source_verify.py) |',
        '| [Paradigm Architect](#paradigm-architect-of-autonomous-reality) | [Autonomous engineering](#6-first-controlled-application) | [Research objectives](#7-additional-research-and-engineering-objectives) | [Evidence and release policy](#13-evidence-and-release-policy) |',
        '',
        '**Research only:** no operating public network, no economic activation. Production remains subject to documented gates.',
        '',
        'Human sovereignty, consent, revocable authority, privacy and independent verification remain binding.',
        '',
        '## The two-layer vision',
        '',
        '**WVP** is an evidence-first, adversarial verification framework for reproducible checks of public software and project claims. ',
        '**AUNEYA** researches a phone-first witness protocol for lawful public digital evidence. ',
        'WVP is its verification core; AUNEYA is the proposed network layer, not an already operating public network.',
        '',
        *evolution_summary(root),
        *paradigm_roadmap(root),
        '## Project independence and governance',
        '',
        '**WVP/AUNEYA is an independent project led by nightfall-wizard.**',
        'It is not owned, operated or governed by nightfallcoin.org or any external crypto project.',
        'External research subjects do not constitute affiliation.',
        'See [independent governance](docs/PROJECT-INDEPENDENCE.md) and [Gate 3 device acceptance](docs/auneya/AUNEYA-GATE3-DEVICE-ACCEPTANCE.md).',
        '',
        '<!-- WVP-RELEASE-TRUTH:START -->',
        '## Release truth — independent identities',
        '',
        '| Track | Verified status |',
        '| --- | --- |',
        f'| WVP published stable | **[{snap["wvp"]}]({p_wvp})** · [GitHub latest (all release tracks)]({LATEST}) |',
        f'| WVP source package | **`{source}`** · [`Cargo.toml`](reference/rust/wvp-release-check/Cargo.toml); source is not a release |',
        f'| AUNEYA published release | **[{snap["auneya_preview"]}]({p_aun})** · distinct from WVP |',
        f'| AUNEYA research implementation | **v{research}** · [latest research specification](docs/auneya/{MILESTONES[-1][3]}); {release_relation} |',
        '| AUNEYA historical research v1.10 | **[v1.10](docs/auneya/AUNEYA-INDEPENDENT-HIGHWATER-V1.10.md)** · not a published v1.10 release |',
        '',
        f'*Release API snapshot checked on {snap["observed_utc"]} UTC; this snapshot is not real-time. ',
        f'The repository `releases/latest` link is live but is not a WVP-only selector. Source: [`published release evidence`]({SNAP}).*',
        '<!-- WVP-RELEASE-TRUTH:END -->',
        '',
        '## WVP verification surface',
        '',
        '- [WVP v0.6.0 commit-bound source verification](tools/wvp_source_verify.py) verifies complete regular-file inventories and SHA-256 commitments against a pinned Git commit.',
        '- [Source verification specification](docs/release/WVP-V060-SOURCE-VERIFICATION.md) and [adversarial tests](tests/test_wvp_source_verify.py). Source identity is not an independent audit or binary safety claim.',
        '',
        '- [Rust release checker](reference/rust/wvp-release-check/src/lib.rs) and [adversarial classification tests](reference/rust/wvp-release-check/tests/adversarial_classification.rs) separate recorded evidence from unsupported release claims.',
        '- [Release-truth guard](tools/wvp_release_truth.py) distinguishes published WVP, source packages and AUNEYA research versions.',
        '- [WVP v0.5.2 local evidence verifier](tools/wvp_repro_v052.py) and [adversarial contract tests](tests/test_wvp_repro_v052.py) provide reproducible local checks, not independent audit proof.',
        '- [Evidence-first release policy](docs/release/WVP-RELEASE-TRUTH-AND-AUNEYA-GATES.md) documents strict claim boundaries.',
        '',
        '## AUNEYA implemented research milestones',
        '',
        'Each row links to committed source, an engineering document and an adversarial test file.',
        '**File existence is evidence of implementation, not proof that an independent audit passed.**',
        '',
        '| Version | Capability | Source / specification / tests |',
        '| --- | --- | --- |'
    ]

    for version, title, src, doc, test in MILESTONES:

        lines.append(
            f'| v{version} | {title} | '
            f'[code](tools/auneya/{src}) · '
            f'[spec](docs/auneya/{doc}) · '
            f'[tests](tests/{test}) |'
        )

    lines += [
        '',
        '## Contribute to the Provable Web',
        '',
        '**Developers wanted:** cryptography, Python, Rust, JavaScript, Android/Termux and independent reproducibility.',
        '',
        f'Start with the [contribution guide](CONTRIBUTING.md) and [v{research} conformance tests](tests/{MILESTONES[-1][4]}).',
        '',
        f'Run `python3 -m unittest discover -s tests -p {MILESTONES[-1][4]} -v` to reproduce the current cryptographic capability.',
        '',
        'Independent contributions are welcome. Final integration authority remains with nightfall-wizard.',
        '',
        '## Roadmap and research gates',
        '',
        'Based on the [v1.9 engineering roadmap](docs/auneya/AUNEYA-ROADMAP-V1.9.md):',
        '',
        '| Gate | Current evidence boundary |',
        '| --- | --- |',
        '| 1 · Authenticated peer evidence | Implemented as local research capability (v1.6) |',
        '| 2 · Peer transport | Partially implemented: bounded localhost TCP + signed responder receipts (v1.7/v1.8); v1.29 controlled mutual TLS research |',
        '| 3 · External replay anchors | Partially implemented: checkpoints (v1.9), quorum (v1.11), portable capsules (v1.12) signed recipient ACKs (v1.13) and offline history audit (v1.14); v1.25-v1.30 recovery and v2.0-v2.9 certificate/accountability/catch-up/keeper retention/challenge admission/authenticated quorum/recipient recovery/portable recovery bundles, persistent admission, portable evidence and quorum research; no independently proven remote retention |',
        '| 4 · Public reproducibility | Incomplete: v1.15 ACK and v1.16 full-quorum Node.js cross-language checks implemented as research; v1.18 schema, v1.19 adversarial checks and v1.20 candidate wire profile added; independent replication and normative ratification remain outstanding |',
        '| 5 · External validation | Not completed: real second-device trials, independent cryptographic/privacy/security/legal reviews |',
        '| 6 · Production decision | **BLOCKED** · no automatic network or economic activation |',
        '',
        '**Next engineering priority (Gate 3):** independent physical-device trials,',
        'authenticated receipt retention, rollback/recovery attack tests across distinct devices,',
        'and reproducible signed acceptance vectors.',
        'The existing v1.9 checkpoint file stored beside its database is **not** an independent anchor.',
        'A v1.10 keeper in the same rollback domain also does not establish independent retention.',
        '',
        '## Start and reproduce locally (Termux)',
        '',
        '```sh',
        './tools/auneya/auneya_one_command_local_demo.sh',
        'python3 -m unittest discover -s tests -p "test_auneya_anchor_v19.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_witness_v110.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_capsule_v112.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate3_receipt_v113.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate3_audit_v114.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate3_interop_v115.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate3_full_v116.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate4_bundle_v118.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_gate4_adversarial_v119.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_wire_v120.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_guard_v121.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_fieldtrial_v122.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_transparency_v123.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_consistency_v124.py" -v',
        'python3 -m unittest discover -s tests -p "test_wvp_release_truth.py" -v',
        'python3 -m unittest discover -s tests -p "test_wvp_source_verify.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_recovery_v125.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_anchor_v126.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_store_v127.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_field_v128.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_remote_v129.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_network_v130.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_proof_v20.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_state_v21.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_accountability_v22.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_catchup_v23.py" -v',
        'python3 -m unittest discover -s tests -p "test_auneya_keeper_store_v25.py" -v',
        'python3 tools/readme_truth.py --check',
        '```',
        '',
        'The demo is **local non-value simulation**, not real token collection.',
        'Cryptographic tests may require `openssl` and `node` on the device.',
        'The README checker validates traceability and freshness against the checked-in release snapshot.',
        '',
        '## Canonical project documents',
        '',
        '- [Paradigm Architect Roadmap](docs/auneya/AUNEYA-PARADIGM-ARCHITECT-ROADMAP.md) — complete Autonomous Reality architecture and strategic horizon.',
        '- [Accelerated Evolution Roadmap](docs/auneya/AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md) - Vision 2226, Engineering Now; strategic research targets.',
        '- [Protocol Charter](docs/auneya/AUNEYA-PROTOCOL-CHARTER.md) — purpose, legal and economic boundaries.',
        '- [AUNEYA technical whitepaper v0.1 DRAFT](docs/auneya/AUNEYA-WHITEPAPER-V0.1-DRAFT.md) — research, **not** final protocol approval.',
        '- [AUNEYA engineering roadmap v1.9](docs/auneya/AUNEYA-ROADMAP-V1.9.md) — six gates and remaining work.',
        '- [Recipient ACK v1.13 research](docs/auneya/AUNEYA-GATE3-RECIPIENT-RECEIPTS-V1.13.md) — signed local acceptance, not proof of separate devices.',
        '- [Gate 3 interoperability v1.15](docs/auneya/AUNEYA-GATE3-CROSS-LANGUAGE-V1.15.md) — independently implemented recipient ACK verification and deterministic test vectors.',
        '- [Gate 3 full-quorum v1.16](docs/auneya/AUNEYA-GATE3-FULL-QUORUM-V1.16.md) — independently rechecks signed quorum and WVP report commitments in Node.js.',
        '- [Gate 4 offline evidence contract v1.18](docs/auneya/AUNEYA-GATE4-DUAL-EVIDENCE-V1.18.md) — schema-bound dual verification; no physical-device claim.',
        '- [Gate 4 adversarial conformance v1.19](docs/auneya/AUNEYA-GATE4-ADVERSARIAL-V1.19.md) — 15 Python/Node negative vectors; still no physical-device claim.',
        '- [Capsule wire research v1.20](docs/auneya/AUNEYA-CAPSULE-WIRE-PROFILE-V1.20.md) — bounded format and Python/Node attack conformance.',
        '- [Gate 4 differential rejection v1.21](docs/auneya/AUNEYA-GATE4-DIFFERENTIAL-V1.21.md) — 100+ deterministic tamper and framing attacks checked in Python and Node.js; no device-independence claim.',
        '- [Gate 3 field-trial verifier v1.22](docs/auneya/AUNEYA-GATE3-FIELDTRIAL-V1.22.md) — pinned quorum, signed ACK and recipient floor, cross-verified in two runtimes; real separate-device gate still open.',
        '- [Evidence transparency v1.23](docs/auneya/AUNEYA-TRANSPARENCY-V1.23.md) — Merkle inclusion in Python/Node and externally pinned prefix history; real independent anchors still open.',
        '- [Merkle consistency v1.24](docs/auneya/AUNEYA-CONSISTENCY-V1.24.md) — compact RFC 9162 prefix proofs in Python/Node with bounded file input; independent retention still open.',
        '- [Authenticated rollback recovery v1.25](docs/auneya/AUNEYA-RECOVERY-V1.25.md) — local authenticated recovery conformance; independent physical-device retention remains open.',
        '- [WVP release identity policy](docs/release/WVP-RELEASE-TRUTH-AND-AUNEYA-GATES.md) — release/source distinction.',
        '- [Security disclosures](SECURITY.md) · [MIT license](LICENSE).',
        '',
        '## Security and honest claim boundaries',
        '',
        'WVP/AUNEYA currently **do not claim**: an independent security audit;',
        'independent witness/device identity; public P2P networking; global consensus;',
        'Sybil resistance; trusted time; distributed rollback immunity; reproducible binary builds;',
        'mainnet readiness; economic activation; transferable units; or legal clearance.',
        'An Ed25519 signature proves possession of a signing key, not observer independence or factual truth.',
        '',
        '<!-- WVP-V050-PUBLISHED:START -->',
        '## Historical release notes',
        '',
        f'WVP [v0.5.0](https://github.com/{REPO}/releases/tag/v0.5.0) is an already published historical release,',
        'not an unreleased source candidate.',
        '<!-- WVP-V050-PUBLISHED:END -->',
        '<!-- WVP:V040-PUBLIC-STATUS:START -->',
        '',
        '**HISTORICAL SNAPSHOT ONLY:** WVP',
        f'[v0.4.0](https://github.com/{REPO}/releases/tag/v0.4.0) was published;',
        'older prepared-not-released records describe a past pre-publication stage, not current status.',
        'Earlier README text is preserved in Git history.',
        '<!-- WVP:V040-PUBLIC-STATUS:END -->',
        '',
        '## Maintainer workflow',
        '',
        'The README is generated by [`tools/readme_truth.py`](tools/readme_truth.py) and checked by',
        '[CI](.github/workflows/readme-truth.yml). To refresh against public GitHub release facts,',
        'run `python3 tools/readme_truth.py --refresh` in an authenticated Termux environment.',
        'A scheduled CI check detects release changes; it does **not** silently modify releases or the protocol.',
        ''
    ]

    return '\n'.join(line.rstrip() for line in lines)


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument(
        '--refresh',
        action='store_true'
    )

    group.add_argument(
        '--check',
        action='store_true'
    )

    group.add_argument(
        '--check-live',
        action='store_true'
    )

    args = parser.parse_args()

    if args.check_live:

        evidence(ROOT)

        saved = json.loads(
            (ROOT / SNAP).read_text(
                encoding='utf-8'
            )
        )

        actual = live_tags()

        if any(
            actual[key] != saved[key]
            for key in actual
        ):
            raise ValueError(
                'New published release: '
                'run --refresh and update README'
            )

        print(
            'PASS: recorded published releases '
            'still current'
        )

        return

    if args.refresh:
        refresh_snapshot(ROOT)

    expected = render(ROOT)

    readme = ROOT / 'README.md'

    if args.check:

        if (
            not readme.exists()
            or readme.read_text(
                encoding='utf-8'
            ) != expected
        ):
            raise ValueError(
                'README drift: use --refresh '
                'to regenerate'
            )

        print(
            'PASS: README, source, docs, '
            'test links, roadmap and '
            'release snapshot agree'
        )

    else:

        if (
            not readme.exists()
            or readme.read_text(
                encoding='utf-8'
            ) != expected
        ):

            readme.write_text(
                expected,
                encoding='utf-8'
            )

            print(
                'README updated from verifiable '
                'repository evidence'
            )

        else:

            print(
                'README already current'
            )


if __name__ == '__main__':

    try:
        main()

    except (
        ValueError,
        OSError,
        subprocess.CalledProcessError
    ) as exc:

        sys.exit(
            'FAIL CLOSED: ' + str(exc)
        )
