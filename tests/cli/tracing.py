"""Bounded execution trace contract and black-box control flow checks."""

import json
import subprocess
from pathlib import Path


def observe(binary, work, source, limit=256, flags=()):
    proc = subprocess.run([binary, "--trace", str(limit), "--diagnostic-json", "--stats",
                           *flags, "-p", source], cwd=work, capture_output=True, timeout=5)
    lines = [json.loads(line) for line in proc.stderr.splitlines()]
    error = lines.pop(0) if proc.returncode else None
    steps, summary, stats = lines[:-2], lines[-2], lines[-1]
    assert all(step["trace"] == "step" for step in steps)
    assert summary["trace"] == "summary" and summary["instructions"] == stats["instructions"]
    assert stats["liveAfterGC"] == 0 and len(steps) == min(limit, stats["instructions"])
    assert summary["truncated"] is (stats["instructions"] > limit)
    return proc.returncode, proc.stdout, error, steps, summary, stats


def check_traces(check, binary, work):
    for args in ([], [""], ["-1"], ["1.0"], ["65537"], ["9" * 100]):
        check(["--trace", *args], code=2, error=b"npkjs: --trace expects an integer from 0 to 65536\n")
    check(["--trace", "0", "--trace", "1", "-p", "42"], code=2, error=b"npkjs: duplicate --trace\n")
    check(["--trace", "65536", "--check", "-"], data=b"if(true)2")
    check(["--trace", "65536", "-p", "1+"], code=1, error=b"<eval>:1:3: SyntaxError: expected expression\n")
    check(["-p", "1", "--trace", "5"], b"1\n")
    check(["--trace", "0", "-p", "42"], b"42\n", error=(
        b'{"trace":"summary","instructions":2,"branches":0,"handlers":0,"completion":"normal","truncated":true}\n'))

    for condition, pcs, result in (("true", [0, 1, 2, 3, 5], b"1\n"), ("false", [0, 1, 4, 5], b"2\n")):
        code, out, error, steps, summary, _ = observe(binary, work, condition + " ? 1 : 2")
        assert (code, out, error) == (0, result, None)
        assert [step["pc"] for step in steps] == pcs
        assert summary["branches"] == len(pcs) - 3 and summary["completion"] == "normal"
        assert all(s["depth"] == 0 and s["source"] == 1 for s in steps)
        jump = steps[1]
        assert (jump["op"], jump["operand"], jump["offset"], jump["end"]) == (
            "JumpFalse", 4, len(condition) + 1, len(condition) + 2)
        assert (jump["taken"], jump["next"], jump["height"], jump["targets"]) == (
            condition == "false", pcs[2], 0, 0)

    # The literal owns one operand at the branch and two at the join.
    # The key must be converted before the initializer runs.
    code, out, error, steps, _, _ = observe(binary, work, '({[true?"x":"z"]:42}).x')
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["op"] for s in steps] == [
        "NewObject", "Const", "JumpFalse", "Const", "Jump", "LiteralKey",
        "Const", "DefineData", "EndObject", "Const", "GetElement", "End"]
    assert [(s["height"], s["targets"]) for s in steps if "next" in s] == [(1, 0), (2, 0)]

    # The opening count, present indices and logical length are
    # independent. A branch in the next element keeps prior values.
    source = "[,40,true?2:0,,][2]"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=["--gc-stress"])
    assert (code, out, error) == (0, b"2\n", None)
    assert [(s["op"], s["operand"]) for s in steps if "Array" in s["op"]] == [
        ("NewArray", 2), ("ArrayItem", 1), ("ArrayItem", 2), ("EndArray", 4)]
    assert [(s["height"], s["targets"]) for s in steps if "next" in s] == [(2, 0), (3, 0)]

    # Item operands count the holes since the previous append. Iterating
    # over several elements must still trace only one spread instruction.
    source = "[,40,,...[1,2,3],true?42:0,,,][6]"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=["--gc-stress"])
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["op"], s["operand"]) for s in steps if s["op"] in {
        "ArrayBuilder", "AppendArray", "SpreadArray", "FinishArray"}] == [
        ("ArrayBuilder", 3), ("AppendArray", 1), ("SpreadArray", 1), ("AppendArray", 0), ("FinishArray", 2)]
    assert [(s["height"], s["targets"]) for s in steps if "next" in s] == [(1, 0), (2, 0)]

    # Creating the three closures must not enter their bodies.
    source = "({get x(){throw 1},set x(v){throw 2},m(){throw 3}})"
    code, out, error, steps, _, _ = observe(binary, work, source)
    assert (code, out, error) == (0, b"[Object]\n", None)
    assert [s["op"] for s in steps] == [
        "Begin", "NewObject", "Const", "LiteralKey", "Closure", "DefineGetter",
        "Const", "LiteralKey", "Closure", "DefineSetter",
        "Const", "LiteralKey", "Closure", "DefineMethod", "EndObject", "Complete", "End"]

    # A getter returns to the paid spread instruction. Its continuation
    # must not count or trace a second spread before the next definition.
    source = "({...{get x(){return 42}}}).x"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=["--gc-stress"])
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["op"] for s in steps] == [
        "NewObject", "NewObject", "Const", "LiteralKey", "Closure", "DefineGetter", "EndObject",
        "SpreadObject", "Body", "Const", "Return", "EndObject", "Const", "GetElement", "End"]

    # A limit is a bound on retained instructions only. In particular,
    # a later transfer must never annotate an earlier retained step.
    source = "outer:{try{try{7;break outer}finally{3}}finally{1}}"
    code, out, error, steps, summary, stats = observe(binary, work, source)
    assert (code, out, error) == (0, b"7\n", None)
    assert [(s["pc"], s["next"]) for s in steps if "next" in s] == [(6, 8), (11, 14), (17, 20)]
    assert [(s["op"], s["flow"], s["originPc"]) for s in steps if "flow" in s] == [
        ("Finally", "transfer", 6), ("Resume", "transfer", 6)] * 2
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n)
        expected = dict(summary, truncated=n < len(steps))
        assert short == (code, out, error, steps[:n], expected, stats), (n, short)

    # A denied dispatch has no record. An operation that fails after
    # paying for dispatch does, even if it produces no result.
    for source, budget, expected in (("true", 0, []), ("true", 1, ["Const"]),
                                     ("2**3", 5, ["Const", "Const", "Power"])):
        code, out, error, steps, summary, stats = observe(binary, work, source, flags=["--work-limit", str(budget)])
        assert (code, out, error["category"], summary["completion"]) == (6, b"", "LimitError", "limit")
        assert [s["op"] for s in steps] == expected and stats["work"] == budget

    # Leaving a handler by throwing skips Resume. A returning function
    # runs its cleanup before resuming in the older frame.
    for source, kind, expected in (
        ("try{throw 1}catch(e){e+1}finally{0}", "normal",
         [("Catch", "throw", 3), ("Finally", "normal", None), ("Resume", "normal", None)]),
        ("function f(){try{return 1}finally{2}}f()", "normal", [("Finally", "return", 8), ("Resume", "return", 8)]),
        ("try{throw 1}finally{throw 2}", "throw", [("Finally", "throw", 3)]),
        ("try{1n+2}catch{}finally{0}", "normal",
         [("Catch", "throw", 4), ("Finally", "normal", None), ("Resume", "normal", None)]),
    ):
        code, _, _, steps, summary, _ = observe(binary, work, source)
        assert code == int(kind == "throw") and summary["completion"] == kind
        assert [(s["op"], s["flow"], s.get("originPc")) for s in steps if "flow" in s] == expected

    # A failed parse has a source ID but executes nothing. A throw in
    # the next source retains its UTF-16 span through the caller's cleanup.
    source = """try{eval(")")}catch{}try{eval("'🌍';throw 9")}finally{0}"""
    code, out, error, steps, summary, _ = observe(binary, work, source, flags=["--gc-stress"])
    assert (code, out, error["source"], summary["completion"]) == (1, b"", "<eval:2>", "throw")
    assert {s["source"] for s in steps} == {1, 3}
    [throw] = [s for s in steps if s["op"] == "Throw"]
    assert (throw["source"], throw["offset"], throw["end"], throw["depth"]) == (3, 5, 10, 1)
    for s in steps:
        if s["op"] in ("Finally", "Resume"):
            assert (s["originSource"], s["originPc"], s["flow"]) == (3, throw["pc"], "throw")
    assert summary["handlers"] == 2 and steps[-1]["op"] == "Resume"

    # Actual replacement skips both the old return and forwarding jumps.
    source = "'use strict';function f(n){return n ? f(n-1) : 42}f(2)"
    _, out, _, steps, summary, _ = observe(binary, work, source)
    assert out == b"42\n" and max(s["depth"] for s in steps) == 1 and summary["branches"] == 3
    assert [s["op"] for s in steps if s.get("tail")] == ["Call", "Call"]
    assert sum(s["op"] == "Return" for s in steps) == 1 and all(s["op"] != "Jump" for s in steps)

    # Forwarding keeps the original CallMethod width and trace site.
    # Conversion may suspend it once. Tail replacement consumes no extra frame.
    source = "let c=Function.prototype.call;c.call((1).constructor,null,{valueOf(){return eval('42')}})"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["depth"], s["operand"]) for s in steps if s["op"] == "CallMethod"] == [(0, 3), (1, 1)]
    source = "'use strict';function f(n){return n?f.call(this,n-1):this.x}f.call({x:42},2)"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(s["depth"] for s in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("CallMethod", source.index("(this"))] * 2

    # The apply site retains two operands even though the final call
    # receives one. All three implicit calls are part of the same step.
    source = ("(1).constructor.apply(null,{get length(){return 1},"
              "get 0(){return {valueOf(){return 42}}}})")
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["depth"], s["operand"]) for s in steps if s["op"] == "CallMethod"] == [(0, 2)]
    assert [s["depth"] for s in steps if s["op"] == "Return"] == [1, 1, 1]

    # A getter can append trace entries between the tail call's charge
    # and frame replacement. Keep the annotation on the original site,
    # including when the saved prefix ends before the getter returns.
    source = ("'use strict';function f(x){return x}function g(){return f.apply.apply(f,"
              "{length:2,get 1(){return {length:1,get 0(){return 42}}}})}g()")
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("CallMethod", source.index("(f,"))]
    stop = next(i for i, step in enumerate(steps) if step.get("tail")) + 1
    for limit in (stop - 1, stop):
        code, out, error, prefix, summary, _ = observe(binary, work, source, limit, ("--gc-stress",))
        assert (code, out, error) == (0, b"42\n", None)
        assert prefix == steps[:limit] and summary["truncated"]

    # A bound invocation keeps the original site, including in a tail
    # call where the prefix supplies an extra argument.
    source = ("let b;function f(x,n){'use strict';return n?b(n-1):x+this.n}"
              "b=f.bind({n:40},2);b(2)")
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(step["depth"] for step in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("Call", source.index("(n-1"))] * 2

    # One native query is suspended across two conversions. Each
    # conversion can run another query without duplicating its caller.
    source = ("let o={x:42},k={toString(){return o.hasOwnProperty("
              "{toString(){return 'x'}})?'x':'y'}};Object.hasOwn(o,k)?o.x:0")
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["depth"], s["operand"]) for s in steps if s["op"] == "CallMethod"] == [(0, 2), (1, 1)]
    assert [s["depth"] for s in steps if s["op"] == "Return"] == [2, 1]

    # Both operands need two calls. The suspended operator appears
    # once, and each implicit call enters at the next frame depth.
    source = "let a=Object();a.valueOf=()=>a;a.toString=()=>21;a+a"
    code, out, error, steps, _, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["depth"] for s in steps if s["op"] == "Add"] == [0]
    assert [s["depth"] for s in steps if s["op"] == "Return"] == [1] * 4
    assert (stats["instructions"], stats["work"]) == (31, 359)

    # ArraySetLength suspends a single Store for two independent calls.
    source = "function f(...a){let k=Object();k.valueOf=()=>1;a.length=k;return a[0]}f(42,7)"
    code, out, error, steps, _, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["op"], s["depth"]) for s in steps if s["offset"] == source.index("=k;")] == [("Store", 1)]
    assert [s["depth"] for s in steps if s["op"] == "Return"] == [2, 2, 1]
    assert (stats["instructions"], stats["work"]) == (30, 328)

    # The constructor call is charged and traced once. The conversion
    # method uses the vacated frame, then the generated source enters.
    source = "'use strict';let a=Object();a.toString=()=> 'return 42';function make(){return Function(a)}make()()"
    code, out, error, steps, _, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["op"], s["depth"], s.get("tail")) for s in steps if s["offset"] == 87] == [("Call", 1, True)]
    assert [(s["source"], s["depth"]) for s in steps if s["op"] == "Body"] == [(1, 1), (1, 1), (2, 1)]
    assert (stats["instructions"], stats["work"]) == (27, 387)

    # A native console call follows the same reference path as a guest method.
    code, out, error, steps, _, _ = observe(binary, work, "console.log(42)")
    assert (code, out, error) == (0, b"42\nundefined\n", None)
    assert [s["op"] for s in steps] == ["Load", "Const", "GetMethod", "Const", "CallMethod", "End"]

    # Spread calls and construction trace one builder and one call instruction,
    # retain tail annotations across strict calls, and never duplicate on conversion.
    source = "'use strict';function f(n,a){return n?f(...[n-1,a+1]):a}f(2,40)"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(s["depth"] for s in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("CallSpread", source.index("(..."))] * 2
    source = "'use strict';let o={f(n,a){return n?this.f(...[n-1,a+1]):a}};o.f(2,40)"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(s["depth"] for s in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("CallMethodSpread", source.index("(..."))] * 2
    source = "new (1).constructor(...[{valueOf(){return 42}}]).valueOf()"
    code, out, error, steps, _, _ = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["op"] for s in steps if s["op"] in {"ArrayBuilder", "SpreadArray", "ConstructSpread"}] == [
        "ArrayBuilder", "SpreadArray", "ConstructSpread"]
    assert [s["depth"] for s in steps if s["op"] == "Return"] == [1]

    # for-of traces loop setup, iteration and IteratorClose once per visit,
    # counts IterClose as a handler, and keeps truncation prefixes invariant.
    source = ("let i={[Symbol.iterator](){return this},next(){return {value:42,done:false}},"
              "return(){let a=1;if(a)return {}}};outer:for(let x of i){for(let y of i)break outer}42")
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert summary["handlers"] == 2
    assert [(s["op"], s["flow"]) for s in steps if s["op"] == "IterClose"] == [
        ("IterClose", "transfer"), ("IterClose", "transfer")]
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n, flags=("--gc-stress",))
        assert short == (code, out, error, steps[:n], dict(summary, truncated=n < len(steps)), stats), (n, short)

    # for-in traces EnumOpen, EnumNext, IterValue and EnumEnd, permits strict
    # tail calls with no extra frame, and keeps truncation prefixes invariant.
    source = "'use strict';function f(n,a){if(n===0)return a;for(let k in {x:1})return f(n-1,a+1)}f(2,40)"
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(s["depth"] for s in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("Call", source.index("(n-1"))] * 2
    assert [s["op"] for s in steps if s["op"] in {"EnumOpen", "EnumNext", "IterValue", "EnumEnd"}] == [
        "EnumOpen", "EnumNext", "IterValue", "EnumOpen", "EnumNext", "IterValue"]
    source = "let s=0,p={a:40,b:2},o=Object.create(p);for(let k in o)s+=o[k];s"
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["op"] for s in steps if s["op"] in {"EnumOpen", "EnumNext", "IterValue", "EnumEnd"}] == [
        "EnumOpen", "EnumNext", "IterValue", "EnumNext", "IterValue", "EnumNext", "EnumEnd"]
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n, flags=("--gc-stress",))
        assert short == (code, out, error, steps[:n], dict(summary, truncated=n < len(steps)), stats), (n, short)

    # Destructuring traces object and array pattern opcodes once per visit
    # across getters, defaults, rest exclusions, and IteratorClose, with
    # invariant truncation prefixes.
    source = ("let n=0,o={get a(){n++;return undefined},b:2};"
              "let {a=40,...r}=o;n===1?a+r.b:0")
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [(s["op"], s["operand"]) for s in steps if s["op"] in {
        "ObjOpen", "ObjKey", "ObjGet", "ObjNext", "ObjRest", "ObjClose"}] == [
        ("ObjOpen", 1), ("ObjKey", 1), ("ObjGet", 0), ("ObjNext", 0), ("ObjRest", 1), ("ObjClose", 0)]
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n, flags=("--gc-stress",))
        assert short == (code, out, error, steps[:n], dict(summary, truncated=n < len(steps)), stats), (n, short)

    source = ("let a,b,c=0,i={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},"
              "return(){c=1;return {}}};[,a=40,...b]=[1,undefined,2];let [x]=i;c===1?a+b[0]:0")
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert [s["op"] for s in steps if s["op"] in {
        "Dup", "ArrOpen", "ArrSkip", "ArrNext", "ArrRest", "ArrClose"}] == [
        "Dup", "ArrOpen", "ArrSkip", "ArrNext", "ArrRest", "ArrClose", "ArrOpen", "ArrNext", "ArrClose"]
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n, flags=("--gc-stress",))
        assert short == (code, out, error, steps[:n], dict(summary, truncated=n < len(steps)), stats), (n, short)

    # CatchPattern counts as a handler with throw flow, and parameter patterns
    # trace ArgIndex, RestArg, StartBody, and strict tail calls cleanly.
    source = "try{throw {a:40,b:2}}catch({a,b}){a+b}"
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert summary["handlers"] == 1
    assert [(s["op"], s["flow"]) for s in steps if s["op"] == "CatchPattern"] == [("CatchPattern", "throw")]
    for n in range(len(steps) + 2):
        short = observe(binary, work, source, n, flags=("--gc-stress",))
        assert short == (code, out, error, steps[:n], dict(summary, truncated=n < len(steps)), stats), (n, short)

    source = "'use strict';const f=([n,a],...[d])=>n?f([n-1,a+d],d):a;f([2,40],1)"
    code, out, error, steps, summary, stats = observe(binary, work, source, flags=("--gc-stress",))
    assert (code, out, error) == (0, b"42\n", None)
    assert max(s["depth"] for s in steps) == 1
    assert [(s["op"], s["offset"]) for s in steps if s.get("tail")] == [("Call", source.index("([n-1"))] * 2
    assert [s["op"] for s in steps if s["op"] in {"ArgIndex", "RestArg", "StartBody"}] == [
        "ArgIndex", "RestArg", "StartBody"] * 3

    # Observe labelled break and continue with a live closure. Compare
    # all seven counters against the same untraced run in each GC mode.
    demo = Path("examples/tickets.js").read_text(encoding="utf-8")
    output = b"Duplicate ticket = 42\nRequests closed = 4\n42\n"
    for flags in ([], ["--gc-stress"]):
        plain = check(["--stats", *flags, "-p", demo], output, stats={})
        code, out, error, steps, summary, stats = observe(binary, work, demo, flags=flags)
        assert (code, out, error, stats) == (0, output, None, plain)
        assert (len(steps), summary["branches"], summary["handlers"]) == (187, 20, 5)
        assert [s["flow"] for s in steps if s["op"] == "Finally"] == ["normal", "transfer"] * 2
