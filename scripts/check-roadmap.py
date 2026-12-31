"""Validate the plan's ordered tables and print the next unfinished step."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "roadmap"


def require(ok, message):
    if not ok:
        raise SystemExit(f"roadmap: {message}")


def table(path, header, width):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = [i for i, line in enumerate(lines) if line.startswith("| " + header + " |")]
    require(len(start) == 1, f"{path.name}: expected one {header} table")
    i = start[0] + 1
    require(lines[i:i + 1] == ["| " + "--- | " * (width - 1) + "--- |"],
            f"{path.name}: wrong table width")
    for line in lines[i + 1:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        require(len(cells) == width and all(cells), f"{path.name}: incomplete row {line}")
        yield cells


def steps():
    listed = []
    for i, (label, last, _) in enumerate(table(PLAN / "README.md", "Milestone", 3), 1):
        number = f"{i:02}"
        match = re.fullmatch(rf"\[{number} · [^\]]+\]\((steps/{number}-[a-z]+\.md)\)", label)
        require(match, f"expected milestone {number}, got {label}")
        path = PLAN / match[1]
        listed.append(path)
        rows = list(table(path, "Step", 4))
        require(rows and rows[-1][0] == last, f"{path.name}: expected final step {last}")
        for j, (step, task, _, _) in enumerate(rows, 1):
            expected = f"{number}.{j:02}"
            require(step == expected, f"{path.name}: expected {expected}, got {step}")
            yield step, path.name, task
    require(listed and listed == sorted((PLAN / "steps").glob("*.md")),
            "milestone index and step files differ")


def main():
    tasks = list(steps())
    done = list(table(PLAN / "STATUS.md", "Step", 3))
    require([row[0] for row in done] == [row[0] for row in tasks[:len(done)]],
            "completion log must follow the plan without gaps")
    if len(done) < len(tasks):
        current = (PLAN / "STATUS.md").read_text(encoding="utf-8").split("## In progress", 1)
        require(len(current) == 2 and f"**{tasks[len(done)][0]}**" in current[1].split("## Completed steps")[0],
                "In progress must identify the next step in bold")
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    tracked = set(files.decode().split("\0"))
    for step, evidence, _ in done:
        name = evidence.strip("`")
        require(name in tracked and (ROOT / name).is_file(), f"{step}: missing tracked evidence {name}")
    docs = [ROOT / name for name in sorted(tracked) if name.endswith(".md")]
    for path in docs:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            target = link.split("#", 1)[0]
            if target and "://" not in target:
                dest = (path.parent / target).resolve()
                require(dest.is_relative_to(ROOT) and dest.exists(), f"{path.name}: broken link {link}")
    print(f"Roadmap: {len(done)}/{len(tasks)} steps complete")
    if len(done) < len(tasks):
        step, filename, task = tasks[len(done)]
        print(f"Next: {step} in roadmap/steps/{filename}\n{task}")


if __name__ == "__main__":
    main()
