"""Independent, bounded tree evaluation. No VM bytecode or external JS engine."""

import json
import random
import sys
import tempfile
from pathlib import Path

from tracing import observe

FIRST = 411000
COUNT = 1200
# Primitive leaves are already in JS spelling. Arithmetic below uses
# small exact integers. There are no mutable bindings or unbounded loops.
LEAVES = ("true", "false", "null", "undefined", "0", "1", "2", "7")
LOGICAL = {"&&": "And", "||": "Or", "??": "Coalesce"}


def program(seed):
    if seed == FIRST:
        # The jump over the false arm lands on Neg. Advancing it one
        # instruction still leaves a balanced stack but flips the result.
        return ("value", ("neg", ("?", "true", "1", "2")))
    rng = random.Random(seed)

    def integer(depth):
        if not depth:
            return str(rng.randrange(9))
        return (rng.choice(("+", "-")), integer(depth - 1), integer(depth - 1))

    def expr(depth=2):
        if not depth:
            return rng.choice(LEAVES)
        op = rng.choice(("?", "!", "===", "<", ",", *LOGICAL))
        if op == "<":
            return (op, integer(1), integer(1))
        arity = 3 if op == "?" else 1 if op == "!" else 2
        return (op, *(expr(depth - 1) for _ in range(arity)))

    def statement(depth):
        if not depth:
            return (rng.choice(("value", "value", "throw")), expr())
        tag = rng.choice(("if", "switch", "while", "try"))
        if tag == "try":
            arms = rng.choice(("catch", "finally", "both"))
            return (tag, statement(depth - 1),
                    None if arms == "finally" else statement(depth - 1),
                    None if arms == "catch" else statement(depth - 1))
        width = {"while": 1, "if": 2, "switch": 3}[tag]
        return (tag, expr(), *(statement(depth - 1) for _ in range(width)))

    return statement(1 + seed % 3)


def render(tree):
    if isinstance(tree, str):
        return tree
    op, *args = tree
    a, *rest = [render(arg) if arg else "" for arg in args]
    if op == "value":
        return a + ";"
    if op == "throw":
        return "throw " + a + ";"
    if op == "if":
        return f"if({a}){{{rest[0]}}}else{{{rest[1]}}}"
    if op == "while":
        return f"while({a}){{{rest[0]}break;}}"
    if op == "switch":
        return f"switch({a}){{case 0:{rest[0]}break;case 1:{rest[1]}break;default:{rest[2]}}}"
    if op == "try":
        catch, cleanup = rest
        return "try{" + a + "}" + ("catch{" + catch + "}" if catch else "") + (
            "finally{" + cleanup + "}" if cleanup else "")
    if op == "?":
        return f"({a}?{rest[0]}:{rest[1]})"
    if op in ("!", "neg"):
        return ("!" if op == "!" else "-") + a
    return f"({a}{op}{rest[0]})"


def truth(value):
    return value not in ("0", "false", "null", "undefined")


def boolean(value):
    return "true" if value else "false"


class Evaluator:
    def __init__(self):
        self.events = []

    def branch(self, name, taken=True):
        self.events.append((name, taken))
        return taken

    def expr(self, tree):
        if isinstance(tree, str):
            return tree
        op, left, *rest = tree
        a = self.expr(left)
        if op == "neg":
            return str(-int(a))
        if op == "!":
            return boolean(not truth(a))
        if op == "?":
            if self.branch("JumpFalse", not truth(a)):
                return self.expr(rest[1])
            result = self.expr(rest[0])
            self.branch("Jump")
            return result
        if op in LOGICAL:
            keep = {"&&": not truth(a), "||": truth(a), "??": a not in ("null", "undefined")}
            if self.branch(LOGICAL[op], keep[op]):
                return a
            return self.expr(rest[0])
        b = self.expr(rest[0])
        if op == ",":
            return b
        if op == "===":
            return boolean(a == b)
        if op == "<":
            return boolean(int(a) < int(b))
        if op == "+":
            return str(int(a) + int(b))
        if op == "-":
            return str(int(a) - int(b))
        raise ValueError(op)

    def run(self, tree):
        tag, first, *rest = tree
        if tag == "try":
            catch, cleanup = rest
            kind, value = self.run(first)
            if catch:
                if kind == "throw":
                    self.events.append(("Catch", kind))
                    kind, value = self.run(catch)
                else:
                    self.branch("Go")
            if cleanup:
                self.events.append(("Finally", kind))
                override, result = self.run(cleanup)
                if override == "throw":
                    return override, result
                self.events.append(("Resume", kind))
            return kind, value
        value = self.expr(first)
        if tag in ("value", "throw"):
            return ("normal" if tag == "value" else "throw"), value
        if tag == "switch":
            for index in range(2):
                if self.branch("Case", value == str(index)):
                    break
            else:
                self.branch("NoMatch")
                return self.run(rest[2])
        elif tag in ("if", "while"):
            if self.branch("Unless", not truth(value)):
                return self.run(rest[1]) if tag == "if" else ("normal", "undefined")
            index = 0
        else:
            raise ValueError(tag)
        kind, value = self.run(rest[index])
        if kind == "normal":
            self.branch("Go" if tag == "if" else "Transfer")
        return kind, value


def compare(binary, work, seed):
    tree = program(seed)
    source = render(tree)
    model = Evaluator()
    kind, value = model.run(tree)
    flags = ["--gc-stress", "--work-limit", "4096"]
    try:
        code, out, error, steps, summary, _ = observe(binary, work, source, 512, flags)
        actual = error["message"] if error else out.decode().removesuffix("\n")
        assert (code, summary["completion"], actual) == (int(kind == "throw"), kind, value), (
            "completion", kind, value, code, summary, actual)
        if error:
            assert error["category"] == "Uncaught" and out == b""
        else:
            assert out == (value + "\n").encode()
        events = []
        for i, step in enumerate(steps):
            if "next" in step:
                landing = step["operand"] if step["taken"] else step["pc"] + 1
                assert step["next"] == landing == steps[i + 1]["pc"], ("destination", i, step)
                events.append((step["op"], step["taken"]))
            if "flow" in step:
                events.append((step["op"], step["flow"]))
        assert not summary["truncated"]
        assert events == model.events, ("events", model.events, events)
        assert summary["branches"] == sum(isinstance(x, bool) for _, x in model.events)
        assert summary["handlers"] == sum(op in ("Catch", "Finally") for op, _ in model.events)
    except Exception as exc:
        failure = Path("build") / f"trace-failure-{binary.parent.name}-{seed}.json"
        record = dict(seed=seed, source=source, completion=kind, result=value, events=model.events,
                      error=repr(exc), command=[str(binary), "--trace", "512", "--diagnostic-json",
                                               "--stats", *flags, "-p", source])
        failure.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        raise AssertionError(f"seed {seed}, {source[:120]} (saved in {failure}): {exc}") from exc
    return source


def check_model(binary, work):
    sources = {compare(binary, work, seed) for seed in range(FIRST, FIRST + COUNT)}
    if len(sources) != COUNT:
        raise AssertionError(f"only {len(sources)} distinct trace programs")
    print(f"{binary}: {COUNT} execution traces matched, seeds {FIRST}–{FIRST + COUNT - 1}")


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir="build") as directory:
        if len(sys.argv) == 3:
            print(compare(target, directory, int(sys.argv[2])))
        else:
            check_model(target, directory)
