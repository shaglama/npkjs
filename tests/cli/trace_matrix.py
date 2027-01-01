"""Optional cross-build check of stack locations. Run after scripts/test.sh."""

import json
import subprocess
from itertools import product
from pathlib import Path

from diagnostics import record


DEPTHS = (1, 2, 3, 7, 14, 15, 16, 17, 29, 40, 128, 256)
ERRORS = (
    ("missing", "missing", "ReferenceError", "name is not defined"),
    ("null[1]=3", "[", "TypeError", "cannot set property of null or undefined"),
    ("Object.length++", ".", "TypeError", "assignment to read-only property"),
    ("1n/0n", "/", "RangeError", "BigInt division by zero"),
    ("({}) instanceof (()=>1)", "instanceof", "TypeError", "instanceof prototype is not an object"),
    ("throw 23", "throw", "Uncaught", "23"),
    ("throw ()=>4", "throw", "Uncaught", "[Function]"),
)
CLEANUPS = ("", "finally{try{other}catch{}}", "finally{try{throw 2}catch{}}")


def chain(depth, error, cleanup, period, style):
    """Generate innermost first so each caller occupies the next line."""
    failure, token, category, message = error
    method, argument = {"call": (".call", "null"), "apply": (".apply", "null,[1]")}.get(style, ("", ""))
    target = "b" if style == "bind" else "f"
    lines = []
    frames = []
    start = 0

    def append(name, prefix, marker, suffix, *, retained=True):
        nonlocal start
        offset = start + len(prefix.encode())
        column = len(prefix.encode("utf-16le")) // 2 + 1
        if retained:
            frames.append((name, offset, offset + len(marker), len(lines) + 1, column))
        lines.append(prefix + marker + suffix)
        start += len(lines[-1].encode()) + 2  # CRLF

    for i in range(depth):
        head = f'function f{i}(){{"🐞";'
        if i == 0 and failure == "Object.length++":
            head += '"use strict";'
        if cleanup:
            head += "try{"
        tail = ("}" + cleanup if cleanup else "") + "}"
        if style == "bind":
            tail += f"let b{i}=f{i}.bind(null,1);"
        if i == 0:
            before, after = failure.split(token, 1)
            append("f0", head + before, token, after + tail)
        else:
            # In mixed chains every other caller forwards the result
            # strictly. Dropped frames never count toward truncation.
            replace = period > 0 and i % period == 0
            if replace:
                head += '"use strict";return '
            if style == "Reflect.construct" and not replace:
                # Use a distinct new target at each level. The original
                # call marker survives list expansion and prototype lookup.
                append(f"f{i}", head + style, "(", f"f{i - 1},[1],f{i})" + tail)
            elif style == "Reflect.apply" or style == "Reflect.construct":
                append(f"f{i}", head + "Reflect.apply", "(", f"f{i - 1},null,[1])" + tail, retained=not replace)
            elif style == "construct" and not replace:
                # Even a strict return of a new expression retains the
                # caller. The marker spans the full new keyword.
                if not cleanup:
                    head += '"use strict";return '
                append(f"f{i}", head, "new", f" f{i - 1}()" + tail)
            else:
                append(f"f{i}", head + f"{target}{i - 1}" + method, "(", argument + ")" + tail, retained=not replace)
    if style == "Reflect.construct":
        append("<script>", style, "(", f"f{depth - 1},[1],Object)")
    elif style == "Reflect.apply":
        append("<script>", style, "(", f"f{depth - 1},null,[1])")
    elif style == "construct":
        append("<script>", "", "new", f" f{depth - 1}")
    else:
        append("<script>", f"{target}{depth - 1}" + method, "(", argument + ")")
    return "\r\n".join(lines), record(category, message, frames[:16], truncated=len(frames) > 16)


def compare():
    count = 0
    variants = [(cleanup, 0) for cleanup in CLEANUPS] + [("", 1), ("", 2)]
    styles = ("plain", "construct", "call", "apply", "bind", "Reflect.apply", "Reflect.construct")
    for depth, error, (cleanup, period), style in product(DEPTHS, ERRORS, variants, styles):
        source, expected = chain(depth, error, cleanup, period, style)
        for mode, flags in product(("O0", "O2"), ([], ["--gc-stress"])):
            binary = Path("build") / mode / "npkjs"
            command = [binary, "--diagnostic-json", "--stats", *flags, "-p", source]
            result = subprocess.run(command, capture_output=True, timeout=10)
            diagnostic, _, stats = result.stderr.partition(b"\n")
            if (result.returncode != 1 or result.stdout or diagnostic + b"\n" != expected
                    or json.loads(stats)["liveAfterGC"] != 0):
                raise AssertionError((mode, flags, depth, error, cleanup, period, style, expected, result.stderr))
        count += 1
    print(count, "stack traces matched at both optimization levels and collection modes")


if __name__ == "__main__":
    compare()
