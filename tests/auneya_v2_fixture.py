import sys
import tempfile

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "tools/auneya"))

import auneya_proof_v20 as p
import auneya_state_v21 as s
import auneya_accountability_v22 as f


class Fixture:

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)

        cls.root = Path(cls.temp.name)
        cls.keys = []
        public = []

        for i in range(4):
            private = cls.root / ("key%d.pem" % i)
            der = cls.root / ("key%d.der" % i)

            p.keygen(private, der)

            cls.keys.append(private)
            public.append(der.read_bytes().hex())

        cls.policy = p.make_policy("aa" * 32, public)
        cls.pin = p.policy_id(cls.policy)

        cls.first = p.statement(
            cls.pin, 1, p.ZERO, "11" * 32
        )

        cls.conflict = p.statement(
            cls.pin, 1, p.ZERO, "22" * 32
        )

    def votes(self, body, indices=(0, 1, 2)):
        return [
            p.sign_raw(body, self.keys[i])
            for i in indices
        ]

    def cert(self, body, indices=(0, 1, 2)):
        return p.certificate(
            body,
            self.votes(body, indices),
            self.policy,
            self.pin,
        )

    def new_db(self):
        import uuid

        path = self.root / (uuid.uuid4().hex + ".sqlite")

        s.initialize(
            path, self.policy, self.pin, self.keys[0]
        )

        return path

    def state(self, db):
        return s.status(
            db, self.policy, self.pin, self.keys[0]
        )["state"]

    def sign(self, db, body, expected=None, parent=None):
        return s.sign_once(
            db,
            self.policy,
            self.pin,
            self.keys[0],
            body,
            expected if expected is not None else self.state(db),
            parent,
        )
