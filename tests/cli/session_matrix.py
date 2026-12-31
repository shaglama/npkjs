"""Optional comparison against distinct vm.Script entries in a Node.js context."""

import json
import subprocess
from itertools import product
from pathlib import Path


def programs():
    first = ("0", "var x;0", "var x=3;0", "function x(){return 4} 0",
             "let x=5;0", "const x=6;0", "x=7", "throw 8; let x=1")
    second = ("x=9", "var x;0", "var x=11;0", "function x(){return 12} 0",
              "let x=13;0", "const x=14;0", "write(15)", "read()",
              "{let x=16;read()}", "var x;throw 17")
    for a, b, spelling, readers, writer in product(
        first, second, ("x", r"\u0078"), ("", "'use strict';"), ("", "'use strict';")
    ):
        # These closures are compiled before the binding they use. Both
        # successful writes and failing declarations can affect later calls.
        setup = readers + "function read(){return typeof x==='function'?x():x} function write(v){return x=v} 0"
        yield [setup.replace("x", spelling), a, "read()", writer + b, "read()", "write(42)", "read()"]


REFERENCE = """
const fs = require('node:fs'), vm = require('node:vm');
const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
const results = cases.map(inputs => {
    const realm = vm.createContext();
    return inputs.map(source => {
        try {
            const value = new vm.Script(source).runInContext(realm);
            if (value === undefined || typeof value === 'number') return String(value);
        } catch (e) {
            if (typeof e === 'number') return 'Uncaught';
            if (['SyntaxError', 'TypeError', 'ReferenceError'].includes(e.name)) return e.name;
            throw e;
        }
        throw Error('unexpected observation');
    });
});
process.stdout.write(JSON.stringify(results));
"""


def main():
    cases = list(programs())
    if len({tuple(case) for case in cases}) != 640:
        raise AssertionError("expected 640 distinct sessions")
    oracle = subprocess.run(["node", "-e", REFERENCE], input=json.dumps(cases), text=True,
                            capture_output=True, check=True, timeout=30)
    expected = json.loads(oracle.stdout)
    print("Reference", subprocess.check_output(["node", "--version"], text=True).strip(), flush=True)
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/sessionprobe.npk"], check=True)
        binary = Path("build") / mode / "sessionprobe"
        for sources, want in zip(cases, expected, strict=True):
            proc = subprocess.run([binary, *sources], capture_output=True, text=True, timeout=5)
            if proc.returncode or proc.stderr or proc.stdout.splitlines() != want:
                raise AssertionError((mode, sources, want, proc.stdout, proc.stderr, proc.returncode))
        print(f"{mode}: {len(cases)} sessions, {sum(map(len, cases))} script observations matched")


if __name__ == "__main__":
    main()
