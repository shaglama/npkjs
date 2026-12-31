"""Count candidate Test262 files without extracting or executing upstream code."""

import hashlib
import sys
import tarfile
from collections import Counter
from pathlib import Path

REVISION = "3bdf15a6e251c469fea90cc613486b84272785a7"
ARCHIVE = "85e9e9fecb4ccfcb45271d563a928643750b6b6a556a97d8571f934999956dd6"
MANIFEST = "e96cf766cf2bed826940dda018557f85468a4077c321e880e7e96a9460cdc94e"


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
