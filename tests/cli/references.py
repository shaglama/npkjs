"""Executable identifier references, updates and completion values."""
from pathlib import Path


def check_references(check, fail):
    check(["-p", "let x = 2; x++ + ++x"], b"6\n")
    fail("typeof x; let x", 8, "cannot access binding before initialization", 1, "ReferenceError")
    cases = (
        ("let x=1; {let x=2; x++} x", "1"), ("let x=1; {x++;} x", "2"),
        ("let x=1; {let x=3; x} let y=2;", "3"), ("1;var y;{let z;};", "1"),
        ("let a=4, b=a*2, c; c=a+b", "12"), ("var x; var x; x", "undefined"),
        ("x; { var x=5; }", "undefined"), ("{ var x=5; } var x; x", "5"),
        ("x=4; var x; x", "4"), ("let x; x", "undefined"), ("const x=2;", "undefined"),
        ("'use strict'; let a=0; a=2", "2"), ("let x=4; (x)++", "4"),
        ("let x=4; ++((x))", "5"), ("let x='9'; x++ + x", "19"),
        ("let x=false; ++x", "1"), ("let x=null; x--", "0"), ("let x; x++", "NaN"),
        ("let x='-0'; x++", "-0"), ("let x=-0; --x", "-1"),
        ("let x=1n; x-- + --x", "0n"), ("let x=0n; x--; x", "-1n"),
        ("let x=2n**100n; ++x", "1267650600228229401496703205377n"),
        ("let x=3; x += (x = 7); x", "10"), ("let x=2; x+=x++; x", "4"),
        ("let x=1; let y=3; x += y *= x = 5; x*100+y", "1615"),
        ("let x=1; x=(x+=2, x**=2); x", "9"), ("let x=5; (x)=6", "6"),
        ("let x=2, n=0; x += (x=5, n++, 8); x*10+n", "101"),
        ("x = y = 2; x++ + ++y", "5"), ("x = typeof x; x", "undefined"),
        (r"let π=1; \u03c0 += 2; π", "3"), (r"\u0061=4; a++ + a", "9"),
        (r"let \u{10400} = 1; {let 𐐀 = 7; 𐐀}", "7"),
        ("let x='A'; {let x='B'; x+='!';} x", "A"), ("let console=3; console", "3"),
        ("typeof ((missing))", "undefined"), ("typeof null", "object"),
        ("typeof typeof missing", "string"), ("typeof (x=2)", "number"),
        ("typeof (1n+2n)", "bigint"), ("typeof ''", "string"), ("typeof !0", "boolean"),
        ("typeof undefined", "undefined"), ("typeof NaN", "number"), ("void 0 === undefined", "true"),
        ("Infinity === 1/0", "true"), ("NaN === NaN", "false"),
        ("var undefined=4; undefined", "undefined"), ("{let undefined=4; undefined}", "4"),
        ("undefined=2", "2"), ("Infinity=3; Infinity", "Infinity"),
        ("let s='🌍'; s += (s='!'); s", "🌍!"), ("let n=1n; { let t=n++; n+=t; } n", "3n"),
    )
    for source, expected in cases:
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", source], (expected + "\n").encode())
    for op, expected in (("+", 10), ("-", 6), ("*", 16), ("/", 4), ("%", 0), ("**", 64),
                         ("<<", 32), (">>", 2), (">>>", 2), ("&", 0), ("|", 10), ("^", 10)):
        check(["-p", f"let x=8; (x {op}= 2) === x"], b"true\n")
        check(["-p", f"let x=8; x {op}= 2; x"], f"{expected}\n".encode())
        if op != ">>>":
            check(["--gc-stress", "-p", f"let x=8n; x {op}= 2n; x"], f"{expected}n\n".encode())
    check(["-p", "let x=1; { let x=2; console.log(x) } console.log(x); x++"], b"2\n1\n1\n")
    check(["-p", "console.log(typeof x); x=7; console.log(typeof x); x"], b"undefined\nnumber\n7\n")
    check(["-p", "console.log(x); var x=3; x"], b"undefined\n3\n")
    check(["-p", "let x=1; " + "{ " * 128 + "x++;" + " }" * 128 + " x"], b"2\n")
    check(["-p", "let x=0; " + "x=" * 128 + "1; x"], b"1\n")
    check(["-p", "let x=1; " + "x," * 10000 + "x"], b"1\n")
    check(["-p", "let x=1; " + "x+" * 10000 + "x"], b"10001\n")
    check(["-p", "let x = 1\nx++\n++x"], b"3\n")
    # Grow the slot lists and resolve every spelling again after growth.
    # Use -p to exercise flat slots. A method call can expose Function
    # and therefore requires the compiler to capture global cells.
    count = 4096
    total = "+".join(f"a{i}" for i in range(count))
    for decl in ("", "var ", "let "):
        init = ";".join(f"{decl}a{i}={i}" for i in range(count))
        check(["--gc-stress", "--stats", "-p", f"{init};{total}"], f"{sum(range(count))}\n".encode(),
              stats={"requests": 2, "collections": 2})

    for source, col in (("let x=x", 7), ("let x=1; { let x=x }", 18), ("x; const x=1", 1),
                        ("var x=3; {typeof (x); let x}", 19), ("let a=b,b=1", 7), ("x++; let x", 1)):
        fail(source, col, "cannot access binding before initialization", 1, "ReferenceError")
    fail("let x; { x=console.log(1); let x }", 11, "cannot access binding before initialization",
         1, "ReferenceError", b"1\n")
    for source, col in (("x += console.log(1)", 1), ("typeof (0,missing)", 11), ("x++", 1),
                        ("x = x + 1", 5), ("{let x=1;} x", 12)):
        fail(source, col, "name is not defined", 1, "ReferenceError")
    fail("'use strict'; missing = console.log(1)", 23, "name is not defined", 1, "ReferenceError", b"1\n")
    fail("const x=1; x = console.log(7)", 14, "assignment to constant binding", 1, "TypeError", b"7\n")
    fail("const x=1; x++", 13, "assignment to constant binding", 1, "TypeError")
    fail("const x=1n; x+=1", 14, "cannot mix BigInt and Number", 1, "TypeError")
    fail("'use strict'; Infinity++", 23, "assignment to read-only global", 1, "TypeError")
    for name in ("undefined", "NaN", "Infinity"):
        check(["--check", "-"], data=f"let {name}".encode())
        fail(f"let {name}", 5, "restricted global binding")
    for source in ("console.log(3); let console=0",
                   r"\u0063onsole.log(4); const console=1"):
        fail(source, 1, "cannot access binding before initialization", 1, "ReferenceError")
    check(["-p", "console.log(3); {var console;}"], b"3\nundefined\n")
    fail("console.log(7); f?.()", 17, "name is not defined", 1, "ReferenceError", b"7\n")
    for suffix in ("x.y += 2", "x[0]++"):
        fail("console.log(7); " + suffix, 17, "name is not defined", 1, "ReferenceError", b"7\n")
    check(["-p", "console.log(7); console = 1"], b"7\n1\n")
    for op in ("||=", "&&=", "??="):
        fail(f"console.log(7); x {op} 2", 17, "name is not defined", 1, "ReferenceError", b"7\n")

    demo = str(Path("examples/bindings.js").resolve())
    output = (b"1. Deposit 125 cents\n2. Withdrawal 50 cents\n"
              b"Net change = 75 cents\nClosing balance = 9007199254741068 cents\n")
    check([demo], output)
    check(["--gc-stress", "--stats", demo], output, stats={"requests": 71, "collections": 71})
    source = "let x=3n; { let y=x++; x += (x = y + 1n); } x"
    flags = ["--stats", "--gc-stress"]
    exact = check([*flags, "-p", source], b"8n\n", stats={"work": 52, "instructions": 20, "requests": 11})
    for extra in (0, 1):
        check([*flags, "--heap-bytes", str(exact["peakBytes"] + extra), "--work-limit", str(52 + extra),
               "-p", source], b"8n\n", stats=exact)
    check([*flags, "--work-limit", "51", "-p", source], code=6, stats={"instructions": 20},
          error=f"<eval>:1:{len(source)+1}: LimitError: work limit exceeded\n".encode())
    check([*flags, "--heap-bytes", str(exact["peakBytes"] - 1), "-p", source], code=6,
          stats={"instructions": 15}, error=b"<eval>:1:26: LimitError: heap byte limit exceeded\n")
