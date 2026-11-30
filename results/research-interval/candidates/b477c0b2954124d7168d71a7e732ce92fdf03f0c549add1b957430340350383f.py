"""Copy to submissions/<name>/solver.py and implement solve(request).

Read one request from stdin, write exactly one JSON object to stdout. Put logs
on stderr. Complete public parameters are available; custom white-box math is
permitted. Never claim a result unless the reference verifier accepts it.
"""
import json
import sys


def solve(request):
    if request.get("protocol_version") != 1:
        raise ValueError("unsupported protocol")
    challenge = request["challenge"]
    budget = request["budget"]
    # Replace this with an algorithm for an explicitly supported track.
    return {"answer": None, "metrics": {"reason": "template-not-implemented"}}


if __name__ == "__main__":
    print(json.dumps(solve(json.load(sys.stdin)), allow_nan=False))
