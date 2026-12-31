"""Shared inventory and archive checks for deterministic Test262 selections."""

import hashlib
import json
import tarfile
from collections import Counter
from pathlib import Path

from research.census import ARCHIVE, REVISION
from runner import variants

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


def inventory(selected, baseline, validate=validate_case):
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
            validate(entry, *selected[path])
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
    selected = set(selected)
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
    if sources.keys() != selected:
        raise ValueError("missing archive members")
    return sources
