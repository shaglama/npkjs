"""Generate trees and evaluate them independently using exact small integers in binary64."""

import math
import operator
import random
import subprocess
import sys
import tempfile
from pathlib import Path

BINARY = Path(sys.argv[1]).resolve()
SEED = 0x4E504B
RNG = random.Random(SEED)
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def tree(depth):
    if depth == 0 or RNG.randrange(5) == 0:
        value = RNG.randrange(100)
        return str(value), float(value)
    left, a = tree(depth - 1)
    if RNG.randrange(6) == 0:
        return f"- ({left})", -a
    right, b = tree(depth - 1)
    op = RNG.choice(list(OPS))
    value = OPS[op](a, b)
    if abs(value) > 2147483647:
        return left, a
    return f"({left} {op} {right})", value


cases = {}
while len(cases) < 256:
    source, expected = tree(5)
    cases[source] = "-0" if expected == 0 and math.copysign(1, expected) < 0 else str(int(expected))

with tempfile.TemporaryDirectory(dir="build") as work:
    for source, expected in cases.items():
        result = subprocess.run([BINARY, "-p", source], cwd=work, capture_output=True, timeout=5)
        if (result.returncode, result.stdout, result.stderr) != (0, f"{expected}\n".encode(), b""):
            raise AssertionError(f"seed {SEED}, {source} expected {expected}, got {result}")
print(f"{BINARY}: {len(cases)} generated expressions passed, seed {SEED}")
