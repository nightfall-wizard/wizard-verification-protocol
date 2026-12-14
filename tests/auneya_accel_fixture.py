import tempfile
from pathlib import Path

import auneya_proof_v20 as p
import auneya_catchup_v23 as c
import auneya_keeper_v24 as k
import auneya_keeper_store_v25 as s
import auneya_keeper_challenge_v26 as h


class Sample:

    def __init__(self, root):
        self.root = Path(root)
        self.network = "ab" * 32

        self.keys = []

        for i in range(3):
            key = self.root / f"signer-{i}.pem"
            p.keygen(key, self.root / f"signer-{i}.der")
            self.keys.append(key)

        self.policy = p.make_policy(
            self.network,
            [p.public_key(x) for x in self.keys]
        )

        self.pin = p.policy_id(self.policy)

        self.body1 = p.statement(
            self.pin, 1, p.ZERO, "11" * 32
        )

        self.cert1 = self.certificate(self.body1)

        self.body2 = p.statement(
            self.pin, 2,
            p.checkpoint_id(self.body1),
            "22" * 32
        )

        self.cert2 = self.certificate(self.body2)

        self.zero = c.floor_id(self.pin, 0, p.ZERO)

        self.floor1 = c.floor_id(
            self.pin, 1, p.checkpoint_id(self.body1)
        )

        self.floor2 = c.floor_id(
            self.pin, 2, p.checkpoint_id(self.body2)
        )

    def certificate(self, body):
        return p.certificate(
            body,
            [p.sign_raw(body, x) for x in self.keys],
            self.policy,
            self.pin,
        )

    def keeper(self, name):
        key = self.root / f"{name}.pem"
        public = self.root / f"{name}.der"
        db = self.root / f"{name}.sqlite"

        identity = p.keygen(key, public)["signer"]

        s.initialize(
            db, self.policy, self.pin, identity
        )

        head = k.sign_head(
            self.cert1, self.policy, self.pin, key
        )

        s.advance(
            db, self.policy, self.pin, identity,
            self.zero, self.floor1, [self.cert1], head
        )

        return identity, key, db, head

    def request(self):
        identity, key, db, head = self.keeper("request")

        journal = self.root / "challenge.sqlite"
        h.initialize_journal(journal)

        challenge = h.issue(
            journal, self.pin, identity, self.floor1
        )

        response = h.respond(
            db, self.policy, challenge, key
        )

        return {
            "policy": self.policy,
            "challenge": challenge,
            "response": response,
            "now": h.clock_now(),
        }
