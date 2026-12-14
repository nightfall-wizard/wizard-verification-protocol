import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "tools/auneya")
)

from auneya_accel_fixture import *

import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor

import auneya_authenticated_tls_v213 as m


class TLSTests(unittest.TestCase):

    def test_mutual_tls_and_wrong_pin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)

            ca_key = root / "ca.key"
            ca = root / "ca.pem"

            p.openssl(
                "req", "-x509", "-newkey", "rsa:2048",
                "-nodes", "-days", "1",
                "-subj", "/CN=AUNEYA-test-CA",
                "-addext", "basicConstraints=critical,CA:TRUE,pathlen:0",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                "-addext", "subjectKeyIdentifier=hash",
                "-keyout", ca_key, "-out", ca
            )

            certs = {}

            for name in ("server", "client"):
                key = root / f"{name}.key"
                csr = root / f"{name}.csr"
                crt = root / f"{name}.pem"
                ext = root / f"{name}.ext"

                ext.write_text(
                    "basicConstraints=critical,CA:FALSE\n"
                    "keyUsage=critical,digitalSignature\n"
                    "subjectKeyIdentifier=hash\n"
                    "authorityKeyIdentifier=keyid:always\n"
                    "extendedKeyUsage="
                    + ("serverAuth" if name == "server"
                       else "clientAuth")
                    + "\nsubjectAltName=DNS:localhost\n"
                )

                p.openssl(
                    "req", "-new", "-newkey", "rsa:2048",
                    "-nodes", "-subj", "/CN=localhost",
                    "-keyout", key, "-out", csr
                )

                p.openssl(
                    "x509", "-req", "-in", csr,
                    "-CA", ca, "-CAkey", ca_key,
                    "-CAcreateserial", "-days", "1",
                    "-extfile", ext, "-out", crt
                )

                der = p.openssl(
                    "x509", "-in", crt, "-outform", "DER"
                )

                certs[name] = (
                    crt, key, m.certificate_pin(der)
                )

            server = m.context(
                ca, *certs["server"][:2], True
            )

            client = m.context(
                ca, *certs["client"][:2], False
            )

            def exchange(pin):
                a, b = socket.socketpair()

                def serve():
                    deadline = time.monotonic() + 8

                    with m.authenticate(
                        a, server, certs["client"][2],
                        deadline, server=True
                    ) as tls:
                        try:
                            data = m.receive(tls, deadline)
                            m.send(tls, data, deadline)
                        except (OSError, EOFError):
                            return

                with ThreadPoolExecutor(1) as pool:
                    task = pool.submit(serve)

                    try:
                        deadline = time.monotonic() + 8

                        with m.authenticate(
                            b, client, pin, deadline,
                            hostname="localhost"
                        ) as tls:
                            m.send(tls, b"proof", deadline)

                            self.assertEqual(
                                m.receive(tls, deadline),
                                b"proof"
                            )
                    finally:
                        b.close()
                        try:
                            task.result(timeout=10)
                        except (OSError, EOFError):
                            if pin == certs["server"][2]:
                                raise

            exchange(certs["server"][2])

            with self.assertRaisesRegex(
                ssl.SSLError,
                "Peer certificate pin mismatch"
            ):
                exchange("00" * 32)
