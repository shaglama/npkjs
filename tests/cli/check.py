"""Black-box process contract. No JS runtime is needed to run these tests."""

import subprocess
import sys
import tempfile
from pathlib import Path

binary = Path(sys.argv[1]).resolve()
checks = 0


def check(args, output=b"", code=0, error=b"", data=b""):
    global checks
    run = subprocess.run([binary, *args], cwd=work, input=data, capture_output=True, timeout=5)
    actual = (run.returncode, run.stdout, run.stderr)
    expected = (code, output, error)
    if actual != expected:
        raise AssertionError(f"{args!r}: expected {expected!r}, got {actual!r}")
    checks += 1


with tempfile.TemporaryDirectory(dir="build") as directory:
    work = Path(directory).resolve()
    usage = b"npkjs: expected -e SOURCE, -p SOURCE, --check FILE, FILE or -\n"
    for args in ([], ["-e"], ["-p"], ["--"], ["--check"], ["--unknown"]):
        check(args, code=2, error=usage)
    check(["--version"], b"npkjs 0.1.0-dev\n")
    with subprocess.Popen([binary, "--help"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, cwd=work) as proc:
        try:
            status = proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise
        if status or not proc.stdout.read().startswith(b"Usage: npkjs ") or proc.stderr.read():
            raise AssertionError("help failed with stdin held open")
    check(["missing.js"], code=3, error=b"npkjs: cannot open missing.js\n")
    (work / "-file name.js").write_bytes(b"123")
    for args in (["--", "-file name.js"], ["-"], ["-e", ""]):
        check(args, code=4, error=b"npkjs: execution is not available yet\n")
    check(["-"], data=b" " * 1048577, code=6, error=b"npkjs: source exceeds 1048576 bytes\n")

print(f"{binary}: {checks} CLI cases and nonblocking help passed")
