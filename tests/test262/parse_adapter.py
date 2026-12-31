"""Decode test-only parser reports. No harness, resolution or evaluation here."""

import re
import subprocess
from dataclasses import dataclass

from runner import Observation

REPORT = re.compile(rb"npkjs-parse-v1\tparse\t(OK|SyntaxError|Unsupported)\t([0-9]{1,7})\t([0-9]{1,7})\n")
RESULTS = {
    (0, b"OK"): Observation("normal", "parse"),
    (1, b"SyntaxError"): Observation("throw", "parse", "SyntaxError"),
    (4, b"Unsupported"): Observation("unsupported", "parse"),
}


@dataclass(frozen=True)
class Parsed:
    observation: Observation
    span: tuple[int, int] | None = None
    status: int | None = None


def diagnostic_span(source, start):
    if start == len(source):
        return start, start
    if not 0 <= start < len(source):
        raise ValueError("diagnostic outside source")
    # Reject a continuation byte as a start. The probe uses byte offsets.
    char = source[start:].decode("utf-8")[0]
    return start, start + len(char.encode())


def decode(proc, source):
    status = proc.returncode
    if status < 0 or 80 <= status <= 99:
        return Parsed(Observation("crash"), status=status)
    invalid = Parsed(Observation("infrastructure"), status=status)
    match = REPORT.fullmatch(proc.stdout)
    if not match or proc.stderr:
        return invalid
    kind, lo, hi = match.groups()
    seen = RESULTS.get((status, kind))
    if seen is None:
        return invalid
    span = int(lo), int(hi)
    try:
        expected = (0, len(source)) if seen.state == "normal" else diagnostic_span(source, span[0])
    except ValueError:
        return invalid
    if span != expected:
        return invalid
    return Parsed(seen, span, status)


def observe(binary, source):
    try:
        proc = subprocess.run([binary], input=source, capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return Parsed(Observation("timeout"))
    except OSError:
        return Parsed(Observation("infrastructure"))
    result = decode(proc, source)
    if proc.returncode != 0:
        return Parsed(Observation("throw", "parse", "SyntaxError"), result.span, proc.returncode)
    return result
