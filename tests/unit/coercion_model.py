"""Compare primitive conversions on arbitrary UTF-16 input with a local Node.js."""

import json
import math
import random
import struct
import subprocess
from pathlib import Path

SEED = 0x309
NODE = """
function show(n) { return Object.is(n, -0) ? "-0" : String(n); }
function attempt(f) {
    try { return show(f()); } catch (e) { return e.name; }
}
const types = [Int8Array, Uint8Array, Uint8ClampedArray, Int16Array, Uint16Array, Int32Array, Uint32Array];
for (const s of JSON.parse(require("node:fs").readFileSync(0, "utf8"))) {
    const n = Number(s);
    const canonical = s === "-0" || s === String(n) ? show(n) : "undefined";
    const integer = Math.trunc(n) || 0;
    const length = Math.max(0, Math.min(Number.MAX_SAFE_INTEGER, integer));
    // asUintN applies ToIndex to the width. Zero avoids allocating a large result.
    const index = attempt(() => { BigInt.asUintN(s, 0n); return integer; });
    console.log(canonical, show(n), ...types.map(t => show(new t([s])[0])),
                show(integer), show(length), index,
                attempt(() => BigInt.asIntN(64, s)), attempt(() => BigInt.asUintN(64, s)));
}
"""


def cases():
    rng = random.Random(SEED)
    yield from ["", "0", "-0", "NaN", "Infinity", " +Infinity", "-Infinity", "-.5", "1.e-2",
                "1e", "0.0.0", ".", "-1e-99999", "1e99999", "0x1e3", "0O11", "0B101",
                "-0x10", "+0o77", "1n", "1_2", "01", "1\0", "1\ud800", "\udc00", "1\u0131", "١"]
    for cp in [*range(0x21), 0x85, 0xA0, 0x1680, 0x180E, *range(0x2000, 0x200C),
               0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF]:
        yield chr(cp) + "-123" + chr(cp)
    for i in range(255):
        tie = i + 0.5
        for x in (math.nextafter(tie, 0), tie, math.nextafter(tie, math.inf)):
            yield repr(x)
    for width in (7, 8, 15, 16, 30, 31, 32, 52, 53, 63, 64, 65, 1024):
        for delta in range(-2, 3):
            for sign in (-1, 1):
                yield str(sign * ((1 << width) + delta))
    for _ in range(1024):
        x = struct.unpack(">d", rng.getrandbits(64).to_bytes(8, "big"))[0]
        yield repr(x)
    for _ in range(128):
        x = rng.getrandbits(rng.randrange(1, 1152))
        for fmt in ("#b", "#o", "d", "#X"):
            yield format(x, fmt)
    # A far-tail sticky bit breaks an exact midpoint between 1 and its successor.
    half = "1.00000000000000011102230246251565404236316680908203125"
    yield half + "0" * 2048
    yield half + "0" * 2048 + "1"
    yield "1" + "0" * 4096 + "e-4096"
    for _ in range(1024):
        yield "".join(rng.choices("0123456789+-eE. \t\nxbo_\0\ud800", k=rng.randrange(1, 32)))


def main():
    inputs = list(cases())
    encoded = [s.encode("utf-16le", errors="surrogatepass") for s in inputs]
    data = b"".join(struct.pack("<H", len(b) // 2) + b for b in encoded)
    expected = subprocess.check_output(
        ["node", "-e", NODE], input=json.dumps(inputs).encode(), timeout=20).splitlines()
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/coerceprobe.npk"], timeout=120, check=True)
        probe = Path("build") / mode / "coerceprobe"
        for short in (b"\x01", b"\x01\x00x"):
            bad = subprocess.run([probe], input=short, capture_output=True, timeout=5)
            if (bad.returncode, bad.stdout, bad.stderr) != (2, b"", b""):
                raise AssertionError((mode, "truncated UTF-16 record", bad))
        run = subprocess.run([probe], input=data, capture_output=True, timeout=30)
        if run.returncode or run.stderr:
            raise AssertionError((mode, SEED, run.returncode, run.stderr, len(run.stdout.splitlines())))
        for s, want, got in zip(inputs, expected, run.stdout.splitlines(), strict=True):
            if want != got:
                raise AssertionError((mode, SEED, s, want, got))
        print(mode, len(inputs), "UTF-16 inputs matched Node.js on 14 conversions, seed", SEED, flush=True)


if __name__ == "__main__":
    main()
