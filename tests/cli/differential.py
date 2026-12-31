"""Optional local Node comparison and byte-input stress. Run after scripts/test.sh."""

import random
import subprocess
from pathlib import Path

RNG = random.Random(691)
BINARIES = [Path("build") / mode / "npkjs" for mode in ("O0", "O2")]


def term(depth):
    atom = RNG.choice(["", "+ ", "- "]) + str(RNG.randrange(10))
    if depth and RNG.randrange(4) == 0:
        return "(" + expr(depth - 1) + ")"
    return atom


def expr(depth):
    return term(depth) + "".join(
        RNG.choice([" + ", " - ", " * "]) + term(depth) for _ in range(RNG.randrange(3))
    )


def run(binary, source):
    result = subprocess.run([binary, "-"], input=source, capture_output=True, timeout=10)
    return result.returncode, result.stdout, result.stderr


cases = [expr(2) for _ in range(3000)]
source = ";\n".join("console.log(" + case + ")" for case in cases).encode()
print("Reference", subprocess.check_output(["node", "--version"], text=True).strip())
expected = run("node", source)
if expected[0] or expected[2] or len(expected[1].splitlines()) != len(cases):
    raise AssertionError(f"reference failed: {expected[2]!r}")
for binary in BINARIES:
    actual = run(binary, source)
    if actual != expected:
        for case, want, got in zip(cases, expected[1].splitlines(), actual[1].splitlines()):
            if want != got:
                raise AssertionError((binary, case, want, got))
        raise AssertionError((binary, actual[0], len(actual[1]), actual[2]))
    print(binary, len(cases), "expressions agree, including",
          expected[1].splitlines().count(b"-0"), "negative zeros")

for _ in range(1000):
    data = bytes(RNG.choices(b"+-.(123*; abc)0123456789\x00\xff\r\n", k=RNG.randint(0, 130)))
    debug, optimized = [run(b, data) for b in BINARIES]
    if debug[0] not in (0, 1, 3, 4, 6) or debug != optimized:
        raise AssertionError((data, debug, optimized))
print("1000 byte-input comparisons passed")
