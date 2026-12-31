"""Independent arithmetic and binary64 conversion checks. No reference JS required."""

import math
import operator
import random
import struct
import subprocess
import sys
import tempfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

BINARY = Path(sys.argv[1]).resolve()
SEED = 0x4E504B
RNG = random.Random(SEED)
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def display(value):
    """Use CPython's shortest digits, with the shell's sign and exponent rules."""
    if math.isnan(value):
        return "NaN"
    if math.copysign(1, value) < 0:
        return "-" + display(-value)
    if math.isinf(value):
        return "Infinity"
    text = repr(value).removesuffix(".0")
    if "e" not in text:
        return text
    mantissa, exponent = text.split("e")
    power = int(exponent)
    if power < -6 or power >= 21:
        return f"{mantissa}e{power:+d}"
    digits = mantissa.replace(".", "")
    if power < 0:
        return "0." + "0" * (-power - 1) + digits
    return digits.ljust(power + 1, "0")


def tree(depth):
    if depth == 0 or RNG.randrange(5) == 0:
        value = RNG.randrange(100)
        return str(value), float(value)
    left, a = tree(depth - 1)
    if RNG.randrange(6) == 0:
        return f"- ({left})", -a
    right, b = tree(depth - 1)
    op = RNG.choice(list(OPS))
    return f"({left} {op} {right})", OPS[op](a, b)


def integer_literals():
    values = [0, 1, 7, 8, 15, 16, 2**30, 2**31 - 1, 2**31, 2**53 - 1, 2**53, 2**53 + 1, 2**53 + 3]
    # Halfway from the largest finite value to overflow.
    boundary = 2**1024 - 2**970
    values.extend([boundary - 1, boundary, boundary + 1])
    values.extend(RNG.randrange(2**31) for _ in range(120))
    values.extend(RNG.getrandbits(RNG.randrange(1, 1026)) for _ in range(120))
    for n in values:
        expected = float(str(n))
        for fmt in ("_d", "#_b", "#_o", "#_X"):
            yield format(n, fmt), expected


def decimals():
    for threshold in (1e-6, 1e21, 1e-300, 1e23, 2.0**-1022, 2.0**53):
        for x in (math.nextafter(threshold, 0), threshold, math.nextafter(threshold, math.inf)):
            yield repr(x), x
    for _ in range(512):
        x = struct.unpack(">d", RNG.getrandbits(64).to_bytes(8, "big"))[0]
        if math.isfinite(x):
            yield repr(x), x
    # Exact midpoints and their two neighbours at a precision beyond the
    # retained prefix. This distinguishes a sticky digit from an exact tie.
    for x in (0.0, 5e-324, math.nextafter(2.0**-1022, 0), 2.0**-1022,
              0.125, 1.0, math.nextafter(1.0, 2.0), 2.0**53, 1e300):
        y = math.nextafter(x, math.inf)
        halfway = (Fraction(x) + Fraction(y)) / 2
        scale = halfway.denominator.bit_length() - 1
        exact = halfway.numerator * 5**scale * 10**810
        for adjustment, expected in ((-1, x), (0, float(halfway)), (1, y)):
            yield f"{exact + adjustment}e-{scale + 810}", expected


def powers():
    # Exact integer powers of two, including the tie to zero, and
    # nonintegral exponents on either side of the subnormal boundary.
    for power in range(-1076, 1025):
        yield f"2**{power}", float(Fraction(2) ** power) if power < 1024 else math.inf
    # Include exact half-way products such as 7**19 and 6**34. Round
    # the arbitrary-precision integer once, without using a host pow.
    for base in range(2, 180):
        for power in range(46):
            yield f"{base}**{power}", float(base ** power)
    # Decimal.from_float preserves the actual binary inputs. Keep enough
    # digits to round the high-precision result independently of libm.
    rng = random.Random(0x310)
    with localcontext() as context:
        context.prec = 100
        for base in ("0.5", "1", "2"):
            for power in ("0.5", "-0.5"):
                yield f"{base}**{power}", float(Decimal(base) ** Decimal(power))
        for i in range(1024):
            if i % 4 == 0:
                x = math.nextafter(1.0, rng.choice([0.0, 2.0]))
                y = rng.uniform(-4e18, 4e18)
            elif i % 4 == 1:
                x = math.ldexp(rng.uniform(1, 2), rng.randint(-1074, 1023))
                y = rng.uniform(-2.0, 2.0)
            elif i % 4 == 2:
                x = rng.uniform(0.5, 2.0)
                y = rng.uniform(-64.0, 64.0)
            else:
                x = rng.uniform(1.5, 2.0)
                y = rng.uniform(-1076, -1021) / math.log2(x)
            expected = Decimal.from_float(x) ** Decimal.from_float(y)
            yield f"{x!r}**{y!r}", float(expected)


def check_literals(work, literals):
    program = ";".join(f"console.log({s})" for s, _ in literals).encode()
    result = subprocess.run([BINARY, "-"], cwd=work, input=program, capture_output=True, timeout=10)
    if result.returncode or result.stderr:
        raise AssertionError(f"seed {SEED}: exit {result.returncode}, stderr {result.stderr!r}")
    outputs = result.stdout.splitlines(keepends=True)
    for (source, expected), line in zip(literals, outputs, strict=True):
        want = display(expected)
        if line != f"{want}\n".encode() or struct.pack(">d", float(line)) != struct.pack(">d", expected):
            raise AssertionError(f"seed {SEED}, {source} expected {want}, got {line!r}")


cases = {}
while len(cases) < 256:
    source, expected = tree(5)
    cases[source] = display(expected)

with tempfile.TemporaryDirectory(dir="build") as work:
    for source, expected in cases.items():
        result = subprocess.run([BINARY, "-p", source], cwd=work, capture_output=True, timeout=5)
        if (result.returncode, result.stdout, result.stderr) != (0, f"{expected}\n".encode(), b""):
            raise AssertionError(f"seed {SEED}, {source} expected {expected}, got {result}")

    integers = list(integer_literals())
    fractions = list(decimals())
    check_literals(work, integers)
    check_literals(work, fractions)
    exponents = list(powers())
    for start in range(0, len(exponents), 2048):
        check_literals(work, exponents[start:start + 2048])
print(f"{BINARY}: {len(cases)} expressions, {len(integers)} integers and {len(fractions)} decimals passed, seed {SEED}")
print(f"{BINARY}: {len(exponents)} Number powers passed, seed 0x310")
