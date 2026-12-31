"""Count candidate Test262 files without extracting or executing upstream code."""

import hashlib
import sys
import tarfile
from collections import Counter
from pathlib import Path

PINS = Path(__file__).resolve().parents[1] / ".github/ci/pins.env"
pins = dict(line.split("=", 1) for line in PINS.read_text().splitlines() if line.startswith("TEST262_"))
REVISION = pins["TEST262_COMMIT"]
ARCHIVE = pins["TEST262_SHA256"]
MANIFEST = pins["TEST262_PATHS_SHA256"]


def main(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE:
        sys.exit("Test262 archive digest mismatch")
    cases = []
    fixtures = 0
    prefix = f"test262-{REVISION}/"
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.startswith(prefix + "test/"):
                continue
            name = member.name.removeprefix(prefix)
            if name.endswith("_FIXTURE.js"):
                fixtures += 1
            elif name.endswith(".js"):
                cases.append(name)
    manifest = "".join(name + "\n" for name in sorted(cases))
    if hashlib.sha256(manifest.encode()).hexdigest() != MANIFEST:
        sys.exit("Test262 path manifest mismatch")
    for group, count in sorted(Counter(p.split("/")[1] for p in cases).items()):
        print(f"{group:12} {count:6}")
    print(f"{len(cases)} candidates, {fixtures} JS fixtures. No tests executed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 research/census.py path/to/test262.tar.gz")
    main(Path(sys.argv[1]))
