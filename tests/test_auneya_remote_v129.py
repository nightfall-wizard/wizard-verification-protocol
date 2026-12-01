"""Real mutual TLS and bounded framing tests."""

import socket
import ssl
import struct
import unittest

from concurrent.futures import ThreadPoolExecutor

from test_auneya_anchor_v126 import Fixture, a

import auneya_store_v127 as store
import auneya_field_v128 as field
import auneya_remote_v129 as remote


class RemoteTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        root = cls.root

        cls.ca = root / "ca.pem"
        ca_key = root / "ca-key.pem"

        a.openssl(
            "req", "-x509",
            "-newkey", "ed25519",
            "-nodes",
            "-subj", "/CN=AUNEYA Test CA",
            "-days", "1",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
            "-addext",
            "keyUsage=critical,keyCertSign,cRLSign",
            "-keyout", ca_key,
            "-out", cls.ca,
        )

        ca_key.chmod(0o600)

        cls.certificates = {}

        for role in ("server", "client"):
            key = root / (role + "-tls-key.pem")
            req = root / (role + ".csr")
            cert = root / (role + "-tls.pem")
            ext = root / (role + ".ext")

            usage = (
                "serverAuth"
                if role == "server"
                else "clientAuth"
            )

            ext.write_text(
                "basicConstraints=critical,CA:FALSE\n"
                "keyUsage=critical,digitalSignature\n"
                "extendedKeyUsage=" + usage + "\n"
                "subjectAltName=DNS:localhost\n"
            )

            a.openssl(
                "req", "-new",
                "-newkey", "ed25519",
                "-nodes",
                "-subj", "/CN=localhost",
                "-keyout", key,
                "-out", req,
            )

            key.chmod(0o600)

            a.openssl(
                "x509", "-req",
                "-in", req,
                "-CA", cls.ca,
                "-CAkey", ca_key,
                "-CAcreateserial",
                "-days", "1",
                "-extfile", ext,
                "-out", cert,
            )

            der = ssl.PEM_cert_to_DER_cert(
                cert.read_text()
            )

            cls.certificates[role] = (
                cert, key, a.sha(der)
            )

    def test_mutual_tls_end_to_end(self):
        db = self.root / "remote.sqlite"

        store.initialize(db)

        issued = store.challenge(
            db, a.scope(self.cfg)
        )

        nonce = issued["challenge"]

        receipt = a.issue(
            self.cfg,
            nonce,
            self.private,
        )

        raw = field.pack(
            self.cfg, nonce, receipt
        )

        server_cert, server_key, server_pin = (
            self.certificates["server"]
        )

        client_cert, client_key, client_pin = (
            self.certificates["client"]
        )

        server_context = remote.tls_context(
            True,
            self.ca,
            server_cert,
            server_key,
        )

        client_context = remote.tls_context(
            False,
            self.ca,
            client_cert,
            client_key,
        )

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)

            port = listener.getsockname()[1]

            with ThreadPoolExecutor(
                max_workers=1
            ) as pool:

                future = pool.submit(
                    remote.serve_once,
                    listener,
                    server_context,
                    client_pin,
                    db,
                    self.cfg,
                    nonce,
                    a.sha(raw),
                    issued["state_sha256"],
                )

                response = remote.client(
                    "127.0.0.1",
                    port,
                    client_context,
                    "localhost",
                    server_pin,
                    nonce,
                    raw,
                )

                self.assertEqual(
                    response,
                    future.result(timeout=120),
                )

        self.assertEqual(
            response["status"], "ADMITTED"
        )

        self.assertEqual(
            response["state_sha256"],
            store.snapshot(db)["state_sha256"],
        )

    def test_wrong_client_certificate_pin(self):
        server_cert, server_key, _ = (
            self.certificates["server"]
        )

        client_cert, client_key, _ = (
            self.certificates["client"]
        )

        server_context = remote.tls_context(
            True,
            self.ca,
            server_cert,
            server_key,
        )

        client_context = remote.tls_context(
            False,
            self.ca,
            client_cert,
            client_key,
        )

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            listener.settimeout(15)

            port = listener.getsockname()[1]

            def server():
                connection, _ = listener.accept()

                with connection:
                    connection.settimeout(15)

                    with server_context.wrap_socket(
                        connection,
                        server_side=True,
                    ) as tls:
                        remote.peer_pin(
                            tls, "0" * 64
                        )

            with ThreadPoolExecutor(
                max_workers=1
            ) as pool:

                future = pool.submit(server)

                with socket.create_connection(
                    ("127.0.0.1", port),
                    timeout=15,
                ) as connection:

                    with client_context.wrap_socket(
                        connection,
                        server_hostname="localhost",
                    ):
                        with self.assertRaises(
                            ValueError
                        ):
                            future.result(
                                timeout=15
                            )

    def test_oversized_frame(self):
        left, right = socket.socketpair()

        with left, right:
            left.sendall(
                struct.pack("!I", 65537)
            )

            with self.assertRaises(ValueError):
                remote.receive(
                    right, 65536, 1
                )

    def test_public_bind_rejected(self):
        with self.assertRaises(ValueError):
            remote.allowed_host("8.8.8.8")

        with self.assertRaises(ValueError):
            remote.allowed_host("0.0.0.0")


if __name__ == "__main__":
    unittest.main()
