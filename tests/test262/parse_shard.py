"""Run the edition-17 lexical selection in both builds. Never evaluate JavaScript."""

import hashlib
import json
import subprocess
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic_ns

from corpus import HERE, MODES, REVISION, digest, inventory, read_sources, selection
from lexical import LEXICAL
from parse_adapter import diagnostic_span, observe
from runner import variant_source, verdict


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
