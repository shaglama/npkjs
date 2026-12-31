"""Compare native property transitions with Reflect.defineProperty in Node.js."""

import itertools
import subprocess
from pathlib import Path

# A record is one extensibility bit, six current fields and six proposed fields.
# 0 omits a field. The all-zero current row means there is no own property.
NODE = r"""
const names = ["value", "writable", "get", "set", "enumerable", "configurable"];
const values = [Symbol(), false, true, undefined, null, () => 1, () => 2, 0, -0, NaN];
function decode(s) {
    const d = {};
    names.forEach((key, i) => { if (s[i] !== "0") d[key] = values[s[i]]; });
    return d;
}
function encode(d) {
    return names.map(key => Object.hasOwn(d, key)
        ? values.findIndex(v => Object.is(v, d[key])) : 0).join("");
}
const input = require("node:fs").readFileSync(0, "ascii");
const answers = [];
for (let i = 0; i < input.length; i += 13) {
    const obj = {};
    const current = input.slice(i + 1, i + 7);
    if (current !== "000000") Object.defineProperty(obj, "p", decode(current));
    if (input[i] === "0") Object.preventExtensions(obj);
    const proposal = decode(input.slice(i + 7, i + 13));
    let outcome;
    try {
        outcome = String(Reflect.defineProperty(obj, "p", proposal));
    } catch (error) {
        if (!(error instanceof TypeError)) throw error;
        outcome = "TypeError";
    }
    const stored = Object.getOwnPropertyDescriptor(obj, "p");
    const state = stored ? encode(stored) : "000000";
    answers.push([outcome === "true" ? state : outcome, outcome, state].join(" "));
}
process.stdout.write(answers.join("\n") + "\n");
"""


def descriptors(partial):
    missing = "0" if partial else ""
    flags = missing + "12"
    data = itertools.product(missing + "3456789", flags, "0", "0")
    accessors = itertools.product("0", "0", missing + "356", missing + "356")
    for body in itertools.chain(data, accessors):
        for attributes in itertools.product(flags, repeat=2):
            yield "".join(body + attributes)


def main():
    current = ["000000", *descriptors(False)]
    # Generic updates occur in both products. Include mixed descriptors
    # and non-callable endpoints even on non-extensible targets.
    malformed = {"310500", "020300", "303000", "005400", "004000", "000900"}
    proposals = sorted(set(descriptors(True)) | malformed)
    cases = ["".join(row) for row in itertools.product("01", current, proposals)]
    data = "".join(cases).encode()
    expected = subprocess.check_output(["node", "-e", NODE], input=data, timeout=20).splitlines()
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/descriptorprobe.npk"], check=True, timeout=120)
        probe = Path("build") / mode / "descriptorprobe"
        for bad in (data[:12], b"100000000000x", b"1000000000005", b"1300000000000"):
            run = subprocess.run([probe], input=bad, capture_output=True, timeout=5)
            if (run.returncode, run.stdout, run.stderr) != (2, b"", b""):
                raise AssertionError((mode, "invalid property record", run))
        run = subprocess.run([probe], input=data, capture_output=True, timeout=30)
        if run.returncode or run.stderr:
            raise AssertionError((mode, run.returncode, run.stderr, len(run.stdout.splitlines())))
        for case, want, got in zip(cases, expected, run.stdout.splitlines(), strict=True):
            if want != got:
                raise AssertionError((mode, case[0], case[1:7], case[7:], want, got))
        refused = sum(row.startswith(b"false ") for row in expected)
        errors = sum(row.startswith(b"TypeError ") for row in expected)
        print(mode, len(cases), "descriptor transitions and stored properties matched Node.js,",
              len(cases) - refused - errors, "accepted,", refused, "refused,", errors, "TypeErrors", flush=True)


if __name__ == "__main__":
    main()
