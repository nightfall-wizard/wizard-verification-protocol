#!/usr/bin/env python3
"""Bounded mutually authenticated field-evidence transport."""

import argparse
import ipaddress
import socket
import ssl
import struct
import time

import auneya_anchor_v126 as a
import auneya_field_v128 as field

MAX_ACK = 4096
FRAME_TIMEOUT = 15
RESPONSE_TIMEOUT = 120

ALLOWED_NETWORKS = tuple(
    ipaddress.ip_network(value)
    for value in (
        "127.0.0.0/8",
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
    )
)


def allowed_host(value):
    ip = ipaddress.IPv4Address(value)

    a.need(
        any(ip in net for net in ALLOWED_NETWORKS),
        "Explicit loopback or private IPv4 required",
    )

    return str(ip)


def tls_context(server, ca, cert, key):
    ctx = ssl.SSLContext(
        ssl.PROTOCOL_TLS_SERVER
        if server
        else ssl.PROTOCOL_TLS_CLIENT
    )

    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED

    ctx.load_verify_locations(cafile=str(ca))

    a.read(key, 65536, True)

    ctx.load_cert_chain(
        certfile=str(cert),
        keyfile=str(key),
    )

    return ctx


def peer_pin(sock, expected):
    a.hexstr(expected)

    certificate = sock.getpeercert(
        binary_form=True
    )

    a.need(
        bool(certificate),
        "Peer certificate required",
    )

    a.equal(a.sha(certificate), expected)


def read_exact(sock, length, deadline):
    data = bytearray()

    while len(data) < length:
        remaining = deadline - time.monotonic()

        a.need(
            remaining > 0,
            "Frame deadline exceeded",
        )

        sock.settimeout(remaining)

        chunk = sock.recv(
            min(65536, length - len(data))
        )

        a.need(
            bool(chunk),
            "Truncated transport frame",
        )

        data.extend(chunk)

    return bytes(data)


def receive(sock, limit, timeout):
    deadline = time.monotonic() + timeout

    header = read_exact(
        sock, 4, deadline
    )

    size = struct.unpack("!I", header)[0]

    a.need(
        0 < size <= limit,
        "Invalid frame length",
    )

    return read_exact(sock, size, deadline)


def send(sock, raw, limit, timeout):
    a.need(
        0 < len(raw) <= limit,
        "Invalid outgoing frame length",
    )

    sock.settimeout(timeout)

    sock.sendall(
        struct.pack("!I", len(raw)) + raw
    )


def serve_once(
    listener,
    context,
    client_pin,
    db,
    cfg,
    challenge,
    package_pin,
    expected_state=None,
):
    listener.settimeout(FRAME_TIMEOUT)

    connection, _ = listener.accept()

    with connection:
        connection.settimeout(FRAME_TIMEOUT)

        with context.wrap_socket(
            connection,
            server_side=True,
        ) as tls:

            peer_pin(tls, client_pin)

            raw = receive(
                tls,
                field.MAX_PACKAGE,
                FRAME_TIMEOUT,
            )

            result = field.admit(
                db,
                cfg,
                challenge,
                raw,
                package_pin,
                expected_state,
            )

            acknowledgement = {
                "status": "ADMITTED",
                "challenge": challenge,
                "package_sha256": a.sha(raw),
                "state_sha256":
                    result["state_sha256"],
            }

            send(
                tls,
                a.canon(acknowledgement),
                MAX_ACK,
                FRAME_TIMEOUT,
            )

            return acknowledgement


def client(
    host,
    port,
    context,
    server_name,
    server_pin,
    challenge,
    raw,
):
    host = allowed_host(host)

    with socket.create_connection(
        (host, port),
        timeout=FRAME_TIMEOUT,
    ) as connection:

        with context.wrap_socket(
            connection,
            server_hostname=server_name,
        ) as tls:

            peer_pin(tls, server_pin)

            send(
                tls,
                raw,
                field.MAX_PACKAGE,
                FRAME_TIMEOUT,
            )

            response = a.decode(
                receive(
                    tls,
                    MAX_ACK,
                    RESPONSE_TIMEOUT,
                ),
                MAX_ACK,
            )

            a.need(
                type(response) is dict
                and set(response) == {
                    "status",
                    "challenge",
                    "package_sha256",
                    "state_sha256",
                }
                and response["status"]
                    == "ADMITTED",
                "Invalid acknowledgement",
            )

            a.equal(
                response["challenge"],
                challenge,
            )

            a.equal(
                response["package_sha256"],
                a.sha(raw),
            )

            a.hexstr(
                response["state_sha256"]
            )

            return response


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    sub = parser.add_subparsers(
        dest="command", required=True
    )

    for command in ("serve", "send"):
        p = sub.add_parser(command)

        p.add_argument("host")
        p.add_argument("port", type=int)

        for name in (
            "ca", "cert", "key", "peer_pin",
        ):
            p.add_argument(name)

        if command == "serve":
            for name in (
                "db", "config", "challenge",
                "package_pin",
            ):
                p.add_argument(name)

            p.add_argument("--expected-state")
        else:
            for name in (
                "server_name",
                "challenge",
                "package",
            ):
                p.add_argument(name)

    args = parser.parse_args()

    host = allowed_host(args.host)

    a.need(
        1 <= args.port <= 65535,
        "Invalid port",
    )

    context = tls_context(
        args.command == "serve",
        args.ca,
        args.cert,
        args.key,
    )

    if args.command == "send":
        return client(
            host,
            args.port,
            context,
            args.server_name,
            args.peer_pin,
            args.challenge,
            a.read(
                args.package,
                field.MAX_PACKAGE,
            ),
        )

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    ) as listener:

        listener.bind((host, args.port))
        listener.listen(1)

        return serve_once(
            listener,
            context,
            args.peer_pin,
            args.db,
            a.load_config(args.config),
            args.challenge,
            args.package_pin,
            args.expected_state,
        )


if __name__ == "__main__":
    a.cli(main)
