"""Mutually authenticated, certificate-pinned TLS channels."""

import hashlib
import hmac
import ssl

import auneya_wire_framing_v212 as wire

VERSION = "2.13.0"


def context(cafile, certfile, keyfile, server):
    if server:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_verify_locations(cafile=cafile)
    else:
        ctx = ssl.create_default_context(
            ssl.Purpose.SERVER_AUTH, cafile=cafile
        )

    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.verify_flags |= ssl.VERIFY_X509_STRICT
    ctx.load_cert_chain(certfile, keyfile)
    ctx.options |= ssl.OP_NO_COMPRESSION

    return ctx


def certificate_pin(der):
    if type(der) is not bytes or not der:
        raise ValueError("Missing peer certificate")

    return hashlib.sha256(der).hexdigest()


def authenticate(sock, ctx, expected_pin, deadline,
                 server=False, hostname=None):

    if (
        type(expected_pin) is not str
        or len(expected_pin) != 64
        or any(x not in "0123456789abcdef"
               for x in expected_pin)
    ):
        raise ValueError("Invalid certificate pin")

    if not server and (
        not hostname or not ctx.check_hostname
    ):
        raise ValueError("Client hostname verification required")

    if ctx.verify_mode != ssl.CERT_REQUIRED:
        raise ValueError("Peer certificate verification required")

    if ctx.minimum_version < ssl.TLSVersion.TLSv1_3:
        raise ValueError("TLS 1.3 required")

    tls = None

    try:
        sock.settimeout(wire.remaining(deadline))

        tls = ctx.wrap_socket(
            sock,
            server_side=server,
            server_hostname=None if server else hostname,
            do_handshake_on_connect=False
        )

        tls.settimeout(wire.remaining(deadline))
        tls.do_handshake()

        actual = certificate_pin(
            tls.getpeercert(binary_form=True)
        )

        if not hmac.compare_digest(actual, expected_pin):
            raise ssl.SSLError("Peer certificate pin mismatch")

        wire.remaining(deadline)

        return tls

    except BaseException:
        if tls is not None:
            tls.close()
        else:
            sock.close()
        raise


def send(tls, payload, deadline):
    if not isinstance(tls, ssl.SSLSocket):
        raise TypeError("Authenticated TLS socket required")

    if not tls.getpeercert(binary_form=True):
        raise ssl.SSLError("Peer not authenticated")

    wire.send(tls, payload, deadline)


def receive(tls, deadline):
    if not isinstance(tls, ssl.SSLSocket):
        raise TypeError("Authenticated TLS socket required")

    if not tls.getpeercert(binary_form=True):
        raise ssl.SSLError("Peer not authenticated")

    return wire.receive(tls, deadline)
