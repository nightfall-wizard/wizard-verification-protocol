"""Length-delimited bounded binary transport."""

import struct
import time

VERSION = "2.12.0"
MAGIC = b"AUV2"
HEADER = struct.Struct("!4sI")
MAX_PAYLOAD = 16 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(payload):
    require(
        type(payload) is bytes
        and 0 < len(payload) <= MAX_PAYLOAD,
        "Invalid frame payload"
    )

    return HEADER.pack(MAGIC, len(payload)) + payload


def header(raw):
    require(len(raw) == HEADER.size, "Truncated header")
    magic, size = HEADER.unpack(raw)

    require(
        magic == MAGIC and 0 < size <= MAX_PAYLOAD,
        "Invalid frame header"
    )

    return size


def decode(raw):
    require(
        type(raw) is bytes
        and HEADER.size < len(raw) <= HEADER.size + MAX_PAYLOAD,
        "Invalid frame size"
    )

    size = header(raw[:HEADER.size])

    require(
        len(raw) == HEADER.size + size,
        "Truncated frame or trailing data"
    )

    return raw[HEADER.size:]


def remaining(deadline):
    seconds = deadline - time.monotonic()

    if seconds <= 0:
        raise TimeoutError("Frame deadline exceeded")

    return seconds


def read_exact(sock, size, deadline):
    require(
        type(size) is int
        and 0 <= size <= MAX_PAYLOAD,
        "Invalid read length"
    )

    result = bytearray()

    while len(result) < size:
        sock.settimeout(remaining(deadline))

        chunk = sock.recv(
            min(65536, size - len(result))
        )

        if not chunk:
            raise EOFError("Truncated stream")

        result.extend(chunk)

    remaining(deadline)

    return bytes(result)


def receive(sock, deadline):
    size = header(
        read_exact(sock, HEADER.size, deadline)
    )

    return read_exact(sock, size, deadline)


def send(sock, payload, deadline):
    sock.settimeout(remaining(deadline))
    sock.sendall(encode(payload))
    remaining(deadline)
