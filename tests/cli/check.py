"""Black-box script contract. No JavaScript runtime is needed to run the suite."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from arguments import check_arguments
from arrows import check_arrows
from boxing import check_boxing
from branches import check_branches
from console import check_console
from constructors import check_constructors
from control import check_control
from conversion import check_conversion
from delete_names import check_delete_names
from diagnostics import check_diagnostics
from eval_calls import check_eval
from exceptions import check_exceptions
from finalizers import check_finalizers
from function_apply import check_function_apply
from function_bind import check_function_bind
from function_call import check_function_call
from functions import check_functions
from limits import check_demo, check_limits
from arrays import check_arrays
from iterators import check_iterators
from literals import check_literals
from members import check_members
from object_queries import check_object_queries
from prototype_reads import check_prototype_reads
from prototype_changes import check_prototype_changes
from own_descriptors import check_own_descriptors
from bulk_descriptors import check_bulk_descriptors
from define_property import check_define_property
from define_properties import check_define_properties
from reflect_access import check_reflect_access
from enumeration import check_enumeration
from object_prototype import check_object_prototype
from integrity import check_integrity
from object_iterables import check_object_iterables
from reflect_calls import check_reflect_calls
from script_properties import check_script_properties
from global_builtins import check_global_builtins
from call_spread import check_call_spread
from for_of import check_for_of
from for_in import check_for_in
from destructuring import check_destructuring
from optional import check_optional
from parameters import check_parameters
from receivers import check_receivers
from references import check_references
from rest import check_rest
from symbols import check_symbols
from tail_calls import check_tail_calls
from trace_model import check_model
from tracing import check_traces
from with_scope import check_with

binary = Path(sys.argv[1]).resolve()
example = Path("examples/first.js").resolve()
checks = 0


def check(args, output=b"", code=0, error=b"", data=b"", stats=None):
    global checks
    run = subprocess.run([binary, *args], cwd=work, input=data, capture_output=True, timeout=5)
    stderr = run.stderr
    counters = None
    if stats is not None:
        fields = {"work", "instructions", "peakBytes", "requests", "retries", "collections", "liveAfterGC"}
        if not stderr.endswith(b"\n"):
            raise AssertionError(("missing stats", args, run))
        prefix, sep, record = stderr[:-1].rpartition(b"\n")
        stderr = prefix + sep
        counters = json.loads(record)
        if (counters.keys() != fields or any(type(v) is not int or v < 0 for v in counters.values())
                or counters["liveAfterGC"] or counters["instructions"] > counters["work"]
                or any(counters[k] != v for k, v in stats.items())):
            raise AssertionError((args, stats, counters))
    actual = (run.returncode, run.stdout, stderr)
    expected = (code, output, error)
    if actual != expected:
        raise AssertionError(f"{str(args)[:200]}: expected {expected!r}, got {actual!r}")
    checks += 1
    return counters


def fail(source, col, reason, code=1, category="SyntaxError", output=b""):
    error = f"<eval>:1:{col}: {category}: {reason}\n".encode()
    check(["-p", source], output, code, error)


with tempfile.TemporaryDirectory(dir="build") as directory:
    work = Path(directory).resolve()
    check_traces(check, binary, work)
    check_model(binary, work)
    check_with(check, fail)
    check_tail_calls(check, fail)
    check_diagnostics(check, fail, work)
    check_finalizers(check, fail)
    check_exceptions(check, fail)
    check_eval(check, fail)
    check_arrows(check, fail)
    check_receivers(check, fail)
    check_symbols(check, fail)
    check_members(check, fail)
    check_literals(check, fail)
    check_arrays(check, fail)
    check_iterators(check, fail)
    check_boxing(check, fail)
    check_optional(check, fail)
    check_delete_names(check, fail)
    check_arguments(check, fail)
    check_functions(check, fail)
    check_function_call(check, fail)
    check_function_apply(check, fail)
    check_function_bind(check, fail)
    check_object_queries(check, fail)
    check_prototype_reads(check, fail)
    check_prototype_changes(check, fail)
    check_own_descriptors(check, fail)
    check_bulk_descriptors(check, fail)
    check_define_property(check, fail)
    check_define_properties(check, fail)
    check_reflect_access(check, fail)
    check_enumeration(check, fail)
    check_object_prototype(check, fail)
    check_integrity(check, fail)
    check_reflect_calls(check, fail)
    check_script_properties(check, fail)
    check_global_builtins(check, fail)
    check_call_spread(check, fail)
    check_for_of(check, fail)
    check_for_in(check, fail)
    check_destructuring(check, fail)
    check_object_iterables(check, fail)
    check_console(check, fail)
    check_conversion(check, fail)
    check_constructors(check, fail)
    check_parameters(check, fail)
    check_rest(check, fail)
    check_control(check, fail)
    check_branches(check, fail)
    check_references(check, fail)
    check_limits(check)
    (work / "--stats").write_bytes(b"console.log(42)")
    check(["--", "--stats"], b"42\n")
    usage = b"npkjs: expected -e SOURCE, -p SOURCE, --check FILE, FILE or -\n"
    for args in ([], ["-e"], ["-p"], ["--"], ["--check"], ["--unknown"]):
        check(args, code=2, error=usage)
    check(["--version"], b"npkjs 0.1.0-dev\n")
    with subprocess.Popen([binary, "--help"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, cwd=work) as proc:
        try:
            status = proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise
        if status or not proc.stdout.read().startswith(b"Usage: npkjs ") or proc.stderr.read():
            raise AssertionError("help failed with stdin held open")
    check(["missing.js"], code=3, error=b"npkjs: cannot open missing.js\n")
    check(["."], code=3, error=b"npkjs: cannot read source\n")
    check(["missing\nfile"], code=3, error=b"npkjs: cannot open missing\\x0afile\n")
    (work / "-file name.js").write_bytes(b"console.log(123)")
    check(["--", "-file name.js", "--version"], b"123\n")
    check(["--check", "-file name.js"])
    check(["--check", "-"], data=b"console.log(2147483647 + 1)")
    check(["--check", "-"], code=1, data=b"1+", error=b"<stdin>:1:3: SyntaxError: expected expression\n")
    # ASI applies after complete statements. A continuation still wins.
    check(["-p", "1\n2\nconsole.log(3)\n4"], b"3\n4\n")
    check(["-p", "console.log(1)/*\n*/console.log(2)\n3\n+4"], b"1\n2\n7\n")
    check(["-p", "1\n(2)"], code=1, error=b"<eval>:2:1: TypeError: value is not callable\n")
    for gap in ("\n", "\r", "\r\n", "\u2028", "\u2029", "/*\n*/"):
        check(["--check", "-"], data=f"function f(){{return{gap}42}}".encode())
        col = 3 if gap.startswith("/*") else 1
        check(["--check", "-"], data=f"throw{gap}x".encode(), code=1,
              error=f"<stdin>:2:{col}: SyntaxError: line break after throw\n".encode())
        for header in (f"for(x{gap}y;z);", f"for(x;y{gap}z);"):
            check(["--check", "-"], data=header.encode(), code=1,
                  error=f"<stdin>:2:{col}: SyntaxError: expected ';' in for header\n".encode())
    check(["--check", "-"], data=b"throw\n/x/", code=1,
          error=b"<stdin>:2:1: SyntaxError: line break after throw\n")
    for source in (b"var x\n/r/", b"let x\n/=r/", b"{}\n/r/"):
        check(["--check", "-"], data=source, code=4,
              error=b"<stdin>:2:1: Unsupported: unsupported token\n")
    for source in ("{}", "{1\n2}", "let x; const y=0, z=y; var a, b=1", "if(x)if(y)f();else g()",
                   "a:b:for(;;){while(x){continue a}break b}", "out:{break out}", "x:;x:;",
                   "while(x){break\nmissing}", "do ; while(x) y()", "for(const x of xs){}",
                   "for(let i=0;i<n;i++) if(i)continue", "for(x in a,b);", "for(x of (a,b));",
                   "for(let i=(x in y);i in z;i++);", "for(a=x?b in c:d;;);",
                   "switch(x){case 1:case 2:break; default: debugger}", "try{}catch{}",
                   "try{throw e} catch(e){f(e)} finally {g()}", "function f(a,a){return 0}",
                   "function f(a,b,){'use strict';return a+b}", "function f(){'use strict'} with(x){}",
                   r"function f(){'use\x20strict';with(x){}}", "{'use strict'; with(x){}}",
                   "let a;{let a} function f(){var a}", "function f(a){var a; return a}"):
        check(["--check", "-"], data=source.encode())
    fail("throw;", 6, "expected expression")
    fail("return 0", 1, "return outside function")
    fail("continue", 1, "continue outside loop")
    fail("break", 1, "break outside loop or switch")
    fail("a: a: while (true) break a", 4, "duplicate label")
    fail(r"a: \u0061: ;", 4, "duplicate label")
    fail("x:{while(1)continue x}", 21, "continue label must name a loop")
    fail("x: foo(); break x;", 17, "unknown label")
    fail("for (i=0 i<3; i++) x", 10, "expected ';' in for header")
    fail("for(let x=1 of xs);", 13, "expected one uninitialized loop binding")
    fail("for (x = 0 in y);", 12, "invalid assignment target")
    fail("if(x)else y", 6, "unexpected statement clause")
    fail("if(x) y else z", 9, "expected ';' between statements")
    fail("loop: while (x) { function f(){ break loop } }", 39, "unknown label")
    fail("for(;;){function f(){continue}}", 22, "continue outside loop")
    fail("switch(x){default: default:}", 20, "duplicate default clause")
    fail("try{}", 6, "expected catch or finally")
    fail("'use strict'; with(x)y", 15, "with in strict mode")
    fail("function f(eval){'use strict'}", 12, "invalid binding in strict mode")
    fail(r"function f(){'\1';'use strict'}", 15, "legacy escape in strict mode")
    fail("const x", 7, "missing const initializer")
    fail("if(false){const bad;}", 17, "missing const initializer")
    # Check declaration instantiation before any preceding effects can run.
    for prefix, suffix in (("var x; let ", "x"), ("let x; function ", "x(){}"),
                           ("if(false){{var x;}} const ", "x=1"),
                           ("function f(){return; let x; var ", "x;}"),
                           ("function f(a){if(false){var x;} let ", "x;}"),
                           ("function f(a){const ", r"\u0061=1}"),
                           ("{function f(){} let ", "f;}"),
                           ("switch(0){case 1: var x; case 2: let ", "x;}")):
        prefix = "console.log(1); " + prefix
        fail(prefix + suffix, len(prefix) + 1, "duplicate binding")
    for source in ("var x; {let x; {let x;}}", "{let x} var x", "let x; function f(){var x}",
                   "function f(a,a){var a; function a(){} }", "function a(){} var a; function a(){}",
                   "for(const x of xs){let x;}", r"let \u{10400}; {let 𐐀;}", "{let a;}{const a=1}"):
        check(["--check", "-"], data=source.encode())
    for source, col in (("let a;{var a}", 12), ("if(false){let a;let a}", 21),
                        (r"let a;const \u0061=2", 13), ("function f(a){let a}", 19),
                        ("function f(a,a){'use strict'}", 14), ("try{}catch(x){var x}", 19),
                        ("for(let x of xs){var x}", 22), ("switch(x){case 1:let y;default:let y}", 36)):
        fail(source, col, "duplicate binding")
    fail("({x=1})", 4, "invalid shorthand initializer")
    check(["--check", "-"], data=b"({x=1}=obj)")
    fail("({x=1}=obj)", 8, "name is not defined", 1, "ReferenceError")
    check(["--check", "-"], data=b"for ({a} of xs);")
    fail("for ({a} of xs);", 6, "unsupported destructuring loop target", 4, "Unsupported")
    check(["--check", "-"], data=b"for (let [a,b] of xs){}")
    fail("for (let [a,b] of xs){}", 6, "unsupported destructuring loop target", 4, "Unsupported")
    fail("function f(x=){}", 14, "expected expression")
    fail("async function f(){}", 1, "unsupported async function", 4, "Unsupported")
    fail("function* f(){}", 1, "unsupported generator", 4, "Unsupported")
    fail("async x => x", 1, "unsupported async function", 4, "Unsupported")
    check(["-p", "() => x"], b"[Function]\n")
    fail("x = async function(){}", 5, "unsupported async function", 4, "Unsupported")
    fail("for (let.x of xs);", 6, "invalid for-of target")
    check(["--check", "-"], data=b"if(x) let\ny=1")
    check(["-p", "console.log(7); {console.log(9)}"], b"7\n9\nundefined\n")
    check(["-p", "console.log(7); let x=3"], b"7\nundefined\n")
    check(["-p", "console.log(7); if(false) console.log(9)"], b"7\nundefined\n")
    check(["-p", "console.log(7); a:;"], b"7\nundefined\n")
    for stmt in ("debugger",):
        fail("console.log(7); " + stmt, 17, "unsupported statement", 4, "Unsupported")
    for start, stop in (("{", "}"), ("if(x)", ""), ("function f(){", "}"), ("while(1)", "")):
        check(["--check", "-"], data=(start * 128 + ";" + stop * 128).encode())
        fail(start * 129 + ";" + stop * 129, len(start) * 129 + 1,
             "statement nesting exceeds 128", 6, "LimitError")
    check(["--check", "-"], data=b"var x;\n" * 10000)
    names = "let " + ",".join(f"entry{i}" for i in range(4096)) + ";"
    check(["--check", "-"], data=names.encode())
    check(["--check", "-"], data=(names + "{var entry4095}").encode(), code=1,
          error=f"<stdin>:1:{len(names) + 6}: SyntaxError: duplicate binding\n".encode())
    check(["-e", ""])
    check(["-p", "\ufeff1\ufeff+\u00a02"], b"3\n")
    check(["-p", "#! /usr/bin/env npkjs\r\n1+2"], b"3\n")
    check(["-p", "#! empty"], b"undefined\n")
    check(["-p", "1 + /* x /* */ 2 // trailing"], b"3\n")
    check(["-p", "console/*comment*/.log(3)"], b"3\nundefined\n")
    check(["-e", r"\u0063onsole.l\u{6F}g(42)"], b"42\n")
    check(["-e", r"con\u{000000000073}ole.\u006cog(7)"], b"7\n")
    for name in ("π", "𐐀", "a\u0301", "A\u200c\u200d", "$_", "async", "await", "yield",
                 r"\u{10400}", r"_\u200D", r"consol\u0065X", r"\u0061wait"):
        fail(name, 1, "name is not defined", 1, "ReferenceError")
    for name in (r"#\u0069f", "#π"):
        fail(name, 1, "unsupported token", 4, "Unsupported")
    for name in ("\u200c", "\u200d", "\u0301", "🌍", "#", "#0", "#\u200c"):
        fail(name, 1, "invalid identifier start")
    fail("𐐀🌐", 3, "invalid identifier start")
    fail("console.foo🌐", 12, "invalid identifier start")
    for invalid in ("\\", r"\x41", r"\u", r"\u00FG", r"\u{}", r"\u{42", r"\u{110000}",
                    r"\u{FFFFFFFFFFFFFFFFFFFF}", r"\uD801\uDC00", r"\u{dfff}", r"\u200C", r"\u0030"):
        fail(invalid, 1, "invalid identifier escape")
    fail(r"a\u{2d}", 2, "invalid identifier escape")
    fail(r"#\u{30}", 2, "invalid identifier escape")
    fail(r"console.log(1); \u0069f", 17, "escaped reserved word")
    check(["-p", r"console.\u0069f"], b"undefined\n")
    fail("1 + /* unterminated", 5, "unterminated block comment")
    fail("/unterminated", 1, "unterminated regular expression")
    fail("console.log(1); /[/", 17, "unterminated regular expression")
    fail("1 + /a\\\nb/", 5, "unterminated regular expression")
    fail("1 + /a\u2028b/", 5, "unterminated regular expression")
    fail("console.log(/", 13, "unterminated regular expression")
    fail("(`unfinished", 2, "unterminated template literal")
    for source in ("/x/gi", "/[/]/", r"/a\/b/", "/=x/"):
        fail(source, 1, "unsupported token", 4, "Unsupported")
    for source in ("''", '""', r"'a\'b'", r'"a\"b"', r"'\x00\uD800\u{1f30d}\uDFFF'",
                   "'a\u2028b\u2029'", r"'\0\07\377\400\8\9'", "`text`", "`a${1 + 2}b`",
                   "`a${`b${2}c`}d${3}e`", "`${(1+2)*3}${console.log(4)}`", "`${x}`",
                   r"tag`\xZ${1}\u{110000}${2}\8`", r"tag`ok${tag`\9`}tail`"):
        check(["--check", "-"], data=source.encode())
    for line in ("\n", "\r", "\r\n", "\u2028", "\u2029"):
        check(["--check", "-"], data=("'a\\" + line + "b'").encode())
        check(["--check", "-"], data=("`a" + line + "b`").encode())
    for source in (r"'\x0'", r'"\u12g0"', r"'\u{}'", r"'\u{110000}'"):
        fail(source, 2, "invalid string escape")
    for escape in (r"\x", r"\u0", r"\u{}", r"\u{110000}", r"\01", r"\08", r"\7", r"\8", r"\9"):
        check(["--check", "-"], data=("tag`" + escape + "`").encode())
        fail("`" + escape + "`", 2, "invalid template escape")
    fail("`${1}\\x`", 6, "invalid template escape")
    fail("tag`${`\\8`}`", 8, "invalid template escape")
    fail("`${}`", 4, "expected expression")
    fail("`${1", 5, "expected '}' in template")
    fail("`${1}abc", 5, "unterminated template literal")
    for source in ("'a\nb'", "'\r'", '"x', "'\\", r"'a\'"):
        fail(source, 1, "unterminated string literal")
    check(["-p", "console.log(1); 'x'"], b"1\nx\n")
    check(["-p", "''"], b"\n")
    check(["-p", '"use strict"; "OK"'], b"OK\n")
    check(["-p", r"'\x00\b\t\v\f\n\r\0'"], b"\x00\b\t\v\f\n\r\x00\n")
    check(["-p", r"'\07\377\9'"], b"\x07\xc3\xbf9\n")
    check(["-p", "'a\\\r\nb'"], b"ab\n")
    check(["-p", "`a\r\nb\rc\\n`"], b"a\nb\nc\n\n")
    check(["-p", r"`\${x}`"], b"${x}\n")
    check(["-p", r"'\ud83c' + '\udf0d'"], "🌍\n".encode())
    check(["-p", r"'\ud800' + '\0' + '\udfff'"], "�\0�\n".encode())
    check(["-p", r"'\udfff\ud800\ud800\udfff'"], "��\U000103ff\n".encode())
    check(["-"], b"a\0b\n", data=b"console.log('a\0b')")
    check(["-e", "console.log('α' + `β` + 'γ')"], "αβγ\n".encode())
    check(["-p", "'v=' + -0 + ',' + (0/0) + ',' + (1/-0)"], b"v=0,NaN,-Infinity\n")
    check(["-p", "1 + 2 + 'x' + 3 + 4"], b"3x34\n")
    check(["-p", "'x' + (1+2)"], b"x3\n")
    check(["-p", "console.log('before') + '!'"], b"before\nundefined!\n")
    check(["-p", "'seen ' + console.log('first')"], b"first\nseen undefined\n")
    # Over 72 MiB of intermediate UTF-16 data. The computed prefix lives
    # below the accumulator on the stack. Only the pool retains the suffix.
    chain = "+".join(["'x'"] * 8700)
    check(["-p", f"('L'+1)+({chain})+'R'"], b"L1" + b"x" * 8700 + b"R\n")
    check(["-p", "console.log(1); +('2')"], b'1\n2\n')
    check(["-p", "Symbol.keyFor(Symbol.for('k'))"], b"k\n")
    check(["-p", "console.log(1); Symbol('x')"], b"1\nSymbol(x)\n")
    check(["-p", "console.log(1); ('x'+3)*2"], b'1\nNaN\n')
    check(["-p", "'a' + 1n"], b'a1\n')
    fail("console.log('ignored'); x", 25, "name is not defined", 1, "ReferenceError", b"ignored\n")
    fail("'f'`x`", 4, "unsupported template literal", 4, "Unsupported")
    # Compare every code unit at the output boundary, including isolated
    # surrogates, U+0000 and the adjacent pair across DBFF/DC00.
    escaped = "".join(f"\\u{i:04x}" for i in range(65536)).encode()
    units = b"".join(i.to_bytes(2, "little") for i in range(65536))
    rendered = units.decode("utf-16-le", errors="replace").encode()
    check(["-"], rendered + b"\n", data=b"console.log('" + escaped + b"')")
    full = b"z" * (1048576 - len(b"console.log('')"))
    check(["-"], full + b"\n", data=b"console.log('" + full + b"')")
    fail("`a${1}b`", 1, "unsupported template literal", 4, "Unsupported")
    fail("console.log(1); '\\xZ'", 18, "invalid string escape")
    fail(r"'use strict';'\07'", 15, "legacy escape in strict mode")
    fail(r"'\1';'use strict'", 2, "legacy escape in strict mode")
    fail(r'"use strict"; "\8"', 16, "legacy escape in strict mode")
    fail("'use strict'; 077", 15, "legacy number in strict mode")
    fail("'use strict'; 08.5", 15, "legacy number in strict mode")
    fail(r"'use strict';p\u0075blic", 14, "reserved identifier in strict mode")
    for source in (r"'use\x20strict';'\07'", r"('use strict');'\1'", r";'use strict';01",
                   r"'ok';;'use strict';08", r"`use strict`;'\9'", r"'use strict';'\0'"):
        check(["--check", "-"], data=source.encode())
    check(["--check", "-"], data=b"'a\0b'")
    check(["--check", "-"], data=b"`${" * 128 + b"1" + b"}`" * 128)
    fail("`${" * 129 + "1" + "}`" * 129, 388, "expression nesting exceeds 128", 6, "LimitError")
    check(["-p", "1,2"], b"2\n")
    check(["--check", "-"], data=b"1,2")
    check(["--check", "-"], data=b"1?.x")
    check(["-p", "1?.x"], b"undefined\n")
    for source, expected in (("1&&2", 2), ("1||2", 1), ("1??2", 1), ("1?2:3", 2)):
        check(["--check", "-"], data=source.encode())
        check(["-p", source], f"{expected}\n".encode())
    for source in ("1?.2:3", "1..x", "a /= b", "a in b instanceof c", "a[b,c] <<= d",
                   "x = y += z **= 3", "a ? b = c : d = e", "(-x) ** 2 ** -3", "++x ** y--",
                   "void ~typeof !x", "delete obj?.key", "this.default", "x?.if", r"o.\u0069f",
                   "true && (false ?? null)", "(a || b) ?? (c && d)", "a ?? b ?? c",
                   "(x)++", "((x)) = y", "(x?.y)[k]++", "(x?.y).z ||= 3", "a().k = v",
                   "f(x, ...args, y,)", "f?.(...args)", "new new F", "new A.b(1).c(...d)",
                   "new (a?.b)(x)", "new A()?.b", "new A`x`(1)", "(x?.y)`ok`",
                   "a?.[f(x,y)]?.().b", "o.f`x${z?.(1) ? a.b : c[d]}`", "[,,1, ...xs,]",
                   "({a, 0: true, [x]: 1, ...y, default: false,})", "`a${{x:1}.x}b`",
                   "({__proto__, __proto__:null, ['__proto__']:1})", "'use strict'; obj.eval++"):
        check(["--check", "-"], data=source.encode())
    for op in "= += -= *= /= %= **= <<= >>= >>>= &= |= ^= &&= ||= ??=".split():
        check(["--check", "-"], data=f"a.b {op} c".encode())
        fail(f"1{op}2", 2, "invalid assignment target")
    for source, col in (("1++2", 2), ("1--2", 2), ("x+y=1", 4), ("++(x+y)", 1), ("a?.b++", 5),
                        ("(a?.b)=x", 7), ("a?.b().c=x", 9), ("(a,b)=x", 6), ("this++", 5),
                        ("f()=x", 4), ("--f()", 1), ("a?.[x] ||= 2", 8), ("(x++)++", 6)):
        fail(source, col, "invalid assignment target")
    for source in ("-2**2", "!x**y", "typeof x**2", "a**-b**c", "void f() ** 2"):
        fail(source, source.rindex("**") + 1, "parenthesize unary operand before '**'")
    for source in ("a??b||c", "a??b&&c", "a||b??c", "a&&b??c"):
        fail(source, 5, "parenthesize '??' mixed with '&&' or '||'")
    fail("new a?.b()", 6, "optional chain cannot be a constructor")
    fail("new a?.()", 6, "optional chain cannot be a constructor")
    fail("a?.b.c`x`", 7, "optional chain cannot tag a template")
    fail("a?.", 4, "expected property name")
    fail("f(...,)", 6, "expected expression")
    fail("f(,x)", 3, "expected expression")
    fail("f(x, ...)", 9, "expected expression")
    fail("a?b,c:d", 4, "expected ':'")
    fail("a[x", 4, "expected ']'")
    fail("({if})", 3, "invalid shorthand property")
    fail("({a b})", 5, "expected ':'")
    fail("x + in", 5, "expected expression")
    fail("new typeof x", 5, "expected expression")
    check(["--check", "-"], data=b"({get x(){},set x(v){},f(){return 1}})")
    check(["--check", "-"], data=b"({x} = obj)")
    fail("({x} = obj)", 8, "name is not defined", 1, "ReferenceError")
    check(["--check", "-"], data=b"[x] = xs")
    fail("[x] = xs", 7, "name is not defined", 1, "ReferenceError")
    fail(r"({__proto__:null, '__pr\x6fto__':1})", 19, "duplicate __proto__ property")
    fail("'use strict'; (eval)++", 16, "restricted target in strict mode")
    fail(r"'use strict'; \u0061rguments = 1", 15, "restricted target in strict mode")
    fail("'use strict'; delete ((x))", 15, "cannot delete a name in strict mode")
    check(["-p", "(x/*\n*/++)"], code=1, error=b"<eval>:2:3: SyntaxError: expected ')'\n")
    check(["-p", "(1);(console.log((2),));((3))"], b"2\n3\n")
    fail("console.log(7); console.log(`a${1}`)", 29, "unsupported template literal", 4, "Unsupported")
    fail("console.log(7); new console.log(2)", 17, "value is not a constructor", 1, "TypeError", b"7\n")
    check(["-p", "console.log(7); 1**2"], b'7\n1\n')
    fail("console.log(7); a?.x=1", 21, "invalid assignment target")
    for start, stop in (("new ", ""), ("x**", ""), ("x=", ""), ("x?", ":y"),
                        ("f(", ")"), ("o[", "]"), ("[", "]")):
        check(["--check", "-"], data=(start * 128 + "x" + stop * 128).encode())
        fail(start * 129 + "x" + stop * 129, len(start) * 129 + 1,
             "expression nesting exceeds 128", 6, "LimitError")
    # The first arm exceeds the limit before entering the last alternative.
    check(["--check", "-"], data=b"a?b:" * 128 + b"x")
    fail("a?b:" * 129 + "x", 515, "expression nesting exceeds 128", 6, "LimitError")
    check(["--check", "-"], data=b"({x:" * 64 + b"1" + b"})" * 64)
    fail("({x:" * 65 + "1" + "})" * 65, 258, "expression nesting exceeds 128", 6, "LimitError")
    check(["--check", "-"], data=b"a" + b".x()" * 10000)
    fail("1 + /x/g", 5, "unsupported token", 4, "Unsupported")
    check(["-p", "(1)/2"], b"0.5\n")
    check(["-p", "console.log(1)/2"], b'1\nNaN\n')
    check(["-p", "1\n/2"], b"0.5\n")
    fail(" #!late", 2, "hashbang must start at byte zero")
    fail("\ufeff#!late", 2, "hashbang must start at byte zero")
    fail("/*🌍*/)", 7, "expected expression")
    for line in ("\r", "\n", "\r\n", "\u2028", "\u2029"):
        check(["-p", f"#!x{line}1+2"], b"3\n")
        check(["-p", f"1// trailing{line}+2"], b"3\n")
        check(["-p", f"/* one{line}two */)"], code=1,
              error=b"<eval>:2:7: SyntaxError: expected expression\n")
    for space in ("\t", "\v", "\f", " ", "\u00a0", "\u1680", "\u2000", "\u200a",
                  "\u202f", "\u205f", "\u3000", "\ufeff"):
        check(["-p", f"1{space}+2"], b"3\n")
    check(["-p", ""], b"undefined\n")
    check(["-p", "; ;\t;"], b"undefined\n")
    check(["-p", "1;2;;;"], b"2\n")
    check(["-e", "1;2", "--help"])
    check(["-p", "2+3*4"], b"14\n")
    for expr in ("-0", "-0 * 3", "0 * -1", "-0 + -0", "-0 - 0", "+(-0)"):
        check(["-p", expr], b"-0\n")
    for expr in ("-(-0)", "-0 + 0", "-0 * -1", "-0 - -0", "1 - 1"):
        check(["-p", expr], b"0\n")
    check(["-p", "8-3-2"], b"3\n")
    check(["-p", "-(2+3)*4"], b"-20\n")
    check(["-p", "+1 + +2 - -3"], b"6\n")
    check(["-p", "console.log(7)"], b"7\nundefined\n")
    check(["-p", "console . log (console.log(1)); 3"], b"1\nundefined\n3\n")
    check(["-p", "console.log(-0); console.log(console.log(0)); -0"], b"-0\n0\nundefined\n-0\n")
    check(["-p", "1+" * 20000 + "1"], b"20001\n")
    sample = b"14\n-10\n42\n"
    check([example], sample)
    check(["-"], sample, data=example.read_bytes())
    check(["-e", example.read_text()], sample)
    check(["--check", example])
    strings = example.with_name("strings.js")
    check(["--check", strings])
    check([strings], "Hello, 🌍!\n6 × 7 = 42\nDigits 23\nSum 5\nTwo lines,\none string.\n".encode())
    operators = example.with_name("operators.js")
    check(["--check", operators])
    operator_output = ("9007199254740992\n9007199254740993n\ntrue\nOne above 2⁶⁴ = 18446744073709551617\n"
                       "Top byte = 202\ntrue\nfalse\n").encode()
    check([operators], operator_output)
    check_demo(check, operators, operator_output)
    numbers = example.with_name("numbers.js")
    check(["--check", numbers])
    check([numbers], b"0.30000000000000004\n0.3333333333333333\n9007199254740992\n"
                     b"9007199254740994\n-0\n-Infinity\n5e-324\n0\nInfinity\nNaN\n")

    fail("console.log(1); 2 + ", 21, "expected expression")
    fail("1 2", 3, "expected ';' between statements")
    fail("(1+2", 5, "expected ')'")
    fail("1)", 2, "expected ';' between statements")
    fail("1 + *2", 5, "expected expression")
    fail("consoleX.log(3)", 1, "name is not defined", 1, "ReferenceError")
    check(["-p", "let x = 1"], b"undefined\n")
    check(["-p", "console.log(7); x=2"], b"7\n2\n")
    check(["-p", "console.log(7)*4"], b'7\nNaN\n')
    check(["-p", "1+console.log(-0)"], b'-0\nNaN\n')
    check(["-p", "-console.log(0)"], b'0\nNaN\n')

    check(["-p", "0x2a + 0b1_0 * 0o10 - 1_6"], b"42\n")
    check(["-p", "-0X0_0"], b"-0\n")
    check(["-p", "0B1010 * 0O11"], b"90\n")
    for source in ("2_147_483_647", "0x7fff_FfFf", "0o17_777_777_777", "0b" + "1" * 31):
        check(["-p", source], b"2147483647\n")
    for source, result in [
        ("01", "1"), ("010", "8"), ("08", "8"), ("00078.1", "78.1"), ("1.2", "1.2"),
        (".1_0", "0.1"), ("1.", "1"), (".3E+5", "30000"), ("1.e-3", "0.001"),
        ("1_0.0_1e1_2", "10010000000000"), ("1e-6", "0.000001"), ("1e-7", "1e-7"),
        ("1e20", "100000000000000000000"), ("1e21", "1e+21"), ("0.1+0.2", "0.30000000000000004"),
        ("1/3", "0.3333333333333333"), ("1/2+3%2*4", "4.5"), ("-5.5%2", "-1.5"),
        ("18/3/2", "3"), ("11%4*2", "6"), ("2.5e-7*4", "0.000001"),
        ("-4%2", "-0"), ("1/-0", "-Infinity"), ("0/0", "NaN"), ("-0/3", "-0"),
        ("1%0", "NaN"), ("1e999%2", "NaN"), ("1e999-1e999", "NaN"), ("-1e-999", "-0"),
        ("1e999", "Infinity"), ("-1e308*2", "-Infinity"), ("1e-323/2", "5e-324"),
        ("1.7976931348623157e308", "1.7976931348623157e+308"),
        ("2.225073858507201e-308", "2.225073858507201e-308"),
        ("1000000000000000128", "1000000000000000100"),
        ("9007199254740993", "9007199254740992"), ("0x20_0000_0000_0003", "9007199254740996"),
        ("0x8000_0000", "2147483648"), ("2147483648", "2147483648"),
        ("2147483647+1-1", "2147483647"), ("-2147483647-1", "-2147483648"),
        ("2147483647*2147483647", "4611686014132420600"),
    ]:
        check(["-p", source], (result + "\n").encode())
    # Primitive conversions and comparisons exercise both operand orders.
    for source, expected in [
        ("true", "true"), ("false", "false"), ("null", "null"), ("void 0", "undefined"),
        ("!''", "true"), ("!0n", "true"), ("!!'0'", "true"), ("!(0/0)", "true"),
        ("+'010'", "10"), ("+'1_000'", "NaN"), ("+'-0'", "-0"), ("-'0'", "-0"),
        ("'0o10' - true", "7"), ("' 2.5 ' * null", "0"), ("false + true", "1"),
        ("true + null + 'x' + (void 0)", "1xundefined"), ("'x'+true+null+(-0)+(-7n)", "xtruenull0-7"),
        ("-7n + '!' + 4n", "-7!4"), ("'ab' === ('a'+'b')", "true"), ("'a' < 'aa'", "true"),
        (r"'\uD800\uDC00' < '\uE000'", "true"), (r"'\uD800' !== '\uD801'", "true"),
        ("'10' < '2'", "true"), ("'10' < 2", "false"), ("0/0 === 0/0", "false"),
        ("0/0 != 0/0", "true"), ("-0 === 0", "true"), ("null == void 0", "true"),
        ("null !== void 0", "true"), ("false == null", "false"), ("null >= 0", "true"),
        ("false == '  '", "true"), ("true === 1", "false"), ("true == 1n", "true"),
        ("1n == '0x1'", "true"), ("'  ' == 0n", "true"), ("1n != '1.0'", "true"),
        ("1n === 1", "false"), ("(2n+3n) === 5n", "true"), ("1n < 1.25", "true"),
        ("-1.25 < -1n", "true"), ("-1n < -0.9999999999999999", "true"),
        ("0n > -5e-324", "true"), ("-0 == 0n", "true"), ("1n < 1e999", "true"),
        ("-1e999 < -1n", "true"), ("9007199254740993n == 9007199254740993", "false"),
        ("9007199254740993n > 9007199254740993", "true"), ("9007199254740993 < 9007199254740993n", "true"),
        ("(-9007199254740993n) < -9007199254740993", "true"),
        ("1.7976931348623157e308 == ((1n << 1024n) - (1n << 971n))", "true"),
        ("(1n << 1051n) > 1.7976931348623157e308", "true"),
        ("~0", "-1"), ("~'0xffffffff'", "0"), ("0xffffffff & 0x80000000", "-2147483648"),
        ("0x80000000 | 1", "-2147483647"), ("-1 ^ 0x80000000", "2147483647"),
        ("1>>>2", "0"), ("-1 >>> 0", "4294967295"), ("-1 >>> -1", "1"), ("-5 >> 33", "-3"),
        ("-1 << 31", "-2147483648"), ("1 << '32.99'", "1"), ("1e999 | (0/0)", "0"),
        ("~0n", "-1n"), ("-7n / 3n", "-2n"), ("-7n % 3n", "-1n"), ("2n ** 64n", "18446744073709551616n"),
        ("-5n >> 1n", "-3n"), ("1n << -2n", "0n"), ("-3n >> -5n", "-96n"),
        ("(~3n & 15n) ^ (1n | 4n)", "9n"), ("2n * 5n - 3n", "7n"),
        ("1**2", "1"), ("2 ** 3 ** 2", "512"), ("(-0) ** 3", "-0"), ("(-0) ** -3", "-Infinity"),
        ("(-1e999)**-3", "-0"), ("(-1e999)**0.5", "Infinity"), ("(0/0)**0", "1"),
        ("1 ** (0/0)", "NaN"), ("(-1) ** (1/0)", "NaN"), ("(-2) ** 0.5", "NaN"),
        ("9**'0.5'", "3"), ("2**-1074", "5e-324"), ("2**-1075", "0"), ("2**1024", "Infinity"),
        ("(-2)**-1075", "-0"), ("1.0000000000000002 ** 4503599627370496", "2.718281828459045"),
    ]:
        check(["-p", source], (expected + "\n").encode())
    for op in ("<", "<=", ">", ">="):
        for lhs, rhs in (("'1.2'", "1n"), ("2n", "'2n'"), ("0/0", "1"), ("0n", "void 0")):
            check(["-p", f"{lhs} {op} {rhs}"], b"false\n")
    check(["-p", "console.log(1n) > console.log(2n)"], b"1n\n2n\nfalse\n")
    check(["-p", "console.log(true); void console.log(null)"], b"true\nnull\nundefined\n")
    # A guest throw stops execution at the operator. Parse and lowering
    # errors in a later statement still prevent every earlier effect.
    for expr, offset, category, message in [
        ("+1n", 1, "TypeError", "cannot convert BigInt to Number"),
        ("1n+1", 3, "TypeError", "cannot mix BigInt and Number"),
        ("false*2n", 6, "TypeError", "cannot mix BigInt and Number"),
        ("1n>>>0n", 3, "TypeError", "unsigned right shift requires Numbers"),
        ("2n/0n", 3, "RangeError", "BigInt division by zero"),
        ("2n%0n", 3, "RangeError", "BigInt division by zero"),
        ("2n**-1n", 3, "RangeError", "negative BigInt exponent"),
        ("1n<<9999999999999999999999n", 3, "LimitError", "operation exceeds budget"),
    ]:
        prefix = "console.log(7); "
        fail(prefix + expr + "; console.log(8)", len(prefix) + offset, message,
             6 if category == "LimitError" else 1, category, b"7\n")
    fail("console.log(7); +1n; 0&&1", 17, "cannot convert BigInt to Number", 1, "TypeError", b"7\n")
    fail("console.log(7); +1n; 0&&f.x()", 17, "cannot convert BigInt to Number", 1, "TypeError", b"7\n")
    fail("console.log(7); +1n; 0&&/x/", 25, "unsupported token", 4, "Unsupported")
    fail("console.log(7); +1n; 0+", 24, "expected expression")
    check(["-p", "console.log(7); this"], b"7\n[globalThis]\n")
    fail("console.log(7); " + "9" * 73729 + "n", 17, "work limit exceeded", 6, "LimitError")
    for source in ("0n", "1_000n", "0xAn", "0b1_0n", "0O7n", "9" * 300 + "n"):
        check(["--check", "-"], data=source.encode())
        check(["-p", source], (str(int(source[:-1], 0)) + "n\n").encode())
    check(["--check", "-"], data=b"2147483648 + 0x8000_0000")
    check(["-p", "console.log(7); 0n"], b'7\n0n\n')
    check(["-p", "console.log(7); 2147483648"], b"7\n2147483648\n")
    fail("2147483648 +", 13, "expected expression")
    check(["-p", "1..x"], b"undefined\n")
    fail("1..", 4, "expected property name")
    fail("0xA.1", 4, "expected ';' between statements")
    fail("1n.2", 3, "expected ';' between statements")
    check(["--check", "-"], data=b"9" * 1048575 + b"n")
    # At the source budget, neither exponent accumulation nor the number of
    # digits should exhaust conversion storage. One large shift cancels.
    for prefix, digit, suffix, expected in [
        (b"1.", b"0", b"1", b"1"), (b"1e", b"9", b"", b"Infinity"),
        (b"0x", b"0", b"f", b"15"), (b"0b", b"1", b"", b"Infinity"),
        (b"1", b"0", b"e-1048553", b"1"),
    ]:
        room = 1048576 - len(b"console.log()" + prefix + suffix)
        literal = prefix + digit * room + suffix
        check(["-"], expected + b"\n", data=b"console.log(" + literal + b")")
    check(["-"], data=b"9" * 1048575 + b"_", code=1,
          error=b"<stdin>:1:1048576: SyntaxError: invalid numeric separator\n")
    for source, col in (("0x_FF", 3), ("0b_1", 3), ("0O_7", 3), ("0_0", 2), ("01_2", 3),
                        ("08_2", 3), ("1__2", 2), ("1_", 2), ("1_n", 2), ("1_.1", 2),
                        ("1._0", 3), ("1.1_e1", 4), ("1e_2", 3), ("1e+_2", 4), ("0x1_", 4)):
        fail(source, col, "invalid numeric separator")
    for source in ("0x", "0b2", "0O8", "0Xn"):
        fail(source, 3, "expected digit after base prefix")
    for source in ("1e", "1E+", ".2e-", "1.e+"):
        fail(source, len(source) + 1, "expected exponent digits")
    for source in (".2n", "0.n", "2.3n", "1e2n", "00n", "08n"):
        fail(source, len(source), "invalid BigInt suffix")
    for source, col in (("1.x", 3), ("1π", 2), ("3in", 2), (r"1\u0061", 2), ("1n0", 3),
                        ("0xABg", 5), ("0b12", 4), ("0o78", 4), ("1nn", 3), ("1e-1e", 5),
                        ("9" * 40 + "x", 41)):
        fail(source, col, "invalid character after numeric literal")
    for code in ("2147483647", "-2147483647"):
        check(["-p", code], (code + "\n").encode())
    check(["-p", "(" * 128 + "1" + ")" * 128], b"1\n")
    fail("(" * 129 + "1" + ")" * 129, 130, "expression nesting exceeds 128", 6, "LimitError")
    fail("- " * 129 + "1", 259, "expression nesting exceeds 128", 6, "LimitError")
    check(["-"], data=b" " * 1048575 + b"1")
    prefix, suffix = br"\u{", b"63}onsole.log(1)"
    check(["-"], b"1\n", data=prefix + b"0" * (1048576 - len(prefix + suffix)) + suffix)
    check(["-"], data=prefix + b"0" * (1048576 - len(prefix)), code=1,
          error=b"<stdin>:1:1: SyntaxError: invalid identifier escape\n")
    check(["-"], data=b" " * 1048577, code=6, error=b"npkjs: source exceeds 1048576 bytes\n")
    check(["-"], data=b"1;\r\n1+\x00", code=1, error=b"<stdin>:2:3: SyntaxError: unexpected NUL\n")
    check(["-"], data=b"\r\n1 + \r)", code=1, error=b"<stdin>:3:1: SyntaxError: expected expression\n")
    for bad in (b"\xff", b"\xc0\x80", b"\xe0\x80\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80",
                b"\xf0\x80\x80\x80", b"\x80", b"\xc2a", b"\xe2\x82"):
        check(["-"], data=b"console.log(1);\n" + bad, code=3,
              error=b"<stdin>:2:1: InputOutputError: invalid UTF-8\n")
    with open("/dev/full", "wb") as full:
        for mode, source in (("-p", "1"), ("-e", "console.log(42)"), ("-e", "let f=console.log;f(1,2)"),
                             ("-e", "try{eval('console.log()')}catch{}")):
            run = subprocess.run([binary, mode, source], cwd=work, stdout=full,
                                 stderr=subprocess.PIPE, timeout=5)
            if run.returncode != 3 or b"cannot write standard output" not in run.stderr:
                raise AssertionError(("output failure did not propagate", source, run))
        run = subprocess.run([binary, "--trace", "1", "-e", "1"], cwd=work, stdout=subprocess.PIPE,
                             stderr=full, timeout=5)
        if run.returncode != 3 or run.stdout:
            raise AssertionError("trace write failure did not propagate")
        run = subprocess.run([binary, "--stats", "-e", "1"], cwd=work, stdout=subprocess.PIPE,
                             stderr=full, timeout=5)
        if run.returncode != 3 or run.stdout:
            raise AssertionError("statistics write failure did not propagate")
        run = subprocess.run([binary, "--diagnostic-json", "-p", "throw 5"], cwd=work, stdout=subprocess.PIPE,
                             stderr=full, timeout=5)
        if run.returncode != 3 or run.stdout:
            raise AssertionError("diagnostic write failure did not propagate")

print(f"{binary}: {checks} CLI cases, nonblocking help and failed write passed")
