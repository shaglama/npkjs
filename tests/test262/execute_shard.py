"""Exercise the Script adapter against a reviewed raw Test262 selection."""

import json
import subprocess
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic_ns

from corpus import HERE, MODES, REVISION, digest, inventory, read_sources, selection, validate_case
from execute_adapter import Adapter
from lexical import HASHBANG
from runner import harness, run_variant, variant_source


def validate_raw(entry, production, case):
    validate_case(entry, production, case)
    if entry["flags"] != ["raw"] or entry["features"] != ["hashbang"]:
        raise ValueError(f"{entry['path']}: expected the reviewed raw hashbang flags and feature")


def measure(adapter, entry, variant, body):
    source = variant_source(entry, variant, body)
    start = monotonic_ns()
    seen = run_variant(adapter, entry, variant, body)
    elapsed = monotonic_ns() - start
    expected = entry.get("negative", {"phase": "runtime", "type": "OK"})
    return {"expected": expected, "actual": asdict(seen.observation), "result": seen.result,
            "sha256": digest(source), "bytes": len(source), "duration_ns": elapsed}


def run(mode, entries, selected, sources, revision):
    out = Path("build") / mode
    helpers = {key.removeprefix("harness/"): data for key, data in sources.items() if key.startswith("harness/")}
    adapter = Adapter(out / "executeprobe", helpers)
    binary_hash = digest(adapter.binary.read_bytes())
    observations = {}
    plan = []
    failures = []
    with (out / "test262-execute.jsonl").open("w", encoding="utf-8") as stream:
        for path, entry in sorted(entries.items()):
            production, case = selected[path]
            for variant in entry["variants"]:
                key = path, variant
                if key in observations:
                    raise ValueError(f"duplicate run: {key}")
                original = measure(adapter, entry, variant, sources[path])
                control = None
                if case.fragment:
                    # These three corrected scripts still contain their
                    # original guard. They must reach it and throw a string.
                    _, repaired = case.twin(sources[path])
                    guard = entry | {"negative": {"phase": "runtime", "type": "Uncaught"}}
                    control = measure(adapter, guard, variant, repaired)
                observations[key] = original["actual"], control and control["actual"]
                plan.append([key, production.section, original["sha256"], original["expected"],
                             control and control["sha256"], control and control["expected"]])
                record = {"revision": REVISION, "engine": revision, "probe_sha256": binary_hash,
                          "path": path, "variant": variant, "mode": mode, "seed": None,
                          "section": production.section, "features": entry["features"], "flags": entry["flags"],
                          "source_sha256": digest(sources[path]), "original": original, "control": control}
                print(json.dumps(record, sort_keys=True), file=stream)
                for label, check in (("original", original), ("control", control)):
                    if check and check["result"] != "pass":
                        failures.append(f"{mode} {path} {variant} {label}: {check}")
    if failures:
        raise ValueError(f"{len(failures)} execution checks failed\n" + "\n".join(failures[:8]))
    return observations, digest(json.dumps(plan, sort_keys=True).encode())


def main():
    selected = selection([HASHBANG])
    baseline = json.loads((HERE / "baseline.json").read_text())
    entries, pending, groups = inventory(selected, baseline, validate_raw)
    helpers = {"harness/" + name for entry in entries.values()
               for name in harness(entry["flags"], entry["includes"])}
    sources = read_sources(selected.keys() | helpers)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    reference = None
    for mode in MODES:
        observations, checksum = run(mode, entries, selected, sources, revision)
        if reference is not None and reference != (observations, checksum):
            raise ValueError("different execution observations across optimization levels")
        reference = observations, checksum
        counts = Counter(variant for path, variant in observations)
        if counts + pending != baseline["variants"] or sum(groups.values()) != sum(pending.values()):
            raise ValueError("unreconciled variants")
        evaluated = sum(seen["phase"] == "runtime" for seen, control in observations.values())
        rejected = sum(seen["phase"] == "parse" for seen, control in observations.values())
        controls = sum(control is not None for seen, control in observations.values())
        print(f"{mode}: {evaluated} Test262 scripts completed, {rejected} parse negatives "
              f"and {controls} runtime controls matched")
    summary = {
        "revision": REVISION, "manifest_sha256": baseline["manifest_sha256"], "selection_sha256": checksum,
        "discovered_paths": baseline["tests"], "fixtures": sum(baseline["fixtures"].values()),
        "discovered_variants": sum(baseline["variants"].values()), "selected_paths": len(entries),
        "modes": MODES, "by_variant": counts, "matched_per_mode": len(observations),
        "evaluated_per_mode": evaluated, "parse_negatives_per_mode": rejected,
        "controls_per_mode": controls, "pending": sum(pending.values()),
        "pending_by_variant": pending, "pending_by_directory": groups,
    }
    Path("build/test262-execute.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
