"""Archive a local milestone 03 replay after scripts/test.sh. No timing gate."""

import hashlib
import json
import subprocess
from pathlib import Path
from time import monotonic_ns

DEMO = Path("examples/operators.js")
REPORT = Path("build/values-replay.json")
TOOLS = [".github/ci/pins.env", ".tools/npk/npkc", ".tools/npk/npkrt.o",
         ".tools/test262/test262.tar.gz", "tests/test262/parse-baseline.json", str(DEMO)]
OUTPUT = ("9007199254740992\n9007199254740993n\ntrue\nOne above 2⁶⁴ = 18446744073709551617\n"
          "Top byte = 202\ntrue\nfalse\n").encode()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def observe(binary, flags, code, output, diagnostic=b""):
    args = [str(binary), "--stats", *flags, str(DEMO)]
    start = monotonic_ns()
    run = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    elapsed = monotonic_ns() - start
    prefix, sep, record = run.stderr.removesuffix(b"\n").rpartition(b"\n")
    if (run.returncode, run.stdout, prefix + sep) != (code, output, diagnostic) or not run.stderr.endswith(b"\n"):
        raise AssertionError((args, run.returncode, run.stdout, run.stderr))
    stats = json.loads(record)
    if stats["liveAfterGC"] != 0 or ("--gc-stress" in flags and stats["collections"] != stats["requests"]):
        raise AssertionError((args, stats))
    return {"flags": flags, "exit": code, "stdout": run.stdout.decode(),
            "diagnostic": diagnostic.decode(), "stats": stats}, elapsed


def replay(binary):
    rows, timings = [], []

    def run(*args):
        row, elapsed = observe(binary, *args)
        rows.append(row)
        timings.append(elapsed)
        return row["stats"]

    plain = run([], 0, OUTPUT)
    stress = ["--gc-stress"]
    forced = run(stress, 0, OUTPUT)
    work, peak = forced["work"], forced["peakBytes"]
    if plain["work"] != work or plain["instructions"] != forced["instructions"]:
        raise AssertionError((plain, forced))
    run(stress + ["--heap-bytes", str(peak - 1)], 6, b"9007199254740992\n9007199254740993n\ntrue\n",
        b"examples/operators.js:7:32: LimitError: heap byte limit exceeded\n")
    run(stress + ["--work-limit", str(work - 1)], 6, OUTPUT,
        b"examples/operators.js:11:1: LimitError: work limit exceeded\n")
    for delta in (0, 1):
        flags = stress + ["--heap-bytes", str(peak + delta), "--work-limit", str(work + delta)]
        if run(flags, 0, OUTPUT) != forced:
            raise AssertionError((binary, flags, "counters changed"))
    return rows, timings


def main():
    report = {
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "dirty": bool(subprocess.check_output(["git", "status", "--porcelain"])),
        "sha256": {path: digest(path) for path in TOOLS},
        "elapsed_ns": {},
    }
    for mode in ("O0", "O2"):
        binary = Path("build") / mode / "npkjs"
        report["sha256"][str(binary)] = digest(binary)
        rows, timings = replay(binary)
        if rows != report.setdefault("observations", rows):
            raise AssertionError("optimization levels disagree on output, status or counters")
        report["elapsed_ns"][mode] = timings
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} matching observations per build, archived in {REPORT}")


if __name__ == "__main__":
    main()
