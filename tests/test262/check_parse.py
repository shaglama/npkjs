"""Contract tests for the private parse probe. No synthetic corpus credit."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from lexical import Case, Production
from parse_adapter import decode, observe
from corpus import REVISION, digest, inventory, selection, validate_case
from parse_shard import check_source, run_case
from runner import Observation, verdict

NEGATIVE = {"flags": [], "negative": {"phase": "parse", "type": "SyntaxError"}}


class ProbeTests(unittest.TestCase):
    def test_unsupported_cannot_pass(self):
        seen = observe(BINARY, b"class C {}")
        self.assertEqual(verdict(NEGATIVE, seen.observation), "unsupported",
                         "an unsupported production cannot satisfy a parse negative")

    def test_acceptance_is_parse_only(self):
        source = b'console.log(7); throw new Error("never evaluated");'
        seen = observe(BINARY, source)
        self.assertEqual(seen.observation, Observation("normal", "parse"))
        self.assertEqual(seen.span, (0, len(source)))
        self.assertEqual(verdict(NEGATIVE, seen.observation), "mismatch")

    def test_byte_spans(self):
        for source, expected in [(b"1+", (2, 2)), (b"0b2;", (2, 3)),
                                 ("/*🌍*/🌍".encode(), (8, 12)), (b"throw\r\nx", (7, 8))]:
            with self.subTest(source=source):
                seen = observe(BINARY, source)
                self.assertEqual(seen.observation, Observation("throw", "parse", "SyntaxError"))
                self.assertEqual(seen.span, expected)

    def test_non_syntax_failures(self):
        for source in (b"\xff", b"(" * 129 + b"x" + b")" * 129, b" " * 1048577):
            with self.subTest(size=len(source)):
                self.assertEqual(verdict(NEGATIVE, observe(BINARY, source).observation), "infrastructure")

    def test_process_failure(self):
        for failure, state in [(subprocess.TimeoutExpired("probe", 5), "timeout"),
                               (FileNotFoundError(), "infrastructure")]:
            with self.subTest(state=state), patch("parse_adapter.subprocess.run", side_effect=failure):
                self.assertEqual(verdict(NEGATIVE, observe(BINARY, b"0b2").observation), state)

    def test_span_required(self):
        self.assertEqual(check_source(BINARY, b"0b2;", NEGATIVE, (1, 2))["result"], "mismatch")
        valid = b"npkjs-parse-v1\tparse\tSyntaxError\t1\t2\n"
        proc = subprocess.CompletedProcess([], 1, valid, b"")
        self.assertEqual(decode(proc, "é".encode()).observation.state, "infrastructure")

    def test_invalid_reports(self):
        valid = b"npkjs-parse-v1\tparse\tSyntaxError\t1\t2\n"
        for code, report, err in [
            (1, b"", b""), (0, valid, b""), (1, valid, b"unexpected stderr"),
            (1, valid * 2, b""), (1, valid.replace(b"parse\t", b"runtime\t"), b""),
            (1, valid.replace(b"Syntax", b"Type"), b""), (1, valid[:-1], b""),
            (1, valid.replace(b"1\t2", b"2\t1"), b""), (1, valid.replace(b"1\t2", b"3\t4"), b""),
            (1, valid.replace(b"1\t2", b"0\t2"), b""), (1, valid, b"trap"),
            (-11, valid, b""), (97, valid, b""), (70, valid, b""),
        ]:
            with self.subTest(code=code, report=report):
                result = decode(subprocess.CompletedProcess([], code, report, err), b"x)")
                self.assertIn(result.observation.state, {"infrastructure", "crash"})


class SelectionTests(unittest.TestCase):
    bad = Case("bad", "0b2", "0b1", 2)
    group = Production("12.9.3", "example", (), (Case("ok"), bad))
    spec = dict(NEGATIVE, kind="test", path="test/language/example/bad.js",
                variants=["sloppy", "strict"], features=[], includes=[], locale=[])

    def test_scope(self):
        validate_case(self.spec, self.group, self.bad)
        for change in (dict(kind="fixture"), dict(features=["unknown"]), dict(includes=["other.js"]),
                       dict(locale=["fr"]), dict(flags=["module"]), dict(flags=["async"]),
                       dict(variants=["sloppy"]), dict(negative=None),
                       dict(negative={"phase": "runtime", "type": "SyntaxError"}),
                       dict(negative={"phase": "parse", "type": "TypeError"})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_case(self.spec | change, self.group, self.bad)

    def test_duplicates_and_missing_controls(self):
        with self.assertRaisesRegex(ValueError, "duplicate selection"):
            selection([self.group, self.group])
        with self.assertRaisesRegex(ValueError, "both positive and negative"):
            selection([Production("12.9.3", "example", (), (self.bad,))])
        for case in (Case("bad", "2", "2"), Case("bad", "0b3", "0b1"), Case("bad", "2", "1", 1)):
            with self.subTest(case=case), self.assertRaises(ValueError):
                case.twin(b"0b2;")

    def test_inventory_integrity(self):
        line = (json.dumps(self.spec) + "\n").encode()
        baseline = dict(revision=REVISION, tests=1, fixtures={}, variants={"sloppy": 1, "strict": 1},
                        manifest_sha256=digest(line))
        selected = selection([self.group])
        for data, expected, error in [
            (line + b" ", baseline, "pin mismatch"),
            (line, baseline, "missing tests"),
            (line, baseline | {"tests": 2}, "inventory counts"),
            (line * 2, baseline | {"manifest_sha256": digest(line * 2)}, "duplicate inventory"),
        ]:
            with self.subTest(error=error), patch("corpus.MANIFEST") as manifest:
                manifest.read_bytes.return_value = data
                with self.assertRaisesRegex(ValueError, error):
                    inventory(selected, expected)

    def test_repair_preserves_bytes_and_variant(self):
        source = b"// 0b2\r\n0b2;"
        self.assertEqual(self.bad.twin(source), (10, b"// 0b2\r\n0b1;"))
        for variant, offset in [("sloppy", 10), ("strict", 24)]:
            original, twin = run_case(BINARY, self.spec, variant, source, self.bad)
            self.assertEqual(original["actual"]["span"], (offset, offset + 1))
            self.assertEqual((original["result"], twin["result"]), ("pass", "pass"))
            self.assertEqual(twin["bytes"], original["bytes"])


if __name__ == "__main__":
    BINARY = Path(sys.argv.pop(1))
    unittest.main()
