"""Test262 invocation and verdict rules. Adapters supply observations."""

from dataclasses import dataclass

STRICT_PREFIX = b'"use strict";\n'
COMPLETE = "Test262:AsyncTestComplete"
ASYNC_ERROR = "Test262:AsyncTestFailure:"


def variants(flags):
    """Raw controls harness and rewriting, independently of the module goal."""
    if "module" in flags:
        return ["module"]
    if "raw" in flags:
        return ["raw"]
    if "onlyStrict" in flags:
        return ["strict"]
    if "noStrict" in flags:
        return ["sloppy"]
    return ["sloppy", "strict"]


def harness(flags, includes):
    if "raw" in flags:
        return []
    files = ["assert.js", "sta.js"]
    if "async" in flags:
        files.append("doneprintHandle.js")
    return files + includes


@dataclass(frozen=True)
class Observation:
    # Infrastructure failures must never satisfy a negative test.
    state: str
    phase: str = ""
    constructor: str = ""
    printed: tuple[str, ...] = ()


def verdict(case, seen):
    if seen.state in ("timeout", "crash", "unsupported", "infrastructure"):
        return seen.state
    if seen.state not in ("normal", "throw") or seen.phase == "harness":
        return "infrastructure"
    negative = case.get("negative")
    if negative:
        matches = (seen.state == "throw" and seen.phase == negative["phase"]
                   and seen.constructor == negative["type"])
        return "pass" if matches else "mismatch"
    if seen.state != "normal":
        return "mismatch"
    if "async" in case["flags"]:
        if any(line.startswith(ASYNC_ERROR) for line in seen.printed):
            return "mismatch"
        count = seen.printed.count(COMPLETE)
        if not count:
            return "timeout"
        if count != 1:
            return "mismatch"
    return "pass"


def variant_source(case, variant, source):
    """Apply the same byte-preserving transformation in both runners."""
    if variant not in case["variants"]:
        raise ValueError("unknown variant")
    return STRICT_PREFIX + source if variant == "strict" else source


@dataclass(frozen=True)
class Outcome:
    observation: Observation
    result: str


def run_variant(adapter, case, variant, source):
    """Adapters allocate and tear down one realm per call, including on failure."""
    source = variant_source(case, variant, source)
    files = harness(case["flags"], case["includes"])
    goal = "module" if variant == "module" else "script"
    with adapter.realm(case, variant) as realm:
        seen = realm.observe(goal, files, source, "async" in case["flags"])
    return Outcome(seen, verdict(case, seen))
