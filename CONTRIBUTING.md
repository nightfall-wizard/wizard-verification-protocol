

<!-- AUNEYA-CONTRIBUTOR-ENTRY:START -->

# WVP/AUNEYA - Build the Provable Web

WVP/AUNEYA is independently maintained by
nightfall-wizard.

Developers are welcome to help build independently
verifiable information, evidence and accountable
witness infrastructure.

## Start contributing in minutes

Requirements: Git, Python 3.11+ and OpenSSL
with Ed25519 support.

Android/Termux setup:

    pkg install -y git python openssl
    git clone https://github.com/nightfall-wizard/wizard-verification-protocol.git
    cd wizard-verification-protocol
    python3 -m unittest discover -s tests -p test_auneya_keeper_v24.py -v

Record the source identity:

    git rev-parse HEAD

Desktop Linux and macOS developers can run the
same Python tests with equivalent dependencies.

## Your first useful contribution

Choose a bounded task:

- Reproduce the signed keeper tests.
- Add a cryptographic rejection vector.
- Review signature and hash domain separation.
- Design an independent retention experiment.
- Improve phone-first performance measurements.
- Review an explicit claim boundary.

## Evidence required for pull requests

Describe:

1. The claim being implemented or tested.
2. The exact source commit.
3. How another developer can reproduce the result.
4. Positive and negative test cases.
5. Remaining limitations.

Include actual evidence, not assumed results.

Never submit private keys, access tokens, personal
device identifiers or private third-party data.

Report undisclosed security vulnerabilities using
SECURITY.md rather than public issue details.

## Engineering governance

The maintainer retains final integration authority.

Research milestones, published releases and
production decisions are separate.

Generated README content must remain synchronized
with the evidence registry.

No contribution may fabricate external independence,
audit status, economic activation or production
readiness.

No financial reward or token allocation is promised.

<!-- AUNEYA-CONTRIBUTOR-ENTRY:END -->
