"""Structured failures and bounded stacks. Byte offsets are zero based."""

import json
import re


def record(category, message, frames, *, label="<eval>", phase="runtime", code=1, truncated=False, point=None,
           sources=None):
    sites = []
    for i, (name, lo, hi, line, col) in enumerate(frames):
        site = dict(function=name)
        if sources is not None:
            site["source"] = sources[i]
        sites.append(dict(site, offset=lo, end=hi, line=line, column=col))
    offset, line, column = point if point is not None else (frames[0][1], *frames[0][3:])
    data = dict(phase=phase, code=code, category=category, message=message, source=label,
                offset=offset, line=line, column=column, frames=sites, truncated=truncated)
    # The shell writes C0 controls as six-byte escapes. Match escaped
    # backslashes as a unit so that a literal \n remains two characters.
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    short = dict(zip("bfnrt", "\b\f\n\r\t", strict=True))
    text = re.sub(r"\\(\\|[bfnrt])", lambda m: m[0] if m[1] == "\\" else f"\\u{ord(short[m[1]]):04x}", text)
    assert json.loads(text) == data
    return (text + "\n").encode()


def check_diagnostics(check, fail, work):
    option = "--diagnostic-json"
    check([option, "-p", "21*2"], b"42\n")
    source = "function read(){\n  return missing\n}\nfunction start(){read()}\nstart()"
    fail(source.replace("\n", " "), 27, "name is not defined", 1, "ReferenceError")
    frames = [("read", 26, 33, 2, 10), ("start", 57, 58, 4, 22), ("<script>", 66, 67, 5, 6)]
    check([option, "-p", source], code=1, error=record("ReferenceError", "name is not defined", frames))
    check([option, option, "-p", "1"], code=2, error=b"npkjs: duplicate --diagnostic-json\n")

    check([option, "--gc-stress", "--stats", "-p", "try{missing}catch{42}"], b"42\n", stats={})
    check(["-p", "42", option], b"42\n")
    check(["-p", source], code=1, error=b"<eval>:2:10: ReferenceError: name is not defined\n")

    def uncaught(source, category, message, frames, *, truncated=False, output=b""):
        expected = record(category, message, frames, truncated=truncated)
        for flags in ([], ["--gc-stress"]):
            check([option, "--stats", *flags, "-p", source], output, code=1, error=expected, stats={})

    ref = "name is not defined"
    script = "<script>"
    # Both the implicit Get and the subsequent hook call suspend the
    # outer script at the full operator span.
    uncaught("0 instanceof {get [Symbol.hasInstance](){throw 22}}", "Uncaught", "22",
             [("<anonymous>", 41, 46, 1, 42), (script, 2, 12, 1, 3)])
    uncaught("0 instanceof {[Symbol.hasInstance](){throw 23}}", "Uncaught", "23",
             [("<anonymous>", 37, 42, 1, 38), (script, 2, 12, 1, 3)])
    # Construction suspends at the new keyword. A strict tail call
    # still drops the constructor's frame when the replacement throws.
    uncaught("function C(){missing}function make(){return new C()}make()", "ReferenceError", ref,
             [("C", 13, 20, 1, 14), ("make", 44, 47, 1, 45), (script, 56, 57, 1, 57)])
    uncaught("'use strict';function g(){missing}function F(){return g()}new F", "ReferenceError", ref,
             [("g", 26, 33, 1, 27), (script, 58, 61, 1, 59)])
    uncaught("function F(x=missing){}new F()", "ReferenceError", ref,
             [("F", 13, 20, 1, 14), (script, 23, 26, 1, 24)])
    # The method prints and throws only on explicit invocation.
    # Rendering an uncaught object must never call guest code.
    hook = "function box(...a){return a}function toString(){console.log(91);throw 92}"
    uncaught(hook + "throw box(toString)", "Uncaught", "[Array]", [(script, 73, 78, 1, 74)])
    uncaught(hook + "box(toString)[0]()", "Uncaught", "92",
             [("toString", 64, 69, 1, 65), (script, 89, 90, 1, 90)], output=b"91\n")
    named = hook + "let o=Object();o.toString=toString;"
    at = len(named)
    uncaught(named + "throw o", "Uncaught", "[Object]", [(script, at, at + 5, 1, at + 1)])
    call = at + len("o.toString")
    uncaught(named + "o.toString()", "Uncaught", "92",
             [("toString", 64, 69, 1, 65), (script, call, call + 1, 1, call + 1)], output=b"91\n")
    uncaught(source, "ReferenceError", ref, frames)
    uncaught("function fail(){throw 42}[{},,fail(),console.log(0)]", "Uncaught", "42",
             [("fail", 16, 21, 1, 17), (script, 34, 35, 1, 35)])
    uncaught("let a={get x(){throw 42}};({...a})", "Uncaught", "42",
             [("x", 15, 20, 1, 16), (script, 28, 31, 1, 29)])
    uncaught("({m(){missing}}).m()", "ReferenceError", ref,
             [("m", 6, 13, 1, 7), (script, 18, 19, 1, 19)])
    uncaught(r"({get \u0078(){throw 42}}).x", "Uncaught", "42",
             [("x", 15, 20, 1, 16), (script, 26, 27, 1, 27)])
    uncaught("({set x(v){throw v}}).x=42", "Uncaught", "42",
             [("x", 11, 16, 1, 12), (script, 21, 22, 1, 22)])
    uncaught("let f=(function 内(){\u2028'😃';missing});\r\nf()", "ReferenceError", ref,
             [("内", 32, 39, 2, 6), (script, 45, 46, 3, 2)])
    uncaught("let x = function() { throw 4 }; x()", "Uncaught", "4",
             [("<anonymous>", 21, 26, 1, 22), (script, 33, 34, 1, 34)])
    uncaught("function t1(t=missing){} t1()", "ReferenceError", ref,
             [("t1", 14, 21, 1, 15), (script, 27, 28, 1, 28)])
    uncaught("function pack(...a){return a}let a=pack(()=>{1n/0n});a[0]()", "RangeError",
             "BigInt division by zero", [("<arrow>", 47, 48, 1, 48), (script, 57, 58, 1, 58)])
    uncaught("function f(){null[2]=3}f()", "TypeError", "cannot set property of null or undefined",
             [("f", 17, 18, 1, 18), (script, 24, 25, 1, 25)])
    uncaught("try{null[1]=2}catch(e){throw e}", "TypeError", "cannot set property of null or undefined",
             [(script, 8, 9, 1, 9)])

    # The same store can suspend at the key or at the length conversion.
    # Preserve the correct caller span even when the guest method throws.
    for method, body, target, site in (
        ("toString", "throw 42", "a[k]=k", "["),
        ("valueOf", "if(++n===2)throw 42;return 2", "a['length']=k", "="),
    ):
        source = f"let k=Object(),n=0;k.{method}=()=>{{{body}}};function f(...a){{{target}}}f(1,2)"
        throw, caller, call = source.index("throw"), source.rindex(site), source.rindex("(")
        uncaught(source, "Uncaught", "42",
                 [("<arrow>", throw, throw + 5, 1, throw + 1), ("f", caller, caller + 1, 1, caller + 1),
                  (script, call, call + 1, 1, call + 1)])

    # The method can tail-call Function, losing its own frame before
    # parsing fails. The surviving caller still points at the assignment.
    source = "'use strict';function f(...a){let k=Object(); k.valueOf=()=>Function(')'); a.length=k}f(42)"
    caller, call = source.rindex("="), source.rindex("(")
    frames = [("<generated>", 24, 24, 3, 1), ("f", caller, caller + 1, 1, caller + 1),
              (script, call, call + 1, 1, call + 1)]
    check([option, "--gc-stress", "-p", source], code=1,
          error=record("SyntaxError", "expected expression", frames, label="<Function:1>",
                       sources=["<Function:1>", "<eval>", "<eval>"]))

    for operation, token, message in (
        ("delete Object.prototype", ".", "cannot delete non-configurable property"),
        ("delete Object?.prototype", "?.", "cannot delete non-configurable property"),
        ("Object.length?.()", "?.", "value is not callable"),
        ("delete null[0]", "[", "cannot delete property of null or undefined"),
        ("'x' in null", "in", "right operand of in is not an object"),
    ):
        source = "'use strict';try{" + operation + "}catch(e){throw e}"
        lo = source.index(token)
        uncaught(source, "TypeError", message, [(script, lo, lo + len(token), 1, lo + 1)])

    for operation in ("Object.length++", "++Object['length']", "Object.length+=1", "Object.name&&='x'"):
        source = "'use strict';try{" + operation + "}catch(e){throw e}"
        lo = source.index("Object") + len("Object")
        uncaught(source, "TypeError", "assignment to read-only property", [(script, lo, lo + 1, 1, lo + 1)])

    # VM errors retain their creation sites. A new throw of a caught
    # primitive has its own stack. A normal cleanup loses neither trace.
    uncaught("function f(){missing}try{f()}catch(e){throw e}", "ReferenceError", ref,
             [("f", 13, 20, 1, 14), (script, 26, 27, 1, 27)])
    uncaught("function f(){throw 3}try{f()}catch(e){throw e}", "Uncaught", "3", [(script, 38, 43, 1, 39)])
    uncaught("let f=()=>{throw 'ok'};function g(){try{f()}finally{try{other}catch{}}}g()", "Uncaught", "ok",
             [("<arrow>", 11, 16, 1, 12), ("g", 41, 42, 1, 42), (script, 72, 73, 1, 73)])
    uncaught("function f(){missing}function g(){try{f()}finally{0()}}g()", "TypeError", "value is not callable",
             [("g", 51, 52, 1, 52), (script, 56, 57, 1, 57)])
    uncaught("try{missing}finally{try{missing}catch{}}", "ReferenceError", ref, [(script, 4, 11, 1, 5)])
    uncaught("function f(){throw 3}function g(){try{f()}finally{throw 4}}g()", "Uncaught", "4",
             [("g", 50, 55, 1, 51), (script, 60, 61, 1, 61)])
    uncaught("console.log(1);function h(){throw h}h()", "Uncaught", "[Function]",
             [("h", 28, 33, 1, 29), (script, 37, 38, 1, 38)], output=b"1\n")
    uncaught(r"""throw '雪\n\t\0\x1b\x7f"\\'""", "Uncaught", '雪\n\t\0\x1b\x7f"\\', [(script, 0, 5, 1, 1)])

    uncaught(r"throw '\\n'", "Uncaught", r"\n", [(script, 0, 5, 1, 1)])
    for name, display in ((r"\u0066", "f"), ("a" * 128, "a" * 128), ("a" * 129, "<long name>")):
        source = "function " + name + "(){missing}" + name + "()"
        lo = source.index("missing")
        call = source.rindex("(")
        uncaught(source, "ReferenceError", ref, [(display, lo, lo + 7, 1, lo + 1), (script, call, call + 1, 1, call + 1)])

    for depth in (0, 14, 15, 255):
        source = f"function f(n){{if(n)return f(n-1);throw 42}}f({depth})"
        frames = [("f", 33, 38, 1, 34)] + [("f", 27, 28, 1, 28)] * depth
        frames.append((script, source.rindex("("), source.rindex("(") + 1, 1, source.rindex("(") + 1))
        uncaught(source, "Uncaught", "42", frames[:16], truncated=len(frames) > 16)
    source = "function f(n){if(n)return f(n-1);missing}try{f(40)}catch(e){throw e}"
    uncaught(source, "ReferenceError", ref, [("f", 33, 40, 1, 34)] + [("f", 27, 28, 1, 28)] * 15,
             truncated=True)

    # Validation and argument failures precede replacement. Only the
    # surviving callers contribute to the stack once entry succeeds.
    uncaught("'use strict';function f(){return 1()}f()", "TypeError", "value is not callable",
             [("f", 34, 35, 1, 35), (script, 38, 39, 1, 39)])
    uncaught("'use strict';function f(){return g(missing)}function g(){}f()", "ReferenceError", ref,
             [("f", 35, 42, 1, 36), (script, 59, 60, 1, 60)])
    uncaught("'use strict';function f(n){return n?f(n-1):bad()}function bad(){missing}f(500)",
             "ReferenceError", ref, [("bad", 64, 71, 1, 65), (script, 73, 74, 1, 74)])
    uncaught("'use strict';function g(){missing}function f(){try{return g()}finally{}}f()",
             "ReferenceError", ref, [("g", 26, 33, 1, 27), ("f", 59, 60, 1, 60), (script, 73, 74, 1, 74)])
    uncaught("'use strict';function g(){missing}function f(){try{throw 9}finally{return g()}}f()",
             "ReferenceError", ref, [("g", 26, 33, 1, 27), (script, 80, 81, 1, 81)])

    # Conversion runs after any tail replacement. A thrown value must
    # report the method and the surviving call site, with no generated frame.
    uncaught("let a=Object();a.toString=function fmt(){throw 7};function make(){return new Function(a)}make()",
             "Uncaught", "7", [("fmt", 41, 46, 1, 42), ("make", 73, 76, 1, 74), (script, 93, 94, 1, 94)])
    uncaught("'use strict';let a=Object();a.toString=function fmt(){throw 7};function make(){return Function(a)}make()",
             "Uncaught", "7", [("fmt", 54, 59, 1, 55), (script, 102, 103, 1, 103)])
    source = "let a=Object();a.toString=()=>eval(\"'return }'\");Function(a)"
    frames = [("<generated>", 31, 31, 3, 8), (script, 57, 58, 1, 58)]
    check([option, "--gc-stress", "-p", source], code=1,
          error=record("SyntaxError", "unexpected '}'", frames, label="<Function:2>", sources=["<Function:2>", "<eval>"]))

    # Generated positions count UTF-16 units, entry positions count bytes.
    # Each frame gets its own label if any source differs from the entry.
    dynamic = "<Function:1>"
    for source, message, location, call in (
        ('Function("/*","*/ ) {")', "unterminated block comment", (19, 1, 20), 8),
        ('Function("a","return }")', "unexpected '}'", (32, 3, 8), 8),
        ('try{Function(")")}catch(e){eval("0");throw e}', "expected expression", (24, 3, 1), 12),
    ):
        offset, line, col = location
        frames = [("<generated>", offset, offset, line, col), (script, call, call + 1, 1, call + 1)]
        check([option, "--gc-stress", "-p", source], code=1,
              error=record("SyntaxError", message, frames, label=dynamic, sources=[dynamic, "<eval>"]))
    source = 'let f=Function("x","\'🌍\';return eval(x)");f("missing")'
    frames = [("<generated>", 0, 7, 1, 1), ("anonymous", 41, 42, 3, 17), (script, 45, 46, 1, 44)]
    check([option, "--gc-stress", "-p", source], code=1,
          error=record("ReferenceError", ref, frames, label="<eval:2>", sources=["<eval:2>", dynamic, "<eval>"]))

    generated = "<eval:1>"
    # A direct eval keeps f. Indirect eval drops it before entering
    # the new script, even when the compiler reports a syntax error.
    for call, rest in (
        ('eval("missing")', [("f", 37, 38, 1, 38), (script, 50, 51, 1, 51)]),
        ('(0,eval)("missing")', [(script, 54, 55, 1, 55)]),
    ):
        frames = [("<generated>", 0, 7, 1, 1), *rest]
        check([option, "--gc-stress", "-p", "'use strict';function f(){return " + call + "}f()"], code=1,
              error=record("ReferenceError", ref, frames, label=generated, sources=[generated] + ["<eval>"] * len(rest)))
    source = """'use strict';function f(){return g()}let g=Function("'use strict';return (0,eval)(')')");f()"""
    frames = [("<generated>", 0, 0, 1, 1), (script, 90, 91, 1, 91)]
    check([option, "--gc-stress", "-p", source], code=1,
          error=record("SyntaxError", "expected expression", frames, label="<eval:2>", sources=["<eval:2>", "<eval>"]))

    frames = [("<generated>", 4, 4, 1, 5), ("f", 25, 26, 1, 26), (script, 36, 37, 1, 37)]
    check([option, "--gc-stress", "-p", 'function f(){let x=3;eval("var x")}f()'], code=1,
          error=record("SyntaxError", "eval declaration conflicts with lexical binding", frames,
                       label=generated, sources=[generated, "<eval>", "<eval>"]))
    file = work / "entry.js"
    file.write_text(r"""function f(){return eval("'🌍';\r\n)")}f()""", encoding="utf-8")
    frames = [("<generated>", 7, 7, 2, 1), ("f", 24, 25, 1, 25), (script, 42, 43, 1, 41)]
    check([option, "--gc-stress", file.name], code=1,
          error=record("SyntaxError", "expected expression", frames, label=generated,
                       sources=[generated, file.name, file.name]))
    source = """let f=eval("(function 内(){'😃';1n+1})");eval('1');f()"""
    frames = [("内", 21, 22, 1, 22), (script, 55, 56, 1, 52)]
    check([option, "--gc-stress", "-p", source], code=1,
          error=record("TypeError", "cannot mix BigInt and Number", frames, label=generated,
                       sources=[generated, "<eval>"]))
    frames = [("<generated>", 0, 5, 1, 1), (script, 26, 27, 1, 27)]
    check([option, "-"], code=1, data=b'try{eval(")")}catch{};eval("throw 7")',
          error=record("Uncaught", "7", frames, label="<eval:2>", sources=["<eval:2>", "<stdin>"]))
    frames = [("bad", 15, 22, 1, 16), ("<arrow>", 5, 6, 1, 6), (script, 39, 40, 1, 40)]
    check([option, "-p", 'function bad(){missing}eval("(f=>f())")(bad)'], code=1,
          error=record("ReferenceError", ref, frames, sources=["<eval>", generated, "<eval>"]))
    frames = [("<generated>", 2, 3, 1, 3), (script, 8, 9, 1, 9)]
    check([option, "-p", 'try{eval("1n+2")}catch(e){eval("3"); throw e}'], code=1,
          error=record("TypeError", "cannot mix BigInt and Number", frames, label=generated,
                       sources=[generated, "<eval>"]))
    uncaught('try{eval(")")}catch{};missing', "ReferenceError", ref, [(script, 22, 29, 1, 23)])

    # Source decoding and pre-execution checks have locations, never
    # synthetic guest frames. A host refusal during display has no residual throw.
    check([option, "-"], code=3, data=b"a\n\xff",
          error=record("InputOutputError", "invalid UTF-8", [], phase="decode", code=3,
                       label="<stdin>", point=(2, 2, 1)))
    check([option, "--check", "-"], code=1, data=b"1+",
          error=record("SyntaxError", "expected expression", [], phase="parse", label="<stdin>", point=(2, 1, 3)))
    check([option, "-p", "function undefined(){}"], code=1,
          error=record("TypeError", "restricted global function", [], phase="compile", point=(9, 1, 10)))
    check([option, "-p", "for(let x of xs){}"], code=4,
          error=record("Unsupported", "unsupported statement", [], phase="compile", code=4, point=(0, 1, 1)))
    check([option, "--work-limit", "4", "-p", "throw 7"], code=6,
          error=record("LimitError", "work limit exceeded", [], code=6, point=(0, 1, 1)))
    check([option, "--gc-stress", "--stats", "--heap-bytes", "438", "-p", "try{missing}catch(e){e}"],
          code=6, error=record("LimitError", "heap byte limit exceeded", [], code=6, point=(12, 1, 13)), stats={})
    for name, label in (('雪\n".js', '雪\n".js'), ("bad\udcff.js", "bad\ufffd.js")):
        (work / name).write_text("throw this", encoding="utf-8")
        check([option, name], code=1, error=record("Uncaught", "[globalThis]", [(script, 0, 5, 1, 1)], label=label))
