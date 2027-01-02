"""Optional local Node comparison and byte-input stress. Run after scripts/test.sh."""

import json
import math
import random
import struct
import subprocess
from fractions import Fraction
from itertools import product
from pathlib import Path

RNG = random.Random(691)
BINARIES = [Path("build") / mode / "npkjs" for mode in ("O0", "O2")]


def term(depth):
    atom = RNG.choice(["", "+ ", "- "]) + str(RNG.randrange(10))
    if depth and RNG.randrange(4) == 0:
        return "(" + expr(depth - 1) + ")"
    return atom


def expr(depth):
    return term(depth) + "".join(
        RNG.choice([" + ", " - ", " * "]) + term(depth) for _ in range(RNG.randrange(3))
    )


def run(binary, source):
    result = subprocess.run([binary, "-"], input=source, capture_output=True, timeout=10)
    return result.returncode, result.stdout, result.stderr


def compare_output(cases, label):
    source = ";\n".join("console.log(" + case + ")" for case in cases).encode()
    expected = run("node", source)
    if expected[0] or expected[2] or len(expected[1].splitlines()) != len(cases):
        raise AssertionError(f"reference failed: {expected[2]!r}")
    for binary in BINARIES:
        actual = run(binary, source)
        if actual != expected:
            for case, want, got in zip(cases, expected[1].splitlines(), actual[1].splitlines()):
                if want != got:
                    raise AssertionError((binary, case, want, got))
            raise AssertionError((binary, actual[0], len(actual[1]), actual[2]))
    print(len(cases), label, "agree in both builds, including",
          expected[1].splitlines().count(b"-0"), "negative zeros")


print("Reference", subprocess.check_output(["node", "--version"], text=True).strip())
compare_output([expr(2) for _ in range(3000)], "expressions")

# Test both operand orders. Include computed values, unpaired surrogates,
# invalid StringToBigInt inputs and values beyond the last finite Number.
primitives = [
    "void 0", "null", "true", "false", "0", "-0", "0/0", "1/0", "-1/0",
    "-5e-324", "-1.5", "0.5", "9007199254740993", "0n", "-1n", "1n",
    "9007199254740993n", "1n<<1051n", "''", "'1.0'", "' 0x01 '", "'1'+'2'",
    r"'\uD800'", r"'\uD800\uDC00'", r"'\uE000'",
]
relations = "== != === !== < <= > >=".split()
compare_output([f"({a}) {op} ({b})" for a in primitives for b in primitives for op in relations],
               "primitive comparisons")

op_rng = random.Random(0x310)
mixed = []
for _ in range(128):
    n = op_rng.getrandbits(op_rng.randint(53, 1024)) * op_rng.choice([1, -1])
    x = float(n)
    for delta in (-1, 0, 1):
        a, b = f"{int(x) + delta}n", repr(x)
        mixed.extend(f"({a}) {op} ({b})" for op in ("==", "<", ">"))
        mixed.extend(f"({b}) {op} ({a})" for op in ("==", "<=", ">="))
compare_output(mixed, "mixed comparisons around rounded binary64 integers")

shifts = []
for _ in range(512):
    a = op_rng.uniform(-1e16, 1e16)
    b = op_rng.uniform(-100, 100)
    shifts.extend(f"({a}) {op} ({b})" for op in "& | ^ << >> >>>".split())
compare_output(shifts, "Number bitwise operations")

big_ops = []
for _ in range(128):
    a = op_rng.getrandbits(160) * op_rng.choice([1, -1])
    b = op_rng.choice([-65, -31, -3, 1, 2, 15, 64])
    big_ops.extend(f"({a}n) {op} ({b}n)" for op in "+ - * / % & | ^ << >>".split())
    big_ops.extend([f"({b}n)**{abs(b)}n", f"'n=' + ({a}n)", f"~({a}n)"])
compare_output(big_ops, "BigInt operations and string joins")

special_bases = ["0", "-0", "1", "-1", "2", "-2", "0.5", "-0.5", "1/0", "-1/0", "0/0"]
special_exponents = special_bases + ["3", "-3", "9007199254740991", "-9007199254740992"]
# Positive finite square roots and reciprocal roots are implementation
# approximations. Check the nearest result separately from Node's choice.
roots = {(a, b) for a in ("0.5", "1", "2") for b in ("0.5", "-0.5")}
compare_output([f"({a})**({b})" for a in special_bases for b in special_exponents if (a, b) not in roots],
               "special Number powers")
for a, b in sorted(roots):
    source = f"console.log(({a})**({b}))".encode()
    nearest = math.sqrt(float(a) if b == "0.5" else 1 / float(a))
    expected = (0, (repr(nearest).removesuffix(".0") + "\n").encode(), b"")
    for binary in BINARIES:
        got = run(binary, source)
        if got != expected:
            raise AssertionError((binary, source, expected, got))
    reference = run("node", source)
    if reference != expected:
        if reference[0] or reference[2] or abs(float(reference[1]) - nearest) != math.ulp(nearest):
            raise AssertionError((source, expected, reference))
        print(source, "rounds to", nearest, "Node differs by one ulp:", reference[1].strip().decode())

throws = ["+1n", "2n**-1n", "1n/0n", "1n%0n", "1n>>>1n", "true+1n", "2n-'2'"]
throws += [f"1n {op} 1" for op in "+ - * / % ** & | ^ << >> >>>".split()]
for source in throws:
    expected = run("node", f"try {{ {source} }} catch (e) {{ console.log(e.name) }}".encode())
    if expected not in [(0, b"RangeError\n", b""), (0, b"TypeError\n", b"")]:
        raise AssertionError((source, expected))
    for binary in BINARIES:
        code, out, err = run(binary, f"console.log(1); {source}; console.log(2)".encode())
        if code != 1 or out != b"1\n" or b": " + expected[1].strip() + b": " not in err:
            raise AssertionError((binary, source, expected, code, out, err))
print(len(throws), "operator exception classes agree and preserve prior output in both builds")

# Powers of two change the spacing between adjacent representable values.
# Test every exponent and the two neighbours of each power.
boundaries = []
for exponent in range(-1074, 1024):
    x = math.ldexp(1.0, exponent)
    boundaries.extend([repr(math.nextafter(x, 0.0)), repr(x), repr(math.nextafter(x, math.inf))])
compare_output(boundaries, "power-of-two boundary literals")

literal_rng = random.Random(0x30502)
for _ in range(4):
    samples = (struct.unpack(">d", literal_rng.getrandbits(64).to_bytes(8, "big"))[0] for _ in range(2500))
    compare_output([repr(x) for x in samples if math.isfinite(x)], "finite random literals")
for _ in range(3):
    samples = []
    for _ in range(1000):
        size = literal_rng.choice([1, 14, 15, 16, 17, 21, 42, 64, 160, 799, 800, 801, 1080])
        order = literal_rng.randrange(-325, 310)
        digits = str(literal_rng.randrange(1, 10)) + "".join(literal_rng.choices("0123456789", k=size - 1))
        shift = literal_rng.randrange(size + 1)
        samples.append(digits[:shift] + "." + digits[shift:] + "e" + str(order - shift + 1))
    compare_output(samples, "variable-length decimal literals")

for _ in range(1000):
    data = bytes(RNG.choices(b"+-.(123*; abc)0123456789\x00\xff\r\n", k=RNG.randint(0, 130)))
    debug, optimized = [run(b, data) for b in BINARIES]
    if debug[0] not in (0, 1, 3, 4, 6) or debug != optimized:
        raise AssertionError((data, debug, optimized))
print("1000 byte-input comparisons passed")

# Separate syntactically valid unbound names from reserved identifiers.
# Use characters shared across both UCD versions. The full, version-specific
# comparison runs separately against the pinned Unicode data.
reserved = """break case catch class const continue debugger default delete do else enum
export extends false finally for function if import in instanceof new null return
super switch this throw true try typeof var void while with""".split()
names = ["as", "async", "of", "let", "static", "await", "yield", r"\u0061sync", r"console.\u0069f"]
names += [rf"\u{ord(w[0]):04x}{w[1:]}" for w in reserved]
for cp in (36, 95, 0xB7, 0x301, 0x3B1, 0x200C, 0x200D, 0x2118, 0x10400, 0x1F310, 0x10FFFF):
    for char in (chr(cp), rf"\u{{{cp:x}}}"):
        names.extend([char, "x" + char])
names.extend([r"\u0030", r"x\u0030", r"\u{}", r"\uD801\uDC00", r"\u{110000}"])
SCRIPT_SYNTAX_REFERENCE = """
const { Script } = require('node:vm');
const cases = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(cases.map(s => {
    try { new Script(s); return true; }
    catch (e) { if (e instanceof SyntaxError) return false; throw e; }
})));
"""


def script_syntax(sources):
    answers = subprocess.check_output(
        ["node", "-e", SCRIPT_SYNTAX_REFERENCE], input=json.dumps(sources).encode(), timeout=10)
    return json.loads(answers)


valid = script_syntax(names)
for binary in BINARIES:
    for name, accepted in zip(names, valid, strict=True):
        code, out, err = run(binary, name.encode("utf-8"))
        expected_code, category = (1, b"SyntaxError:")
        if accepted:
            if name.startswith("console."):
                if (code, out, err) != (0, b"", b""):
                    raise AssertionError((binary, name, code, out, err))
                continue
            expected_code, category = 1, b"ReferenceError:"
        if code != expected_code or out or category not in err:
            raise AssertionError((binary, name, accepted, code, out, err))
    print(binary, len(names), "identifier syntax classifications agree")

# Sloppy Script syntax only. Include separator insertions before and after
# each part, including the base prefix, sign, decimal point and suffix.
numbers = set()
for stem in ("0", "00", "07", "008", "019", "123", "9_9", ".25", "1.", "1.2e+3", "0x",
             "0b", "0O", "0B10", "0o71", "0Xff", "123n", "0x7_Fn", "2e-5"):
    for i in range(1, len(stem) + 1):
        numbers.add(stem[:i] + "_" + stem[i:])
    for tail in ("", "0", "2", "9", "A", "n", "N", "e", "E+", "e-3", "e1_2", ".3", "π", r"\u0061"):
        numbers.add(stem + tail)


def compare_syntax(label, sources):
    sources = sorted(sources)
    valid = script_syntax(sources)
    for binary in BINARIES:
        for source, accepted in zip(sources, valid, strict=True):
            result = subprocess.run([binary, "--check", "-"], input=source.encode(), capture_output=True, timeout=5)
            diagnostic_ok = result.stderr == b"" if accepted else b"SyntaxError:" in result.stderr
            if result.stdout or result.returncode != (0 if accepted else 1) or not diagnostic_ok:
                raise AssertionError((binary, source, accepted, result))
        print(binary, len(sources), label, "syntax classifications agree")


compare_syntax("numeric", numbers)

# An invalid escape can be accepted in a tagged template and rejected in
# an untagged one. Test exactly the same spelling in each grammar position.
texts = set()
for body in ("", "🌍", "\\", r"\\", r"\\n", r"\'", r'\"', r"\`", r"\${x}", r"\q", r"\🌍",
             r"\0", r"\009", r"\09", r"\1", r"\377", r"\400", r"\777", r"\8", r"\9",
             r"\x00", r"\x0", r"\xZ", r"\u1234", r"\u12", r"\u{}", r"\uD800", r"\u{DFFF}",
             r"\u{10FFFF}", r"\u{110000}", r"\u{FFFFFFFFFFFF}", r"\u{00001F30D}",
             "\n", "\r", "\r\n", "\u2028", "\u2029", "\\\n", "\\\r\n", "\\\u2028"):
    for start, stop in (("'", "'"), ('"', '"'), ("'use strict';'", "'"), ("`", "`"),
                        ("tag`", "`"), ("`${1}", "${2}`"), ("tag`${1}", "${2}`")):
        texts.add(start + body + stop)
texts.update(("`${`a${2}`}`", "tag`${`\\8`}`", "`${tag`\\8`}`", "`${}`",
              "`${1", "`${1}abc", "`${1/*}*/+2}`", "`\\\\${2}`", "tag`a``b`"))
compare_syntax("string and template", texts)

# Script syntax only. Call targets have an optional legacy web interpretation.
# Their rejection in npkjs is tested directly in check.py.
expressions = set()
for lhs in ("x", "(x)", "((obj)).x", "f().x", "obj[k]", "a?.b", "(a?.b)", "a?.b.c",
            "(a?.b).c", "a?.().x", "(x,y)", "(x+y)", "this", "true", "null", "(x=y)",
            "0", "new A", "new A()", "new A().x", "++a", "(x ? y : z)"):
    for op in "= += -= *= /= %= **= <<= >>= >>>= &= |= ^= &&= ||= ??=".split():
        expressions.add(f"{lhs} {op} x")
    expressions.update((f"++{lhs}", f"--{lhs}", f"{lhs}++", f"{lhs}--"))
for op in ("+", "-", "~", "!", "typeof ", "void ", "delete ", "++", "--"):
    for atom in ("x", "x++", "a?.b", "obj.x", "(a+b)"):
        expressions.update((f"{op}{atom} ** y", f"({op}{atom}) ** y", f"x ** {op}{atom}"))
for first in ("&&", "||", "??", "&", "|", "^", "+", ",", "==", "<", "in", "instanceof"):
    for second in ("&&", "||", "??", "**", "=", "in", "instanceof"):
        expressions.update((f"a {first} b {second} c", f"(a {first} b) {second} c",
                            f"a {first} (b {second} c)"))
for base in ("a", "(a)", "a.b", "a?.b", "(a?.b)", "a?.()", "f()", "new a", "new a()"):
    for suffix in ("?.x", "?.[x,y]", "?.(...xs)", "(x,y,)", ".default", "`x`", "?.`x`", "?.", ".0"):
        expressions.add(base + suffix)
for body in ("", "a", ",", "a,", ",x", "a,,b", "...", "...x,", "a,...x,y", "a,...x=y",
             "a:b", "[k]:v", "true:1", "(x,y)", "__proto__:1, '__proto__':2"):
    expressions.update((f"f({body})", f"new X({body})", f"[{body}]", f"({{{body}}})"))
for target in ("eval", "arguments", r"\u0065val", "x.eval", "x[arguments]", "x?.eval"):
    for action in (f"delete ({target})", f"++{target}", f"({target}) ||= 1"):
        expressions.update((action, "'use strict';" + action))
expressions.update(("({class:1})", "a?b=c:d=e", "a?b,c:d", "a?b:c,d", "x?.3:4", "a?b:c?d:e", "a?b",
                    "(x/*\n*/++)", "x/*ok*/++", "++\nx", "new new A.b(x).y(z)",
                    "f`${a?.b(c)}${x ? {...y} : z}`", "f`${x, y}`"))
compare_syntax("expression", expressions)

# A function expression can choose its own strictness or inherit it. Its
# name has a separate scope, while duplicate parameters and lexical
# conflicts still apply. The surrounding production controls the next token.
functions = set()
for name in ("", "f", "eval", "arguments", "yield", r"\u0066", "let", "await"):
    for params in ("", "f", "x,x", r"x,\u0078", "arguments", "eval", "yield", "a,b,"):
        for outer, inner in (("", ""), ("'use strict';", ""), ("", "'use strict';")):
            for body in ("return f", "let x", "var f", "with(o){}", "return function(){return x}"):
                functions.add(outer + "let x = function " + name + "(" + params + "){" + inner + body + "}")
for before, after in (("void ", ""), ("(", ")()"), ("new ", "(1)"), ("let v=", " / 2"),
                      ("fn(", ",2)"), ("`${", "}`"), ("for (let i=", ";;) break"),
                      ("if (x) y=", "`test`"), ("x ? ", " : y"), ("switch(", "){default:break}")):
    for body in ("return\n42", "return f(1)", "throw x", "break", "continue", "let x; var x",
                 "return function g(){'use strict'; with(obj){}}", "return ({});"):
        functions.add(before + "function f(x){" + body + "}" + after)
compare_syntax("function expression", functions)

# An arrow inherits the nearest ordinary function, including when its
# head or body appears in a default or a computed property name.
target_syntax = set()
for context in ("%", "if(false){%}", "()=>%", "(x=%)=>x", "({[%](){}})", "function f(){return %}",
                "function f(x=%){return x}", "function f(){return ()=>%}", "function f(x=()=>%){}",
                "({m(){return %}})", "({get x(){return %}})", "({set x(v=%){}})"):
    for spelling in ("new.target", "new . target", "new\n.target", "new./*x*/target",
                     r"n\u0065w.target", r"new.t\u0061rget", "new.Target", "new.other"):
        for expr in ("%", "%.x", "%()", "new %()", "(%)++", "%=1", "typeof %", "%?.x"):
            for strict in ("", "'use strict';"):
                target_syntax.add(strict + context.replace("%", expr.replace("%", spelling)))
compare_syntax("new.target", target_syntax)

# The setter production has one FormalParameter. Keep its trailing comma
# rejection in literals.py because Node v22 accepts that extension.
method_signatures = set()
for name in ("get", "set", "async", "if", r"\u0069f", "42n", "'🌍'", "[x]"):
    for prefix in ("", "get ", "set\n"):
        for params in ("", "x", "x,y", "x,x", r"x,\u0078", "arguments", "x=1", "...x"):
            for outer, body in (("", "return x"), ("'use strict';", "return x"),
                                ("", "'use strict';return x"), ("", "let x")):
                method_signatures.add(outer + "({" + prefix + name + "(" + params + "){" + body + "}})")
compare_syntax("object method", method_signatures)

# Script statements. Keep optional legacy web grammar and future productions
# out of the reference set. Comparing parse success alone cannot distinguish
# return-newline from a return with a value, so the core suite inspects both.
statements = set()
for gap in (" ", "\n", "\r", "\r\n", "\u2028", "\u2029", "/**/", "/*\n*/", "//...\n"):
    for start, stop in (("1", "2"), ("x", "++y"), ("x", "--y"), ("x", "+y"), ("x", "[0]"),
                        ("x", "(y)"), ("let x", "let y"), ("debugger", "y"), ("1", "`x`"),
                        ("throw", "x"), ("'use strict'", "with(x){}"), ("if (x) y", "else z")):
        statements.add(start + gap + stop)
    for keyword in ("return", "throw"):
        statements.add("function f(){" + keyword + gap + "(1+2)}")
    for keyword in ("break", "continue"):
        statements.add("a:while(x){" + keyword + gap + "missing}")
    statements.add("for (i=0" + gap + "i<3; i++);")
    statements.add("for (i=0; i<3" + gap + "i++);")
for body in ("break", "continue", "break a", "continue a", "break b", "continue b", "return 1",
             "a: x", "b: x", "function f(){ break a }", "function f(){ return 1 }"):
    for start in ("", "a:", "a: while (1)", "a: b: for(;;)", "a: if(x) while(1)",
                  "a: switch(x) {case 1:", "a: while(1) switch(x) {default:", "function f()"):
        statements.add(start + "{" + body + "}" + ("}" if "switch" in start else ""))
for init in ("", "let i", "let i=0", "const i", "const i=0", "var a,b", "i", "i,j", "a.b",
             "a?.b", "a+b", "(x in y)", "i = (x in y)", "i = x ? y in z : false", "async"):
    for tail in (";;", ";i<10;i++", " in obj", " of xs", " of xs,ys", " in obj,other"):
        statements.add("for (" + init + tail + ") {}")
for directive in ("", "'use strict';", "'ok';'use strict';", r"'use\x20strict';",
                  "('use strict');", "0;'use strict';", "'use strict'\n"):
    for body in ("with (o) {}", "let eval", "var arguments", "delete (x)", "077", r"'\7'",
                 "x: while(x) continue x", "let a; {var a}", "function g(a,a){}", "public:;"):
        statements.add("function f(){" + directive + body + "}")
        statements.add(directive + body)
    for params in ("a,a", "a,b,", "eval", "arguments", "yield", r"a,\u0061"):
        statements.add("function f(" + params + "){" + directive + "return 1}")
for declaration in ("var x", "let x", "const x=1", "function x(){}"):
    for start, stop in (("let x;", ""), ("var x;", ""), ("{let x; {", "}}"),
                        ("function f(x){", "}"), ("for(let x of xs){", "}"),
                        ("switch(x){case 1:let x;default:", "}")):
        statements.add(start + declaration + stop)
statements.update(("do{}while(x) y()", "do x()\nwhile(y)", "do{}while(0)if(x);", "if(x)\nelse y",
                   "if(x)if(y)z();else w()", "while(x)\n", "if(x) let a=1", "x: x: ;", "a:;a:;",
                   "try{}catch{}", "try{}finally{}", "try{}catch(e){}finally{}", "try{}",
                   "try{}catch(e){let e}", "switch(x){default: default:}", "switch(x){case 1: case 2:}",
                   "for (let of of xs){}", "for (let in obj){}", "for (let of xs){}",
                   "for(let.x of xs);", "for(let.x in xs);", "for(async.x of xs);",
                   "if (x) let\ny=1", "if(x) let y", "while(x) let\ny", "function f(){let\nx=1}",
                   "function f(){'use strict';} with(x){}", "function f(a,b){return\n{a:b}}",
                   "function f(){'use strict'; function g(){with(x){}}}", "throw;", "({x=1})"))
compare_syntax("statement", statements)

# Strict code keeps Annex B block functions out of the reference. Cross
# both declaration orders with the different var and lexical boundaries.
declarations = set()
for first in ("var x;", "let x;", "const x=1;", "function x(){}"):
    for second in (r"var \u0078;", "let x;", "const x=1;", "function x(){}", "var z;"):
        for start, end in (("", ""), ("{", "}"), ("if(false){{", "}}"), ("function nested(){", "}"),
                           ("switch(n){default:", "}"), ("for(;;){", "}")):
            pair = first + start + second + end
            declarations.add("'use strict';" + pair)
            declarations.add("'use strict';function f(a){" + pair + "}")
            declarations.add("'use strict';function f(x){" + pair + "}")
compare_syntax("declaration", declarations)

# Inspect actual code units, including the difference between empty text and
# an absent cooked value. The reference runs only these generated literals.
text_rng = random.Random(207)
pieces = [r"\\", r"\n", r"\b", r"\t", r"\f", r"\v", r"\r", r"\x00", r"\xFF",
          r"\uD800", r"\u{dfff}", r"\uD801\uDC00", r"\u{00001f30d}", r"\u{10ffff}", r"\u{0}",
          r"\0", r"\08", r"\7", r"\8", r"\9", r"\37", r"\400", r"\377", r"\?", r"\🌍", r"\\n",
          "🌍", "x", "2", "\u2028", "\u2029", "\\\n", "\\\r\n", "\\\u2028", "\\\u2029"]


def literal_bodies(pool):
    return ["".join(text_rng.choices(pool, k=text_rng.randrange(12))) for _ in range(600)]


snippets = ["'" + body + "'" for body in literal_bodies(pieces)]
template_pieces = pieces + [r"\xZ", r"\u{110000}", r"\uF", r"\${", r"\`", "\r\n", "\r", "\n"]
snippets.extend("tag`" + body + "`" for body in literal_bodies(template_pieces))
text_reference = r"""
const { Script } = require('node:vm');
const snippets = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const units = s => s === undefined ? null : Array.from({length: s.length}, (_, i) => s.charCodeAt(i));
const program = new Script('[' + snippets.join(',') + ']');
const values = program.runInNewContext({
    tag: args => [units(args.raw[0]), units(args[0])]
}, {timeout: 2000});
console.log(JSON.stringify(values.map((v, i) => typeof v === 'string'
    ? [units(snippets[i].slice(1, -1).replace(/\r\n?/g, '\n')), units(v)] : v)));
"""
expected_parts = json.loads(subprocess.check_output(
    ["node", "-e", text_reference], input=json.dumps(snippets).encode(), timeout=10))
for binary in BINARIES:
    mode = binary.parent.name
    subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/textprobe.npk"], check=True, timeout=120)
    output = subprocess.check_output(
        [binary.with_name("textprobe")], input=";".join(snippets).encode(), timeout=10)
    for snippet, want, line in zip(snippets, expected_parts, output.splitlines(), strict=True):
        if json.loads(line) != want:
            raise AssertionError((mode, snippet, want, line))
    print(mode, len(snippets), "raw and cooked UTF-16 values agree")


# Exercise the entire execution path. Compare the byte stream directly
# because the strings contain newlines, NULs, and unpaired surrogates.
quoted = snippets[:600]
joins = [f"{a} + {b}" for a, b in zip(quoted, reversed(quoted))]
joins += [f"{a} + ({x})" for a, x in zip(quoted, ["1/3", "-0", "0/0", "1/-0", "1e20"] * 120)]
joins += [rf"'\u{hi:04x}' + '\u{lo:04x}'" for hi in (0xd800, 0xd83c, 0xdbff, 0xdc00)
          for lo in (0xd800, 0xdc00, 0xdf0d, 0xdfff)]
templates = ["`" + body + "`" for body in literal_bodies(["x", r"\`", r"\${", "\\\n", "\r\n",
                                                            r"\n", r"\uD800", r"\uDF0D", "🌍", r"\0"])]
string_cases = quoted + joins + templates
program = ";\n".join("console.log(" + case + ")" for case in string_cases).encode()
status, expected, error = run("node", program)
if status or error:
    raise AssertionError((status, error[:200]))
for binary in BINARIES:
    status, actual, error = run(binary, program)
    if status or error or actual != expected:
        i = next((j for j, (a, b) in enumerate(zip(actual, expected)) if a != b),
                 min(len(actual), len(expected)))
        raise AssertionError((binary, status, error[:200], i, expected[i:i+32], actual[i:i+32]))
    print(binary, len(string_cases), "executed string expressions agree byte for byte")


def radix_text(bits, base, decimal):
    """Try the nearest integers on each exact radix grid, shortest first."""
    value = struct.unpack(">d", bits.to_bytes(8, "big"))[0]
    if base == 10 or not math.isfinite(value) or value == 0:
        return decimal
    magnitude = abs(value)
    exact = Fraction(magnitude)
    power = math.floor(math.log(magnitude, base))
    step = Fraction(base) ** power
    while step > exact:
        step /= base
        power -= 1
    while step * base <= exact:
        step *= base
        power += 1
    for _ in range(55):
        floor = exact // step
        choices = sorted((floor, floor + 1), key=lambda m: (abs(m * step - exact), m % 2))
        for m in choices:
            try:
                if float(m * step) != magnitude:
                    continue
            except OverflowError:
                continue
            digits = ""
            while m:
                m, d = divmod(m, base)
                digits = "0123456789abcdefghijklmnopqrstuvwxyz"[d] + digits
            if power >= 0:
                digits += "0" * power
            else:
                digits = digits.zfill(1 - power)
                digits = (digits[:power] + "." + digits[power:]).rstrip("0").rstrip(".")
            return (("-" if value < 0 else "") + digits).encode()
        step /= base
        power -= 1
    raise AssertionError((hex(bits), base, "no round-trip representation"))


# Drive the Number operations directly with arbitrary input bit patterns.
# Bits include both zero signs, subnormal and normal boundaries, neighbours
# of 1, the largest finite magnitude, infinities and distinct NaN payloads.
magnitudes = [
    0, 1, 0x000fffffffffffff, 0x0010000000000000,
    0x3fefffffffffffff, 0x3ff0000000000000, 0x3ff0000000000001,
    0x4000000000000000, 0x7fefffffffffffff, 0x7ff0000000000000,
    0x7ff0000000000001, 0x7ff8000000000042,
]
words = [sign | value for sign in (0, 1 << 63) for value in magnitudes]
pairs = [(x, y) for x in words for y in words]
number_seed = 0x640301
number_rng = random.Random(number_seed)
pairs.extend((number_rng.getrandbits(64), number_rng.getrandbits(64)) for _ in range(2048))
operands = b"".join(word.to_bytes(8, "big") for pair in pairs for word in pair)
number_reference = """
const input = require('node:fs').readFileSync(0);
const cell = Buffer.alloc(8);
function bits(x) {
    if (Number.isNaN(x)) return "NaN";
    cell.writeDoubleBE(x);
    return cell.readBigInt64BE().toString();
}
for (let i = 0; i < input.length; i += 16) {
    const x = input.readDoubleBE(i), y = input.readDoubleBE(i + 8);
    const results = [-x, 1/x, x+y, x-y, x*y, x/y, x%y];
    if ((x === y) !== (x == y)) throw Error("unexpected Number equality");
    console.log(...results.map(bits), +Object.is(x,y), +[x].includes(y), +(x === y),
                String(x), bits(Number(String(x))));
}
"""
expected_numbers = subprocess.check_output(
    ["node", "-e", number_reference], input=operands, timeout=10).splitlines()
for i, ((x, _), line) in enumerate(zip(pairs, expected_numbers, strict=True)):
    expected_numbers[i] += b" " + radix_text(x, 2 + i % 35, line.split()[-2])
for binary in BINARIES:
    mode = binary.parent.name
    subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/numberprobe.npk"], check=True, timeout=120)
    probe = binary.with_name("numberprobe")
    refused = subprocess.run([probe], input=operands[:15], capture_output=True, timeout=5)
    if (refused.returncode, refused.stdout, refused.stderr) != (2, b"", b""):
        raise AssertionError((mode, "partial binary64 pair", refused))
    lines = subprocess.check_output([probe], input=operands, timeout=30).splitlines()
    for (x, y), want, got in zip(pairs, expected_numbers, lines, strict=True):
        if got != want:
            raise AssertionError((mode, number_seed, hex(x), hex(y), want, got))
    print(mode, len(pairs), "binary64 pairs agree on arithmetic, equality, decimal and radix output, seed", number_seed)

# One fresh Script context per source. Capture both the last nonempty
# completion and the exact order of effects, including effects before throws.
effect_reference = """
const { Script } = require('node:vm');
const { inspect } = require('node:util');
const inputs = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
function show(v) { return typeof v === 'string' ? v : inspect(v); }
console.log(JSON.stringify(inputs.map(source => {
    const out = [];
    const context = { console: { log(x) { out.push(show(x)); } } };
    if (process.argv[1] === 'console') {
        const { Console } = require('node:console');
        const { Writable } = require('node:stream');
        // A Console instance inherits a second log method. The Node
        // global only has its own, so copy the bound method onto a plain object.
        context.console.log = new Console(new Writable({
            write(chunk, encoding, done) { out.push(chunk.toString().slice(0, -1)); done(); }
        })).log;
    }
    let error = null;
    // Node's stack formatter can call an inherited conversion hook
    // after an uncaught exception. Observe only the script's effects.
    try {
        const script = new Script(source);
        const options = { displayErrors: false };
        if (['Script declarations', 'Implicit globals', 'Eval global declarations',
             'Built-in global properties'].includes(process.argv[1])) {
            // A contextified sandbox intercepts descriptor and deletion
            // operations and cannot be frozen like an ordinary global.
            const vm = require('node:vm');
            const realm = vm.createContext(vm.constants.DONT_CONTEXTIFY);
            realm.console = context.console;
            out.push(show(script.runInContext(realm, options)));
        } else {
            out.push(show(script.runInNewContext(context, options)));
        }
    }
    catch (e) { error = e?.name ?? 'Uncaught'; }
    return [out.map(x => x + '\\n').join(''), error];
})));
"""


def compare_effects(label, programs):
    answers = json.loads(subprocess.check_output(
        ["node", "-e", effect_reference, label], input=json.dumps(programs).encode(), timeout=15))
    for binary in BINARIES:
        for source, (expected, error) in zip(programs, answers, strict=True):
            p = subprocess.run([binary, "--gc-stress", "-p", source], capture_output=True, timeout=5)
            if (p.stdout != expected.encode() or p.returncode != int(error is not None)
                    or (error is None and p.stderr) or (error and f": {error}: ".encode() not in p.stderr)):
                raise AssertionError((binary, source, expected, error, p))
        print(binary, len(programs), label, "completions, effects and error classes agree under forced GC")


# Exercise the real Node console for primitive output. A method read
# precedes argument effects, even when the argument deletes the property.
console_cases = []
for callee in ("console.log", "console['log']", "(console?.log)", "console.log?.",
               "(0,console.log)", "saved", "console?.log?.", "alias.log"):
    for args in ("", "1,-0,2n", "'one',true,null,void 0", "i++,i++", "i++,missing",
                 "(delete console.log,1),i++", "(console=Object(),2)", "(console.log=saved,3)"):
        for edit in ("", "console.log=replacement;", "delete console.log;", "console.log=0;"):
            for dynamic in (False, True):
                call = f"{callee}({args})"
                if dynamic:
                    call = "eval(" + json.dumps(call) + ")"
                console_cases.append("let i=0,alias=console,saved=console.log;"
                                     "function replacement(x){'use strict';saved(this===alias,x);i+=10}"
                                     + edit + call + ";i")
compare_effects("console", console_cases)

# Keep the observable order separate from the completion. Try both
# conversion hints, mutations between lookups, and abrupt returns.
conversion_cases = []
for first in ("return this.n", "return this", "return 'x'", "return 2n", "throw 7",
              "this.toString=()=>42;return this"):
    for second in ("return 'x'", "return this", "return 2", "throw 8"):
        for operator in ("+a", "-a", "~a", "a+1", "1+a", "a+1n", "a*2", "a**2", "a<<1", "a==2",
                         "a==null", "a===2", "a==b", "a<b", "a>b", "a+b", "b-a", "a!=false",
                         "a+(a.n=41,1)", "a++", "++a", "a+=1", "b[a]", "b[a]=console.log(3)",
                         "a in b", "delete b[a]", "a in 1", "null[a]"):
            setup = ("let a=Object(),b=Object();a.n=2;b.x=40;b[2]=42;"
                     "a.valueOf=function(){console.log(1);" + first + "};"
                     "a.toString=function(){console.log(2);" + second + "};"
                     "b.valueOf=()=>{console.log(4);return 3};")
            conversion_cases.append(setup + operator)
compare_effects("ordinary conversion", conversion_cases)

# Mix the three brands, including ordinary overrides and detached calls.
# Return primitives only so host object inspection is outside the comparison.
boxing_cases = []
for value in ("false", "true", "0", "-0", "42", "NaN", "Infinity", "0n", "-42n", "2n**100n"):
    setup = f"let x=Object({value}),p=x.constructor.prototype,k=Object();"
    for expression in ("x.valueOf()", "x.toString()", "x+1", "x+1n", "x==0", "x<1", "!!x",
                       "x===Object(x)", "p.valueOf()", "p.toString()", "k[x]=42;k[x]",
                       "let f=x.valueOf;f()", "x.tag=Object.prototype.toString;x.tag()",
                       "x.valueOf=()=>x;''+x", "delete p.valueOf;+x", "x.constructor(x)",
                       "new x.constructor(x).valueOf()", "x.constructor.name", "x.toString.length"):
        boxing_cases.append(setup + expression)
    for other in ("42", "false", "-1n"):
        for method in ("valueOf", "toString"):
            for result in ("return 16", "throw 1", "return this", "return undefined"):
                boxing_cases.append(setup + f"x.f=Object({other}).{method};"
                                    "k.valueOf=function(){console.log(1);" + result + "};"
                                    "x.f(k,console.log(2))")
    for radix in ("undefined", "1.9", "2", "8", "'10'", "16.9", "36", "37", "Infinity", "2n", "Object(2)"):
        boxing_cases.append(setup + f"x.toString({radix})")
for value in ("false", "0", "0n"):
    for source in ("return true", "return 1.5", "return '42'", "return 42n", "throw 1", "return this",
                   "return eval('42')", "return Function('return 1')"):
        for call in ("f(k)", "o.f(k)", "new f(k).valueOf()", "o.f(k,console.log(2))"):
            boxing_cases.append(f"let f=Object({value}).constructor,k=Object(),o=Object();o.f=f;"
                                "k.valueOf=function(){console.log(1);" + source + "};"
                                "k.toString=()=>{console.log(3);return 'x'};" + call)
compare_effects("primitive boxing", boxing_cases)

# Explicit Number and BigInt conversions at both sides of a rounding
# midpoint. Cover carries, limb boundaries and the overflow threshold.
numeric_cases = []
numeric_rng = random.Random(0x0503)
for shift in (1, 2, 29, 30, 31, 60, 61, 121, 512, 970, 971):
    for high in (2**52, 2**52+1, 2**53-1, numeric_rng.randrange(2**52, 2**53)):
        midpoint = (high << shift) + (1 << (shift - 1))
        for delta in (-1, 0, 1):
            n = midpoint + delta
            for sign in ("", "-"):
                numeric_cases.append(f"Object(0).constructor({sign}{n}n)")
        integer = float(high << shift)
        for sign in ("", "-"):
            numeric_cases.append(f"Object(0n).constructor({sign}{integer!r})")
compare_effects("numeric wrappers", numeric_cases)

# Compare individual UTF-16 units by equality so a lone surrogate never
# passes through either shell's UTF-8 output encoder.
strings_boxed = []
for text in ("", "az", "A🌍", "\0x\ud800", "\udc00\ud800"):
    for key in ("0", "-0", "1", "2n", "3", "'-0'", "'01'", "'1.0'", "'length'", "Object(1)", "4294967295"):
        setup = (f"let s=Object({json.dumps(text)}),k={key},p=s.constructor.prototype;"
                 "function show(v){if(v==='\\ud83c')return 'high';if(v==='\\udf0d')return 'low';"
                 "if(v==='\\ud800')return 'lead';if(v==='\\udc00')return 'trail';return v}")
        for proto in ("", "p[k]='p';"):
            for action in ("show(s[k])", "k in s", "delete s[k]", "s[k]='y';show(s[k])",
                           "s[k]??='y';show(s[k])", "show(s?.[k])", "show(s[k]++)"):
                for strict in ("", "'use strict';"):
                    strings_boxed.append(strict + setup + proto + action)
for first in ("return this", "return 'x'", "return 40n", "return eval('42')", "throw 1", "return undefined"):
    for second in ("return 1", "return this", "throw 2"):
        for call in ("S(k)", "new S(k).valueOf()", "o.S(k,console.log(3))", "new o.S(k).length"):
            strings_boxed.append("let S=Object('').constructor,k=Object(),o=Object();o.S=S;"
                                 "k.toString=function(){console.log(1);" + first + "};"
                                 "k.valueOf=function(){console.log(2);" + second + "};" + call)
compare_effects("String wrappers", strings_boxed)

# Compare each yielded String inside the engine to preserve lone
# surrogates. Include pairs formed only by runtime concatenation.
string_iterators = []
units = ("\0", "a", "\ud7ff", "\ud800", "\udbff", "\udc00", "\udfff", "\ue000")
for left in units:
    for right in units:
        for expr in ("s", "Object(s)", "s[k]()", "{[k]:''[k],toString(){return s}}"):
            for dynamic in (False, True):
                spread = "[..." + expr + "]"
                if dynamic:
                    spread = "eval(" + json.dumps(spread) + ")"
                string_iterators.append(f"let s={json.dumps(left)}+{json.dumps(right)},k=Symbol.iterator,b={spread};"
                                        "console.log(b.length);console.log(b[0]===s);console.log(b[0]===s[0]);"
                                        "b[1]===s[1]")
for result in ("return '🌍x'", "return 42", "return 42n", "return eval(\"'ab'\")",
               "return Symbol()", "return this", "return undefined", "throw 7"):
    for hook in ("toString", "[Symbol.toPrimitive]", "valueOf", "other"):
        for action in ("[...o].length", "o[k]().next().done", "o[k]().next().value.length", "[...o[k]()].length"):
            for strict in ("", "'use strict';"):
                string_iterators.append(strict + "let k=Symbol.iterator,o={[k]:''[k],toString:null,valueOf:null,get "
                                        + hook + "(){console.log(1);return function(h){console.log(h);console.log(this===o);"
                                        + result + "}}};try{" + action + "}catch(e){if(e===7)console.log(7);else throw e}")
compare_effects("String iterator", string_iterators)

# Vary the callee's strictness independently of the caller. A getter
# returning a method is also exercised across scripts by session_matrix.
primitive_members = []
for value in ("false", "true", "-0", "NaN", "1/0", "40+2", "-1n", "2n**80n", "''", "'4'+'2'"):
    setup = f"let v={value},p=v.constructor.prototype;"
    for method in ("function(){return typeof this}", "function(){'use strict';return typeof this}",
                   "function(a=this){return ()=>a===this}", "function(){'use strict';return eval('this===v')}",
                   "()=>this===globalThis", "Object.prototype.toString", "Object.prototype.valueOf", "p.valueOf"):
        for call in ("v.m()", "v['m']()", "(v?.m)()", "v?.m?.()", "(0,v.m)()", "v.m(p.m=0)",
                     "v.m(v=null)", "eval('v.m()')", "tail()", "v.m()()"):
            # Results can include a fresh wrapper or a closure. Observe
            # identity, type and primitive payload without formatting it.
            primitive_members.append(setup + "p.m=" + method + ";function tail(){'use strict';return v.m()}"
                                     + "let r=" + call + ";console.log(typeof r);"
                                     "typeof r==='object'?r.valueOf():typeof r==='function'?r():r")
    for key in ("0", "1n", "'length'", "'x'", "Object('x')"):
        for strict in ("", "'use strict';"):
            for action in ("v[k]", "delete v[k]", "k in v", "v[k]=3", "v[k]??=3", "v[k]++",
                           "++v[k]", "v[k]+=2", "v?.[k]?.valueOf()"):
                primitive_members.append(strict + setup + f"let k={key};p[k]=7;console.log({action});v[k]")
compare_effects("primitive receivers", primitive_members)

symbol_cases = []
for text in ("undefined", "''", "'x'", "'x'+'y'", "null", "42n", "-0", "true", "'🌍'", r"'\0a'"):
    for kind in ("Symbol", "Symbol.for"):
        setup = f"let s={kind}({text}),b=Object(s),o=Object(),t=Symbol.toPrimitive;o[s]=42;"
        for action in ("s.description", "s.toString()", "b.description", "s.valueOf()===s",
                       "b[t]('number')===s", "s==b", "s===b", "s[t].length", "s[t]===s.valueOf",
                       f"s==={kind}({text})", "Symbol.keyFor(s)", "Symbol.keyFor(b)", "o[b]",
                       "b in o", "delete o[b]", "o[s]++", "o.x=s.toString;o.x()", "s+''", "s<1",
                       "''.constructor(s)", "''.constructor(b)", "s.description='y';s.description",
                       "s[t]=0;typeof s[t]", "delete Symbol.toPrimitive", "delete b[t];b[t]()===s",
                       "delete Symbol.prototype[t];''.constructor(b)", "b.valueOf=()=>7;o[b]",
                       "Symbol(s)", "Symbol.for(s)", "new Symbol(s)"):
            for strict in ("", "'use strict';"):
                symbol_cases.append(strict + setup + action)
compare_effects("Symbol", symbol_cases)

# Each conversion logs its receiver, hint and actual argument count.
# Keep primitive results observable even on a path that later throws.
primitive_hooks = []
for result in ("42", "'x'", "2n", "true", "undefined", "null", "s", "this", "eval('42')", "fail()"):
    for where in ("a", "Object.prototype"):
        setup = ("let t=Symbol.toPrimitive,s=Symbol('x'),a=Object(),o=Object();o[s]=2;o.x=3;"
                 "function fail(){throw 7}a.valueOf=()=>{console.log('fallback');return 1};"
                 + where + "[t]=function(h){'use strict';console.log(this===a);console.log(h);"
                 "console.log(arguments.length);return " + result + "};")
        for action in ("a+1", "''+a", "a==42", "s==a", "a<1", "+a", "~a", "a++", "a*2", "a===1",
                       "o[a]", "a in o", "delete o[a]", "o[a]=4;o[s]", "Symbol(a).description",
                       "Symbol.keyFor(Symbol.for(a))", "Symbol.keyFor(a)", "''.constructor(a)",
                       "(0).constructor(a)", "(42).toString(a)", "new Symbol(a)", "Function(a)()",
                       "function f(...x){x.length=a;return x.length}f(1,2)"):
            for dynamic in (False, True):
                expression = "eval(" + json.dumps(action) + ")" if dynamic else action
                primitive_hooks.append(setup + expression)
for left in ("s", "Object(s)", "a"):
    for op in ("-", "*", "/", "%", "**", "&", "|", "^", "<<", ">>", ">>>", "+", "<", "<=", ">", ">=", "==", "!="):
        primitive_hooks.append("let s=Symbol(),a=Object(),b=Object(),t=Symbol.toPrimitive;"
                               "a[t]=h=>{console.log(h);return s};b[t]=h=>{console.log(h);return 2};"
                               f"{left}{op}(console.log(1),b)")
compare_effects("Symbol.toPrimitive", primitive_hooks)

# Borrow Object.prototype.toString before edits. Keep non-string tags
# uncoerced, even when their conversion would throw or log a call.
tag_cases = []
for value in ("Object()", "Object('x')", "Object(1)", "Object(false)", "Object(42n)", "Object(Symbol())",
              "Object", "Function.prototype", "Symbol.prototype", "(1n).constructor.prototype"):
    for tag in ("'Widget'", "''", "'🌍'", "null", "undefined", "false", "42n", "Symbol()", "bad", "Object('Tag')"):
        setup = ("let t=Symbol.toStringTag,bad=Object(),a=" + value + ";"
                 "bad[Symbol.toPrimitive]=()=>{console.log(1);throw 2};a.tag=Object.prototype.toString;")
        for edit in ("a[t]=v", "Object.prototype[t]=v", "a[t]=v;delete a[t]",
                     "delete Symbol.prototype[t];delete (0n).constructor.prototype[t];Object.prototype[t]=v",
                     "a['Symbol.toStringTag']=v", "a[Object(t)]=v"):
            for strict in ("", "'use strict';"):
                tag_cases.append(strict + setup + f"let v={tag};{edit};a.tag()")
for method in ("function read(...a){return a[0]()}", "function read(){return arguments[0]()}"):
    for tag in ("'Bag'", "''", "null", "undefined", "false", "42n", "Symbol()", "Object('Tag')"):
        for action in ("read(f)", "eval('read(f)')", "f()", "read(f)+'!'"):
            tag_cases.append(method + "let f=Object.prototype.toString;"
                             f"Object.prototype[Symbol.toStringTag]={tag};{action}")
compare_effects("object tag", tag_cases)

# Read the same key through a different spelling after definition.
# Repeat in strict code and include computed "__proto__" as ordinary data.
literal_cases = []
for name, access in (("x", "'x'"), ("default", "'default'"), (r"\u0078", "'x'"), ("0x2A", "42n"),
                     ("1e-7", "'1e-7'"), ("0b11n", "3"), ("'🌍'", "'🌍'"), ("[s]", "s"),
                     ("[Object(s)]", "s"), ("['__proto__']", "'__proto__'")):
    for value in ("42", "n++", "null", "void 0", "eval('n+2')", "{x:42}.x", "1n", "'x'"):
        for action in ("a[k]", "a[k]=2", "k in a", "delete a[k]", "a[k]??n", "a[k]===42"):
            for strict in ("", "'use strict';"):
                literal_cases.append(strict + f"let n=40,s=Symbol(),k={access},a={{[k]:0,{name}:{value}}};"
                                     f"console.log(n);{action}")
for key in ("'x'", "s", "42", "null", "true", "''", "1n", "undefined"):
    for body in ("return key", "return eval('key')", "throw 1", "return this"):
        for rhs in ("n", "++n", "eval('n+2')", "missing"):
            for proto in ("", "__proto__:{x:40},", "__proto__:null,", "__proto__:false,"):
                literal_cases.append("let s=Symbol(),n=0,key=" + key + ",k={[Symbol.toPrimitive]:"
                                     "function(h){console.log(h);n++;console.log(n);" + body + "}};"
                                     "let a={" + proto + "[k]:(console.log(n)," + rhs + "),n};"
                                     "console.log(a.n);a[key]")
compare_effects("object literal", literal_cases)

method_cases = []
for name, access in (("x", "'x'"), ("get", "'get'"), ("default", "'default'"), (r"\u0078", "'x'"),
                     ("42n", "42"), ("'🌍'", "'🌍'"), ("[Object(s)]", "s"), ("__proto__", "'__proto__'")):
    getter = f"get {name}(){{console.log(1);return this.n}}"
    setter = f"set {name}(v){{console.log(2);this.n=v;return 0}}"
    method = f"{name}(v=this.n,...r){{console.log(this.n);return v+(r[0]??0)}}"
    for strict in ("", "'use strict';"):
        for create in ("p", "{__proto__:p,n:40}"):
            # Deleting __proto__ must not expose Node's legacy inherited accessor.
            setup = strict + f"let s=Symbol(),k={access},p={{__proto__:null,n:10,"
            before_action = f"}},a={create};let result=("
            after_action = ");console.log(p.n);console.log(a.n);result"
            for fields in (getter, setter, getter + "," + setter, setter + "," + getter,
                           getter + ",[k]:7," + setter, setter + ",[k]:7," + getter,
                           method + "," + getter, setter + "," + method + "," + getter):
                for action in ("a[k]", "a[k]=42", "a[k]++", "a[k]+=2", "a[k]??=1", "a[k]&&=3",
                               "k in a", "delete a[k]&&k in a"):
                    method_cases.append(setup + fields + before_action + action + after_action)
            for fields in (method, getter + "," + method, setter + "," + method, "[k]:0," + method):
                for action in ("a[k]()", "a[k]?.(undefined,2)", "a[k](10,32)", "new a[k]()", "typeof a[k]"):
                    method_cases.append(setup + fields + before_action + action + after_action)
compare_effects("object method", method_cases)

# The source has an inherited key and an own getter. An earlier index
# has already been copied when that getter changes the remaining entries.
spread_cases = []
for key in ("'x'", "9", "'4294967294'", "'4294967295'", "'__proto__'", "Symbol()", "Symbol.iterator", "'🌍'"):
    for effect in ("", "delete this[k];", "this[k]=7;", "this.z=1;", "delete this.f;",
                   "delete this[k];this[k]=6;", "throw 42;", "eval('this[k]=8');"):
        for fields in ("...a", "[k]:0,...a", "...a,[k]:1", "...a,...a"):
            for strict in ("", "'use strict';"):
                for result in ("b[k]", "'z' in b", "b.f"):
                    spread_cases.append(strict + f"let k={key},a={{__proto__:{{[k]:99}},"
                                        "get f(){console.log(1);" + effect + "return 40},[k]:2};"
                                        "let b={__proto__:null," + fields + "};console.log(a[k]);" + result)
for source in ("null", "undefined", "true", "42", "42n", "Symbol()", "'42'", "Object('42')",
               "Object", "function(){}", "(()=>0)", "{get x(){return 42}}"):
    for initial in ("", "x:1,", "set x(v){throw 0},", "__proto__:{set x(v){throw 0}},"):
        for result in ("b[0]", "'length' in b", "'name' in b", "b.x"):
            spread_cases.append("let b={" + initial + "..." + source + "};" + result)
for signature, source in (("x", "arguments"), ("x=0", "arguments"), ("...r", "r"), ("x,...r", "r")):
    for change in ("x=3", "delete a[0]", "a[4294967294]=42", "a[1]=undefined"):
        for result in ("b[0]", "1 in b", "'length' in b", "b[4294967294]"):
            spread_cases.append(f"function f({signature}){{let a={source};{change};let b={{...a}};return {result}}}f(1,2)")
compare_effects("object spread", spread_cases)

# Observe both presence and value. An elision and an explicit undefined
# give the same read, even after copying into an ordinary object.
array_cases = []
for literal in ("[]", "[,]", "[,,]", "[40,]", "[,40,]", "[undefined,,2]", "[40,,]", "[,undefined,2,,]"):
    for edit in ("", "a[0]=1;", "a[1]=undefined;", "a[4294967294]=42;", "delete a[1];",
                 "a.length=1;", "a.length=0;a.length=3;", "a.length=4294967295;"):
        for key in ("0", "1", "2", "'0'", "1n", "-0", "4294967294", "'length'"):
            for result in ("a[k]", "k in a", "b[k]", "k in b"):
                array_cases.append(f"let a={literal},k={key};{edit}let b={{...a}};console.log(a.length);{result}")
for item in ("n", "++n", "void n++", "eval('++n')", "(()=>++n)()", "({get x(){return ++n}}).x",
             "missing", "eval('throw 42')"):
    for prefix in ("", ",", "[n++],,", "(console.log(n),++n),"):
        for suffix in (",", ",,", ",++n", ",(console.log(n),++n),,"):
            for strict in ("", "'use strict';"):
                for dynamic in (False, True):
                    literal = f"[{prefix}{item}{suffix}]"
                    init = "eval(" + json.dumps(literal) + ")" if dynamic else literal
                    array_cases.append(strict + f"let n=0,a=[0];try{{a={init}}}finally{{"
                                       "console.log(n);console.log(a.length);console.log(1 in a)}n")
compare_effects("array literal", array_cases)

array_properties = []
for literal in ("[]", "[,40]", "[40,,]", "((...xs)=>xs)(40)"):
    for key in ("'x'", "'01'", "'-0'", "1.5", "4294967295", "4294967295n", "-1n", "Symbol('x')",
                "'1e0'", "true", "null", "NaN", "Infinity", "undefined", "0n", "-0"):
        for edit in ("a[k]++", "delete a[k]", "a[k]=undefined", "a.length=0", "a[9]=1",
                     "delete a[k];a[k]=42", "a[k]+=eval('2')", "a.length=4294967295"):
            for result in ("a[k]", "k in a", "b[k]", "k in b"):
                array_properties.append(f"let a={literal},k={key};a[k]=40;{edit};let b={{...a}};"
                                        f"console.log(a.length);console.log(0 in a);{result}")
compare_effects("array property", array_properties)

array_prototypes = []
for literal in ("[]", "[,40]", "Array(2)", "new Array(40,2)", "((...xs)=>xs)(40)"):
    for key in ("0", "1", "4294967294", "'x'", "'01'", "4294967295", "Symbol()", "Symbol.toStringTag"):
        for edit in ("a[k]++", "delete a[k]", "a[k]=undefined", "a.length=0", "p[k]=42",
                     "delete p[k]", "a[k]+=eval('2')", "a[k]=(delete p[k],42)"):
            for named in ("", "a.label=1;"):
                for strict in ("", "'use strict';"):
                    array_prototypes.append(strict + f"let a={literal},k={key},p=Array.prototype;{named}p[k]=2;"
                                            f"{edit};let b={{...a}};console.log(a.length);console.log(a[k]);"
                                            "console.log(p[k]);k in b")
for args in ("", "0", "-0", "42", "4294967295", "4294967296", "-1", "0.5", "NaN", "Infinity",
             "undefined", "'2'", "null", "true", "40n", "40,2"):
    for callee in ("Array", "new Array", "[].constructor", "new ([].constructor)"):
        for result in ("a.length", "a[0]", "0 in a", "a.constructor===Array"):
            array_prototypes.append(f"let a={callee}({args});{result}")
compare_effects("array prototype", array_prototypes)

array_children = []
for parent in ("[]", "[,40]", "Array(2)", "((...xs)=>xs)(40)"):
    for key in ("0", "1", "4294967294", "'length'", "'x'", "'01'", "4294967295", "Symbol()"):
        for edit in ("o[k]++", "o[k]=undefined", "o[k]=42", "o.length=-1", "delete p[k]", "p.length=0",
                     "o[k]+=eval('2')", "o[k]=(delete p[k],42)"):
            for proto in ("p", "{__proto__:p}"):
                for strict in ("", "'use strict';"):
                    array_children.append(strict + f"let p={parent},k={key},o={{__proto__:{proto}}};"
                                          f"Array.prototype[k]=2;p[k]=40;{edit};let b={{...o}};"
                                          "console.log(o[k]);console.log(p[k]);console.log(o.length);"
                                          "console.log(p.length);console.log(k in b);delete o[k];o[k]")
for v in ("undefined", "null", "true", "42", "42n", "'abc'", "Symbol()", "Object(2)", "Array",
          "Array.prototype", "[]", "[,,]", "new Array(42)", "{__proto__:[]}", "{}", "(()=>42)"):
    for fn in ("Array.isArray", "([].constructor.isArray)", "test", "holder.test"):
        array_children.append("let test=Array.isArray,holder={test};" + f"{fn}({v})")
compare_effects("array child", array_children)

# Compare every observation separately. Neither a hole nor the value
# undefined ends iteration. Length and elements can both run guest code.
array_iterators = []
for method in (".values", "[Symbol.iterator]", ".keys", ".entries"):
    show = ("if(!r.done){console.log(r.value[0]);console.log(r.value[1])}"
            if method == ".entries" else "console.log(r.value)")
    step = "function step(){let r=i.next();console.log(r.done);" + show + "return r.done}"
    for literal in ("[]", "[,40]", "[40,,]", "new Array(2)", "((...xs)=>xs)(40,2)", "{__proto__:[40,2]}"):
        for edit in ("a[1]=2", "delete a[1]", "a.length=0", "a.length=1", "a[2]=42", "a[1]=undefined",
                     "Array.prototype[1]=42", "delete Array.prototype.values"):
            for dynamic in (False, True):
                action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
                for strict in ("", "'use strict';"):
                    array_iterators.append(strict + f"let a={literal},i=a{method}();" + step
                                           + f"step();{action};step();step();step();a[4]=7;i.next().done")
    # Stop at done for borrowed methods. Node 22 rereads an exhausted
    # object's length. The CLI suite checks permanent exhaustion directly.
    for length in ("undefined", "null", "'1.9'", "-1", "NaN", "Infinity", "1n", "Symbol()",
                   "{valueOf(){console.log(8);return 2}}", "{toString(){return '1'}}",
                   "{get valueOf(){throw 8}}", "{[Symbol.toPrimitive](h){console.log(h);return 1}}"):
        for body in ("return 42", "throw 42", "return eval('40+2')", "return this[1]"):
            array_iterators.append("let a={get length(){console.log(1);return " + length
                                   + "},get 0(){console.log(2);" + body + "},1:2,v:[]" + method + "},i=a.v();"
                                   + step + "let done=false;try{done=step()}finally{if(!done)step()}done")
compare_effects("array iterator", array_iterators)

# Spread copies iterator values, including inherited or missing indices.
# Compare holes, effects before and after a spread, and abrupt exits.
array_spreads = []
for literal in ("[]", "[,40]", "[40,,]", "[undefined,2]", "Array(2)", "((...r)=>r)(40,2)",
                "{__proto__:[40,2]}", "{0:40,1:2,length:2,[Symbol.iterator]:[].values}"):
    for edit in ("a[1]=2", "delete a[0]", "a.length=0", "a[3]=1", "Array.prototype[0]=42",
                 "a[Symbol.iterator]=[].keys", "Array.prototype[Symbol.iterator]=0", "delete Array.prototype.values"):
        for expr in ("[...a]", "[,...a,,]", "[...[...a],...a]", "[log(1),...a,log(2)]"):
            for dynamic in (False, True):
                init = "eval(" + json.dumps(expr) + ")" if dynamic else expr
                array_spreads.append(f"let a={literal},log=console.log;{edit};let b={init};"
                                     "log(b.length);log(0 in b);log(b[0]);log(1 in b);log(b[1]);log(b[2]);b[3]")
# Each getter can run code or throw. Check both receivers, caching of
# next, absence of a return lookup and suppression of later expressions.
for method in ("return it", "return eval('it')", "return null", "throw 1"):
    for step in ("return result", "return eval('result')", "return 0", "throw 2"):
        for done in ("return i++>0", "return {}", "throw 3", "return eval('i++>0')"):
            for value in ("return 42", "throw 4", "return eval('42')", "return undefined"):
                for strict in ("", "'use strict';"):
                    array_spreads.append(strict + "let log=console.log,i=0,result={get done(){log(3);" + done
                        + "},get value(){log(4);" + value + "}},it={get return(){log(5)},get next(){log(2);"
                        + "return function(){log(this===it);" + step + "}}},src={get [Symbol.iterator](){log(1);"
                        + "return function(){log(this===src);" + method + "}}};"
                        + "try{let b=[log(0),...src,log(6)];log(b.length);b[1]}catch(e){if(e===1||e===2||e===3||e===4)log(e);else throw e}")
compare_effects("array spread", array_spreads)

# Property edits must preserve the code target, receiver and captured
# context. Exercise both function and object inheritance on every read.
function_properties = []
for expr in ("function named(){return ++n}", "()=>++n", "({m(){return ++n}}).m", "eval('()=>++n')"):
    for key in ("'x'", "1", "-0", "1n", "'4294967295'", "'constructor'", "Symbol()", "Symbol.iterator"):
        for change in ("f[k]=1", "f[k]++", "f[k]+=2", "delete f[k]", "f[k]=eval('f()')",
                       "f[k]=missing", "f[k]=()=>f()", "f[k]=(delete f[k],f())"):
            for initial in ("f[k]=10", "Function.prototype[k]=10"):
                for strict in ("", "'use strict';"):
                    function_properties.append(strict + f"let n=0,f={expr},k={key},child={{__proto__:f}};{initial};"
                        + "try{" + change + "}catch(e){console.log(7)}let b={...f};console.log(k in b);"
                        + "console.log(b[k]===f[k]);console.log(k in child);"
                        + "console.log(child[k]===Function?0:typeof child[k]==='function'?child[k]():child[k]);f()")
for expr in ("()=>42", "function f(){return 42}", "({m(){return 42}}).m", "Function('return 42')"):
    for target in ("f", "Function.prototype"):
        for hook in ("valueOf", "toString", "[Symbol.toPrimitive]", "other"):
            for result in ("return this()", "return eval('42')", "throw 7", "return this"):
                for use in ("+f", "({[f]:42})[42]"):
                    function_properties.append(f"let f={expr};f.valueOf=f.toString=null;"
                        + ("delete f.valueOf;delete f.toString;Function.prototype.valueOf=Function.prototype.toString=null;"
                           if target != "f" else "")
                        + target + ("." if hook[0] != "[" else "") + hook
                        + "=function(h){console.log(this===f);console.log(h);" + result + "};"
                        + "try{" + use + "}catch(e){if(e===7)console.log(7);else throw e}")
compare_effects("function property", function_properties)

# Compare the public count before and after changing an own or inherited
# descriptor. Defaults and rest affect the count, never the call target.
function_lengths = []
for params in ("", "x", "x,y,z", "...r", "x,...r", "x=1,y", "x,y=1,z,...r", "x,y,z=1,w=2"):
    for expr in (f"function named({params}){{return 42}}", f"({params})=>42",
                 f"({{m({params}){{return 42}}}}).m", f"eval('({params})=>42')",
                 f"Function('{params}','return 42')"):
        for setup in ("", "delete f.length;", "delete Function.prototype.length;",
                      "delete f.length;delete Function.prototype.length;"):
            for edit in ("f.length++", "f.length+=2", "f.length=(delete f.length,40)",
                         "delete f.length", "child.length=40", "f['len'+'gth']=eval('2')"):
                for strict in ("", "'use strict';"):
                    function_lengths.append(strict + f"let f={expr},child={{__proto__:f}};f[0]=1;f.x=2;"
                        + "console.log(f.length);" + setup + "try{" + edit + "}catch(e){console.log(7)}"
                        + "console.log('length' in f);console.log(f.length);console.log(child.length);"
                        + "console.log(({...f}).length);f()")
compare_effects("function length", function_lengths)

# Copy an existing closure to a computed property without renaming
# it. Check inheritance and shadowing after editing the original.
function_names = []
for expr in ("function named(){return 42}", "(function(){return 42})", "()=>42", "(0,()=>42)",
             "({[k](){return 42}})[k]", "({[k]:()=>42})[k]", "eval('let x=()=>42;x')",
             "Function('return 42')"):
    for key in ("'work'", "Symbol('work')", "Symbol()", "Symbol('')"):
        for setup in ("", "delete f.name;", "delete Function.prototype.name;", "delete f.name;delete Function.prototype.name;"):
            for edit in ("f.name='own'", "delete f.name", "child.name='child'", "f.name=(delete f.name,'next')",
                         "f[0]=f", "f[k]=eval('2')"):
                for strict in ("", "'use strict';"):
                    function_names.append(strict + f"let k={key},f={expr},child={{__proto__:f}};"
                        + "console.log(({[k]:f})[k].name);" + setup + "try{" + edit + "}catch(e){console.log(7)}"
                        + "console.log('name' in f);console.log(f.name);console.log(child.name);"
                        + "console.log(({...f}).name);f()")
compare_effects("function name", function_names)

# Vary whether the first operation reads, replaces or inherits a
# prototype. A public property by that name does not imply construction.
constructor_prototypes = []
for expr in ("function F(){return 42}", "function(){return 42}", "(()=>function(){return 42})()",
             "eval('(function(){return 42})')", "Function('return 42')", "()=>42", "({m(){return 42}}).m",
             "eval('()=>42')"):
    for setup in ("", "f.x=f;", "delete f.name;", "delete f.length;"):
        for initial in ("", "saved=f.prototype;", "Function.prototype.prototype=9;", "f.prototype=undefined;"):
            for edit in ("f.prototype=42", "child.prototype=42", "delete f.prototype", "f.prototype={}",
                         "f.prototype=(delete f.prototype,42)", "f[0]=f"):
                for strict in ("", "'use strict';"):
                    constructor_prototypes.append(strict + f"let f={expr},child={{__proto__:f}},saved;"
                        + setup + initial + "try{" + edit + "}catch(e){console.log(7)}"
                        + "let p=f.prototype;console.log('prototype' in f);console.log(p===saved);"
                        + "console.log(p!==undefined && p.constructor===f);console.log(child.prototype===p);"
                        + "console.log('prototype' in {...f});f()")
compare_effects("constructor prototype", constructor_prototypes)

# The getter may run before an argument replaces the public prototype.
# Observe both this and the actual result, including a strict tail call.
guest_construction = []
for body in ("", "return x", "return this", "return {x:9}", "return g()", "return o.g()",
             "try{return g()}finally{this.x=11}", "try{throw 1}finally{return g()}"):
    for parent in ("F.prototype.y=4", "F.prototype=null", "F.prototype=[6]", "F.prototype=g"):
        for argument in ("2", "undefined", "(F.prototype={y:8},3)", "missing"):
            for result in ("return 1", "return {x:7}", "return this", "throw 5"):
                for strict in ("", "'use strict';"):
                    guest_construction.append(strict + "let seen;function g(){console.log(3);" + result + "}"
                        + "g.y=6;let o={x:5,g,get f(){console.log(1);return F}};"
                        + "function F(x=0){console.log(2);seen=this;this.x=x;" + body + "}" + parent + ";"
                        + "let a=new o.f(" + argument + ");console.log(a===seen);console.log(seen.x);"
                        + "console.log(seen.y);console.log(seen[0]);a.x")
compare_effects("guest construction", guest_construction)

# Keep the callee identity independent of its binding, prototype and
# receiver. A nested ordinary function establishes its own new target.
new_targets = []
for read in ("new.target", "eval('new.target')", "(()=>new.target)()", "(()=>eval('new.target'))()",
             "eval('()=>new.target')()", "(function(){return new.target})()", "({m(){return new.target}}).m()", "x"):
    for initial in ("new.target", "eval('new.target')", "(()=>new.target)()", "this"):
        for invoke in ("F()", "o.f()", "new F", "new o.f()"):
            for edit in ("", "F=null;", "o.f=null;", "F.prototype=0;"):
                for strict in ("", "'use strict';"):
                    new_targets.append(strict + "function F(x=" + initial + "){console.log(x===saved);"
                        + edit + "return ()=>" + read + "}let saved=F,o={f:F};let read=" + invoke
                        + ";let a=read();console.log(a===saved);console.log(a===o);a===undefined?1:0")
compare_effects("new.target", new_targets)

# Read the current prototype after both effects. An object saved before
# replacement may still have the original function's default prototype.
instances = []
for item in ("new F", "F.prototype", "F", "[]", "({})", "({__proto__:null})", "1n", "null"):
    for parent in ("p", "{}", "null", "42", "Object.prototype", "Function.prototype", "Array.prototype", "F"):
        for rhs in ("F", "Object", "Array", "Function", "f", "1", "{}", "({m(){}}).m"):
            for strict in ("", "'use strict';"):
                instances.append(strict + "function F(){}let p=F.prototype,f=()=>0;"
                    + "function left(){console.log(1);return " + item + "}"
                    + "function right(){console.log(2);f.prototype=F.prototype=" + parent + ";return " + rhs + "}"
                    + "left() instanceof right()")

# Check the getter, receiver, argument and boolean result separately.
for item in ("({})", "0", "Symbol()", "new F"):
    for action in ("return 0n", "return x", "return {}", "return x instanceof F", "return NaN",
                   "return eval('this===o')", "throw 42", "return Symbol()"):
        for getter in ("return hook", "return null", "return 1", "throw 2", "return eval('hook')",
                       "return undefined", "delete p[k];return hook", "return Function.prototype[k]"):
            for owner in ("p", "{__proto__:p}", "{__proto__:{__proto__:p}}", "{__proto__:p,[k]:hook}"):
                instances.append("function F(){}let k=Symbol.hasInstance,a=" + item + ";"
                    + "function hook(x){console.log(this===o);console.log(x===a);console.log(arguments.length);"
                    + action + "}let p={get [k](){console.log(this===o);" + getter + "}},o=" + owner
                    + ";function test(){'use strict';return a instanceof o}test()")
compare_effects("instanceof", instances)

# Observe an escaped parameter, the public object and a child independently.
# Names on Array.prototype should never participate in these lookups.
argument_members = []
for params, directive in (("x", ""), ("x", "'use strict';"), ("x=0", ""), ("x,x", "")):
    for key in ("'x'", "'length'", "'01'", "4294967295", "Symbol('x')", "0", "1", "4294967294"):
        for edit in ("a[k]+=2", "a[k]=(delete a[k],2)", "a[0]=2", "a[1]=2", "delete a[k]",
                     "o[k]=2", "a[k]=missing", "a[k]=eval('2')"):
            for setup in ("", "a.n=9;", "delete a.length;", "delete a[0];a.n=9;"):
                argument_members.append("let read,k=" + key + ";function f(" + params + "){" + directive
                    + "read=()=>x;return arguments}let a=f(4,5),o={__proto__:a};"
                    + "Object.prototype[k]=3;Array.prototype[k]=8;" + setup
                    + "a[k]=40;console.log(read());" + edit + ";let b={...a};console.log(o[k]);"
                    + "console.log(a[k]);console.log(b[k]);console.log('length' in b);read()")
compare_effects("arguments properties", argument_members)

# Strict writes agree with the reference. Check the sloppy restricted
# setter against the specification separately below.
callee_cases = []
for signature, before, target, expr, dynamic in product(
        ("(){", "(x,x){", "(x=1){", "(...x){", "(x){'use strict';"),
        ("", "a.n=2;", "delete a.callee;", "delete a.length;a.length=2;"),
        ("a", "child"),
        ("t.callee", "delete t.callee", "t.callee=(++n,2)", "t.callee=(n++,missing)",
         "t.callee===f", "'callee' in t", "delete t.callee;t.callee=1", "t.callee===f && (t.callee=++n)"),
        (False, True)):
    code = "eval(" + json.dumps(expr) + ")" if dynamic else expr
    callee_cases.append("function f" + signature + "return arguments}let a=f(4,5),n=0;"
                        + "let child={__proto__:a},t=" + target + ";Object.prototype.callee=3;"
                        + before + "function run(){'use strict';" + code + "}"
                        + "try{run()}finally{console.log(n);console.log('callee' in {__proto__:null,...a});"
                        + "console.log('callee' in {__proto__:null,...child});"
                        + "try{console.log(a.callee===f);console.log(t.callee===f)}catch{console.log(9)}}n")
compare_effects("arguments callee", callee_cases)

# Compare the iterator receiver, the point of each abrupt completion
# and visible edits after array and object spread, including through a child.
argument_iterators = []
for signature, before, receiver, edit, dynamic in product(
        ("(){", "(x,x){", "(x=1){", "(...x){", "(x){'use strict';"),
        ("", "a.n=2;", "delete a.callee;", "delete a.length;a.length=2;"),
        ("a", "child"),
        ("t[k]=method", "delete t[k]", "t[k]=0", "t[k]=()=>{throw 7}", "t[k]=()=>0",
         "delete t[k];t[k]=method", "t[k]=(a[0]=6,f()[k])", "delete a[k];Object.prototype[k]=method"),
        (False, True)):
    code = "eval(" + json.dumps(edit) + ")" if dynamic else edit
    argument_iterators.append("function f" + signature + "return arguments}let a=f(4,5),k=Symbol.iterator;"
                              + "let child={__proto__:a,0:7},t=" + receiver + ";"
                              + "function method(){console.log(this===t);return [this[0]+1].values()}"
                              + before + code + ";try{let out=[...t];console.log(out.length);out[0]}"
                              + "finally{console.log(k in {__proto__:null,...t});console.log(a[k]===f()[k])}")
compare_effects("arguments iterator", argument_iterators)

# Each form selects its callee before evaluating the arguments. A
# detached call must wait for the same effects before it can throw.
function_calls = []
for target, receiver, form, args, dynamic in product(
        ("function(x){return take(this,x,arguments.length)}",
         "function(x){'use strict';return take(this,x,arguments.length)}",
         "function(x=++n,...r){return take(this,x,r.length)}", "x=>take(this,x,0)"),
        ("null", "undefined", "42", "o"),
        ("f.call(", "f.call?.(", "c.call(c,f,", "(0,f.call)("),
        ("", ",++n", ",n++,++n", ",missing", ",(f.call=0,++n)", ",(delete p.call,++n)",
         ",(f=0,++n)", ",(n=1,eval('++n')),missing"),
        (False, True)):
    expr = form + "(n++," + receiver + ")" + args + ")"
    if dynamic:
        expr = "eval(" + json.dumps(expr) + ")"
    function_calls.append("let n=0,o={},f=" + target + ",c=f.call,p=Function.prototype;"
                          "function take(t,x,k){console.log(t===globalThis?1:t===o?2:typeof t);"
                          "console.log(t===null);console.log(k);return x}"
                          "try{" + expr + "}finally{console.log(n);console.log(c===p.call)}")
compare_effects("function call", function_calls)

# The target is checked after argument evaluation, but before length
# conversion. Observe every index and leave the iterator untouched.
function_apply = []
for form, length, index, dynamic in product(
        ("f.apply(o,a)", "f.apply?.(o,a)", "p.apply.call(f,o,a)", "p.apply.apply(f,[o,a])",
         "p.call.apply(f,a)", "p.apply.call({},o,a)", "(0,p.apply)(o,a)", "f.apply(o,a,missing)"),
        ("return 0", "return 1", "return '2.9'", "return -1", "return 1n", "throw 7",
         "return {valueOf(){console.log('n');return 3}}", "return {valueOf(){throw 8}}"),
        ("return 1", "throw 9", "return eval('1')", "delete this[1];return 1",
         "this[1]=4;return 1", "f=0;return 1", "delete p.apply;return 1", "return undefined"),
        (False, True)):
    expr = "eval(" + json.dumps(form) + ")" if dynamic else form
    function_apply.append("let o={},p=Function.prototype,a={__proto__:{get 1(){console.log(this===a);return 6}},"
                          "get length(){console.log('l');" + length + "},get 0(){console.log(0);" + index + "},"
                          "1:2,get 2(){console.log(2);return 3},get [Symbol.iterator](){throw 10}};"
                          "function f(x,y){'use strict';console.log(this===o);console.log(arguments.length);"
                          "console.log(x);return y}try{" + expr + "}finally{console.log(typeof p.apply)}")
compare_effects("function apply", function_apply)

# Change both receiver and prefix across a second bind. Construction
# substitutes the original target and picks up its current prototype.
function_bind = []
for body, first, second, edit, expr in product(
        ("return this===o?7:8", "return {n:9}", "throw 10", "return eval('new.target===F?11:12')"),
        ("o", "null,1", "o,1,2", "42,undefined"),
        ("", ".bind({n:4},3)"),
        ("", "F.prototype={n:6}", "B.prototype={n:0}", "delete F.name;delete F.length"),
        ("B(4)", "B.call({n:5},4)", "B.apply(null,[4])", "new B(4)", "new B", "B.bind(null,4)()")):
    function_bind.append("let o={n:2};function F(x,y){'use strict';console.log(this===o);"
                         "console.log(new.target===F);console.log(arguments.length);console.log(x);console.log(y);"
                         + body + "}let B=F.bind(" + first + ")" + second + ";" + edit + ";"
                         "console.log(B.name);console.log(B.length);let r=" + expr + ";"
                         "if(typeof r==='object'){console.log(r.n);console.log(r instanceof B)}else console.log(r)")
compare_effects("function bind", function_bind)

# Wrapper methods check their brand before converting an argument.
# Other natives ignore the argument or read properties on the receiver.
# A conversion hook can delete the very method awaiting its result.
native_calls = []
native_targets = (
    ("(1).constructor", "null", ""), ("(1n).constructor", "null", ""), ("''.constructor", "null", ""),
    ("Symbol.for", "null", ".description"), ("Symbol", "null", ".description"),
    ("(42).toString", "42", ""), ("(42n).toString", "42n", ""), ("(42n).toString", "42", ""),
    ("(42).toString", "null", ""), ("(42).toString", "Object(42)", ""), ("(42).toString", "{}", ""),
    ("Function", "undefined", "()"), ("Array", "o", ".length"), ("Object", "o", "===x"),
    ("[].values", "o", ".next().value"), ("[].entries", "o", ".next().value[1]"),
    ("Object.prototype.toString", "o", ""), ("Object.prototype.valueOf", "o", "===o"),
    ("Array.isArray", "null", ""), ("(true).constructor", "null", ""),
)
for (target, receiver, suffix), body, form in product(
        native_targets,
        ("return 2", "return undefined", "return Symbol()", "throw 42", "return eval('2')",
         "return 'return 42'", "return 2n", "return 1.5"),
        ("fn.call(", "c.call(fn,", "c.call(c,fn,", "fn.call?.(")):
    native_calls.append("let c=Function.prototype.call,o={length:1,get 0(){console.log(4);return 42},"
                        "get [Symbol.toStringTag](){console.log(5);return 'OK'}},fn=" + target
                        + ",x={[Symbol.toPrimitive](hint){console.log(hint);delete Function.prototype.call;"
                        + body + "}};" + form + receiver + ",x)" + suffix)
compare_effects("forwarded native", native_calls)

native_apply = []
for (target, receiver, suffix), body, form in product(
        native_targets, ("return 2", "return eval('2')", "throw 42", "return 'return 42'"),
        ("fn.apply({receiver},a)", "fn.call.apply(fn,[{receiver},a[0]])")):
    native_apply.append("let o={length:1,get 0(){console.log(4);return 42},"
                        "get [Symbol.toStringTag](){console.log(5);return 'OK'}},fn=" + target
                        + ",a={length:1,get 0(){console.log(0);return {[Symbol.toPrimitive](hint){"
                        + "console.log(hint);delete Function.prototype.apply;" + body + "}}}};"
                        + form.format(receiver=receiver) + suffix)
compare_effects("applied native", native_apply)

native_bind = []
for (target, receiver, suffix), body, form in product(
        native_targets, ("return 2", "return eval('2')", "throw 42", "return 'return 42'"),
        ("fn.bind({receiver},x)()", "fn.bind({receiver})(x)", "fn.bind({receiver}).apply(null,[x])",
         "fn.bind({receiver},x).call(null)")):
    native_bind.append("let o={length:1,get 0(){console.log(4);return 42},"
                       "get [Symbol.toStringTag](){console.log(5);return 'OK'}},fn=" + target
                       + ",x={[Symbol.toPrimitive](hint){console.log(hint);delete Function.prototype.bind;"
                       + body + "}};" + form.format(receiver=receiver) + suffix)
compare_effects("bound native", native_bind)

# Accessor presence needs only a descriptor. Key conversion can reenter,
# throw, mutate the base or produce a Symbol with an equal description.
object_queries = []
for base, body, call, dynamic in product(
        ("null", "undefined", "'🌍'", "[,1]", "function f(a){}", "Object.prototype",
         "{get x(){console.log(0);throw 1},[s]:1}", "{__proto__:{x:1}}"),
        ("return 'x'", "return 'length'", "return s", "return Symbol('s')", "return -0",
         "return eval('1')", "delete o.x;return 'x'", "throw 42"),
        ("Object.hasOwn(o,k)", "Object.hasOwn.call(null,o,k)", "Object.hasOwn.bind(0,o)(k)",
         "Object.hasOwn.apply(0,[o,k])", "p.hasOwnProperty.call(o,k)", "p.hasOwnProperty.apply(o,[k])",
         "p.propertyIsEnumerable.call(o,k)", "p.propertyIsEnumerable.bind(o,k)()"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    object_queries.append("let s=Symbol('s'),o=" + base + ",p=Object.prototype,"
                          "k={[Symbol.toPrimitive](hint){console.log(hint);" + body + "}};" + call)
compare_effects("object queries", object_queries)

object_identity = []
for left, right, call in product(
        ("undefined", "null", "-0", "NaN", "s", "p", "Object.prototype", "Function.prototype"),
        ("null", "0", "NaN", "s", "p", "Object(p)", "{__proto__:p}", "eval.bind(null)"),
        ("Object.is(a,b,console.log(1))", "Object.is.apply(0,[a,b])",
         "Object.prototype.isPrototypeOf.call(a,b)", "Object.prototype.isPrototypeOf.bind(a)(b)")):
    object_identity.append("let s=Symbol(),p={[Symbol.toPrimitive](){throw 1},[Symbol.hasInstance](){throw 2}},"
                           "a=" + left + ",b=" + right + ";" + call)
compare_effects("object identity", object_identity)

# Compare parent identities within the same realm. An argument can
# delete the method already selected for this call. Neither the brand
# nor a user hook should affect the parent of an ordinary object.
parent_reads = []
for base, callee, arg, dynamic in product(
        ("null", "undefined", "0", "false", "'x'", "0n", "Symbol()", "Object(1)", "[]",
         "function f(){}", "(()=>0).bind(0)", "(function(){return arguments})(1)",
         "[].entries()", "'x'[Symbol.iterator]()", "Object.create(null)",
         "{get constructor(){throw 1},get [Symbol.toPrimitive](){throw 2}}"),
        ("Object.getPrototypeOf({arg})", "Reflect.getPrototypeOf({arg})", "get({arg})", "ref.call(1,{arg})",
         "get.apply(null,[{arg}])", "ref.bind(null,{arg})()", "get.call.call(get,0,{arg})", "Reflect.getPrototypeOf?.({arg})"),
        ("x", "(console.log(1),x)", "(delete Object.getPrototypeOf,x)", "(delete Reflect.getPrototypeOf,x)"),
        (False, True)):
    call = callee.format(arg=arg)
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    parent_reads.append("let x=" + base + ",get=Object.getPrototypeOf,ref=Reflect.getPrototypeOf,p=" + call
                        + ";console.log(p===null);p===get(Object(x))")
compare_effects("prototype reads", parent_reads)

created_objects = []
for parent, call, operation, dynamic in product(
        ("null", "undefined", "42", "[]", "function f(){}", "{x:1}", "{get x(){console.log(1);return this.y}}",
         "{set x(v){console.log(v);this.y=v}}"),
        ("Object.create(p)", "make.call(0,p)", "make.bind(null,p)()", "make.apply(null,[p,undefined])"),
        ("o.x", "o.x=2;o.y", "Object.getPrototypeOf(o)===p", "Reflect.getPrototypeOf(o)===p",
         "'x' in o", "Object.hasOwn(o,'x')", "o.x=1;Object.hasOwn(o,'x')", "o.x=2;delete o.x;o.x"),
        (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    created_objects.append("let make=Object.create,p=" + parent + ",o=" + call + ";o.y=42;" + operation)
compare_effects("object creation", created_objects)

# Describe data and accessor fields separately. Printing only
# primitive observations avoids calling a value's conversion hooks.
descriptor_calls = ("Object.getOwnPropertyDescriptor(o,k)", "Reflect.getOwnPropertyDescriptor(o,k)",
                    "get.call(null,o,k)", "read.bind(null,o)(k)")
descriptor_sources = ("{}", "{x:undefined}", "{x:42,0:40}", "{get x(){throw 7}}",
                      "{get x(){console.log(8);return 1},set x(v){console.log(v)}}", "{set x(v){throw v}}",
                      "Object.create({x:42})", "Object.create(null)", "{[sym]:1n}", "{[sym](){}}",
                      "[]", "[,2]", "[undefined]", "Object('xy')", "Object(1)", "function named(a,b){}",
                      "x=>x", "(function f(a){}).bind(0)", "(function(){return arguments})(1,2)",
                      "(function(){'use strict';return arguments})(3)", "Object", "Reflect", "Array", "Array.prototype")
snapshot_observations = (";if(d){console.log(d.enumerable);console.log(d.configurable);console.log(d.writable);"
                         "console.log('value' in d);console.log(typeof d.get);console.log(typeof d.set);"
                         "console.log('set' in d)}d&&typeof d.value==='function'?d.value.name:d?.value")
descriptor_reads = []
for target, key, call, dynamic in product(
        descriptor_sources, ("'x'", "0", "'name'", "'length'", "sym", "'getOwnPropertyDescriptor'"),
        descriptor_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    descriptor_reads.append("let sym=Symbol(),o=" + target + ",k=" + key
                            + ",get=Object.getOwnPropertyDescriptor,read=Reflect.getOwnPropertyDescriptor,d=" + call
                            + snapshot_observations)
compare_effects("own descriptors", descriptor_reads)

# User code runs during key conversion. Test both the observed key
# and when the receiver becomes eligible for lookup.
descriptor_keys = []
for target, hook, call, dynamic in product(
        ("null", "undefined", "'a'", "1", "{x:1}", "[2]", "Object.create({x:42})", "{get x(){throw 7}}"),
        ("toString(){console.log(1);return 'x'}", "toString(){console.log(2);throw 7}",
         "get toString(){console.log(3);return ()=>0}", "toString(){console.log(delete o.x);return 'x'}",
         "toString(){o.x=42;return eval(\"'x'\")}", "toString(){return {}},valueOf(){console.log(4);return -0}",
         "[Symbol.toPrimitive](h){console.log(h);return 'x'}", "[Symbol.toPrimitive](){console.log(5);return {}}"),
        descriptor_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    descriptor_keys.append("let o=" + target + ",k={" + hook
                           + "},get=Object.getOwnPropertyDescriptor,read=Reflect.getOwnPropertyDescriptor,d=" + call
                           + snapshot_observations)
compare_effects("descriptor keys", descriptor_keys)

# Observe the corresponding field in a full snapshot. Log effects
# during the call too, so a getter read cannot silently go unnoticed.
bulk_reads = []
bulk_sources = descriptor_sources[:-1] + (
    "Object.prototype", "Object.getOwnPropertyDescriptors", "'ab'", "42", "true", "sym", "1n", "null", "undefined")
for target, key, call, dynamic in product(
        bulk_sources, ("'x'", "0", "1", "'name'", "'length'", "sym", "Symbol.iterator", "'getOwnPropertyDescriptor'"),
        ("all(o)", "all.call(0,o)", "all.apply(null,[o])", "all.bind(o,o)()"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    bulk_reads.append("let sym=Symbol(),o=" + target + ",k=" + key
                      + ",all=Object.getOwnPropertyDescriptors,bag=" + call
                      + ",d=Object.hasOwn(bag,k)?bag[k]:undefined" + snapshot_observations)
compare_effects("bulk descriptors", bulk_reads)

# Compare the result as well as the descriptor left behind after a
# rejection, a data/accessor transition or an array length change.
definition_calls = ("Object.defineProperty(o,k,p)", "Reflect.defineProperty(o,k,p)",
                    "put.call(null,o,k,p)", "attempt.bind(0,o,k)(p)")
definition_result = (";let answer;try{let r=CALL;answer=r===o?1:r?2:3}catch(e){answer=4}"
                     "console.log(answer);let d=Object.getOwnPropertyDescriptor(o,k)")
definition_sources = ("{}", "{x:1}", "{get x(){return 2}}", "{set x(v){throw v}}",
                      "Object.create({get x(){throw 7}})", "Object.create(null)", "Object('abc')", "function f(x){}")
proposals = ("{}", "{value:42}", "{value:undefined,writable:true}", "{configurable:false,enumerable:true}",
             "{get:undefined}", "{get(){return 1},set(v){}}", "{value:1,get:undefined}", "{set:null}")
definitions = []
for target, key, desc, call, dynamic in product(
        definition_sources, ("'x'", "0", "sym", "'length'"), proposals, definition_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    definitions.append("let sym=Symbol(),o=" + target + ",k=" + key + ",p=" + desc
                       + ",put=Object.defineProperty,attempt=Reflect.defineProperty"
                       + definition_result.replace("CALL", call) + snapshot_observations)
compare_effects("property definitions", definitions)

# Observe key conversion, inherited fields, field order and abrupt
# completion. Invalid get must be detected before a later set read.
conversion_descriptors = (
    "{get value(){console.log(3);return 42}}",
    "{get enumerable(){console.log(1);this.value=42;return true},get writable(){console.log(4)}}",
    "{get configurable(){console.log(2);delete this.value},value:1}",
    "{get value(){console.log(3);throw 7},get get(){console.log(5)}}",
    "{get get(){console.log(5);return 1},get set(){console.log(6)}}",
    "{get value(){console.log(3)},get get(){console.log(5)},get set(){console.log(6)}}",
    "{get writable(){console.log(4);return true},get set(){console.log(6);throw 8}}",
    "{get value(){console.log(3);Object.defineProperty(o,'x',{value:1});return 2}}",
    "{get value(){console.log(3);return eval('42')},get writable(){console.log(4)}}",
    "{get get(){console.log(5);return ()=>2},get set(){console.log(6);return v=>v}}",
    "Object.create({get configurable(){console.log(2);return true},get value(){console.log(3);return 2}})",
    "{get enumerable(){console.log(1);Object.setPrototypeOf(this,{value:2})}}",
    "{get enumerable(){throw 1}}", "null", "42", "{}")
conversion_cases = []
for target, key, desc, call, dynamic in product(
        ("{}", "null"), ("{toString(){console.log(0);return 'x'}}", "{toString(){throw 7}}",
                        "{[Symbol.toPrimitive](h){console.log(h);return 0}}", "'x'"),
        conversion_descriptors, definition_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    conversion_cases.append("let o=" + target + ",k=" + key + ",p=" + desc
                            + ",put=Object.defineProperty,attempt=Reflect.defineProperty,r=" + call
                            + ";r===o?1:r?2:3")
compare_effects("descriptor conversion", conversion_cases)

indexed_definitions = []
for target, setup, key, desc, call in product(
        ("[40,1,2]", "(function f(x,y){return arguments})(40,1,2)"),
        ("0", "Object.defineProperty(o,1,{configurable:false})", "Object.defineProperty(o,1,{writable:false})",
         "Object.defineProperty(o,'length',{writable:false})"),
        ("0", "1", "4", "'length'", "'x'", "sym"), proposals, definition_calls):
    indexed_definitions.append("let sym=Symbol(),o=" + target + ",k=" + key + ",p=" + desc
                               + ",put=Object.defineProperty,attempt=Reflect.defineProperty;" + setup
                               + definition_result.replace("CALL", call) + ";console.log(o.length);console.log(2 in o)"
                               + snapshot_observations)
compare_effects("indexed definitions", indexed_definitions)

# The same proposal may update an own property or shadow an inherited
# one. Check both the target and the new object when using create.
bulk_calls = ("put(o,p)", "make(o,p)", "put.bind(null,o)(p)", "make.call(null,null,p)")
bulk_definitions = []
for target, key, desc, call in product(definition_sources, ("'x'", "0", "sym", "'length'"), proposals, bulk_calls):
    bulk_definitions.append("let sym=Symbol(),o=" + target + ",k=" + key + ",p={before:{value:1},[k]:" + desc
                            + ",after:{value:2}},put=Object.defineProperties,make=Object.create,r=o;"
                            + "try{r=" + call + ";console.log(r===o)}catch{console.log('throw')}"
                            + "console.log(o.before);console.log(r.after);let d=Object.getOwnPropertyDescriptor(r,k)"
                            + snapshot_observations)
compare_effects("bulk definitions", bulk_definitions)

# Change the source during the first read. Log target state from inside
# later descriptor getters so eager application is observable.
bulk_changes = []
for action, second, call, dynamic in product(
        ("0", "delete this.y", "this.y={value:8}", "this.z={value:7}", "delete this.y;this.y={value:9}",
         "Object.defineProperty(this,'y',{enumerable:false})", "Object.defineProperty(this,'y',{get(){throw 7}})",
         "Object.defineProperty(o,'y',{value:0})", "Object.defineProperty(o,'x',{value:1})", "delete this[k]",
         "this[k]={value:9}", "this.y=null", "o.x=3", "throw 7", "eval('delete p.y')",
         "Object.defineProperties(this,{y:{value:{value:4}}})"),
        ("{get value(){console.log(o.x);return 2}}", "{get(){return this.x}}", "{value:0,get:undefined}",
         "{get get(){console.log(o.x);throw 5}}", "{get enumerable(){console.log(3);return true}}",
         "Object.create({get value(){console.log(4);return 7}})", "{get:0,get set(){console.log(9)}}", "{}"),
        bulk_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    bulk_changes.append("let k=Symbol(),o={x:0},r=o,put=Object.defineProperties,make=Object.create,"
                        + "p={get x(){console.log(this===p);" + action + ";return {value:42}},y:" + second
                        + ",[k]:{get value(){console.log(o.x);return 6}}};try{r=" + call
                        + "}catch(e){console.log(typeof e)}console.log(r.x);console.log(r.y);console.log(r.z);r[k]")
compare_effects("bulk descriptor effects", bulk_changes)

bulk_lengths = []
for setup, value, later, call, dynamic in product(
        ("0", "Object.defineProperty(a,1,{configurable:false})", "Object.defineProperty(a,'length',{writable:false})",
         "Object.defineProperty(a,'x',{value:0})"),
        ("0", "1.5", "1n", "4", "{valueOf(){console.log(a.x);return 1}}", "{valueOf(){return ++n}}",
         "{valueOf(){a[2]=4;return 1}}", "{valueOf(){if(++n===2)throw 7;return 0}}"),
        ("{value:42}", "{get value(){console.log(n);return a.length}}", "{get value(){throw 1}}",
         "{get value(){a[3]=3;return 1}}"),
        ("put(a,p)", "put.call(null,a,p)"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    bulk_lengths.append("let a=[40,1,2],n=0,put=Object.defineProperties;" + setup
                        + ";let p={x:{value:8},length:{value:" + value + ",writable:false},y:" + later
                        + "};try{" + call + "}catch(e){console.log(typeof e)}console.log(a.length);console.log(n);"
                        + "console.log(a.x);console.log(a.y);console.log(2 in a);"
                        + "Object.getOwnPropertyDescriptor(a,'length').writable")
compare_effects("bulk length conversion", bulk_lengths)

# All argument expressions run first. Only an object target permits
# key conversion, which can replace a descriptor or the entire chain.
reflect_keys = []
for target, method, body, dynamic in product(
        ("{}", "{x:2}", "Object.create(p)", "[]", "Object('abc')", "1", "undefined", "null"),
        ("get", "has", "set", "deleteProperty"),
        ("return 'x'", "return sym", "return 0", "throw 7", "return {}",
         "delete o.x;return 'x'", "Object.setPrototypeOf(o,p);return 'x'",
         "Object.defineProperty(o,'x',{value:8});return 'x'"), (False, True)):
    call = "Reflect." + method + "(o,key,(console.log(1),4),(console.log(2),r))"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    reflect_keys.append("let sym=Symbol(),p={get x(){console.log(3);return this.n},"
                        "set x(v){console.log(4);this.n=v},[sym]:9},o=" + target
                        + ",key={[Symbol.toPrimitive](hint){console.log(hint);" + body
                        + "}},r={n:6};console.log(" + call + ");console.log(r.n);Object.hasOwn(o,'x')")
compare_effects("Reflect key effects", reflect_keys)

# Accessors use the supplied receiver, even a primitive. Writable
# data instead requires an own receiver descriptor that accepts a write.
reflect_receivers = []
for key, descriptor, receiver, inherited, dynamic in product(
        ("'x'", "0", "'length'", "Symbol()"),
        ("{}", "{value:3,writable:true}", "{get(){console.log(1);return this.n}}",
         "{get(){'use strict';return this===r?7:8}}", "{set(v){console.log(2);this.n=v;return false}}",
         "{set(v){'use strict';console.log(this===r);throw 7}}",
         "{set(v){delete p[k];this.n=v},configurable:true}", "{get(){throw 8},set(v){this.n=v}}"),
        ("o", "{n:1}", "[5]", "Object('hi')", "42", "undefined", "Object.defineProperty({},k,{value:3})",
         "{set [k](v){console.log(9)}}"), (False, True), (False, True)):
    call = "set(o,k,2,r)"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    reflect_receivers.append("let k=" + key + ",set=Reflect.set,p=Object.defineProperty({},k," + descriptor
                             + "),o=" + ("Object.create(p)" if inherited else "p") + ",r=" + receiver
                             + ";try{console.log(" + call + ")}catch(e){console.log(typeof e)}"
                             "console.log(r?.n);console.log(r?.[k]);console.log(Object.hasOwn(o,k));"
                             "Reflect.get(o,k,r)")
compare_effects("Reflect receivers", reflect_receivers)

# The receiver alone determines whether a write invokes ArraySetLength.
# Recheck its current descriptor after both observable conversions.
reflect_lengths = []
for setup, value, target, receiver, dynamic in product(
        ("0", "Object.defineProperty(a,1,{configurable:false})", "Object.defineProperty(a,'length',{writable:false})",
         "Object.defineProperty(p,'length',{value:3})"),
        ("0", "1.5", "1n", "4", "{valueOf(){console.log(++n);return 1}}", "{valueOf(){return ++n}}",
         "{valueOf(){Object.defineProperty(a,'length',{writable:false});return 3}}",
         "{valueOf(){if(++n===2)throw 7;return 0}}"),
        ("a", "p", "Object.create(a)", "{set length(v){console.log(1)}}"), ("a", "p"), (False, True)):
    call = "Reflect.set(" + target + ",'length',v," + receiver + ")"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    reflect_lengths.append("let a=[40,1,2],p={},n=0,v=" + value + ";" + setup
                           + ";try{console.log(" + call + ")}catch(e){console.log(typeof e)}"
                           "console.log(a.length);console.log(2 in a);console.log(n);console.log(p.length===v);"
                           "Object.getOwnPropertyDescriptor(a,'length').writable")
compare_effects("Reflect length conversion", reflect_lengths)

# Enumerate string and Symbol keys in order without depending on an
# array formatter. Distinguish key-only visits from getter calls.
key_methods = ("Reflect.ownKeys", "Object.getOwnPropertyNames", "Object.getOwnPropertySymbols",
               "Object.keys", "Object.values", "Object.entries", "Object.values.bind(null)",
               "Object.entries.bind(null)")
key_lists = []
for method, target, edit, dynamic in product(
        key_methods,
        ("{}", "[,2]", "Object.create({z:0})", "Object('hi')", "(()=>0).bind(null)",
         "(()=>0)", "Object.create(null)", "(function(x){return arguments})(2)"),
        ("o.x=1", "o[10]=3;o[2]=4", "o[s]=5", "o[s]=6;o.y=1;o[t]=7",
         "o.x=1;o.y=2;delete o.x;o.x=3", "Object.defineProperty(o,'x',{value:8})",
         "o[4294967295]=1;o[4294967294]=2", "Object.defineProperty(o,'x',{enumerable:true,get(){throw 7}})"),
        (False, True)):
    call = "f(o)"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    key_lists.append("let s=Symbol(),t=Symbol(),f=" + method + ",o=" + target + ";" + edit
                     + ";let a=" + call + ";for(let i=0;i<a.length;i++){let v=a[i];"
                     "if(Array.isArray(v)){console.log(v[0]);console.log(v[1])}"
                     "else console.log(v===s?'s':v===t?'t':typeof v==='symbol'?'iterator':v)}a.length")
compare_effects("own key lists", key_lists)

key_effects = []
for method, key, change, visible, dynamic in product(
        key_methods, ("'x'", "s", "2", "'z'"),
        ("delete this[k]", "this[k]=8", "this.y=9", "throw 7", "delete this[k];this[k]=5",
         "Object.defineProperty(this,k,{enumerable:false})", "Object.defineProperty(this,k,{enumerable:true})",
         "eval('this[k]=10')"), ("true", "false"), (False, True)):
    call = "f(o)"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    key_effects.append("let s=Symbol(),k=" + key + ",f=" + method
                       + ",o={get first(){console.log(1);" + change + ";return 3}};"
                       "Object.defineProperty(o,k,{enumerable:" + visible
                       + ",configurable:true,writable:true,value:4});let a=" + call
                       + ";for(let i=0;i<a.length;i++){let v=a[i];if(Array.isArray(v)){console.log(v[0]);"
                       "console.log(v[1])}else console.log(v===s?'s':v)}a.length")
compare_effects("enumeration effects", key_effects)

assign_effects = []
for key, target, change, call, dynamic in product(
        ("'x'", "1", "s", "'z'"),
        ("{}", "[]", "Object('hi')", "Object.defineProperty({},k,{value:1})",
         "{set [k](v){console.log(v);this.n=v}}", "Object.create({set [k](v){console.log(v);throw 8}})",
         "{set [k](v){delete p.y;later.a=7}}", "{get [k](){return 5}}"),
        ("delete this.y", "this.y=2", "this.z=3", "later.a=6", "throw 1",
         "Object.defineProperty(this,'y',{enumerable:false})", "eval('this.y=8')", "r.n=42"),
        ("copy(r,p,null,later)", "copy.bind(null,r)(p,p,later)"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    assign_effects.append("let s=Symbol(),k=" + key + ",copy=Object.assign,r=" + target
                          + ",p={get [k](){console.log(1);" + change + ";return 4},y:0},later={};"
                          "try{console.log(" + call + "===r)}catch(e){console.log(typeof e)}"
                          "console.log(Object.hasOwn(r,k));console.log(r[k]);console.log(r.n);"
                          "console.log(r.y);console.log(r.a);Object.keys(r).length")
compare_effects("assignment effects", assign_effects)

# Delegation uses the original receiver and no arguments. A method
# getter may mutate its own slot before returning a callable.
locale_effects = []
for target, getter, body, call, dynamic in product(
        ("{}", "{n:2}", "Object.create({n:4})", "function f(){}"),
        ("return f", "delete this.toString;return f", "return f.bind({n:8})", "throw 1",
         "return 0", "this.n=5;return f", "return eval('f')", "return ()=>this.n"),
        ("return this.n", "return arguments.length", "return eval('this.n')", "throw 2",
         "return undefined", "return this===o", "return 7n", "return 'text'"),
        ("l.call(o,1,2)", "l.bind(o)(1)"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    locale_effects.append("let o=" + target + ",l=Object.prototype.toLocaleString;"
                          "function f(){console.log(this===o);console.log(arguments.length);" + body + "}"
                          "Object.defineProperty(o,'toString',{configurable:true,get(){console.log(this===o);"
                          + getter + "}});try{" + call + "}finally{console.log(o.n)}")
compare_effects("locale delegation", locale_effects)

proto_effects = []
for target, parent, change, dynamic in product(
        ("{}", "Object.create(null)", "function f(){}", "[]", "(function(){return arguments})()",
         "Object('a')", "{['__proto__']:7}", "Object.create({set __proto__(v){console.log(2)}})"),
        ("null", "o", "{n:5}", "Object.create(o)", "undefined", "0", "Symbol()", "Object.prototype"),
        ("o.__proto__=p", "s.call(o,p)", "s.bind(o)(p)", "Reflect.set(o,'__proto__',p)",
         "Reflect.set(Object.prototype,'__proto__',p,o)", "Object.assign(o,{['__proto__']:p})",
         "Object.defineProperty(o,'__proto__',{value:p})", "delete Object.prototype.__proto__;o.__proto__=p"),
        (False, True)):
    if dynamic:
        change = "eval(" + json.dumps(change) + ")"
    proto_effects.append("let d=Object.getOwnPropertyDescriptor(Object.prototype,'__proto__'),s=d.set,o="
                         + target + ",p=" + parent + ";try{" + change + "}finally{console.log(d.get.call(o)===p);"
                         "console.log(Object.hasOwn(o,'__proto__'));console.log(o.n)}o.__proto__===p")
compare_effects("prototype accessor", proto_effects)

legacy_effects = []
for target, key, kind, edit, dynamic in product(
        ("{}", "[]", "Object('a')", "(function(x){return arguments})(3)", "function f(){}",
         "Object.create(null)", "{get x(){console.log(5);return 6}}", "Object.create({set x(v){console.log(4)}})"),
        ("'x'", "0", "s", "'length'"), ("Getter", "Setter"),
        ("console.log(1)", "throw 7", "delete o[k]", "o[k]=8", "eval('o.n=3')",
         "Object.defineProperty(o,k,{value:1})", "o.__proto__=null", "fn=null"), (False, True)):
    call = "def.call(o,key,fn)"
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    legacy_effects.append("let s=Symbol(),o=" + target + ",k=" + key + ",p=Object.prototype,def=p.__define"
                          + kind + "__,find=p.__lookup" + kind + "__,fn=function(v){console.log(this===o);"
                          "this.n=v;return 6},saved=fn,key={toString(){console.log(0);" + edit + ";return k}};"
                          "try{" + call + ";o[k]=2}finally{console.log(find.call(o,k)===saved);"
                          "console.log(o.n);console.log(Object.hasOwn(o,k))}o[k]")
compare_effects("legacy accessors", legacy_effects)

# Observe flags and side effects first, then do the final read. In
# particular no getter should run while walking a seal or a freeze.
locks = ("Object.preventExtensions", "Reflect.preventExtensions", "Object.seal", "Object.freeze")
integrity_effects = []
for key, desc, lock, edit, dynamic in product(
        ("'x'", "3", "Symbol()", "'__proto__'"),
        ("{value:3,configurable:true}", "{value:5,writable:true,enumerable:true}",
         "{get(){console.log(7);return 8},configurable:true}", "{set(v){console.log(v)}}"), locks,
        ("o[k]=9", "delete o[k]", "o[k]++", "console.log(Reflect.set(o,k,4))",
         "Object.defineProperty(o,k,{value:6})", "Object.seal(o)", "Object.freeze(o)",
         "console.log(Reflect.setPrototypeOf(o,null))"), (False, True)):
    if dynamic:
        edit = "eval(" + json.dumps(edit) + ")"
    integrity_effects.append("let k=" + key + ",o=Object.defineProperty(Object.create(null),k," + desc + ");"
                             + lock + "(o);try{" + edit + "}finally{console.log(Reflect.isExtensible(o));"
                             "console.log(Object.isSealed(o));console.log(Object.isFrozen(o));"
                             "console.log(Object.getOwnPropertyDescriptor(o,k)?.writable)}o[k]")
compare_effects("integrity descriptors", integrity_effects)

# Include sparse lengths, named properties, strict stores and parameter
# mapping. Test sealed arrays without elements separately below.
indexed_locks = []
for target, lock, edit, dynamic, strict in product(
        ("[,1]", "[2,,3]", "Object.defineProperty([4],0,{writable:false})", "[5]",
         "f(1)", "f(2,3)", "g(4)", "g(5,6)"), locks,
        ("o[0]=9", "o[1]=7", "delete o[1]", "o.length=0", "o.length=5", "o.x=2",
         "console.log(Reflect.defineProperty(o,0,{value:4}))", "change(8)"), (False, True), ("", "'use strict';")):
    if dynamic:
        edit = "eval(" + json.dumps(edit) + ")"
    indexed_locks.append("let change=v=>v,read=()=>0;function f(x){change=v=>x=v;read=()=>x;return arguments}"
                         "function g(x){'use strict';change=v=>x=v;read=()=>x;return arguments}let o=" + target
                         + ";o.x=1;" + lock + "(o);try{(function(){" + strict + edit + "})()}finally{"
                         "console.log(read());console.log(o[0]);console.log(o[1]);console.log(o.x);"
                         "console.log(o.length);console.log(Object.isSealed(o))}Object.isExtensible(o)")
compare_effects("integrity indexed", indexed_locks)

# A closed target can still call a setter. A closed receiver can
# update existing data but cannot create a shadowing property.
closed_receivers = []
for base, receiver, lock, edit, dynamic in product(
        ("{}", "{x:2}", "{get x(){console.log(1);return 3}}", "{set x(v){console.log(v);this.n=v}}"),
        ("{}", "{x:1}", "{n:2}", "{set x(v){console.log(v+1)}}"), locks,
        ("console.log(Reflect.set(p,'x',7,o))", "o.x=7", "o.y=1", "o.__proto__=null",
         "Object.assign(o,{x:4,y:5})", "o.__defineGetter__('x',()=>3)", "Object.defineProperty(o,'x',{value:8})",
         "console.log(Reflect.setPrototypeOf(o,p))"), (False, True)):
    if dynamic:
        edit = "eval(" + json.dumps(edit) + ")"
    closed_receivers.append("let p=" + base + ",o=Object.setPrototypeOf(" + receiver + ",p);" + lock +
                            "(o);try{" + edit + "}finally{console.log(Object.hasOwn(o,'x'));console.log(o.n);"
                            "console.log(Object.getPrototypeOf(o)===p);console.log(o.x)}o.y")
compare_effects("integrity receivers", closed_receivers)

# A Reflect list is array-like. Neither method consults an iterator.
# Include a throwing length, inherited indices and changes during Get.
reflect_lists = ("[3,4]", "[,5]", "{length:-1}", "null",
                 "{get length(){console.log(1);throw 7}}",
                 "{length:{valueOf(){console.log(2);return 2.9}},0:6,__proto__:{1:8}}",
                 "{length:2,get 0(){console.log(3);this[1]=9;return 2},get [Symbol.iterator](){throw 6}}",
                 "{length:2,get 0(){console.log(4);throw 9},get 1(){console.log(5)}}")
reflect_applications = []
for target, receiver, items, call, dynamic in product(
        ("f", "f.bind({x:3},7)", "(x,y)=>x+y", "0"),
        ("null", "4", "{x:5}", "{get x(){console.log(9);return 8}}"), reflect_lists,
        ("Reflect.apply(t,o,l)", "a.call(null,t,o,l)", "a.bind(null,t,o)(l)", "a(a,null,[t,o,l])"),
        (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    reflect_applications.append("function f(x,y){'use strict';console.log(this===o);console.log(arguments.length);"
                                "console.log(x);return (this?.x??1)+(y??2)}let a=Reflect.apply,o=" + receiver +
                                ",t=" + target + ",l=" + items + ";" + call)
compare_effects("Reflect.apply", reflect_applications)

# Distinguish the final callee, effective new target and prototype.
# A bound wrapper substitutes only when it is the current new target.
reflect_constructions = []
for target, new_target, items, call, dynamic in product(
        ("F", "b", "d", "()=>0"), ("", ",F", ",G", ",b", ",d", ",p", ",undefined", ",()=>0"),
        reflect_lists, ("c(t,l@)", "Reflect.construct(t,l@)", "c.bind(null,t)(l@)", "Reflect.apply(c,0,[t,l@])"),
        (False, True)):
    call = call.replace("@", new_target)
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    reflect_constructions.append("function F(x,y){console.log(arguments.length);console.log(x);console.log(y);"
                                 "this.tag=()=>new.target}function G(){}let b=F.bind(null,10),d=b.bind(0,11),"
                                 "p=G.bind(null),c=Reflect.construct,l=" + items + ",t=" + target + ";"
                                 "Object.defineProperty(p,'prototype',{get(){console.log(this===p);return {x:3}}});"
                                 "let o=" + call + ",k=o.tag();console.log(k===F);console.log(k===G);"
                                 "console.log(k===b);console.log(k===d);console.log(o instanceof F);"
                                 "console.log(o instanceof G);o.x")
compare_effects("Reflect.construct", reflect_constructions)

# Conversion and parsing precede the prototype lookup for wrappers and
# Function. Array gets the prototype before accepting a numeric length.
native_constructions = []
for target, items, parent, call, dynamic in product(
        ("Object", "Array", "Function", "(1).constructor", "true.constructor", "('').constructor",
         "Array.bind(null)", "Symbol"),
        ("[]", "[42]", "[v]", "['return 42']", "[v,2]", "[{toString(){console.log(7);throw 3}}]",
         "{get length(){console.log(8);return 1},0:v}", "[1.5]"),
        ("return {x:4}", "return null", "throw 5", "return eval('({x:2})')"),
        ("Reflect.construct(t,l,b)", "Reflect.apply(Reflect.construct,0,[t,l,b])"), (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    native_constructions.append("let v={toString(){console.log(1);return '42'},valueOf(){console.log(2);return 3}},"
                                "b=Object.bind(null),t=" + target + ",l=" + items + ";"
                                "Object.defineProperty(b,'prototype',{get(){console.log(6);" + parent + "}});"
                                "let o=" + call + ";console.log(typeof o);console.log(Array.isArray(o));"
                                "console.log(o.length);o.x")
compare_effects("Reflect native construction", native_constructions)


# Observe iterator acquisition once, cached next, both entry reads,
# key conversions and any lookup or invocation of return.
iterator_closes = ("", ",return(){console.log(7);return {}}", ",get return(){console.log(8);throw 3}",
                   ",return(){console.log(9);throw 2}")
iterator_calls = ("Object.METHOD(@)", "f(@)", "Reflect.apply(f,1,[@])", "f.bind(null)(@)")
iterator_prefix = ("let p=0,k=Symbol(),key={[Symbol.toPrimitive](h){console.log(h);return k}},"
                   "bad={toString(){console.log(6);throw 5}},a=")
iterator_body = (",i={[Symbol.iterator](){console.log(1);return this},get next(){console.log(2);"
                 "return function(){console.log(p);return p<a.length?{value:a[p++]}:{done:true}}}")
entry_effects = []
for data, close, call, dynamic, strict in product(
        ("[]", "[['x',3]]", "[['x',1],[k,2],['x',4]]", "[['__proto__',6]]", "[['x',1],0]",
         "[{get 0(){console.log(3);this[1]=5;return key}}]", "[{get 1(){throw 3}}]", "[[bad,4]]"),
        iterator_closes, iterator_calls, (False, True), ("", "'use strict';")):
    call = call.replace("METHOD", "fromEntries").replace("@", "i")
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    entry_effects.append(strict + iterator_prefix + data + iterator_body + close + "},f=Object.fromEntries,r="
                         + call + ";console.log(r.x);console.log(r[k]);console.log(Object.hasOwn(r,'__proto__'));"
                         "Reflect.ownKeys(r).length")
compare_effects("Object.fromEntries", entry_effects)

group_effects = []
for data, callback, close, call, dynamic, strict in product(
        ("[]", "[1]", "[1,2,3,4]", "[,2]"),
        ("j%2", "j%2?'x':key", "j?bad:k", "'__proto__'", "v", "1n", "j?missing:0", "j?boom():0"),
        iterator_closes, iterator_calls, (False, True), ("", "'use strict';")):
    call = call.replace("METHOD", "groupBy").replace("@", "i,g")
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    group_effects.append(strict + iterator_prefix + data + iterator_body + close + "},f=Object.groupBy;"
                         "function boom(){throw 4}function g(v,j){console.log(this===undefined);console.log(v);"
                         "console.log(j);return " + callback + "}let r=" + call + ";"
                         "console.log(Object.getPrototypeOf(r)===null);console.log(r[0]?.length);"
                         "console.log(r[k]?.[1]);console.log(r.__proto__?.length);Reflect.ownKeys(r).length")
compare_effects("Object.groupBy", group_effects)

# Observe both routes after a mutation and after a possible second
# write. The first visible property operation may be in generated code.
script_properties = []
for strict in ("", "'use strict';"):
    for declaration in ("var x=40;", "if(false){var x}x=40;", "function x(){}x=40;", "var x;eval('x=40');"):
        for change in ("x+=2", "this.x+=2", "Reflect.set(this,'x',42)", "eval('this.x+=2')",
                       "Object.defineProperty(this,'x',{value:42,writable:false})",
                       "Object.freeze(this)", "Object.seal(this)", "Reflect.deleteProperty(this,'x')"):
            for write in ("", "x++;", "this.x++;", "eval('x+=2');"):
                for read in ("x", "globalThis.x", "get()", "eval('x')", "Function('return x')()",
                             "Reflect.get(this,'x')", "Object.getOwnPropertyDescriptor(this,'x').value",
                             "Object.getOwnPropertyDescriptor(this,'x').writable"):
                    script_properties.append(strict + declaration + "let get=()=>x;" + change
                                             + ";console.log(x);console.log(this.x);" + write + read)
# Replacing an existing script declaration from eval can occur before
# or after the first property access. A direct call inside a function
# targets a local environment, while an indirect call reaches the script.
for declaration in ("var x=40;", "function x(){}x=40;", "var x=40;let getter=()=>x;", "if(false){var x}x=40;"):
    for prepare in ("", "this.x;", "Object.freeze(this);", "Object.seal(this);", "Object.preventExtensions(this);",
                    "Object.defineProperty(this,'x',{writable:false});"):
        for invoke in ("eval(source)", "(0,eval)(source)", "(function(){return eval(source)})()",
                       "(function(){return (0,eval)(source)})()"):
            for body in ("var x", "var x=42", "function x(){return 42}",
                         "function x(){return 0}function x(){return 42}", "'use strict';var x=41",
                         "var x;this.x=42", "x=42", "eval('function x(){return 42}')"):
                script_properties.append(declaration + prepare + "let source=" + json.dumps(body)
                                         + ",err=false;try{" + invoke + "}catch{err=true}"
                                         + "console.log(err);console.log(x===this.x);typeof x==='function'?x():x")
compare_effects("Script declarations", script_properties)

# Exercise implicit global reads, writes, updates, deletions, accessors,
# prototype inheritance and integrity levels through both routes.
implicit_globals = []
for strict in ("", "'use strict';"):
    for setup in ("", "x=40;", "this.x=40;",
                  "Object.defineProperty(this,'x',{value:40});",
                  "Object.defineProperty(this,'x',{value:40,configurable:true});",
                  "Object.defineProperty(this,'x',{get(){console.log(1);return 40},"
                  "set(v){console.log(this===globalThis?v:0)},configurable:true});",
                  "Object.setPrototypeOf(this,{x:40});",
                  "Object.setPrototypeOf(this,{get x(){console.log(2);return 40},"
                  "set x(v){console.log(this===globalThis?v:0)}});"):
        for guard in ("", "Object.preventExtensions(this);", "Object.seal(this);", "Object.freeze(this);"):
            ops = ("x=42", "x+=2", "this.x=42", "delete this.x",
                   "Reflect.deleteProperty(this,'x')" if strict else "delete x",
                   "x=(delete this.x,42)")
            for op in ops:
                # Node v22.22.1 throws ReferenceError on strict writes to
                # an inherited global data property. Check independently below.
                if strict and setup == "Object.setPrototypeOf(this,{x:40});" and op in ("x=42", "x+=2", "x=(delete this.x,42)"):
                    continue
                for read in ("typeof x==='undefined'?0:x", "Object.hasOwn(this,'x')",
                             "eval('typeof x')", "Function('return typeof x')()"):
                    implicit_globals.append(
                        strict + "let err=false,get=()=>x;try{" + setup + guard + op + "}catch{err=true}"
                        "console.log(err);try{console.log(get())}catch{console.log('ref')}" + read)
compare_effects("Implicit globals", implicit_globals)

# Exercise direct, indirect and function-local eval global declarations
# across dormant and active realms, accessors, prototypes and locks.
eval_globals = []
for setup in ("", "x=40;", "this.x=40;", "var x=40;", "let x=40;",
              "Object.defineProperty(this,'x',{value:40,configurable:true});",
              "Object.defineProperty(this,'x',{get(){console.log(1);return 40},"
              "set(v){console.log(v)},configurable:true});",
              "Object.setPrototypeOf(this,{x:40});"):
    for guard in ("", "this.y=0;", "Object.preventExtensions(this);", "Object.freeze(this);"):
        for invoke in ("eval(src)", "(0,eval)(src)",
                       "(function(){return eval(src)})()", "(function(){return (0,eval)(src)})()"):
            for body in ("var x", "var x=42", "function x(){return 42}", "x=42", "delete x",
                         "'use strict';var x=42", "var x=42;delete x", "var x;this.x=42"):
                # Node v22.22.1 deletes a configurable global accessor and
                # fails to recreate it on a non-extensible global. Check below.
                if ("get(){console.log(1);return 40}" in setup and guard == "Object.preventExtensions(this);"
                        and body == "function x(){return 42}" and invoke != "(function(){return eval(src)})()"):
                    continue
                for after in ("delete this.x", "x=17"):
                    eval_globals.append(
                        setup + guard + "let src=" + json.dumps(body) + ",err=false,get=()=>x;"
                        "try{" + invoke + "}catch{err=true}console.log(err);"
                        "console.log(Object.hasOwn(this,'x'));"
                        "try{let v=get();console.log(typeof v==='function'?v():v)}catch{console.log('ref')}"
                        "try{" + after + "}catch{console.log('after')}"
                        "console.log(Object.hasOwn(this,'x'));typeof x")
compare_effects("Eval global declarations", eval_globals)

# Exercise all eleven built-in realm globals across declarations, lazy
# replacement, deletion, recreation, integrity locks and eval.
builtin_globals = []
bh = ("let E=eval,F=Function,D=Object.defineProperty,G=Object.getOwnPropertyDescriptor,"
      "H=Object.hasOwn,P=Object.preventExtensions,S=Object.seal,Z=Object.freeze,"
      "R={set:Reflect.set,del:Reflect.deleteProperty,def:Reflect.defineProperty,"
      "get:Reflect.getOwnPropertyDescriptor},L=console.log,g=this;")
writable_builtins = ("Object", "Function", "Array", "Symbol", "globalThis", "Reflect", "eval", "console")
for name, decl, action, guard in product(
        writable_builtins,
        ("", "var N;", "function N(){return 42}", "let N=42;"),
        ("this[k]=40", "delete this[k]", "def(this,k,{value:40,writable:false,configurable:false})",
         "ev('function N(){return 42}')"),
        ("", "frz(this);")):
    if name == "eval" and ("ev(" in action):
        continue
    d_code = decl.replace("N", name)
    a_code = action.replace("N", name)
    def_fn = "Reflect.defineProperty" if name == "Object" else "Object.defineProperty"
    get_fn = "Reflect.getOwnPropertyDescriptor" if name == "Object" else "Object.getOwnPropertyDescriptor"
    has_fn = "Reflect.has" if name == "Object" else "Object.hasOwn"
    frz_fn = "Reflect.preventExtensions" if name == "Object" else "Object.freeze"
    ev_fn = "this.eval" if decl.startswith("let ") and name == "eval" else "eval"
    builtin_globals.append(
        d_code + f"let k={json.dumps(name)},g=this,err=false,def={def_fn},get={get_fn},"
        f"has={has_fn},frz={frz_fn},ev={ev_fn};{guard}try{{{a_code}}}catch{{err=true}}"
        f"let desc=get(this,k);let out=''+err+','+has(this,k)+','+(desc?desc.writable:0)"
        f"+','+(desc?desc.enumerable:0)+','+(desc?desc.configurable:0)+','+(this===g)"
        f"+','+(typeof {name}==='number'?{name}:typeof {name});out")
for name, setup, action, guard, strict in product(
        writable_builtins,
        ("", "this[k]=40;", "delete this[k];", "D(this,k,{value:40,writable:false,configurable:false});"),
        ("E('var N')", "E('var N=42')", "E('function N(){return 42}')",
         "E('delete N')", "N=42", "R.del(this,k)"),
        ("", "P(this);"), ("", "'use strict';")):
    a_code = action.replace("N", name)
    builtin_globals.append(
        strict + bh + f"let k={json.dumps(name)},err=false;{setup}{guard}"
        f"try{{{a_code}}}catch{{err=true}}L(err);L(H(this,k));"
        f"let desc=G(this,k);L(desc?desc.enumerable:0);L(desc?desc.configurable:0);"
        f"L(F('return this')()===g);typeof {name}==='number'?{name}:typeof {name}")
for name, guard, action, strict in product(
        ("undefined", "Infinity", "NaN"),
        ("", "P(this);", "S(this);", "Z(this);"),
        ("this[k]=1", "delete this[k]", "R.set(this,k,1)", "R.del(this,k)",
         "R.def(this,k,{value:1})", "R.def(this,k,{value:this[k]})",
         "E('var '+k+'=1')", "E('function '+k+'(){}')"),
        ("", "'use strict';")):
    builtin_globals.append(
        strict + bh + f"let k={json.dumps(name)},err=false;{guard}try{{L({action})}}"
        f"catch{{err=true}}L(err);let desc=G(this,k);"
        f"L(desc.writable);L(desc.enumerable);L(desc.configurable);H(this,k)")
compare_effects("Built-in global properties", builtin_globals)

# Observe the original exception, cleanup receiver, number of arguments
# and inside-out order even if the return getter or method throws.
cleanup_effects = []
for cause, cleanup, (item, call), outer in product(
        ("throw 42", "throw err", "missing", "eval('throw 42')", "try{throw err}finally{console.log(5)}",
         "try{throw err}finally{throw 42}"),
        ("return 2", "return null", "throw 1", "return ()=>{throw 0}",
         "return function(){console.log(this===i);return 0}", "return function(){console.log(arguments.length);return {}}",
         "return function(){Object.fromEntries([1])}", "return function(){try{eval('throw 1')}finally{console.log(7)}}"),
        (("{get 0(){bad()}}", "Object.fromEntries(i)"), ("{0:2,get 1(){bad()}}", "Object.fromEntries(i)"),
         ("[{toString:bad},1]", "Object.fromEntries(i)"), ("4", "Object.groupBy(i,bad)"),
         ("4", "Object.groupBy(i,()=>({toString:bad}))"), ("4", "Reflect.apply(Object.groupBy,null,[i,bad.bind(null)])")),
        ("@", "Object.groupBy(j,()=>@)", "Object.fromEntries([[{toString(){return @}},1]])",
         "eval('Object.groupBy(j,()=>@)')")):
    cleanup_effects.append("let err={t:42},i={[Symbol.iterator](){return this},next(){return {value:" + item + "}},"
                           "get return(){console.log(6);" + cleanup + "}},j={[Symbol.iterator](){return this},"
                           "next(){return {value:3}},return(){console.log(9);throw 2}};function bad(){console.log(1);"
                           + cause + "}try{" + outer.replace("@", call) + "}catch(e){console.log(e===err?40:e===42?42:0)}"
                           "finally{console.log(10)}")
compare_effects("iterator cleanup", cleanup_effects)

# Observe the original receiver, including through inherited getters,
# index holes and a setter that replaces the parent during the write.
prototype_targets = ("{}", "[]", "[,2]", "(function(){return arguments})()", "Object.create(null)",
                     "function F(){}", "(()=>0).bind(null)", "Object('a')")
prototype_calls = ("Object.setPrototypeOf(o,p)", "Reflect.setPrototypeOf(o,p)",
                   "change.call(0,o,p)", "set.bind(null,o)(p)")
changed_objects = []
for target, parent, call, operation, dynamic in product(
        prototype_targets, ("null", "{}", "[40]", "{0:40,x:41}", "{get 0(){console.log(1);return this.n}}",
                            "{get x(){console.log(2);return this.n}}",
                            "{set x(v){console.log(v);Object.setPrototypeOf(this,null);this.n=v}}",
                            "{get x(){throw 1}}"),
        prototype_calls, ("o.x", "o.x=41;o.n", "0 in o?o[0]:42", "o[0]=2;Object.hasOwn(o,0)"),
        (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    changed_objects.append("let o=" + target + ",p=" + parent
                           + ",change=Object.setPrototypeOf,set=Reflect.setPrototypeOf;o.n=40;let r=" + call
                           + ";console.log(r===o);console.log(Object.getPrototypeOf(o)===p);" + operation)
compare_effects("prototype changes", changed_objects)

prototype_cycles = []
for target, parent, call, dynamic in product(
        prototype_targets, ("o", "Object.create(o)", "Object.create(Object.create(o))", "Object.setPrototypeOf([],o)",
                            "Object.setPrototypeOf(()=>1,o)", "Object.getPrototypeOf(o)"),
        prototype_calls, (False, True)):
    if dynamic:
        call = "eval(" + json.dumps(call) + ")"
    prototype_cycles.append("let o=" + target + ",p=" + parent
                            + ",change=Object.setPrototypeOf,set=Reflect.setPrototypeOf,prev=Object.getPrototypeOf(o);"
                            + "try{let r=" + call + ";console.log(r===o||r===true)}"
                            + "finally{console.log(prev===Object.getPrototypeOf(o))}")
compare_effects("prototype cycles", prototype_cycles)

# Delete an installed iterator method, then distinguish an absent
# property from a value inherited by Array.prototype itself.
deleted_iterators = []
for key, parent, receiver, edit, dynamic in product(
        ("'entries'", "'keys'", "'values'", "Symbol.iterator"),
        ("null", "{}", "{[k]:40}", "{get [k](){return this.n}}"),
        ("p", "[]", "Object.create([])"),
        ("delete p[k];Object.setPrototypeOf(p,q)", "Reflect.setPrototypeOf(p,q);delete p[k]",
         "delete p[k];Object.setPrototypeOf(p,q);p[k]=41", "Object.setPrototypeOf(p,q);p[k]=41;delete p[k]"),
        (False, True)):
    if dynamic:
        edit = "eval(" + json.dumps(edit) + ")"
    deleted_iterators.append("let p=Array.prototype,k=" + key + ",q=" + parent + ",a=" + receiver
                             + ";a.n=42;" + edit + ";console.log(Object.hasOwn(p,k));console.log(k in a);a[k]")
compare_effects("deleted array iterators", deleted_iterators)

bindings = []
for start in ("-0", "NaN", "Infinity", "false", "null", "undefined", "'-2'", "'a'", "1", "1n", "-2n", "2n**70n"):
    for expr in ("x++", "--x", "++(x)", "(x)--", "x+=x++", "x*=(x=3)", "x+=(x=5n)", "x=(x++,x)"):
        bindings.append(f"let x={start}; console.log({expr}); x")
for op in ("+", "-", "*", "/", "%", "**", "&", "|", "^", "<<", ">>", ">>>"):
    for initial in ("8", "-5", "'8'", "8n", "-5n"):
        for rhs in ("2", "2n", "(x=1,2)", "(x=1n,2n)"):
            bindings.append(f"let x={initial}; console.log(x {op}= {rhs}); x")
for decl in ("var", "let", "const"):
    for expr in ("x", "typeof (x)", "x++", "x=console.log(3)", "x+=console.log(4)"):
        for body in (f"{expr}; {decl} x=1", f"{decl} x=1; {expr}", f"{{ {expr}; {decl} x=1 }}"):
            bindings.append("console.log(7); " + body)
for prefix in ("", "'use strict';"):
    for body in ("missing = console.log(3)", "missing += console.log(3)", "typeof missing",
                 "x=typeof x;typeof x", "undefined=1", "Infinity++", "var NaN=3", "let undefined=0",
                 "let x=1; {let x=2; console.log(x++)} x", "1; {let x=42;} var y"):
        bindings.append(prefix + body)

# Exercise overlapping references and live intermediate values while
# shadowing one of three outer names. Use a separate reproducible stream.
binding_rng = random.Random(402)
assignments = ("=", "+=", "-=", "*=", "^=", "/=", "%=")


def binding_expr(depth):
    name = binding_rng.choice("xyz")
    if not depth:
        return binding_rng.choice((name, f"({name}++)", f"(--{name})", f"(typeof {name})", f"(++({name}))",
                                   f"(console.log({name}))", "'4'", "1n", "true", "null", "1", "-0", "NaN",
                                   "7", "undefined"))
    op = binding_rng.choice(("", "++", "--", *assignments, ",", "+", "-", "===", "<<", ">", "==", "&",
                             "typeof", "log"))
    if op in ("++", "--"):
        return f"(({name}){op})"
    if op in ("typeof", "log"):
        return f"({'typeof' if op == 'typeof' else 'console.log'}({binding_expr(depth - 1)}))"
    if not op:
        return binding_expr(0)
    left = name if op in assignments else binding_expr(depth - 1)
    return f"({left} {op} {binding_expr(depth - 1)})"


for _ in range(700):
    decl = binding_rng.choice(("let", "const", "var"))
    prefix = binding_rng.choice(("", "'use strict';"))
    x, y, z = [binding_rng.choice(("0", "-0", "1n", "3", "true", "'3'", "null", "undefined")) for _ in range(3)]
    shadow = binding_rng.choice("xyz")
    bindings.append(f"{prefix}{decl} x={x}, y={y}, z={z}; {{let {shadow}=1; {binding_expr(3)};}} "
                    f"{binding_expr(4)}; console.log(x); console.log(y); z")
compare_effects("binding", bindings)

# Check both the expression result and the state left by the selected
# arm. An error after a log must preserve just the prefix of that trace.
branches = []
branch_atoms = ("true", "false", "null", "undefined", "-0", "7", "NaN", "Infinity", "0n", "1n<<80n",
                "''", "'0'", "'🌍'", "'a'+'b'", "-1n")
for start in branch_atoms:
    for op in ("&&", "||", "??"):
        for rhs in ("0", "11n", "missing", "1n/0n", "1n+1"):
            right = f"(console.log('right'), {rhs})"
            for decl, token in (("let", op), ("let", op + "="), ("const", op + "=")):
                branches.append(f"{decl} x={start}; console.log(x); console.log(x {token} {right}); x")
        branches.append(f"let x={start}; x {op}= (console.log(x), x=4, x++); x")
    for arm in ("missing", "0n", "-0", "'text'"):
        branches.append(f"let x={start}; (console.log('test'), x) ? (console.log('yes'), {arm})"
                        " : (console.log('no'), x)")

branch_rng = random.Random(403)


def branch_expr(depth):
    name = branch_rng.choice("xyz")
    if not depth:
        return branch_rng.choice((name, f"({name}++)", f"({name}=1)", f"(console.log({name}), {name})",
                                  "missing", "false", "null", "true", "undefined", "1n", "-0", "'a'+'b'"))
    op = branch_rng.choice(("&&", "||", "??", "&&=", "||=", "??=", "?:", "?:", ",", "+"))
    left = name if op.endswith("=") else branch_expr(depth - 1)
    right = branch_expr(depth - 1)
    if op == "?:":
        return f"({left} ? {right} : {branch_expr(depth - 1)})"
    return f"({left} {op} {right})"


for _ in range(500):
    x, y, z = branch_rng.choices(branch_atoms, k=3)
    branches.append(f"let x={x}, y={y}; const z={z}; const result={branch_expr(4)}; "
                    "console.log(x); console.log(y); console.log(typeof result); result")
compare_effects("branch", branches)

# Probe completion values separately from output. Every generated loop
# advances in its header or test even when a nested continue is taken.
controls = []
for value in branch_atoms:
    for yes in (";", "{}", "7", "{let x=1;}", "{1; void 0}", "console.log('yes')", "missing"):
        for no in ("", " else 2;", " else {console.log('no'); 3}"):
            controls.append(f"42; if ({value}) {yes}" + ("" if yes.endswith(("}", ";")) else ";") + no)
for start in ("-1", "0", "1", "2", "3", "1n", "'1'", "NaN"):
    for position in range(5):
        for stop in ("", "break;"):
            arms = [f"case (console.log('test {i}'),{i}): console.log('hit {i}'); {i}; {stop}" for i in range(3)]
            if position < 4:
                arms.insert(position, f"default: console.log('default'); -1; {stop}")
            controls.append(f"let key={start}; 42; switch ((console.log('key'),key))" + "{" + "".join(arms) + "}")
for loop in ("for(let i=0;i<4;i++)", "while(i++<4)", "do"):
    suffix = " while(++i<4);" if loop == "do" else ""
    for test in ("i===0", "i===1", "i===2", "i<4", "false", "true"):
        for action in ("break", "continue", "break outer", "continue outer", "break done"):
            for final in ("", "i;", "let y=i;", "void 0;"):
                controls.append(f"let i=0; 42; done: {{outer: another: {loop} {{let x=i; console.log(x);"
                                f"if({test}) {action}; {final}}}{suffix}}}")

control_rng = random.Random(404)
for _ in range(500):
    width, height = control_rng.randint(1, 5), control_rng.randint(1, 4)
    actions = control_rng.choices(("break", "continue", "continue inner", "break inner", "continue outer",
                                   "break outer", "break end", "score+=x", "score-=j", "console.log(x)"), k=4)
    arms = [f"case {n}: {actions[n]};" for n in range(3)]
    arms.insert(control_rng.randrange(4), f"default: {actions[3]};")
    body = "".join(arms)
    controls.append(f"let score=0; end: {{ outer: for(let i=0;i<{width};i++){{"
                    f"inner: for(let j=0;j<{height};j++){{let x=i*10+j; console.log(x);"
                    f"switch((i+j)%4){{{body}}} score++;}} score+=100;}} }} score")
compare_effects("statement", controls)

# Keep callbacks alive through sibling and recursive invocations. Compare
# effects before throws as well as the completion, without relying on a
# particular host's formatting of function objects.
calls = [
    "function f(n){return n<2?1:n*f(n-1)} f(8)",
    "let f=function g(n){return n?g(n-1):g===f}; f(4)",
    "function f(){return g();function g(){return 3}} f()",
    "let f=0; f(console.log(1), console.log(2))",
    "missing(console.log(42))",
    "function f(){return typeof x} f();let x",
    "let r; function f(n){r=function(){return n};return function(){++n}} let w=f(4);w();w();r()",
    "function f(n){return n?f(n-1)+n:0} f(20)",
    "function f(n,r){let x=n;return n?f(0,function(){return x}):r()} f(7)",
    "let a,b;for(let i=0;i<2;i++){a=b;b=function(){return ++i}} a()+b()",
    "let s;for(let i=0,r=function(){return i};i<3;i++){s=r} s()",
    "function f(a){return function(a){return a}} f(1)(2)",
]
for strict in ("", "'use strict';"):
    for op in ("self=1", "self=null", "x=console.log(3)", "missing=console.log(4)"):
        calls.append("const x=1; let f=function self(){" + strict + op + "; return typeof self}; f()")
    for param in ("n", "n,m", "m,n", "n,n", "n,m,n"):
        if strict and param.count("n") > 1:
            continue
        for args in ("", "1", "2,3", "4,5,6", "7,console.log(1),9,console.log(2)"):
            for body in ("return n", "var n; return ++n", "function n(){return 4} return n()"):
                calls.append(f"function f({param}){{{strict}{body}}} f({args})")
    for decl in ("let", "var"):
        for step in ("i++", "i+=2", "i+=1,j++"):
            for action in ("continue", "continue outer", "break", "break outer", "console.log(j)"):
                for threshold in range(4):
                    calls.append(strict + f"let a,b; outer:for({decl} i=0,j=9;i<4;{step}){{"
                                 "let x=i; a=b; b=function(){return x+10*i+100*j};"
                                 f"if(i==={threshold}){action}; j+=2}} if(a)console.log(a()); b()")

call_rng = random.Random(405)
for _ in range(640):
    start = call_rng.choice(("0", "false", "7", "3n", "'x'", "null", "undefined"))
    var = call_rng.choice(("let", "var", "const"))
    update = call_rng.choice(("x++", "++x", "x+=n", "x=n", "x||=n", "x??=n", "x+=read()", "x-=n"))
    arg = call_rng.choice(("2", "1n", "'!'", "read()", "console.log(0)"))
    actions = call_rng.choices(("a", "b", "read"), k=4)
    calls.append(f"let read; function make(v){{{var} x=v; read=function(){{return x}};"
                 f"return function update(n){{return {update}}}}} let a=make({start}), b=make(4);"
                 + "".join(f"console.log({action}({arg}));" for action in actions) + "read()")
compare_effects("call", calls)

# A strict directive in a function with defaults is illegal even when
# the function would already inherit strictness. Bare strings after the
# prologue and escaped spellings do not introduce a strict directive.
default_signatures = set()
for outer in ("", "'use strict';"):
    for formals in ("x=1", "x=1,x", r"x,\u0078=2", "x,x,y=1", "x=1,y=x,", "x=", "x=(1,2)",
                    "x=eval", "eval=1", "arguments=1", "x=function(y=2){return y}", "x='k' in obj"):
        for body in ("", "let x", "var x", "function x(){}", "return x", "'use strict'", "'other';'use strict'",
                     r"'use\x20strict'", "0;'use strict'", "('use strict')"):
            for start in ("function f", "let f=function"):
                default_signatures.add(f"{outer}{start}({formals}){{{body}}}")
compare_syntax("default parameter", default_signatures)

# Parameter and body closures must keep their own lexical chains even
# when both escape. Compare side effects, throws and final values.
default_calls = []
for prefix in ("", "'use strict';"):
    for init in ("1", "x", "typeof x", "x+1", "y", "typeof y", "(console.log(3),7)", "z"):
        for later in ("a", "++a", "x", "typeof z", "y", "console.log(4)"):
            for args in ("", "undefined,2", "null", "0,3", "console.log(1),console.log(2)"):
                default_calls.append(prefix + f"let x=9,y=5;function f(a={init},y={later}){{"
                                     "var x=1,z=2;console.log(a);return y}f(" + args + ")")
for decl in ("", "var a;", "var a=8;", "if(false){var a}", "function a(){return 4}"):
    for change in ("", "a=7;", "a=null;", "a=read();"):
        for args in ("", "0", "5", "undefined", "null", "2n"):
            default_calls.append("let after;function f(a=3,read=function(){return ++a}){"
                                 + decl + change + "after=function(){return typeof a==='function'?a():a};"
                                 "return read}let r=f(" + args + ");console.log(after());console.log(r());after()")
default_rng = random.Random(406)
for _ in range(400):
    init = default_rng.choice(("1", "x", "inner(1)", "console.log(3)", "y", "typeof b", "a"))
    later = default_rng.choice(("a", "a+1", "++a", "inner(a)", "console.log(a)", "b", "read()"))
    args = default_rng.choice(("", "0", "undefined", "null,5", "console.log(1),console.log(2)", "'x'", "10n"))
    body = default_rng.choice(("var a;", "var x=2;", "var b=3;", "a=b;", "let y=b;", ""))
    default_calls.append("let x=4,y=9;function inner(v,z=v+1){return z}"
                         f"function f(a={init},b={later},read=function(){{return a}}){{{body}"
                         "console.log(a);console.log(b);return read}f(" + args + ")()")
compare_effects("default parameter", default_calls)

rest_signatures = set()
for outer in ("", "'use strict';"):
    for formals in ("...x", "a,...x", "a=1,...x", "x,...x", r"x,...\u0078", "...", "......x", "...x,",
                    "...x,y", "...x=1", "a,a,...x", "...eval", "...arguments", "...yield", "...\nx", "x=2,...y"):
        for body in ("", "let x", "var x", "function x(){}", "return x", "'use strict'", "'other';'use strict'",
                     r"'use\x20strict'"):
            for start in ("function f", "let f=function"):
                rest_signatures.add(f"{outer}{start}({formals}){{{body}}}")
compare_syntax("rest parameter", rest_signatures)

rest_calls = []
for prefix in ("", "'use strict';"):
    for formals in ("...xs", "x,...xs", "x,y,...xs", "x=xs,...xs", "x=console.log(3),...xs"):
        for body in ("", "var xs;", "xs[0]=4;", "xs[1] ??= 2;", "xs[0]++;", "xs.length=0;",
                     "xs[4]=xs[1];", "xs.length='1';", "xs.length=-2;", "xs[0] ||= console.log(4);"):
            for args in ("", "1", "undefined,'2',0", "console.log(1),console.log(2),3", "2n,3n,4n"):
                rest_calls.append(prefix + f"function f({formals}){{{body}console.log(xs.length);"
                                  "console.log(xs[0]);return xs[1]} f(" + args + ")")

# Operate on one escaped array through two names. Observe both length
# and a selection of dense and sparse positions after each sequence.
rest_rng = random.Random(4062)
for _ in range(500):
    parts = ["function make(...xs){return xs} let a=make(0,2,undefined),b=a;"]
    for _ in range(5):
        base = rest_rng.choice(("a", "b"))
        key = rest_rng.choice(("0", "'1'", "2n", "3", "7", "1000", "4294967294", "'length'"))
        op = rest_rng.choice(("=", "+=", "&&=", "||=", "??="))
        rhs = rest_rng.choice(("0", "4", "-1", "'3'", "a[1]", "b[0]++", "a.length", "console.log(5)"))
        parts.append(f"console.log({base}[{key}]{op}{rhs});")
    parts.append("console.log(a.length);console.log(b[0]);console.log(a[1]);b[4294967294]")
    rest_calls.append("".join(parts))
compare_effects("rest parameter", rest_calls)

# Use the same edit sequence on arrays and three arguments layouts.
# Check both sides of any surviving parameter alias after every action.
indexed_edits = []
for start in ("function f(...a){let x=1;", "function f(x){let a=arguments;",
              "function f(x){'use strict';let a=arguments;", "function f(x=2){let a=arguments;"):
    for seed in range(32):
        rng = random.Random(seed)
        parts = [start]
        for _ in range(32):
            key = rng.choice(("0", "1", "2", "4", "7n", "'length'", "4294967294", "-0"))
            value = rng.randrange(10)
            remove, write = f"delete a[{key}]", f"a[{key}]={value}"
            op = rng.choice((remove, remove, write, write, f"a.length={value}", f"x={value}"))
            parts.append(f"console.log({op});console.log({key} in a);console.log(a[{key}]);"
                         "console.log(x);console.log(a.length);")
        indexed_edits.append("".join(parts) + "}f(1,undefined,3)")
compare_effects("indexed edit", indexed_edits)

# Replace the method during the first conversion. Observe both lookups,
# the result identity and edits that survive a failed length assignment.
length_cases = []
for first in ("1", "1.75", "4294967297", "-1.25", "NaN", "Infinity", "' 2 '", "1n"):
    for second in ("return 0", "return -0", "return 1", "return 2", "return 4294967295",
                   "return 1.75", "return NaN", "return 2n", "return this", "throw 7",
                   "a[7]=9;return 1", "a.length=0;return eval('2')"):
        for store in ("r=a.length=k", "r=a['length']=k", "r=a[q]=k", "r=a.length&&=k",
                      "r=a.length??=k", "a.length=0;r=a.length||=k", "with(a){r=length=k}", "r=a[1]=k"):
            length_cases.append(
                "function f(...a){let k=Object(),q=Object(),r;"
                "q.toString=()=>{console.log('key');return 'length'};"
                "k.toString=()=>{console.log('fallback');return '1'};"
                "k.valueOf=function(){console.log('first');this.valueOf=function(){console.log('second');"
                + second + "};return " + first + "};try{" + store + "}finally{"
                "console.log(r===k);console.log(a.length);console.log(1 in a);console.log(a[7])}"
                "return a[0]}f(40,5,6)")
compare_effects("array length", length_cases)

# A nested target may refer to the same array or replace the binding
# while either reference is live. Check short circuits on both sides.
nested_rng = random.Random(43)
nested_updates = []
for _ in range(384):
    start = nested_rng.choice(("'abc'", "1", "0", "undefined", "-0", "NaN", "7n", "null"))
    outer = nested_rng.choice(("+=", "-=", "||=", "&&=", "??=", "=", "*=", "^="))
    inner = nested_rng.choice(("+=", "-=", "||=", "&&=", "??=", "=", "*=", "^="))
    rhs = nested_rng.choice(("a[0]--", "++a[1]", "a[i++]=2", "a['length']--", "a.length", "b[0]()", "b[0](a.length++)"))
    left = nested_rng.choice(("a[0]", "get()[i++]", "get()[0n]", "a.length", "a['length']"))
    right = nested_rng.choice(("a[1]", "get()[i++]", "a[2]", "get().length", "a['length']"))
    nested_updates.append("let i=0; function put(...v){return v} function get(){console.log(i);return a} "
                          f"let a=put({start}, '2', 3);let b=put(function(v=7){{a=put(4,5);return v}});"
                          f"console.log({left} {outer} {right} {inner} {rhs});console.log(i);"
                          "console.log(a[0]);console.log(a[1]);a.length")
compare_effects("nested assignment", nested_updates)

# A name shares only its final position, and only when supplied. Log
# the observable values after a write through either side.
argument_cases = []
for prefix, formals in (("", "x"), ("", "x,x"), ("", "x,y,x"), ("", "x,y"),
                        ("'use strict';", "x"), ("", "x=3"), ("", "x,y=4"), ("", "x,...xs")):
    for actuals in ("", "1", "1,2", "undefined,4,5", "0,2,3", "5n,6n,7n", "'1',null"):
        for change in ("x=9", "a[0]=8", "a[1]=7", "a[2]=6", "a[0]++", "x+=1", "a[1] ??= ++x",
                       "a[0]+=++x", "a.length=0", "a.length='3'", "a[7]=a[0]", "x &&= a[0]++"):
            argument_cases.append(prefix + f"function f({formals}){{let a=arguments;{change};"
                                  "console.log(x);console.log(a.length);console.log(a[0]);"
                                  "console.log(a[1]);return a[2]}f(" + actuals + ")")

# Defaults run with an unmapped object even if the body will declare its
# own arguments. An explicit formal of that name has its own TDZ.
for formals in ("a=arguments.length", "a=arguments[1]", "a=(arguments[1]=7),b", "a=arguments,...xs",
                "a=arguments,arguments", "arguments=3,a=arguments", "a=arguments,b=(arguments=5)"):
    for decl in ("", "var arguments;", "var arguments=3;", "function arguments(){}", "let arguments=6;"):
        for actuals in ("", "undefined,2", "3,5"):
            argument_cases.append("let arguments=1;" + f"function f({formals}){{{decl}"
                                  "console.log(typeof arguments);console.log(a===arguments);"
                                  "return typeof a==='object'?a[1]:a}f(" + actuals + ")")

# Escape the object and a closure over x, then alternate between them.
arg_rng = random.Random(4063)
for _ in range(400):
    formals = arg_rng.choice(("x", "x,x", "x,x,x", "x=5", "x,...r"))
    actuals = arg_rng.choice(("", "1", "undefined,2", "1,2,3", "null,5", "3n"))
    steps = arg_rng.choices(("inc()", "a[0]++", "a[1]=5", "a[2]=4", "a[0] ??= 3",
                             "a[1]+=inc()", "a.length=0", "a[9]=7", "a[0]"), k=5)
    argument_cases.append("let inc;" + f"function make({formals}){{inc=function(){{return ++x}};"
                          "return arguments}let a=make(" + actuals + ");"
                          + "".join(f"console.log({step});" for step in steps)
                          + "console.log(inc());console.log(a[0]);console.log(a[1]);a[2]")
compare_effects("arguments", argument_cases)

# Grouping preserves a member reference. Other expressions can detach
# the function, even when they were evaluated through the same property.
receivers = []
for script in ("", "'use strict';"):
    for directive in ("", "'use strict';"):
        for collect in ("function pack(...a){return a}", "function pack(){return arguments}"):
            for target in ("a[0]", "(((a[0])))", "base()[key()]", "a[0n]", "(0,a[0])",
                           "(true?a[0]:f)", "(a[0]&&f)", "(a[0]||0)", "(a[0]??f)",
                           "(g=a[0])", "(a[0]=f)", "(a[0]||=g)"):
                for args in ("", "2", "a=null", "a[0]=0", "a[1]=7", "a[0](1)", "g(2)", "console.log(4)"):
                    receivers.append(script + collect + "let a=pack(f,3),b=a,g=f;"
                                     "function base(){console.log(1);return a}"
                                     "function key(){console.log(2);return 0}"
                                     "function f(x){" + directive + "console.log(this===b);"
                                     "console.log(this===globalThis);console.log(this===undefined);"
                                     "return this===b?this[1]:typeof this}"
                                     + target + "(" + args + ")")

# An argument can drop the last reference in the caller. A default can
# call a second method before the body observes its own receiver again.
for script in ("", "'use strict';"):
    for collect in ("function pack(...a){return a}", "function pack(){return arguments}"):
        for first in ("this", "this[1]()", "other()", "this[2]++", "this.length", "this[2]=7"):
            for target in ("a[0]", "(a[0])", "(0,a[0])", "a[1]", "a[2]"):
                for args in ("", "undefined", "a=undefined", "3", "console.log(11)", "a[1]()"):
                    # Property access on the global object belongs to 05.
                    # Exercise its identity here and the strict undefined
                    # receiver's TypeError on the other path.
                    default = "this===globalThis?other():" + first
                    receivers.append(script + collect + "function other(){console.log(5);return this}"
                                     "function f(x=" + default + ",y=this,...r){console.log(x===this);"
                                     "console.log(y===this);return this===undefined||this===globalThis?0:this[2]}"
                                     "let a=pack(f,other,4);let v=" + target + "(" + args + ");"
                                     "typeof v==='object'?v===a:v")
# The global receiver survives changes to the writable name.
for script in ("", "'use strict';"):
    for decl in ("", "var globalThis;", "let globalThis=2;", "function globalThis(){return 3}"):
        for change in ("", "globalThis=0;", "globalThis=undefined;", "globalThis=this;", "globalThis=fn;"):
            for end in ("this===globalThis", "fn()===this", "typeof globalThis", "fn()===globalThis", "typeof fn()"):
                receivers.append(script + decl + "function fn(){return this}" + change + end)

# Alternate receivers across nested calls while an outer store is pending.
receiver_rng = random.Random(4064)
for _ in range(400):
    data = receiver_rng.choice(("return arguments", "return r"))
    store = receiver_rng.choice(("a[1]+=", "b[1]??=", "b[1]&&=", "a[1]=", ""))
    script = receiver_rng.choice(("", "'use strict';"))
    calls = receiver_rng.choices(("a[0]", "b[0]", "(a[0])", "(b['0'])", "(a)[0n]"), k=receiver_rng.randrange(1, 10))
    arg = receiver_rng.choice(("1", "2", "false", "3n", "null", "a[1]++", "--b[1]", "(a[1]=b[1])", "(b[1]&&=a[1])"))
    nested = "".join(call + "(" for call in calls) + arg + ")" * len(calls)
    receivers.append(script + "function pack(...r){" + data + "}"
                     "function run(n){console.log(this[1]);this[1]+=n;return this[1]}"
                     "let a=pack(run,3),b=pack(run,5);console.log(" + store + nested + ");a[1]+b[1]")
compare_effects("receiver", receivers)

# Skip an uninterrupted suffix as a unit. A grouped call still keeps
# its receiver, but grouping the result ends the earlier short circuit.
chains = []
for base in ("null", "undefined", "pack(null)", "pack(0)", "pack(f)"):
    for call in ("a?.[key()](arg())", "a[key()]?.(arg())", "a?.[key()]?.(arg())",
                 "(a?.[key()])(arg())", "(a?.[key()])?.(arg())", "(0,a?.[key()])?.(arg())",
                 "(a?.[key()]??f)(arg())", "a?.[key()](a?.[1]??arg())"):
        for tail in (call + "[last()]", call + "?.[last()]", "(" + call + ")[last()]",
                     "(" + call + ")?.[last()]"):
            for result in ("pack(v)", "null"):
                for operation in ("", "delete "):
                    chains.append("function pack(...xs){return xs}function key(){console.log(1);return 0}"
                                  "function arg(){console.log(2);a=null;return 42}"
                                  "function f(v){'use strict';console.log(this===saved);return " + result + "}"
                                  "function last(){console.log(3);return 0}"
                                  "let a=" + base + ",saved=a;" + operation + tail)
compare_effects("optional chain", chains)

arrow_signatures = set()
for outer in ("", "'use strict';"):
    for head in ("x", "async", "eval", "arguments", "yield", "let", "await", "(x)", "()", "(x,)", "(x,y)",
                 "(x,x)", r"(x,\u0078)", "(arguments)", "(eval)", "(x=1)", "(x=1,y=x,)", "(...x)", "(x,...xs)",
                 "(x=3,...x)", "(...x,)", "(...x=2)", "(...x,y)", "(x+=1)", "((x))", "(x.y)", "(x=()=>x)",
                 "(x=(a,b)=>a+b)", "(x=(1,2))", "(x='k' in obj)", "(x, ...y)", "(x=(z=>z)(1))"):
        for body in ("x", "y=>x+y", "x=1", "(x,y)", "x?z=>z:y", "{}", "{return x}", "{let x}", "{var x}",
                     "{'use strict'}", "{function x(){}}", "{'other';'use strict';return arguments}"):
            arrow_signatures.add(outer + "let f=" + head + "=>" + body)
for head in ("x", "()", "(x)", "(x,y)", "(x=1,...r)", "(...x)", "(x,)"):
    for between in (" ", "\n", "/*x*/", "/*\n*/", "\r\n", "\u2028", "\u2029", "//x\n"):
        for suffix in ("=>x", "=>{return 1}", "=>\n{}", "=>", "=>{}()"):
            arrow_signatures.add("let f=" + head + between + suffix)
for context in ("f({})", "a={}", "1+{}", "void {}", "x&&{}", "1?{}:x", "x?y:{}", "({})()", "x,{}",
                "for(let f={};;)break", "`a${{}}`"):
    for arrow in ("x=>x", "()=>x", "(x,y)=>x+y", "(x=>x)", "a=>b=>b", "x=>{}", "x=>({k:x})", "x=>x,y=>y"):
        arrow_signatures.add(context.replace("{}", arrow))
compare_syntax("arrow", arrow_signatures)

# A method returns an arrow that is invoked through another object.
# Strictness, defaults and the second object's identity vary independently.
arrow_calls = []
for script in ("", "'use strict';"):
    for pack in ("function pack(...a){return a}", "function pack(){return arguments}"):
        for head in ("x", "x=1", "x,...r", "x=arguments[0],...r"):
            for body in ("arguments[0]", "x", "this[1]", "this===a", "this===b", "arguments.length",
                         "arguments[0]=v", "x+=v", "this[1]+=v", "arguments[0]+=x"):
                for arrow in ("v=>" + body, "(v=2)=>{return " + body + "}", "()=>v=>" + body):
                    for args in ("3", "undefined,5", "null,6"):
                        make = "function make(" + head + "){get=()=>x;arg=()=>arguments[0];return " + arrow + "}"
                        invoke = "b[0]()(4)" if arrow.startswith("()=>") else "b[0](4)"
                        arrow_calls.append(script + pack + "let get,arg;" + make + "let a=pack(make,7);"
                                           "let b=pack(a[0](" + args + "),8);console.log(" + invoke + ");"
                                           "console.log(get());console.log(arg());a[1]")

# Resolve arguments through intervening arrows, parameters and body vars.
for script in ("", "'use strict';"):
    for prefix in ("", "let arguments=5;", "var arguments;", "function arguments(){return 1}"):
        for head in ("", "x", "arguments", "x=arguments", "arguments=3,y=arguments"):
            for body in ("", "let arguments=6;", "var arguments;", "var arguments=7;"):
                for expr in ("typeof arguments", "arguments===x", "arguments===a"):
                    arrow_calls.append(script + "function make(x){let a=arguments;" + prefix +
                                       "return (" + head + ")=>{" + body + "return ()=>" + expr + "}}make(1)()()")
compare_effects("arrow", arrow_calls)

# Observe successful exits, rethrows, empty completions and the values
# visible to callers after unwinding expressions in progress.
exceptions = []
for strict in ("", "'use strict';"):
    for value in ("undefined", "null", "false", "-0", "7", "NaN", "'caught'", "9007199254740993n"):
        for arm in ("{}", "(e){}", "(e){e}", "(e){let x=e;x}", "(e){console.log(e);e=3;e}",
                    "(e){console.log(typeof e);throw e}", "(e){throw ()=>e}"):
            for action in ("x", "throw x", "fail(x)", "nested(x)", "defaults()", "(()=>{throw x})()"):
                exceptions.append(strict + "let x=" + value + ";function fail(v){throw v}"
                                  "function nested(v){try{fail(v)}catch(t){console.log(t);throw t}}"
                                  "function defaults(a=fail(x)){return a}"
                                  "99;try{try{1;" + action + "}catch" + arm +
                                  "}catch(f){typeof f==='function'?f():f}")

for strict in ("", "'use strict';"):
    for operation in ("missing", "missing++", "x;let x", "const x=4;x=0", "1n/0n", "1n+2", "1n**-1n",
                      "null[0]", "null[1]++", "null[1]=log(1)", "0(log(2))", "((v=w,w=1)=>v)()",
                      "((...r)=>r.length=-1)()", "log(3);throw this"):
        for catch in ("return typeof e", "return ()=>e", "throw e", "throw typeof e", "return e===this"):
            exceptions.append(strict + "function log(x){console.log(x);return x}"
                              "function f(){try{" + operation + "}catch(e){" + catch + "}}"
                              "try{let v=f();typeof v==='function'?typeof v():v}"
                              "catch(x){console.log(typeof x);try{throw x}catch(y){x===y}}")

# Alternate catches within a suspended caller and outside it. Both the
# receiver and a compound assignment can be pending when the callee throws.
exception_rng = random.Random(407)
for _ in range(500):
    prefix = exception_rng.choice(("", "'use strict';"))
    fail = exception_rng.choice(("throw x", "throw -x", "throw x+1", "return x", "throw ++x", "throw x*2"))
    recover = exception_rng.choice(("return e", "return e+1", "throw e", "throw 2*e", "return -e"))
    factory = exception_rng.choice(("function pack(...a){return a}", "function pack(){return arguments}"))
    store = exception_rng.choice(("a[1]+=", "b[1]=", "a[1]&&=", "b[1]-=", "n+=", ""))
    expr = exception_rng.choice(("a[1]++", "b[1]", "++n", "n=4", "f(n)"))
    for _ in range(exception_rng.randrange(1, 9)):
        expr = exception_rng.choice(("a[0]", "b[0]", "f", "rescue", "init")) + "(" + expr + ")"
    exceptions.append(prefix + factory + "let n=2;function f(x){console.log(x);" + fail + "}"
                      "function rescue(x){try{return f(x)}catch(e){console.log(e);" + recover + "}}"
                      "function init(x,y=f(x)){return y}function plus(x){return this[1]+x}"
                      "let a=pack(plus,3),b=pack(rescue,5);try{console.log(" + store + expr +
                      ")}catch(e){console.log(e);n+=e}console.log(a[1]);console.log(b[1]);n")
compare_effects("exception", exceptions)

# Capture a completion before cleanup. Log both the mutation order and
# the eventual result, including a throw replaced by a return or vice versa.
finalizers = []
for value in ("2", "-0", "null", "undefined"):
    for action in ("", "return", "return x", "throw x", "return fail(x)", "return missing", "return ()=>x"):
        for arm in ("", "catch{n+=2}", "catch(e){n+=3;return e}", "catch(e){n+=4;throw e}",
                    "catch(e){n+=5;return ()=>e}"):
            for cleanup in ("", "return x", "throw x", "return ()=>x", "fail(n)", "try{fail(n)}catch{n++}",
                            "try{return 9}finally{n++}", "try{throw 8}finally{return n}"):
                finalizers.append("let n=0;function fail(x){throw x}function f(x){try{n++;" + action + "}" + arm +
                                  "finally{console.log(n);x=7;n+=10;" + cleanup + "}}"
                                  "function see(v){if(typeof v==='function')v=v();"
                                  "console.log(v!==null&&typeof v==='object'?'error':v)}"
                                  "try{see(f(" + value + "))}catch(e){console.log('caught');see(e)}n")

# The final script result can also be the value before a break or
# continue. Test transfers within a cleanup and out to an ancestor.
for action in ("", "1", "let t=2", "throw 3", "4;break", "5;continue", "6;break outer", "7;continue outer"):
    for arm in ("", "catch{8}", "catch(e){e;continue outer}", "catch(e){e;break outer}"):
        for cleanup in ("", "9", "10;break", "11;continue", "12;break outer", "13;continue outer",
                        "inner:{14;break inner}", "try{throw 15}catch(e){e}", "if(j)throw 16"):
            finalizers.append("try{outer:for(let i=0;i<2;++i){for(let j=0;j<2;++j){console.log(i*10+j);"
                              "99;try{" + action + "}" + arm + "finally{console.log(-1);" + cleanup +
                              "}}}}catch(x){console.log('caught');x}")

# Vary nested finalizers, catches inside cleanup, and calls with pending
# indexed references. Keep the generator bounded and deterministic.
cleanup_rng = random.Random(4072)
for _ in range(512):
    body = cleanup_rng.choice(("return n", "return ()=>n", "throw n", "throw ()=>n", "return bad(n)", "++n"))
    for level in range(cleanup_rng.randint(1, 6)):
        arm = cleanup_rng.choice(("", "catch(e){n+=2;return e}", "catch(e){n++;throw e}", "catch{++n}"))
        effect = cleanup_rng.choice(("", "return n", "throw n", "return ()=>n", "bad(n)", "if(n%3)return -n",
                                     "try{bad(n)}catch(e){n=e+1}", "try{n++}finally{n+=2}"))
        body = "try{" + body + "}" + arm + "finally{console.log(" + str(level) + ");++n;" + effect + "}"
    finalizers.append("function bad(x){throw x}function f(n){" + body + "}"
                      "function pack(...r){return r}function add(x){return this[1]+x}"
                      "function read(x){return typeof x==='function'?x():x}"
                      "let a=pack(add,2);try{a[1]+=a[0](read(f(1)))}catch(x){console.log(read(x))}a[1]")
compare_effects("finally", finalizers)

# Check these against the specified results independently. Node v22.22.1
# differs on two finalizers, two assignments whose RHS creates a new
# binding, global declaration preflight, a default parameter conflict,
# compound key reuse, two ArraySetLength cases with ToUint32(-1),
# three with assignments whose RHS deletes the chosen property and
# the length getter of an exhausted array-like iterator. It also
# suppresses restricted arguments setter exceptions in sloppy code
# and overlooks writable length on non-extensible arrays without elements.
# Object.fromEntries also closes on abrupt next, done and value in
# this Node version. IteratorStepValue failures propagate directly.
# Node also rejects strict writes to inherited global data properties
# and deletes configurable global accessors when eval replaces them on
# a non-extensible global object.
for source, expected, observed in (
    ("'use strict';Object.setPrototypeOf(globalThis,{x:40});"
     "try{x=42;Object.hasOwn(globalThis,'x')?globalThis.x:0}catch{0}", "42", "0"),
    ("Object.defineProperty(globalThis,'x',{get(){return 40},configurable:true});"
     "Object.preventExtensions(globalThis);"
     "try{eval('function x(){return 42}');x()}catch{Object.hasOwn(globalThis,'x')?1:0}", "42", "0"),
    ("let i={[Symbol.iterator](){return this},next(){throw 42},get return(){n=0}},n=42;"
     "try{Object.fromEntries(i)}catch(e){e===42?n:0}", "42", "0"),
    ("let i={[Symbol.iterator](){return this},next(){return {get done(){throw 42}}},return(){n=0}},n=42;"
     "try{Object.fromEntries(i)}catch(e){e===42?n:0}", "42", "0"),
    ("let i={[Symbol.iterator](){return this},next(){return {get value(){throw 42}}},return(){n=0}},n=42;"
     "try{Object.fromEntries(i)}catch(e){e===42?n:0}", "42", "0"),
    ("let a=Object.seal([]);!Object.isFrozen(a)&&Reflect.set(a,'length',42)?a.length:0", "42", "0"),
    ("let a=Object.preventExtensions(Array(3));Object.freeze(a);!Reflect.set(a,'length',42)"
     "&&!Object.getOwnPropertyDescriptor(a,'length').writable?42:0", "42", "0"),
    ("function f(x=0){return arguments}let a=f();try{a.callee=0}catch{42}", "42", "0"),
    ("function f(){'use strict';return arguments}let a=f(),o={__proto__:a},n=0;"
     "try{o.callee}catch{n+=40}try{o.callee=(n++,7)}catch{n++}n", "42", "41"),
    ("function f(x=1){let i=0;with(arguments){try{callee=(i=40)}catch{return i+2}}}f()", "42", "undefined"),
    ("let n=0,i={get length(){n++;return 0},v:[].values}.v();i.next();i.next();n", "1", "2"),
    ("let a=[],x=8;a.x=40;with(a){x+=(delete a.x,2)}x===8?a.x:0", "42", "0"),
    ("let a=[],x=7;a.x=40;with(a){try{(function(){'use strict';x+=(delete a.x,2)})();0}"
     "catch(e){'x' in a?0:x+35}}", "42", "0"),
    ("let a=[],x=7;a.x=40;with(a){try{eval(\"'use strict';x+=(delete a.x,2)\");0}"
     "catch(e){'x' in a?0:x+35}}", "42", "0"),
    ("for(let i=0;i<1;i++)try{4}finally{inner:{break inner}}", "4", "undefined"),
    ("try{try{4}finally{throw 3}}catch{}", "undefined", "4"),
    ('"use strict";try{x=(0,eval)("x=2")+1}catch{}x', "2", "3"),
    ('let x=7;function f(){x=eval("var x=1;3");return x}f()+":"+x', "1:3", "3:7"),
    ('let x=1;try{(0,eval)("function y(){};var x")}catch{}typeof y', "undefined", "function"),
    ('function f(x=eval("var arguments=4")){return arguments}try{f()}catch{42}', "42", "4"),
    ("let k=Object(),a=Object(),n=0;a.x=40;k.toString=()=>{n++;return 'x'};a[k]+=2;n", "1", "2"),
    ("function f(...a){let n=0,k=Object();k.valueOf=()=>++n===1?-1:0;"
     "try{a.length=k}catch{return -1}return a.length}f(42)", "-1", "0"),
    ("function f(...a){let n=0,k=Object();k.valueOf=()=>++n===1?-1:4294967295;"
     "try{a.length=k}catch{return -1}return a.length}f(42)", "4294967295", "-1"),
):
    for binary in BINARIES:
        actual = subprocess.run([binary, "--gc-stress", "-p", source], capture_output=True, timeout=5)
        if actual.returncode or actual.stderr or actual.stdout != (expected + "\n").encode():
            raise AssertionError((binary, source, expected, actual))
    reference = subprocess.check_output(["node", "-p", source], text=True, timeout=5).strip()
    if reference != expected:
        if reference != observed:
            raise AssertionError((source, expected, reference))
        print(source, "evaluates to", expected, "Node reports", reference)

# Vary object environment presence, lexical shadowing and closure lifetime.
# The two records are distinct, even when they have the same shape.
with_cases = []
factory = ("function array(...a){return a}function args(){return arguments}"
           "function other(x=0){return arguments}")
objects = ("array()", "array(3,4)", "args(1)", "other(5,6,7)")
for outer in objects:
    for inner in (*objects, "null"):
        for decl in ("", "let length=5;", "const length=6;", "let x=7;"):
            for expr in ("length", "typeof length", "typeof unknown", "++length", "length--",
                         "length+=(x=4)", "length=(x++,1)", "length=(b=null,2)", "length||=9",
                         "length&&=0", "length??=unknown", "x+=length", "values++"):
                with_cases.append(factory + f"let a={outer},b={inner},x=2,values=3,action;"
                                  "with(a){with(b){" + decl + "action=()=>(" + expr + ")}}"
                                  "console.log(action());console.log(a.length);console.log(b&&b.length);"
                                  "console.log(x);console.log(values);action()")

for strict in ("", "'use strict';"):
    for callee in ("length", "(length)", "(0,length)", "(true?length:0)", "read", "(read)"):
        for argument in ("0", "x++", "length=9", "read(2)"):
            for body in ("return this===a", "return this===undefined", "return x+y", "throw x"):
                with_cases.append(factory + "let x=1,a=args(4);function read(y){" + strict + body + "}"
                                  "a.length=read;try{with(a){console.log(" + callee + "(" + argument + "))}}"
                                  "catch(e){console.log('caught');console.log(e)}x")

# Interleave closures, catches, finalizers and fresh object environments.
# A function expression adds an arguments object while an arrow inherits one.
scope_rng = random.Random(40901)
operations = ("length", "x", "x+=length", "x=arguments[0]", "length++", "++length", "++x",
              "length+=length--", "length+=x", "length ||= 1", "length ??= 1", "length &&= 4",
              "length=1.5", "typeof length", "typeof unknown", "length += (x++, x+1)",
              "length = (x++, length? 4:5)", "typeof arguments", "arguments.length", "++values")
for _ in range(768):
    action = "return " + scope_rng.choice(operations) + ";"
    for _level in range(scope_rng.randint(2, 9)):
        kind = scope_rng.randrange(8)
        if kind == 0:
            action = "return (()=>{" + action + "})();"
        elif kind == 1:
            action = "return (function named(){" + action + "})(4,5);"
        elif kind == 2:
            name = scope_rng.choice(("length", "x", "values"))
            action = f"{{let {name}={scope_rng.randrange(6)};" + action + "}"
        elif kind == 3:
            action = "try{" + action + "}finally{console.log(x)}"
        elif kind == 4:
            action = "try{throw 3}catch(" + scope_rng.choice(("x", "length")) + "){" + action + "}"
        else:
            action = "with(" + scope_rng.choice(("a", "b", "c", "arguments")) + "){" + action + "}"
    with_cases.append(factory + "function test(y,...a){let x=2,length=9,values=10,b=args(1,2),c=array(1);"
                      "with(a){" + action + "}}test(5,6,7,8)")
compare_effects("with", with_cases)

array_names = []
for key in ("x", "map", "at", "values", "y", "callee", "λ", "score"):
    for init in ("40", "undefined", "0", "null"):
        for name in (key, r"\u%04x" % ord(key[0]) + key[1:]):
            for op in (f"{name}??=2", f"++{name}", f"delete {name};0"):
                for block in (op, "eval(" + json.dumps(op) + ")", "(function(){" + op + "})()"):
                    array_names.append(f"let {key}=8,a=[40];a.{key}={init};with(a){{{block}}}"
                                       f"console.log({key});console.log('{key}' in a);let copy={{...a}};copy.{key}")
compare_effects("array with", array_names)

# Resolve the name before choosing read, call, delete or assignment.
# For indirect observation of a write, also check the RHS effect.
callee_names = []
for signature, setup, expr, dynamic, parent in product(
        ("(){", "(x,x){", "(x=0){", "(...r){"),
        ("", "delete a.callee;", "a.own=2;", "delete a.length;a.length=1;"),
        ("typeof callee", "callee===f", "delete callee", "callee===a.callee",
         "typeof callee==='function'?callee(7)===a:0", "delete callee;typeof callee",
         "callee===f?42:0", "(function(){'use strict';return callee=(a.n=2,40)})()"),
        (False, True), ("", "Object.prototype.callee=2;")):
    code = "eval(" + json.dumps(expr) + ")" if dynamic else expr
    callee_names.append("function f" + signature + "if(arguments[0]===7)return this;return arguments}"
                        + "let callee=0,a=f(2,3);" + parent + setup
                        + "with(a){try{" + code + "}finally{console.log(a.n)}}")
compare_effects("arguments with callee", callee_names)

# Preserve the loaded callable while evaluating later arguments, even if
# they replace the writable binding. Compare object results by identity.
eval_cases = []
for strict in ("", "'use strict';"):
    for callee in ("eval", "(eval)", r"\u0065val", "(0,eval)", "e", "(true?eval:e)", "a[0]", "get()"):
        for arg in ("", "undefined", "null", "-0", "NaN", "false", "x++", "1n+2n", "a", "e", "arguments", "get"):
            for effect in ("", "x++", "console.log(x++)", "missing", "e=42", "a[0]=0"):
                arguments = ",".join(value for value in (arg, effect) if value)
                setup = "function get(){return eval}function f(...a){let x=2,e=eval;"
                call = f"let r={callee}({arguments});console.log(x);"
                result = f"r==={arg}" if arg in ("a", "arguments", "get") else "r===eval" if arg == "e" else "r"
                eval_cases.append(strict + setup + call + "return " + result + "}f(eval)")

for callee in ("eval", "(eval)", "e", "a[0]"):
    for arg in ("1", "x++", "e", "a"):
        for effect in ("eval=0", "eval=n=>n+1", "eval=e", "eval=undefined"):
            eval_cases.append("function f(...a){let e=eval,x=2;let r=" + callee + "(" + arg + "," + effect
                              + ");console.log(typeof eval);console.log(x);return "
                              + ("r===" + arg if arg in ("e", "a") else "r") + "}f(eval)")
compare_effects("eval", eval_cases)

# String eval runs in a fresh context for each comparison. Include
# syntax errors, completions and argument effects before compilation.
string_cases = []
for strict in ("", "'use strict';"):
    for callee in ("eval", "(eval)", r"\u0065val", "(0,eval)", "e", "a[0]"):
        for body in (
            "", "1;let a=3", "null", "-0", "2n**65n", "let x=40;x+2", "let undefined=3;undefined",
            "let g=n=>n?n*g(n-1):1;g(6)", "let x=0;for(;x<20;x++);x", "throw 4", "let x=x",
            "try{throw 2}catch(e){e+5}", "1n+1", ")", "010", "'use strict';010", "return 3",
            "'use strict';var x=42;x", "'use strict';function f(n){return n+1}f(41)", "'🌍';\r\n'雪'",
        ):
            for effect in ("", ",console.log(1)", ",missing", ",a[0]=0"):
                call = f"{callee}({json.dumps(body)}{effect})"
                string_cases.append(strict + "function f(...a){let e=eval;try{return " + call
                                    + "}finally{console.log(2)}}f(eval)")

for strict in ("", "'use strict';"):
    for callee in ("eval", "((eval))", "e", "(0,eval)"):
        for body in ("this", "(()=>this)()", "let a=this;a", "(function(){return this})()"):
            for call in ("f()", "a[0]()"):
                string_cases.append(strict + "function pack(...a){return a}function f(){let e=eval;return "
                                    + callee + "(" + json.dumps(body) + ")}let a=pack(f),r=" + call
                                    + ";r===a?1:r===this?2:r===undefined?3:4")
compare_effects("eval source", string_cases)

# Compare how string code sees the binding at its call site. Use a
# fresh realm per case, including for global properties created by eval.
lookup_cases = []
for strict in ("", "'use strict';"):
    for callee in ("eval", "((eval))", r"\u0065val", "(0,eval)", "alias", "pack(eval)[0]"):
        for scope in ("", "{let x=7;@", "{const x=8;@", "try{throw 9}catch(x){@", "{@let x=10;"):
            for body in (
                "x", "typeof x", "++x", "x+=x++", "x+=eval('x+1')", "x=eval('x=41')+1",
                "let x=42;x", "'use strict';var x=3;x", "(()=>x)()", "let y=2;eval('x+y')",
                "typeof arguments", "arguments[0]++", "arguments[0]=42", "x===arguments[0]",
                "typeof missing", "missing", "Infinity", "globalThis===this", "read()", "eval('read()')",
            ):
                statement = f"return {callee}({json.dumps(body)});"
                if scope:
                    statement = scope.replace("@", statement) + "}"
                lookup_cases.append(strict + "function pack(...a){return a}let x=1,alias=eval;"
                                    "function read(){return x}function f(x){let Infinity=17;"
                                    "function read(){return x+1}try{" + statement
                                    + "}finally{console.log(x);console.log(arguments[0])}}"
                                    "try{f(3)}finally{console.log(x)}")

for obj in ("a", "arguments"):
    for callee in ("eval", "(eval)", "(0,eval)", "alias"):
        for body in ("length", "++length", "length=2", "typeof values", "values", "eval('length')"):
            lookup_cases.append("let length=10,values=11,alias=eval;function f(...a){let length=4,values=5;"
                                "try{with(" + obj + "){return " + callee + "(" + json.dumps(body) + ")}}"
                                "finally{console.log(a.length);console.log(arguments.length);console.log(length)}}"
                                "try{f(1,2,3)}finally{console.log(length)}")
for write in ("created=2", r"\u0063reated=2", "try{created=missing}catch{}", "created=eval('created=3')+1"):
    for read in ("created", "typeof created", "created++", "'use strict';created=4", "eval('created')"):
        for callee in ("eval", "(0,eval)"):
            lookup_cases.append("eval(" + json.dumps(write) + ");" + callee + "(" + json.dumps(read) + ")")
compare_effects("eval lookup", lookup_cases)

# Compare declarations in fresh contexts. Read from a closure that
# already exists when eval runs, even when the declaration fails.
declaration_cases = []
for mode in ("", "'use strict';"):
    for callee in ("eval", "((eval))", "(0,eval)", "alias"):
        for outer in ("", "var x=7;", "let x=7;"):
            for local in ("", "var x=8;", "let x=8;", "const x=8;"):
                for body in (
                    "var x", r"var \u0078=42", "if(false){var x}", "var x=40;x+=2",
                    "var x;var x=2;var x", "var x=2;eval('var x=42')", "let x=42",
                    "'use strict';var x=42", "function x(){return 42}", "x();function x(){return 42}",
                    "var y=1;var x=2", "var y=1;function x(){}",
                    "function x(){return 1};function x(){return 2};var y=x()",
                    "throw 0;var x=7", "var x=missing", "var x;eval('x=42')",
                ):
                    call = callee + "(" + json.dumps(body) + ", console.log(1))"
                    declaration_cases.append(mode + outer + "let alias=eval;function f(){" + local
                                             + "let read=()=>typeof x;try{" + call
                                             + "}finally{console.log(read());console.log(typeof y)}"
                                             + "return typeof x==='number'?x:0}f()")
for body in ("var x", "var x=42", "var y=42", "function x(){return 3}", "var z=42", "var x;var y"):
    for place in ("x", "y", "z"):
        call = "eval(" + json.dumps(body) + ")"
        for setup in ("function f(x=2,y=" + call + "){", "function f(x=2,y=4){" + call + ";",
                      "function f(x,y){" + call + ";", "let f=(x=2,y=" + call + ")=>{"):
            declaration_cases.append(setup + "return typeof " + place + "};f()")
compare_effects("eval declarations", declaration_cases)

# Each constructor call gets a fresh realm. Vary the caller's own
# strictness and local names independently of the generated body.
constructor_cases = []
for mode in ("", "'use strict';"):
    for callee in ("Function", "(Function)", "F", "a[0]", "(0,F)", "new Function", "new F", "new a[0]"):
        for params in ([], ["x"], ["x", "y"], ["x,y"], ["x=41", "y=1"], ["x", "...y"]):
            for body in (
                "return typeof x", "return typeof y", "return this===globalThis",
                "'use strict';return this===undefined", "return 010", "return outer",
                "return eval('outer')", "return (0,eval)('outer')", "return typeof local",
                "return typeof anonymous", "arguments[0]=3;return x", "return arguments.length",
                "return Function('return outer')()", "return (()=>outer+1)()", "let x;return x",
                "eval('var z=42');return z",
            ):
                args = ",".join(map(json.dumps, [*params, body]))
                constructor_cases.append(mode + "let x=8,y=9,outer=41,anonymous=1,F=Function;"
                                         + "function make(...a){let outer=1,local=2;return " + callee
                                         + "(" + args + ")}let g=make(F);console.log(typeof g);g(40,2)")
for callee in ("Function", "new Function"):
    for params in ("", "a", "a,", "a//", "a/*", "/*", "a)", "a,a", "a=1", "...a", "a=(", "a=()=>1",
                   r"\u0061", "a/*x*/", "a/*\n*/", "eval", "arguments", "let", "yield", "a,,b"):
        for body in ("", "return 42//", "*/ ) {return 1", "'use strict';return 2", "let a", "return )", "}", "/*"):
            constructor_cases.append("let n=0;try{" + callee + "((n++," + json.dumps(params) + "),(n++,"
                                     + json.dumps(body) + "))()}finally{console.log(n)}")
compare_effects("Function constructor", constructor_cases)

# Argument effects precede conversion. The parameter method may
# replace the body's method, and either method may reenter the compiler.
source_cases = []
for mode in ("", "'use strict';"):
    for callee in ("Function", "F", "new F", "a.f", "a.f?.", "new a.f", "(0,F)", "(a?.f)"):
        for param in ("return 'x'", "return this", "throw 7", "return ')'", "return eval(\"'x'\")",
                      "b.toString=()=>{console.log(4);return 'return 42'};return 'x'"):
            for body in ("return 'return x+1'", "return this", "throw 8", "return 42n",
                         "return 'return }'", "return this.text", "return eval(\"'return x+1'\")",
                         "return Function(\"return 'return x+1'\")()"):
                source_cases.append(mode + "let F=Function,a=Object(),p=Object(),b=Object();"
                                    "a.f=F;b.text='return typeof local';"
                                    "p.toString=function(){console.log(1);" + param + "};"
                                    "p.valueOf=()=>{console.log(3);return 'x'};"
                                    "b.toString=function(){console.log(2);" + body + "};"
                                    "b.valueOf=()=>{console.log(5);return 'return 42'};"
                                    "function make(){let local=9;return " + callee
                                    + "(p,(console.log(0),b))}make()(41)")
compare_effects("Function source conversion", source_cases)

# Node supplies the language results at shallow depth. Separate CLI
# cases check constant stack usage beyond either engine's ordinary limit.
tail_cases = []
for frame in (
    "return @", "return n ? (n ? @ : 0) : 1", "return !n ? 1 : @", "return n && @",
    "return !n || @", "return null ?? @", "return (console.log(n),(@))",
    "try{throw n}catch(e){return @}", "try{throw n}finally{return @}",
    "try{return @}finally{console.log(n)}", "try{return @}catch{console.log(n);return -1}",
    "try{throw n}catch{return @}finally{console.log(n)}",
    "return 1+@", "return @ || 7", "return (@, n)", "return n=@",
):
    for call in ("f(n-1)", "(0,f)(n-1)", "pack(f,n)[0](n-1)", "(()=>f(n-1))()"):
        for end in ("return this===undefined", "return this && this[1]", "return arguments[0]",
                    "return get()", "throw 8", "missing", "return (0,eval)('42')", "return eval('n')"):
            for n in (1, 2, 5):
                tail_cases.append(
                    "'use strict';function pack(...a){return a}function f(n,get=()=>n+2){if(!n){"
                    + end + "}" + frame.replace("@", call) + "}f(" + str(n) + ")")
compare_effects("strict call", tail_cases)

# Spread arguments across calls, optional calls, methods and construction.
# Exercise evaluation order, sparse holes, custom iterators, wrapper
# conversions, bound targets and strict tail calls under forced GC.
call_spread_cases = []
for mode in ("", "'use strict';"):
    for callee in ("f", "o.m", "o?.m", "o.m?.", "(o?.m)", "b", "f.call", "new F", "new B"):
        for args in (
            "...[10,20,12]", "10,...[12,20]", "...[10],12,...[20]", "...[,40]",
            "...'12'", "...i", "...[]", "...bad",
        ):
            for receiver in ("{base:2,m(a,b,c){console.log(this===o);return this.base+(+(a??0))+(+(b??0))+(+(c??0))}}",
                             "null", "{m:null}", "{m:0}"):
                call_spread_cases.append(
                    mode + "let k=0,o=" + receiver
                    + ",f=function(a,b,c){console.log(arguments.length);return (+(a??0))+(+(b??0))+(+(c??0))};"
                    "let b=f.bind(null,10);function F(a,b,c){this.v=(+(a??0))+(+(b??0))+(+(c??0))}"
                    "let B=F.bind(null,10);"
                    "let i={[Symbol.iterator](){console.log('I');return {next(){console.log('N');"
                    "return k<2?{value:[20,22][k++],done:false}:{done:true}}}}};"
                    "let bad={[Symbol.iterator](){console.log('E');return {next(){throw 7}}}};"
                    "let r=" + callee + "(" + args + ");typeof r==='object'&&r?r.v:r"
                )
for form in (
    "('').constructor(...[{toString(){console.log(1);return '42'}},'x'])",
    "(1).constructor(...[{valueOf(){console.log(1);return 42}},'x'])",
    "new ('').constructor(...[{toString(){console.log(1);return '42'}}]).valueOf()",
    "(42).toString(...[{valueOf(){console.log(1);return 16}}])",
    "Function(...['a','b','return a+b'])(...[19,23])",
    "new Array(...[3]).length",
    "new Array(...[19,23])[1]",
    "Reflect.apply(...[(a,b)=>a+b,null,[19,23]])",
    "let n=0;try{(0)(...(n=42,[1]))}catch{n}",
    "let n=42;try{missing(...(n=0,[1]))}catch{n}",
    "let n=0;try{new (0)(...(n=42,[1]))}catch{n}",
    "let o=null,n=42;o?.m(...(n=0,[1]))===undefined?n:0",
    "let o={m:null},n=42;o.m?.(...(n=0,[1]))===undefined?n:0",
    "'use strict';function f(n,a){return n?f(...[n-1,a+1]):a}f(20,22)",
    "'use strict';let o={f(n,a){return n?this.f(...[n-1,a+1]):a}};o.f(20,22)",
    "let x=42;function f(){let x=1;return eval?.(...['x'])}f()",
    "let x=42;function f(){let x=1;return (0,eval)(...['x'])}f()",
):
    call_spread_cases.append(form)
compare_effects("call and construct spread", call_spread_cases)

# Independent ECMA-262 13.3.6.1 checks for direct eval with spread arguments:
# ArgumentListEvaluation handles spread, so eval(...['x']) is direct eval.
# Node.js v22.22.1 treats eval(...['x']) as indirect eval.
for source, expected in (
    ("let x=1;function f(){let x=42;return eval(...['x'])}f()", b"42\n"),
    ("let x=1;function f(){let x=42;return (eval)(...['x'])}f()", b"42\n"),
    ("let x=1;function f(){'use strict';let x=42;return eval(...['x','ignored'])}f()", b"42\n"),
    ("let x=1;function f(){eval(...['var y=42']);return y}f()", b"42\n"),
):
    for binary in BINARIES:
        p = subprocess.run([binary, "--gc-stress", "-p", source], capture_output=True, timeout=5)
        if p.returncode or p.stderr or p.stdout != expected:
            raise AssertionError((binary, source, expected, p))
print("4 independent ECMA-262 direct eval with spread checks agree in both builds")

# for...of loops and general IteratorClose across LHS kinds, iterables,
# completion kinds, return hooks, try/finally interactions and TDZ.
for_of_cases = []
for mode in ("", "'use strict';"):
    for lhs in ("let x", "const x", "var x", "o.x", "o[k]"):
        for src in (
            "[10,20,12]", "[,42]", "'A🌍'", "i", "bad_next", "null",
        ):
            for body in (
                "console.log(x);s+=+(x??0)",
                "console.log(x);if(++c===2)continue;s+=+(x??0)",
                "console.log(x);break",
                "console.log(x);return x",
                "console.log(x);throw 42",
                "try{console.log(x);break}finally{console.log('F')}",
            ):
                if lhs in ("o.x", "o[k]") and "x" in body:
                    b = body.replace("x", "o.x")
                else:
                    b = body
                for_of_cases.append(
                    mode + "let s=0,c=0,n=0,k='x',o={x:0};"
                    "let i={[Symbol.iterator](){console.log('I');return {"
                    "next(){console.log('N');return n<3?{value:[10,20,12][n++],done:false}:{done:true}},"
                    "return(){console.log('R');return {}}}}};"
                    "let bad_next={[Symbol.iterator](){return {next(){console.log('B');throw 7},"
                    "return(){console.log('BR');return {}}}}};"
                    "function run(){for(" + lhs + " of " + src + "){" + b + "}return s}run()"
                )
for ret_hook in (
    "",
    ",return:null",
    ",return:undefined",
    ",return:123",
    ",return(){console.log('R');return {}}",
    ",return(){console.log('R');return 1}",
    ",return(){console.log('R');throw 99}",
    ",get return(){console.log('G');throw 88}",
    ",get return(){console.log('G');return 5}",
):
    for exit_kind in (
        "break",
        "return x",
        "throw 42",
        "try{break}finally{console.log('F')}",
        "try{break}finally{console.log('F');throw 7}",
        "try{throw 7}finally{console.log('F');break}",
        "try{break}finally{console.log('F');if(c++===0)continue}",
    ):
        for_of_cases.append(
            "let c=0,n=0,i={[Symbol.iterator](){return this},"
            "next(){console.log('N');return n++<2?{value:21,done:false}:{done:true}}" + ret_hook + "};"
            "function run(){for(let x of i){" + exit_kind + "}return 100}run()"
        )
for extra in (
    "let x=1;for(let x of [x]){}",
    "let x=1,f;for(let x of [()=>x])f=x;f()",
    "let x=1;for(let x of (eval('x'),[1])){}",
    "let x=1;for(let x of (eval('var x=2'),[1])){}",
    "let x=1;for(const x of (x=2,[1])){}",
    "let x=1;for(let x of [typeof x]){}",
    "let fns=[];for(let x of [10,32])fns[fns.length]=()=>x;fns[0]()+fns[1]()",
    "let fns=[];for(const x of [19,23])fns[fns.length]=()=>x;fns[0]()+fns[1]()",
    "let o={set x(v){console.log('S');throw 42}},i={[Symbol.iterator](){return this},"
    "next(){console.log('N');return {value:1,done:false}},return(){console.log('R');return {}}};"
    "for(o.x of i){}",
    "let a=[1,2],i={[Symbol.iterator](){return this},next(){return {value:-1,done:false}},"
    "return(){console.log('R');return {}}};for(a.length of i){}",
    "let o={},k={toString(){console.log('K');throw 55}},i={[Symbol.iterator](){return this},"
    "next(){console.log('N');return {value:1,done:false}},return(){console.log('R');return {}}};"
    "for((console.log('O'),o)[k] of i){}",
    "let k=0,mk=(t,e)=>({[Symbol.iterator](){return this},next(){console.log(t+'n');return {value:1,done:false}},"
    "return(){console.log(t+'r');if(e)throw e;return {}}});"
    "outer:for(let a of mk('a',0)){for(let b of mk('b',0)){if(++k===1)continue outer;break outer}}",
    "let mk=(t,e)=>({[Symbol.iterator](){return this},next(){console.log(t+'n');return {value:1,done:false}},"
    "return(){console.log(t+'r');if(e)throw e;return {}}});"
    "for(let a of mk('a',99)){for(let b of mk('b',77)){throw 42}}",
    "let mk=(t,e)=>({[Symbol.iterator](){return this},next(){console.log(t+'n');return {value:1,done:false}},"
    "return(){console.log(t+'r');if(e)throw e;return {}}});"
    "for(let a of mk('a',99)){for(let b of mk('b',77)){break}}",
    "eval('1;for(let x of [2,3]){4;continue}')",
    "eval('1;for(let x of [2,3]){if(x===2){4;break}}')",
    "eval('1;for(let x of []){}')",
    "let a=[10,20];a.x=1;with(a){for(var x of [42]){}}console.log(a.x);x",
    "function f(a,b){let s=0;for(let x of arguments)s+=x;return s}f(19,23)",
    "function A(){this.v=20;for(let x of [1,2])return 99}function B(){this.v=0;for(let x of [1,2])return {v:22}}"
    "(new A()).v+(new B()).v",
):
    for_of_cases.append(extra)
compare_effects("for-of", for_of_cases)

# for...in enumeration across LHS kinds, prototypes, shadowing, deletions,
# primitives, arrays, arguments, functions, control flow and completions.
for_in_cases = []
for mode in ("", "'use strict';"):
    for lhs in ("let k", "const k", "var k", "o.k", "o[p]"):
        for src in (
            "{a:10,b:20,c:12}", "child", "shadowed", "[10,,32]", "'A🌍'", "42", "null", "undefined",
        ):
            for body in (
                "console.log(k);n++",
                "console.log(k);if(++n===2)continue;console.log('after')",
                "console.log(k);break",
                "console.log(k);return k",
                "console.log(k);throw 42",
                "try{console.log(k);break}finally{console.log('F')}",
            ):
                b = body.replace("k", "o.k") if lhs in ("o.k", "o[p]") else body
                for_in_cases.append(
                    mode + "let n=0,p='k',o={k:''};"
                    "let proto={a:10,b:20,c:12},child=Object.create(proto);child.x=1;"
                    "let shadowed=Object.create(proto);Object.defineProperty(shadowed,'b',{value:99,enumerable:false});"
                    "function run(){for(" + lhs + " in " + src + "){" + b + "}return n}run()"
                )
for extra in (
    "let o={p1:1,p2:2,p3:3};o.p4=4;o[2]=2;o[0]=0;o[1]=1;delete o.p1;delete o.p3;o.p1=1;"
    "for(let k in o)console.log(k)",
    "let p={a:40,b:100},o=Object.create(p);for(let k in o){console.log(k+':'+o[k]);if(k==='a')delete p.b}",
    "let o={a:40,b:100,c:2};for(let k in o){console.log(k+':'+o[k]);if(k==='a')delete o.b}",
    "let p={x:1,y:2},o=Object.create(p);o.a=10;for(let k in o){console.log(k);if(k==='a')delete p.y}",
    "let p={a:1,b:2},o=Object.create(p);o.a=10;for(let k in o){console.log(k);if(k==='a')delete o.a}",
    "let p2={b:99,c:2},p1=Object.create(p2);Object.defineProperty(p1,'b',{value:0,enumerable:false});"
    "let o=Object.create(p1);o.a=1;for(let k in o)console.log(k)",
    "let s=Symbol('x'),p={[s]:1,b:2},o=Object.create(p);o[s]=9;o.a=1;for(let k in o)console.log(k)",
    "let s=Object('ab');s[5]=42;s.z=1;for(let k in s)console.log(k)",
    "let s=Object('ab'),c=Object.create(s);c[0]='x';for(let k in c)console.log(k)",
    "let a=[10,,20];a.z=3;for(let k in a)console.log(k+':'+a[k])",
    "let a=[10,,20];Array.prototype[1]=12;for(let k in a)console.log(k+':'+a[k]);delete Array.prototype[1]",
    "function f(a,b){for(let k in arguments)console.log(k+':'+arguments[k])}f(19,23)",
    "function f(a){delete arguments.length;arguments.length=2;for(let k in arguments)console.log(k+':'+arguments[k])}f(40)",
    "function F(){}F.a=1;F.b=2;for(let k in F)console.log(k)",
    "let x={a:1};for(let x in x){}",
    "let x={a:1};for(let x in eval('x')){}",
    "let x={a:1};for(let x in (eval('var x=2'),{a:1})){}",
    "let x={a:1};for(const x in {v:typeof x}){}",
    "let fns=[],o={a:10,b:32};for(let k in o)fns[fns.length]=()=>k;o[fns[0]()]+o[fns[1]()]",
    "let fns=[],o={a:19,b:23};for(const k in o)fns[fns.length]=()=>k;o[fns[0]()]+o[fns[1]()]",
    "let hits=0,o={};for((hits++,o).k in null){}for((hits++,o).k in undefined){}for((hits++,o).k in {}){}hits",
    "let o={set x(v){console.log('S:'+v);throw 42}};for(o.x in {a:1,b:2}){}",
    "let o={},a=[1,2];a.x=0;with(a){for(var x in {ab:1}){console.log(a.x)}}console.log(x)",
    "outer:for(let a in {x:1,y:2}){for(let b in {m:1,n:2}){console.log(a+b);if(b==='m')continue outer}}",
    "outer:for(let a in {x:1,y:2}){for(let b in {m:1,n:2}){console.log(a+b);if(a==='x'&&b==='n')break outer}}",
    "eval('1;for(let k in {a:1,b:2}){42;continue}')",
    "eval('1;for(let k in {a:1,b:2}){if(k===\"a\"){42;break}}')",
    "eval('1;for(let k in null){99}')",
    "eval('1;for(let k in {}){99}')",
    "function A(){this.v=20;for(let k in {a:1})return 99}function B(){this.v=0;for(let k in {a:1})return {v:22}}"
    "(new A()).v+(new B()).v",
    "let c=0;Object.prototype.return=()=>{c++;return {}};for(let k in {a:1,b:2}){console.log(k);break}"
    "delete Object.prototype.return;c",
):
    for_in_cases.append(extra)
compare_effects("for-in", for_in_cases)

# Destructuring syntax (cover grammar, binding/assignment/arrow/catch/loop patterns).
destructuring_syntax = {
    "let {} = o;", "let [] = a;", "let {a} = o;", "let {a = 1} = o;", "let {a: b = 1} = o;",
    "let {a: {b = 1} = {}, c: [d = 2] = []} = o;", "let {'a': b, 0: c, 1n: d, [e]: f = 2, ...r} = o;",
    "let [, , a = 1, , ...[b, {c}]] = xs;", "var {a, a} = o;", "const {a: x, b: y} = o;",
    "({a} = o);", "({a = 1} = o);", "({a: o.x = 1} = o);", "({a: (x) = 1} = o);",
    "({__proto__: a, __proto__: b} = o);", "([a, , o[0] = 1, ...o.r] = xs);",
    "([...[a, o.b]] = xs);", "([a] = [b] = xs);", "({a: {b = 1} = {}} = o);",
    "({a = ({b = 1} = o)} = o);", "({a: ({b} = o)});", "({[{a = 1} = {}]: b} = {});",
    "({a = 1}, [b, ...[c]]) => a + b;", "({a: {b = 1} = {}} = {}) => b;",
    "function f({a = 1}, [b, , c = 2], ...[d]) { return a; }",
    "({ m({a}, [b]) { return a + b; }, set s({x}) {} });",
    "try {} catch ({a, b: [c = 1]}) {}", "for (let [k, v] of xs) {}",
    "for (const {a, ...r} of xs) {}", "for (var [a] in o) {}", "for ([a, b] of xs) {}",
    "for ({a = 1} of xs) {}", "for ([o.x] in o) {}", "for (let [a] = [1]; a < 2; a++) {}",
    "let { if: a, default: b, let: c } = o;", "({ if: a, default: b } = o);", "var { let } = o;",
    "let {a};", "let [a];", "var {a};", "const [a];", "let {a, a} = o;", "let [a, a] = xs;",
    "const {a, b: [a]} = o;", "let {a} = o; var a;", "let {let} = o;", "let [let] = xs;",
    "let {...a,} = o;", "let {...a = 1} = o;", "let {...a, b} = o;", "let {...{a}} = o;",
    "let [...a,] = xs;", "let [...a = 1] = xs;", "let [...a, b] = xs;", "let {a: o.x} = o;",
    "let [(a)] = xs;", "let {a: (b)} = o;", "({a = 1});", "({a: {b = 1}});",
    "({a = {b = 1}} = o);", "({[{a = 1}]: b} = {});", "({__proto__: 1, __proto__: 2});",
    "({...a,} = o);", "({...a = 1} = o);", "({...a, b} = o);", "({...{a}} = o);",
    "({...[a]} = o);", "({...1} = o);", "([...a,] = xs);", "([...a = 1] = xs);",
    "([...a, b] = xs);", "([1] = xs);", "({a: 1} = o);", "({m(){}} = o);",
    "({get x(){}} = o);", "({set x(v){}} = o);", "([a]) = xs;", "({a}) = o;",
    "({a} += o);", "([a] &&= xs);", "([a] ??= xs);", "({a: ({b}) = {}} = o);",
    "'use strict'; let {eval} = o;", "'use strict'; ({arguments} = o);",
    "function f([a]) { 'use strict'; }", "([a]) => { 'use strict'; };",
    "function f([a, a]) {}", "function f([a], a) {}", "function f([a]) { let a; }",
    "([o.x]) => 0;", "({a: o.x}) => 0;", "([(a)]) => 0;", "({...a,}) => 0;",
    "({...a = 1}) => 0;", "([...a,]) => 0;", "([...a = 1]) => 0;", "({m(){}}) => 0;",
    "try {} catch ([a, a]) {}", "try {} catch ({a}) { let a; }", "try {} catch ({a}) { var a; }",
    "for (let [a, a] of xs) {}", "for (let [a] of xs) { var a; }",
    "for (let [a] = [1] of xs) {}", "for (({a}) of xs) {}", "for ({m(){}} of xs) {}",
    "({a: b} = o) = 1;", "++([a] = xs);", "([a] = xs)++;", "({a: b?.c} = o);",
    "let { get, set, async } = o;", "({ get = 1, set = 2, async = 3 } = o);",
}
compare_syntax("destructuring", destructuring_syntax)

# Destructuring runtime effects across object/array binding and assignment
# patterns, defaults (undefined vs null), elisions, rest exclusions and IteratorClose.
destructuring_cases = []
for mode in ("", "'use strict';"):
    for form in ("let", "const", "var", "assign"):
        for src in (
            "{a:10,b:32,[s]:99,c:1}",
            "{a:null,b:undefined,[s]:7,c:40}",
            "{get a(){console.log('ga');return 10},get b(){console.log('gb');return undefined},get [s](){console.log('gs');return 5},c:2}",
            "Object.create({a:10,b:32})",
            "[10,32,5]",
            "'ab'",
            "42",
            "null",
            "undefined",
        ):
            if form == "assign":
                stmt = "let a,b,sk,r;({a=1,b=2,[s]:sk=3,...r}=src);console.log(a);console.log(b);console.log(sk);console.log('a' in r);console.log(s in r);Object.keys(r).length"
            else:
                stmt = form + " {a=1,b=2,[s]:sk=3,...r}=src;console.log(a);console.log(b);console.log(sk);console.log('a' in r);console.log(s in r);Object.keys(r).length"
            destructuring_cases.append(mode + "let s=Symbol('s'),src=" + src + ";" + stmt)
for mode in ("", "'use strict';"):
    for form in ("let", "const", "var", "assign"):
        for src in (
            "[10,99,32,5]",
            "[null,99,undefined,42]",
            "[10]",
            "'A🌍B'",
            "{[Symbol.iterator](){console.log('I');return this},next(){console.log('N');return {get done(){console.log('D');return false},get value(){console.log('V');return undefined}}},return(){console.log('R');return {}}}",
            "{[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){console.log('R');throw 99}}",
            "{[Symbol.iterator](){return this},next(){return {value:1,done:false}},return:123}",
            "{[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){return 5}}",
            "null",
        ):
            if form == "assign":
                stmt = "let a,b;([a=10,,b=32]=src);console.log(a);b"
            else:
                stmt = form + " [a=10,,b=32]=src;console.log(a);b"
            destructuring_cases.append(mode + "let src=" + src + ";" + stmt)
for extra in (
    "let log='';let iter={[Symbol.iterator](){log+='I';return this},next(){log+='N';return {get done(){log+='D';return false},get value(){log+='V';return undefined}}},return(){log+='R';return {}}};"
    "let o={set p(v){log+='S'+v}},t=()=>(log+='T','p'),d=()=>(log+='F',42);let r=([o[t()]=d()]=iter);console.log(r===iter);log",
    "let log='',k=()=>(log+='K','a'),t=()=>(log+='T','p'),d=()=>(log+='F',42),o={set p(v){log+='S'+v}},src={get a(){log+='G';return undefined}};"
    "let r=({[k()]:o[t()]=d()}=src);console.log(r===src);log",
    "let reads=0,step=0,i={[Symbol.iterator](){return this},next(){step++;return {done:step>2,get value(){reads++;return step*21}}}};let [,x]=i;console.log(reads);x",
    "let k={[Symbol.toPrimitive](h){console.log(h);return 'a'}};let {[k]:x,...r}={a:40,b:2};console.log('a' in r);x+r.b",
    "let {0:a,1n:b,'2':c,...r}=['x','y','z','w'];console.log(a+b+c);r[3]",
    "let [...[a,b=40]]=[2];a+b",
    "let [a,b,...r]=[1];console.log(Array.isArray(r));r.length",
    "let mk=(t,vs)=>{let k=0;return {[Symbol.iterator](){return this},next(){return k<vs.length?{value:vs[k++],done:false}:{done:true}},return(){console.log(t);return {}}}};"
    "let [[x=(()=>{throw 42})()]]=mk('O',[mk('I',[undefined,2]),9]);x",
    "let i={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},get return(){console.log('gr');throw 99}};"
    "let [x=(()=>{throw 42})()]=i;x",
    "let inner={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){console.log('I');throw 77}};"
    "let outer={[Symbol.iterator](){return this},next(){return {value:inner,done:false}},return(){console.log('O');return {}}};"
    "let [[x]]=outer;x",
    "let c=0;for(let m of [0,1,2]){let i={[Symbol.iterator](){return this},next(){if(m===0)throw 1;return {get done(){if(m===1)throw 2;return false},get value(){if(m===2)throw 3;return 1}}},return(){c++;return {}}};try{let [x]=i}catch{}}c",
    "let {a=()=>1,b:c=function(){}}={};let [d=()=>2]=[];let e,f;({e=()=>3}={});([(f)=()=>4]=[]);console.log(a.name+','+c.name+','+d.name+','+e.name+','+f.name)",
    "let a,b,y,r;({__proto__:a,__proto__:b,x:{y=10}={},...r}={__proto__:null,x:undefined,z:32});console.log(a);console.log(b);console.log(Object.hasOwn(r,'__proto__'));y+r.z",
    "var {a:x,b:x}={a:1,b:42};console.log(globalThis.x);x",
    "let [a=b,b=1]=[];a",
    "let [c=c]=[];c",
    "const a=1;[a]=[2];a",
    "let fns=[];for(let [a,b]=[1,10];a<=3;a++,b+=10)fns[fns.length]=()=>a+b;fns[0]()+fns[1]()+fns[2]()",
    "let {a=40,b=eval('a+2')}={};b",
    "let x=0;function f(a=([x=40]=[])){return x+2}f()",
    "let a=[42,1,2];[a.length]=[{valueOf(){return 1}}];console.log(a.length);a[0]",
    "let o={get a(){delete this.b;this.d=40;return 2},b:99,c:0};let {a,...r}=o;console.log('b' in r);a+r.d",
    "function f(a,b){let [x,...y]=arguments;let {0:z,...r}=arguments;console.log(x===z);console.log('0' in r);return y[0]+r[1]}f(1,21)",
    "let inner={[Symbol.iterator](){return this},next(){return {value:9,done:false}},return(){console.log('I');return {}}};"
    "let outer={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){console.log('O');return {}}};"
    "let [x=Object.fromEntries(inner)]=outer;x",
    "let inner={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){console.log('I');return {}}};"
    "let outer={[Symbol.iterator](){return this},next(){return {value:inner,done:false}},return(){console.log('O');return {}}};"
    "for(let item of outer){let [x=(()=>{throw 42})()]=item}",
    "let src={a:1,get b(){throw 42}},i={[Symbol.iterator](){return this},next(){return {value:src,done:false}},return(){console.log('R');return {}}};"
    "let [{a,...r}]=i;a",
    "let a,b;let r1=({a}=40);let r2=([b]='2');console.log(r1);console.log(r2);b",
    "let s=0,i={[Symbol.iterator](){return this},next(){s++;return {value:s,done:false}}};let [a,]=i;console.log(s);a",
    "let s=0,i={[Symbol.iterator](){return this},next(){s++;return {value:s,done:false}}};let [a,,]=i;console.log(s);a",
    "let a,s=0,i={[Symbol.iterator](){return this},next(){s++;return {value:s,done:false}}};[a,]=i;console.log(s);a",
    "let a,s=0,i={[Symbol.iterator](){return this},next(){s++;return {value:s,done:false}}};[a,,]=i;console.log(s);a",
    "let {constructor:C}={};let {constructor:F}=C;F('return 42')()",
    # Slice 2: parameter patterns, catch patterns, and for-of/for-in pattern heads.
    "function f([a,b=20],{x=22}={}){return a+b+x}console.log(f.length);f([0])",
    "(([a,b=20],{x=22}={})=>a+b+x)([0])",
    "let f=([a=1],b)=>a+b;console.log(f.length);f([],41)",
    "let f=(x,...[a,b=10])=>x+a+b;console.log(f.length);f(12,20)",
    "let f=(...[a=20,b=22])=>a+b;console.log(f.length);f()",
    "let f=({},[],x)=>x;console.log(f.length);f({},[],42)",
    "let f=({[(()=>'k')()]:v})=>v;console.log(f.length);f({k:42})",
    "let o={m([a,b=10],{c=12}={}){return a+b+c}};console.log(o.m.length);o.m([20])",
    "let got=0,o={set p([a,b=22]){got=a+b}};o.p=[20];got",
    "let f=Function('[a,b=20]','{x=22}={}','return a+b+x');console.log(f.length);f([0])",
    "function f([a],b=a+2){return a+b}f([20])",
    "function f([a=10,b=a+12]){return a+b}f([])",
    "function f([a=b,b]){return a}f([undefined,1])",
    "function f([a=1]){var a;return a}f([42])",
    "function f([a]){var a;return a}f([42])",
    "function f([a]){function a(){return 42}return a()}f([1])",
    "function f(a,[b]){function a(){return 40}return a()+b}f(1,[2])",
    "function f([a]){var b=a;function a(){return 42}return b()}f([1])",
    "function f([a]){return g();function g(){return a}}f([42])",
    "function f([a=1],g=()=>a){function a(){return 41}return g()+a()}f([])",
    "function f([a=1],g=()=>a){var a=40;return g()+a}f([2])",
    "function f([arguments]){return arguments}f([42])",
    "function f([a=arguments[1]],b){return a+b}f([undefined],21)",
    "function f([a]){var arguments;return arguments[0][0]+a}f([21])",
    "function f([a=1]){var arguments;return arguments.length+a}f([41])",
    "function f([a]){eval('var a=42');return a}f([1])",
    "function f([a=1],b=eval('a+41')){return b}f([])",
    "function f([a=1]){eval('var a=2');return a}f([10])",
    "function f([a=1],g=()=>a){eval('var a=40');return g()+a}f([2])",
    "function f([a=1],b=eval('var a=2')){return a}f([10])",
    "function f([a=new.target===f]){this.v=a?42:0}(new f([])).v",
    "let f=function g([a=g.length]){return a*42};f([])",
    "'use strict';const loop=([n,acc])=>n===0?acc:loop([n-1,acc+1]);loop([200,0])",
    "let c=0,i={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){c=1;return {}}};"
    "function f([a=(()=>{throw 41})()]){}try{f(i)}catch(e){console.log(e)}c",
    "let s=Symbol('k');function f({[s]:a,...r}){console.log(s in r);return a+r.b}f({[s]:20,b:22})",
    "const f=([{a:[b,{c=12}]=[10,{}]}={},...r])=>b+c+r[0];f([undefined,20])",
    "let y=40;try{throw {a:undefined}}catch({a=y}){let y=2;a+y}",
    "var x=1;try{throw {a:42}}catch({a}){var x=a}x",
    "try{throw null}catch({}){console.log('bad')}finally{console.log('fin')}",
    "try{throw {a:1}}catch({a}){eval('var a=2')}",
    "let fn;try{throw {a:40}}catch({a,b=()=>a}){function g(){return b()+2}fn=g}fn()",
    "let c=0,i={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){c=1;return {}}};"
    "try{try{throw i}catch([a=(()=>{throw 41})()]){} }catch(e){console.log(e)}c",
    "let r=0;outer:for(let i=0;i<3;i++){try{throw [42]}catch([x]){r=x;break outer}}r",
    "eval('try{throw {a:42}}catch({a}){}')",
    "let t=0;for(let {v=10} of [{v:12},{},{v:20}])t+=v;t",
    "let t=0;for(const [a,b=10] of [[10,2],[20]])t+=a+b;t",
    "let t=0;for(var [a,b] of [[10,12],[5,15]])t+=a+b;console.log(a);console.log(b);t",
    "let a=0,b=0,t=0;for([a,b] of [[10,12],[5,15]])t+=a+b;console.log(a);console.log(b);t",
    "let o={},t=0;for({x:o.v} of [{x:20},{x:22}])t+=o.v;t",
    "let fs=[];for(let [a,b] of [[10,11],[10,11]])fs[fs.length]=()=>a+b;fs[0]()+fs[1]()",
    "let t=0;for(let {} of [{},{}])t+=21;t",
    "let t=0;for(const [] of [[],[]])t+=21;t",
    "let a=1;for(let [a] of (a,[[1]])){}",
    "let out='';for(let [a,b] in {ab:1,cd:2})out+=a+b+',';out",
    "let out='';for(const {0:a,1:b='z'} in {x:1,yq:2})out+=a+b+',';out",
    "let a,b,out='';for([a,b] in {pq:1})out+=a+b;console.log(a+b);out",
    "var a,b;for(var [a,b] in {rs:1}){}a+b",
    "let t=0;for(let {} in {a:1,b:2})t+=21;t",
    "let log='',inner={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},return(){log+='I';return {}}},"
    "outer={[Symbol.iterator](){return this},next(){return {value:inner,done:false}},return(){log+='O';return {}}};"
    "try{for(let [a=(()=>{throw 'boom'})()] of outer){}}catch(e){log+=e}log",
    "let c=0,outer={[Symbol.iterator](){return this},next(){return {value:null,done:false}},return(){c=1;return {}}};"
    "try{for(let {} of outer){}}catch{console.log('caught')}c",
    "let t=0;for(let [a,b] of [[10,1],[99,2],[20,11]]){if(a===99)continue;t+=a+b}t",
    "for(const [a] of [[1]]){a=2}",
):
    destructuring_cases.append(extra)
for mode in ("", "'use strict';"):
    for kind in ("let", "const", "var", "assign"):
        for src in ("[[10,32]]", "[[null,undefined]]", "[[]]", "[null]"):
            if kind == "assign":
                destructuring_cases.append(mode + f"let a=0,b=0;for([a=10,b=32] of {src}){{console.log(a);console.log(b)}}a")
            else:
                destructuring_cases.append(mode + f"let r=0;for({kind} [a=10,b=32] of {src}){{console.log(a);console.log(b);r=b}}r")
    for form in ("fn", "arrow", "method"):
        for arg in ("[{a:10,b:32}]", "[{a:null,b:undefined}]", "[{}]", "[null]", "[]"):
            if form == "fn":
                destructuring_cases.append(mode + f"function f({{a=10,b=32}}={{}}){{return [a,b]}}let r=f(...{arg});console.log(r[0]);console.log(r[1]);r[1]")
            elif form == "arrow":
                destructuring_cases.append(mode + f"let f=({{a=10,b=32}}={{}})=>[a,b];let r=f(...{arg});console.log(r[0]);console.log(r[1]);r[1]")
            else:
                destructuring_cases.append(mode + f"let o={{m({{a=10,b=32}}={{}}){{return [a,b]}}}};let r=o.m(...{arg});console.log(r[0]);console.log(r[1]);r[1]")
    for val in ("{a:10,b:32}", "{a:null,b:undefined}", "{}", "null", "undefined"):
        destructuring_cases.append(mode + f"let out=0;try{{throw {val}}}catch({{a=10,b=32}}){{console.log(a);console.log(b);out=b}}out")
compare_effects("destructuring", destructuring_cases)
