"""Run the edition-17 lexical selection in both builds. Never evaluate JavaScript."""

import hashlib
import json
import subprocess
import tarfile
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic_ns

from lexical import LEXICAL
from parse_adapter import diagnostic_span, observe
from research.census import ARCHIVE, REVISION
from runner import variant_source, variants, verdict

HERE = Path(__file__).resolve().parent
ARCHIVE_PATH = Path(".tools/test262/test262.tar.gz")
MANIFEST = Path("build/test262.jsonl")
MODES = ("O0", "O2")
PARSE_ERROR = {"phase": "parse", "type": "SyntaxError"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def selection(productions):
    result = {}
    for production in productions:
        kinds = {bool(case.fragment) for case in production.cases}
        if kinds != {False, True}:
            raise ValueError(f"need both positive and negative cases for {production.directory}")
        for case in production.cases:
            path = f"test/language/{production.directory}/{case.name}.js"
            if path in result:
                raise ValueError(f"duplicate selection: {path}")
            result[path] = production, case
    return result


def validate_case(entry, production, case):
    path = entry["path"]
    if entry["kind"] != "test" or entry["includes"] or entry["locale"]:
        raise ValueError(f"{path}: expected a standalone test")
    if set(entry["flags"]) - {"raw", "onlyStrict", "noStrict"}:
        raise ValueError(f"{path}: unsupported flag or goal")
    if entry["variants"] != variants(entry["flags"]):
        raise ValueError(f"{path}: inconsistent variant expansion")
    if set(entry["features"]) - set(production.features):
        raise ValueError(f"{path}: feature outside reviewed production")
    if entry.get("negative") != (PARSE_ERROR if case.fragment else None):
        raise ValueError(f"{path}: unexpected phase, constructor or polarity")


def inventory(selected, baseline):
    data = MANIFEST.read_bytes()
    if baseline["revision"] != REVISION or digest(data) != baseline["manifest_sha256"]:
        raise ValueError("inventory pin mismatch")
    entries = {}
    paths = set()
    discovered, pending = Counter(), Counter()
    groups = Counter()
    tests = fixtures = 0
    for line in data.splitlines():
        entry = json.loads(line)
        path = entry["path"]
        if path in paths:
            raise ValueError(f"duplicate inventory path: {path}")
        paths.add(path)
        if entry["kind"] == "fixture":
            fixtures += 1
            continue
        tests += 1
        discovered.update(entry["variants"])
        if path in selected:
            validate_case(entry, *selected[path])
            entries[path] = entry
        else:
            pending.update(entry["variants"])
            groups[path.split("/")[1]] += len(entry["variants"])
    if (tests != baseline["tests"] or fixtures != sum(baseline["fixtures"].values())
            or discovered != baseline["variants"]):
        raise ValueError("inconsistent inventory counts")
    if entries.keys() != selected.keys():
        raise ValueError(f"missing tests: {sorted(selected.keys() - entries.keys())}")
    return entries, pending, groups


def read_sources(selected):
    if digest(ARCHIVE_PATH.read_bytes()) != ARCHIVE:
        raise ValueError("Test262 archive digest mismatch")
    prefix = f"test262-{REVISION}/"
    sources = {}
    with tarfile.open(ARCHIVE_PATH, "r|gz") as archive:
        for member in archive:
            if not member.name.startswith(prefix):
                continue
            path = member.name.removeprefix(prefix)
            if path not in selected:
                continue
            if not member.isfile() or path in sources:
                raise ValueError(f"unexpected archive entry for {path}")
            sources[path] = archive.extractfile(member).read()
    if sources.keys() != selected.keys():
        raise ValueError("missing archive members")
    return sources


def check_source(binary, source, expected, span):
    start = monotonic_ns()
    seen = observe(binary, source)
    elapsed = monotonic_ns() - start
    result = verdict(expected, seen.observation)
    if result == "pass" and seen.span != span:
        result = "mismatch"
    return {"bytes": len(source), "sha256": digest(source), "duration_ns": elapsed,
            "expected": expected.get("negative", {"phase": "parse", "type": "OK"}),
            "expected_span": span, "actual": asdict(seen), "result": result}


def run_case(binary, entry, variant, source, case):
    text = variant_source(entry, variant, source)
    span = (0, len(text))
    twin = None
    if case.fragment:
        offset, fixed = case.twin(source)
        span = diagnostic_span(text, len(text) - len(source) + offset)
        control = variant_source(entry, variant, fixed)
        twin = check_source(binary, control, {"flags": []}, (0, len(control)))
    original = check_source(binary, text, entry, span)
    return original, twin


def run(mode, entries, selected, sources, revision):
    out = Path("build") / mode
    binary = out / "parseprobe"
    probe_hash = digest(binary.read_bytes())
    counts, sections = Counter(), {}
    totals = Counter()
    outcomes = {}
    expectations = hashlib.sha256()
    failures = []
    with (out / "test262-parse.jsonl").open("w", encoding="utf-8") as stream:
        for path, entry in sorted(entries.items()):
            production, case = selected[path]
            for variant in entry["variants"]:
                original, twin = run_case(binary, entry, variant, sources[path], case)
                key = (path, variant)
                if key in outcomes:
                    raise ValueError(f"duplicate run: {key}")
                outcomes[key] = original["actual"], twin and twin["actual"]
                # Pin the actual inputs and expected byte locations. A change
                # to a repair or strict prefix needs review even at equal counts.
                plan = [key, production.section, original["sha256"], original["expected"],
                        original["expected_span"], twin and twin["sha256"]]
                expectations.update((json.dumps(plan, sort_keys=True) + "\n").encode())
                counts[variant] += 1
                category = "negative" if twin else "positive"
                totals[category] += 1
                sections.setdefault(production.section, Counter())[category] += 1
                record = {"revision": REVISION, "engine": revision, "probe_sha256": probe_hash,
                          "path": path, "variant": variant, "mode": mode, "seed": None,
                          "features": entry["features"], "flags": entry["flags"],
                          "section": production.section, "source_sha256": digest(sources[path]),
                          "original": original, "control": twin}
                print(json.dumps(record, sort_keys=True), file=stream)
                for label, check in (("original", original), ("control", twin)):
                    if check and check["result"] != "pass":
                        failures.append(f"{mode} {path} {variant} {label}: {check}")
    if failures:
        raise ValueError(f"{len(failures)} parse checks failed\n" + "\n".join(failures[:8]))
    return outcomes, counts, totals, sections, expectations.hexdigest()


def main():
    selected = selection(LEXICAL)
    baseline = json.loads((HERE / "baseline.json").read_text())
    entries, pending, groups = inventory(selected, baseline)
    sources = read_sources(selected)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    reference = None
    for mode in MODES:
        outcomes, counts, totals, sections, checksum = run(mode, entries, selected, sources, revision)
        if reference is not None and reference != (outcomes, checksum):
            raise ValueError("different parse observations across optimization levels")
        reference = outcomes, checksum
        if counts + pending != baseline["variants"] or sum(groups.values()) != sum(pending.values()):
            raise ValueError("unreconciled variants")
        print(f"{mode}: {totals['positive']} accepts, {totals['negative']} syntax errors "
              f"and {totals['negative']} repaired controls matched")
    summary = {
        "revision": REVISION, "manifest_sha256": baseline["manifest_sha256"],
        "selection_sha256": checksum,
        "discovered_paths": baseline["tests"], "fixtures": sum(baseline["fixtures"].values()),
        "discovered_variants": sum(baseline["variants"].values()), "selected_paths": len(entries),
        "modes": MODES, "parse_variants_per_mode": len(outcomes), "by_variant": counts,
        "matched_per_mode": totals, "controls_per_mode": totals["negative"],
        "by_section_per_mode": sections, "pending_parse": sum(pending.values()),
        "pending_by_variant": pending, "pending_by_directory": groups, "executed": 0,
    }
    Path("build/test262-parse.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
