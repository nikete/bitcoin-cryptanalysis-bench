"""One request / one response stdio adapter for reference baselines."""
import json
import sys
import time

from .protocol import PROTOCOL_VERSION, solve


def main():
    request = json.load(sys.stdin)
    if request.get("protocol_version") != PROTOCOL_VERSION:
        raise ValueError("Unsupported solver protocol")
    started = time.perf_counter()
    response = solve(request["challenge"], sys.argv[1], request["budget"])
    response.setdefault("metrics", {})["solver_seconds"] = time.perf_counter() - started
    print(json.dumps(response, allow_nan=False))


if __name__ == "__main__":
    main()
