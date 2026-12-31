"""Write a deterministic Test262 manifest without extracting the source tree."""

import hashlib
import json
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path

import yaml

from research.census import ARCHIVE, MANIFEST, REVISION
from runner import harness, variants

FIELDS = {"description", "esid", "es5id", "es6id", "info", "features",
          "flags", "includes", "negative", "author", "locale"}
FLAGS = {"generated", "async", "noStrict", "onlyStrict", "module", "raw",
         "CanBlockIsTrue", "CanBlockIsFalse"}
PHASES = {"parse", "resolution", "runtime"}


class MetadataLoader(yaml.CSafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError("duplicate metadata key")
        return result


def metadata(path, body, known_features, helpers):
    match = re.search(rb"/\*---(.*?)---\*/", body, re.DOTALL)
    if not match:
        raise ValueError(f"{path}: missing metadata")
    try:
        data = yaml.load(match[1], Loader=MetadataLoader)
    except (yaml.YAMLError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if not isinstance(data, dict) or "description" not in data or data.keys() - FIELDS:
        raise ValueError(f"{path}: missing description or unclassified metadata")
    case = {"kind": "test", "path": path, "status": "pending", "reason": "no execution adapter"}
    for key in ("features", "flags", "includes", "locale"):
        items = data.get(key, [])
        if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
            raise ValueError(f"{path}: expected a list of strings for {key}")
        case[key] = items
    flags = set(case["flags"])
    if flags - FLAGS:
        raise ValueError(f"{path}: unknown flags {flags - FLAGS}")
    if ({"CanBlockIsTrue", "CanBlockIsFalse"} <= flags
            or len(flags & {"onlyStrict", "noStrict", "module"}) > 1
            or ("raw" in flags and (flags & {"onlyStrict", "async"} or case["includes"]))):
        raise ValueError(f"{path}: conflicting flags or includes")
    unknown = set(case["features"]) - known_features
    if unknown:
        raise ValueError(f"{path}: unknown features {unknown}")
    missing = set(harness(flags, case["includes"])) - helpers
    if missing:
        raise ValueError(f"{path}: missing harness files {missing}")
    if "negative" in data:
        err = data["negative"]
        if (not isinstance(err, dict) or set(err) != {"phase", "type"}
                or err["phase"] not in PHASES or not isinstance(err["type"], str) or not err["type"]):
            raise ValueError(f"{path}: invalid negative expectation")
        case["negative"] = err
    case["variants"] = variants(flags)
    return case


def records(archive):
    prefix = f"test262-{REVISION}/"
    members = {}
    for member in archive:
        if not member.isfile():
            continue
        if not member.name.startswith(prefix) or member.name in members:
            raise ValueError(f"unexpected or duplicate archive entry {member.name}")
        members[member.name] = member

    def read(name):
        return archive.extractfile(members[prefix + name]).read()

    names = sorted(name.removeprefix(prefix) for name in members)
    helpers = {name[8:] for name in names if name.startswith("harness/")}
    features = {line.partition("#")[0].strip() for line in read("features.txt").decode().splitlines()}
    features.discard("")
    for path in names:
        if not path.startswith("test/") or path.endswith("forofstatementjs"):
            continue
        if "_FIXTURE" in path.rsplit("/", 1)[-1]:
            yield {"kind": "fixture", "path": path, "reason": "dependency only"}
        else:
            yield metadata(path, read(path), features, helpers)


def generate(path, output):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Test262 archive digest mismatch")
    groups, phases, modes, fixtures = Counter(), Counter(), Counter(), Counter()
    features, includes = set(), set()
    digest, js_paths = hashlib.sha256(), hashlib.sha256()
    with tarfile.open(path, "r:gz") as archive, output.open("wb") as stream:
        for item in records(archive):
            line = (json.dumps(item, sort_keys=True, separators=(",", ":")) + "\n").encode()
            stream.write(line)
            digest.update(line)
            name = item["path"]
            if item["kind"] == "fixture":
                fixtures[Path(name).suffix or "extensionless"] += 1
                continue
            if name.endswith(".js"):
                js_paths.update((name + "\n").encode())
            groups[name.split("/")[1]] += 1
            features.update(item["features"])
            includes.update(item["includes"])
            modes.update(item["variants"])
            if "negative" in item:
                phases[item["negative"]["phase"]] += 1
    if js_paths.hexdigest() != MANIFEST:
        raise ValueError("candidate list differs from the original .js census")
    return {"revision": REVISION, "manifest_sha256": digest.hexdigest(),
            "tests": sum(groups.values()), "groups": groups, "negative": phases,
            "fixtures": fixtures, "features": len(features), "includes": len(includes),
            "variants": modes, "pending": sum(modes.values()), "executed": 0}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: inventory.py path/to/test262.tar.gz manifest.jsonl")
    print(json.dumps(generate(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
