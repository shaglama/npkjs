"""Synthetic runner checks only. No observation here is an engine result."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from inventory import generate, metadata
from runner import COMPLETE, Observation, run_variant

HELPERS = {"assert.js", "sta.js", "doneprintHandle.js", "case.js"}
SOURCE = b"// keep CRLF\r\n1;\r\n"


def case(fields=""):
    raw = ("/*---\ndescription: synthetic\n" + fields + "\n---*/\n").encode()
    return metadata("test/language/example.js", raw + SOURCE, {"BigInt"}, HELPERS)


class FakeHost:
    def __init__(self, result):
        self.result = result
        self.opened = []
        self.calls = []
        self.closed = 0

    @contextmanager
    def realm(self, spec, variant):
        self.opened.append((spec["path"], variant))
        calls = self.calls
        result = self.result

        class FakeRealm:
            def observe(self, *args):
                calls.append((self, *args))
                return result

        try:
            yield FakeRealm()
        finally:
            self.closed += 1


class InventoryTests(unittest.TestCase):
    def test_hash_before_use(self):
        with TemporaryDirectory(dir="build") as temp:
            archive = Path(temp) / "bad.tar.gz"
            output = Path(temp) / "manifest"
            archive.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                generate(archive, output)
            self.assertFalse(output.exists())

    def test_unclassified_metadata_fails(self):
        for fields in ("flags: [newFlag]", "features: [missing]", "flags: [module, onlyStrict]",
                       "includes: [missing.js]", "flags: [raw]\nincludes: [case.js]",
                       "flags: [CanBlockIsFalse, CanBlockIsTrue]", "flags: async", "extra: 1",
                       "flags: []\nflags: []", "negative: {phase: preparse, type: SyntaxError}"):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                case(fields)

    def test_modes(self):
        for flags, modes in (("", ["sloppy", "strict"]), ("onlyStrict", ["strict"]),
                             ("noStrict", ["sloppy"]), ("module", ["module"]),
                             ("raw", ["raw"]), ("raw, module", ["module"])):
            spec = case(f"flags: [{flags}]")
            self.assertEqual(spec["variants"], modes)
            host = FakeHost(Observation("normal"))
            for mode in modes:
                self.assertEqual(run_variant(host, spec, mode, SOURCE).result, "pass")
                _, goal, files, text, wait = host.calls[-1]
                self.assertEqual(goal, "module" if mode == "module" else "script")
                self.assertEqual(files, [] if "raw" in flags else ["assert.js", "sta.js"])
                self.assertEqual(text, (b'"use strict";\n' if mode == "strict" else b"") + SOURCE)
                self.assertFalse(wait)
            self.assertEqual(len(set(row[0] for row in host.calls)), len(modes))
            self.assertEqual(host.closed, len(modes))

    def test_negative_phases(self):
        for phase in ("parse", "resolution", "runtime"):
            spec = case("negative:\n  phase: " + phase + "\n  type: SyntaxError")
            observations = [
                (Observation("throw", phase, "SyntaxError"), "pass"),
                (Observation("throw", phase, "RangeError"), "mismatch"),
                (Observation("throw", "harness", "SyntaxError"), "infrastructure"),
                (Observation("normal"), "mismatch"),
                (Observation("unsupported"), "unsupported"),
                (Observation("timeout"), "timeout"),
                (Observation("crash"), "crash"),
                (Observation("unknown"), "infrastructure"),
            ]
            for wrong in {"parse", "resolution", "runtime"} - {phase}:
                observations.append((Observation("throw", wrong, "SyntaxError"), "mismatch"))
            for seen, expected in observations:
                with self.subTest(phase=phase, seen=seen):
                    host = FakeHost(seen)
                    self.assertEqual(run_variant(host, spec, "strict", SOURCE).result, expected)
                    self.assertEqual(host.closed, 1)

    def test_async(self):
        spec = case("flags: [async]\nincludes: [case.js]")
        for prints, expected in [((), "timeout"), ((COMPLETE,), "pass"),
                                 ((COMPLETE, COMPLETE), "mismatch"),
                                 (("Test262:AsyncTestFailure: error", COMPLETE), "mismatch")]:
            host = FakeHost(Observation("normal", printed=prints))
            self.assertEqual(run_variant(host, spec, "sloppy", SOURCE).result, expected)
            self.assertEqual(host.calls[0][2], ["assert.js", "sta.js", "doneprintHandle.js", "case.js"])
            self.assertTrue(host.calls[0][-1])

    def test_unexpected_exception(self):
        host = FakeHost(Observation("throw", "runtime", "Error"))
        self.assertEqual(run_variant(host, case(), "sloppy", SOURCE).result, "mismatch")
        with self.assertRaises(ValueError):
            run_variant(host, case(), "raw", SOURCE)
        self.assertEqual(host.closed, 1)


if __name__ == "__main__":
    unittest.main()
