"""Check ordinary lookup, write, receiver and deletion rules against Node.js."""

import itertools
import subprocess
from pathlib import Path

# Six digits select the descriptors on the prototype, target and sibling,
# the receiver, whether it is extensible, and the kind of property key.
NODE = r"""
"use strict";
const input = require("node:fs").readFileSync(0, "ascii");
const keys = ["p", "4294967294", Symbol("p")];
const output = [];
let expected, event;
function getter() {
    if (this !== expected || event) throw Error("unexpected getter");
    event = "G";
}
function setter(value) {
    if (this !== expected || value !== 9 || event) throw Error("unexpected setter");
    event = "S";
    return false;
}
function throwing(...args) {
    if (this !== expected || event || (args.length && args[0] !== 9)) throw Error("unexpected call");
    event = "X";
    throw new TypeError();
}
const descriptors = [
    null,
    {value: 1, configurable: true},
    {value: 2, writable: true},
    {value: undefined, writable: true, enumerable: true, configurable: true},
    {get: undefined, set: undefined},
    {get: getter, enumerable: true},
    {set: setter, configurable: true},
    {get: getter, set: setter, enumerable: true, configurable: true},
    {get: throwing, set: throwing}
];
function state(obj, key) {
    const d = Object.getOwnPropertyDescriptor(obj, key);
    if (!d) return "-";
    const flags = String(+d.enumerable) + Number(d.configurable);
    if ("value" in d) return flags + Number(d.writable) + (d.value === undefined ? "U" : d.value);
    const tag = f => f === throwing ? "X" : f ? "Y" : "N";
    return flags + tag(d.get) + tag(d.set);
}
function run(action) {
    event = "";
    try {
        const value = action();
        return event + (value === undefined ? "U" : +value);
    } catch (err) {
        if (event !== "X" || !(err instanceof TypeError)) throw err;
        return event;
    }
}
for (let i = 0; i < input.length; i += 6) {
    const base = Object.create(null), target = Object.create(base), sibling = Object.create(base);
    const key = keys[input[i + 5]];
    [base, target, sibling].forEach((o, j) => {
        const d = descriptors[input[i + j]];
        if (d) Object.defineProperty(o, key, d);
    });
    expected = [base, target, sibling, null, undefined, 7][input[i + 3]];
    if (input[i + 4] === "0") Object.preventExtensions(expected);
    output.push([
        +Reflect.has(target, key),
        run(() => Reflect.get(target, key, expected)),
        run(() => Reflect.set(target, key, 9, expected)),
        state(base, key), state(target, key), state(sibling, key),
        +Reflect.deleteProperty(target, key), +Reflect.has(target, key),
    ].join(" "));
}
process.stdout.write(output.join("\n") + "\n");
"""


def main():
    # A separate receiver descriptor is useful only for the sibling.
    # Primitive receivers have no extensibility bit to vary.
    cases = [
        f"{base}{target}{sibling}{receiver}{extensible}{key}"
        for base, target, receiver, key in itertools.product(range(9), range(9), range(6), range(3))
        for sibling in (range(9) if receiver == 2 else [0])
        for extensible in ([0, 1] if receiver < 3 else [1])
    ]
    if len(cases) != 6075 or len(set(cases)) != len(cases):
        raise AssertionError("expected 6,075 distinct property cases")
    data = "".join(cases).encode()
    expected = subprocess.check_output(["node", "-e", NODE], input=data, timeout=20).splitlines()
    print("Reference", subprocess.check_output(["node", "--version"], text=True).strip(), flush=True)
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/propertyprobe.npk"], check=True, timeout=120)
        binary = Path("build") / mode / "propertyprobe"
        for bad in (b"00000", b"000600", b"009000", b"000020", b"000300", b"00000x"):
            run = subprocess.run([binary], input=bad, capture_output=True, timeout=5)
            if (run.returncode, run.stdout, run.stderr) != (2, b"", b""):
                raise AssertionError((mode, bad, run))
        run = subprocess.run([binary], input=data, capture_output=True, timeout=30)
        if run.returncode or run.stderr:
            raise AssertionError((mode, run.returncode, run.stderr, len(run.stdout.splitlines())))
        for case, want, got in zip(cases, expected, run.stdout.splitlines(), strict=True):
            if want != got:
                raise AssertionError((mode, case, want, got))
        print(f"{mode}: {len(cases)} property and receiver cases matched", flush=True)


if __name__ == "__main__":
    main()
