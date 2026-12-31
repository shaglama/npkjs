"""Private execution protocol and synthetic scripts. No corpus credit."""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from execute_adapter import Adapter, Request, probe
from execute_shard import validate_raw
from lexical import HASHBANG
from runner import run_variant, variants

HELPERS = {
    "assert.js": b"let order=1;function check(v){if(v!==42)throw 0}",
    "sta.js": b"order=order*10+2; function answer(){return x+2}",
    "extra.js": b"order=order*10+3;const x=40;",
}


def run(source, *, negative=None, flags=("raw",), includes=(), helpers=HELPERS, variant=None):
    case = dict(path="test/synthetic.js", flags=flags, variants=variants(flags), includes=list(includes))
    if negative:
        case["negative"] = dict(zip(("phase", "type"), negative, strict=True))
    return run_variant(Adapter(BINARY, helpers), case, variant or case["variants"][0], source)


class SessionTests(unittest.TestCase):
    def test_separate_inputs(self):
        source = (b"if(order!==123) throw 1;check(answer());check(eval('x+2'));"
                  b"check(Function('return x+2')());")
        for variant in ("sloppy", "strict"):
            with self.subTest(variant=variant):
                self.assertEqual(run(source, flags=(), variant=variant, includes=("extra.js",)).result, "pass")
        self.assertEqual(run(b"#!raw\r\nif(typeof order!=='undefined') throw 0").result, "pass")
        # The strict directive belongs to the case alone.
        self.assertEqual(run(b"missing=1", flags=(), variant="sloppy").result, "pass")
        self.assertEqual(run(b"missing=1", flags=(), variant="strict").result, "mismatch")

    def test_isolation_in_one_process(self):
        # Include abrupt completion, an eval-created global and conflicts
        # that only arise if two different variants share their session.
        requests = [
            Request([("a.js", b"let x=40; eval('var y=2'); throw 9")]),
            Request([("b.js", b"if(typeof x!=='undefined'||typeof y!=='undefined')throw 1;")]),
            Request([("c.js", b"let x=1;")]),
            Request([("d.js", b"let x=2;")]),
        ]
        results = probe(BINARY, requests)
        self.assertEqual([r.state for r in results], ["throw", "normal", "normal", "normal"],
                         "each variant needs a fresh session, even after a throw")

    def test_phase_and_constructor(self):
        for source, phase, constructor in (
            (b"let =", "parse", "SyntaxError"),
            (b"eval('let =')", "runtime", "SyntaxError"),
            (b"const x=1;x=2", "runtime", "TypeError"),
            (b"missing", "runtime", "ReferenceError"),
            (b"1n/0n", "runtime", "RangeError"),
        ):
            with self.subTest(source=source):
                seen = run(source, negative=(phase, constructor))
                self.assertEqual(seen.result, "pass")
                self.assertEqual(seen.observation.phase, phase)
                wrong = "parse" if phase == "runtime" else "runtime"
                self.assertEqual(run(source, negative=(wrong, constructor)).result, "mismatch")
                self.assertEqual(run(source, negative=(phase, "Error")).result, "mismatch")
                self.assertEqual(run(source).result, "mismatch")
        self.assertEqual(run(b"throw 'TypeError'", negative=("runtime", "TypeError")).result, "mismatch")
        # Never evaluate an accepted parse-negative, even to throw.
        accepted = run(b"while(true){}", negative=("parse", "SyntaxError"))
        self.assertEqual((accepted.result, accepted.observation.instructions), ("mismatch", 0))
        # An existing global lexical conflict happens during instantiation.
        self.assertEqual(run(b"let order=3", flags=(), negative=("runtime", "SyntaxError")).result, "pass")

    def test_harness_errors(self):
        for faulty in (b"let =", b"missing", b"throw 42"):
            with self.subTest(faulty=faulty):
                seen = run(b"missing", flags=(), includes=("extra.js",), helpers=HELPERS | {"extra.js": faulty},
                           negative=("runtime", "ReferenceError"))
                self.assertEqual(seen.result, "infrastructure")
                self.assertEqual((seen.observation.phase, seen.observation.index), ("harness", 2))
        self.assertEqual(run(b"0", flags=(), helpers={}).result, "infrastructure")
        self.assertEqual(run(b"0", flags=(), helpers=HELPERS | {"sta.js": b"class A{}"}).result, "unsupported")

    def test_unsupported_and_host_limits(self):
        for flags in (("async",), ("module",), ("raw", "module")):
            self.assertEqual(run(b"0", flags=flags).result, "unsupported")
        self.assertEqual(run(b"class A{}", negative=("parse", "SyntaxError")).result, "unsupported")
        self.assertEqual(run(b"eval('class A{}')", negative=("runtime", "SyntaxError")).result, "unsupported")
        for source in (b"\xff", b" " * 1048577, b"while(true){}", b"(" * 129 + b"0" + b")" * 129):
            with self.subTest(size=len(source)):
                self.assertEqual(run(source, negative=("runtime", "RangeError")).result, "infrastructure")

    def test_selection_requires_raw_hashbang(self):
        case = HASHBANG.cases[0]
        entry = dict(kind="test", path="test/language/comments/hashbang/not-empty.js", flags=["raw"],
                     variants=["raw"], features=["hashbang"], includes=[], locale=[])
        validate_raw(entry, HASHBANG, case)
        for change in (dict(flags=[], variants=["sloppy", "strict"]), dict(features=[]),
                       dict(includes=["extra.js"]), dict(negative={"phase": "runtime", "type": "SyntaxError"})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_raw(entry | change, HASHBANG, case)

    def test_batch_requires_successful_teardown(self):
        record = b"npkjs-exec-v1\t0\truntime\tOK\t2\n"
        requests = [Request([("first.js", b"1")]), Request([("second.js", b"2")])]
        for status, data in ((0, record), (0, record * 3), (70, record * 2), (0, record + b"invalid\n")):
            with self.subTest(status=status), patch("execute_adapter.subprocess.run",
                    return_value=subprocess.CompletedProcess([], status, data, b"")):
                self.assertEqual([r.state for r in probe(BINARY, requests)], ["infrastructure"] * 2)

    def test_process_failures(self):
        for error, result in ((subprocess.TimeoutExpired("test", 5), "timeout"),
                              (FileNotFoundError(), "infrastructure")):
            with patch("execute_adapter.subprocess.run", side_effect=error):
                self.assertEqual(run(b"missing", negative=("runtime", "ReferenceError")).result, result)

    def test_malformed_reports(self):
        record = b"npkjs-exec-v1\t0\truntime\tReferenceError\t2\n"
        for status, data, err in (
            (-11, record, b""), (97, record, b""), (70, record, b""), (1, record, b""),
            (0, record, b"error"), (0, b"", b""), (0, record * 2, b""), (0, record[:-1], b""),
            (0, record.replace(b"runtime", b"parse"), b""), (0, record.replace(b"runtime", b"harness"), b""),
            (0, record.replace(b"0\t", b"1\t"), b""), (0, record.replace(b"2\n", b"-1\n"), b""),
            (0, record.replace(b"ReferenceError", b"Anything"), b""),
        ):
            with self.subTest(code=status, data=data), patch("execute_adapter.subprocess.run",
                    return_value=subprocess.CompletedProcess([], status, data, err)):
                seen = run(b"missing", negative=("runtime", "ReferenceError"))
                self.assertEqual(seen.result, "crash" if status in (-11, 97) else "infrastructure")


if __name__ == "__main__":
    BINARY = Path(sys.argv.pop(1))
    unittest.main()
