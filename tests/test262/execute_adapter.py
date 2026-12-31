"""Run the private Script host. Every input retains its own label and bytes."""

import re
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from runner import Observation


@dataclass(frozen=True)
class Request:
    # The last source is the test. Earlier sources form its harness.
    scripts: list[tuple[str, bytes]]
    parse_only: bool = False


@dataclass(frozen=True)
class Execution(Observation):
    index: int | None = None
    instructions: int | None = None
    status: int | None = None


RECORD = re.compile(rb"npkjs-exec-v1\t([0-9]{1,7})\t(harness|parse|runtime)\t"
                    rb"(OK|Unsupported|SyntaxError|TypeError|ReferenceError|RangeError|Uncaught)\t([0-9]{1,7})\n")


def decode(line, request):
    match = RECORD.fullmatch(line)
    if not match:
        raise ValueError("bad record")
    i, phase, kind, steps = match.groups()
    i, phase, kind, steps = int(i), phase.decode(), kind.decode(), int(steps)
    test = len(request.scripts) - 1
    if i > test or (i < test) != (phase == "harness") or steps > 1_000_000:
        raise ValueError("impossible input or instruction count")
    if phase == "parse":
        if steps or kind not in {"OK", "SyntaxError", "Unsupported"} or (kind == "OK" and not request.parse_only):
            raise ValueError("bad parse observation")
    if phase == "runtime" and (request.parse_only or (kind == "OK" and not steps)):
        raise ValueError("bad runtime observation")
    if phase == "harness" and kind == "OK":
        raise ValueError("successful harness is not a test result")
    state = {"OK": "normal", "Unsupported": "unsupported"}.get(kind, "throw")
    return Execution(state, phase, kind if state == "throw" else "", index=i, instructions=steps, status=0)


def probe(binary, requests):
    """A process failure invalidates the entire batch, including earlier records."""
    def failed(state, status=None):
        return [Execution(state, status=status) for _ in requests]

    if not requests or any(not r.scripts for r in requests):
        raise ValueError("empty batch or variant")
    try:
        with TemporaryDirectory(dir="build") as directory:
            args = [binary]
            for n, request in enumerate(requests):
                for i, (label, body) in enumerate(request.scripts):
                    # Never use an archive name as a destination path.
                    path = Path(directory) / f"{n}-{i}.js"
                    path.write_bytes(body)
                    role = "parse" if request.parse_only else "test"
                    args.extend([role if i == len(request.scripts) - 1 else "harness", label, path])
            proc = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return failed("timeout")
    except OSError:
        return failed("infrastructure")
    status = proc.returncode
    if status < 0 or 80 <= status <= 99:
        return failed("crash", status)
    if status or proc.stderr:
        return failed("infrastructure", status)
    try:
        lines = proc.stdout.splitlines(keepends=True)
        return [decode(line, req) for line, req in zip(lines, requests, strict=True)]
    except ValueError:
        return failed("infrastructure", status)


@dataclass
class Adapter:
    binary: Path
    helpers: dict[str, bytes]

    @contextmanager
    def realm(self, case, variant):
        yield ScriptRealm(self, case["path"], (case.get("negative") or {}).get("phase") == "parse")


@dataclass
class ScriptRealm:
    adapter: Adapter
    path: str
    parse_only: bool

    def observe(self, goal, files, source, wait):
        if goal != "script" or wait:
            return Execution("unsupported")
        try:
            scripts = [("harness/" + name, self.adapter.helpers[name]) for name in files]
        except KeyError:
            return Execution("infrastructure", "harness")
        scripts.append((self.path, source))
        return probe(self.adapter.binary, [Request(scripts, self.parse_only)])[0]
