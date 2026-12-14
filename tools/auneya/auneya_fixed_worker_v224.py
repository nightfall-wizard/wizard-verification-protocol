"""Fixed-instruction worker. Never executes supplied code."""

import json
import resource
import sys


def main():
    memory = int(sys.argv[1])

    if not 16777216 <= memory <= 1073741824:
        raise ValueError("Invalid worker memory limit")

    resource.setrlimit(
        resource.RLIMIT_AS,
        (memory, memory)
    )

    raw = sys.stdin.buffer.read(4097)

    if len(raw) > 4096:
        raise ValueError("Oversized worker request")

    request = json.loads(raw)

    if type(request) is not dict:
        raise ValueError("Invalid worker request")

    if set(request) != {"op", "value"}:
        raise ValueError("Unknown worker fields")

    op = request["op"]
    value = request["value"]

    if type(value) is not int or not 0 <= value <= 1000000:
        raise ValueError("Invalid counter")

    operations = {
        "read": 0,
        "increment": 1,
        "decrement": -1,
    }

    if type(op) is not str or op not in operations:
        raise ValueError("Operation denied")

    result = value + operations[op]

    if not 0 <= result <= 1000000:
        raise ValueError("Counter bounds exceeded")

    print(json.dumps({"value": result}, separators=(",", ":")))


if __name__ == "__main__":
    main()
