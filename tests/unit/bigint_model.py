"""Optional exact BigInt model. Run from the repository root with Python 3.10+."""

import operator
import random
import subprocess
from pathlib import Path

SEED = 0x308
DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul,
       "&": operator.and_, "|": operator.or_, "^": operator.xor}


def digits(x, radix):
    result = ""
    n = abs(x)
    while n:
        n, digit = divmod(n, radix)
        result = DIGITS[digit] + result
    return ("-" if x < 0 else "") + (result or "0")


def cases():
    rng = random.Random(SEED)
    edges = [0, 1, -1]
    for n in (1, 29, 30, 31, 53, 60, 90, 120, 256):
        edges.extend(sign * ((1 << n) + delta) for delta in (-1, 0, 1) for sign in (-1, 1))

    def operand():
        return rng.choice((-1, 1)) * rng.getrandbits(rng.randint(1, 640))

    pairs = [(x, y) for x in edges for y in (0, -1, 1, x, -x, rng.choice(edges))]
    pairs.extend((operand(), operand()) for _ in range(512))
    pairs.extend([(2**4097 - 1, -(2**3961 + 5)), (-(2**5171 + 1), 2**3989 - 3)])
    for i, (x, y) in enumerate(pairs):
        for op, fn in OPS.items():
            yield op, x, y, fn(x, y)
        yield "=", x, y, (x > y) - (x < y)
        if y:
            q = abs(x) // abs(y)
            if (x < 0) != (y < 0):
                q = -q
            yield "/", x, y, q
            yield "%", x, y, x - q * y
        else:
            yield "/", x, y, "RangeError"
            yield "%", x, y, "RangeError"
        yield "~", x, 0, ~x
        yield "n", x, 0, -x
        shift = rng.choice([0, 1, 29, 30, 31, 60, -30, -60, rng.randint(-720, 720)])
        yield "<", x, shift, x << shift if shift >= 0 else x >> -shift
        yield ">", x, shift, x >> shift if shift >= 0 else x << -shift
        width = rng.choice([0, 1, 29, 30, 31, 60, 120, rng.randint(0, 720)])
        u = x % (1 << width)
        yield "u", x, width, u
        yield "s", x, width, u - (1 << width) if width and u >> (width - 1) else u
        radix = 2 + i % 35
        yield "t", x, radix, digits(x, radix)
        fmt = ("_d", "#_b", "#_o", "#_X")[i % 4]
        yield "t", format(abs(x), fmt) + "n", 10, abs(x)
    for x in edges + [operand() for _ in range(160)]:
        for exponent in (-1, 0, 1, 2, rng.randint(3, 18)):
            yield "p", x, exponent, x**exponent if exponent >= 0 else "RangeError"
    huge = 2**5000
    for x in (-2, -1, 0, 1, 2):
        yield ">", x, huge, -int(x < 0)
        yield "<", x, -huge, -int(x < 0)
        yield "<", x, huge, "Limit" if x else 0
        yield ">", x, -huge, "Limit" if x else 0
        for k in (huge, huge + 1):
            yield "p", x, k, "Limit" if abs(x) > 1 else x ** (2 + k % 2)


def check(probe, batch):
    data = "".join(row for row, _ in batch).encode()
    run = subprocess.run([probe], input=data, capture_output=True, timeout=30)
    lines = run.stdout.decode().splitlines()
    if run.returncode or run.stderr or len(lines) != len(batch):
        raise AssertionError((probe, SEED, run.returncode, run.stderr, batch[len(lines):len(lines)+1]))
    for (row, expected), got in zip(batch, lines, strict=True):
        if got != expected:
            raise AssertionError((probe, SEED, row, expected, got))


def main():
    vectors = [(f"{op}{x} {y}\n", str(want)) for op, x, y, want in cases()]
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/bigprobe.npk"], check=True, timeout=120)
        probe = Path("build") / mode / "bigprobe"
        bad = subprocess.run([probe], input=b"+1 2", capture_output=True, timeout=5)
        if (bad.returncode, bad.stdout, bad.stderr) != (2, b"", b""):
            raise AssertionError((probe, "partial input", bad))
        for i in range(0, len(vectors), 512):
            check(probe, vectors[i:i+512])
        print(mode, len(vectors), "BigInt cases matched, seed", SEED, flush=True)


if __name__ == "__main__":
    main()
