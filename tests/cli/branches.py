"""Short-circuit evaluation, logical assignments and conditional expressions."""
from pathlib import Path


def check_branches(check, fail):
    check(["-p", "let x=0; false && x++; x"], b"0\n")
    fail("true && missing", 9, "name is not defined", 1, "ReferenceError")
    for value, truth, nullish, text in (
        ("false", False, False, "false"), ("true", True, False, "true"),
        ("null", False, True, "null"), ("undefined", False, True, "undefined"),
        ("void 0", False, True, "undefined"), ("-0", False, False, "-0"),
        ("NaN", False, False, "NaN"), ("0n", False, False, "0n"),
        ("''", False, False, ""), ("'0'", True, False, "0"), ("'🌍'", True, False, "🌍"),
        ("'a'+'b'", True, False, "ab"), ("-3", True, False, "-3"),
        ("1n<<70n", True, False, "1180591620717411303424n"), ("Infinity", True, False, "Infinity"),
    ):
        check(["--gc-stress", "-p", f"{value} ? 'yes' : 'no'"], b"yes\n" if truth else b"no\n")
        for op, use_rhs in (("&&", truth), ("||", not truth), ("??", nullish)):
            result = "42" if use_rhs else text
            count = int(use_rhs)
            check(["-p", f"let n=0; console.log(({value}) {op} (n++, 42)); n"],
                  f"{result}\n{count}\n".encode())
            check(["--gc-stress", "-p", f"let x={value}, n=0; console.log(x {op}= (n++, 42)); console.log(x); n"],
                  f"{result}\n{result}\n{count}\n".encode())
            source = f"const x={value}; x {op}= console.log('write')"
            if use_rhs:
                column = len(source.split(op, 1)[0].encode("utf-16-le")) // 2 + 1
                fail(source, column, "assignment to constant binding", 1, "TypeError", b"write\n")
            else:
                check(["-p", source], (text + "\n").encode())

    for source, expected in (
        ("false && (1n/0n)", "false"), ("true || +1n", "true"),
        ("'' ?? missing", ""), ("0 ?? missing", "0"), ("-0 && missing", "-0"),
        ("0n ?? missing", "0n"), ("(0 ?? 1) || 2", "2"), ("(null || 0) ?? 1", "0"),
        ("'x' || true && missing", "x"), ("false && missing || 'ok'", "ok"),
        ("true && false ? 3 : 4", "4"), ("false ? 1 : true ? 2 : 3", "2"),
        ("true ? false ? 1 : 2 : 3", "2"), ("0 ? missing : (true ? 9 : missing)", "9"),
        ("let x=1; x+= (x &&= x+1); x", "3"), ("let x=2; x+= (x ||= 6); x", "4"),
        ("let x=0; (x) ||= (x=2, x++); x", "2"),
        ("let x=0; x ||= (x ||= 2); x", "2"), ("let x=1; x &&= x &&= 8; x", "8"),
        ("let x=1; x &&= (x ??= 8); x", "1"), ("let x=null; x ??= (x ??= 2); x", "2"),
        ("let x=0; x ||= false ? 4 : 7; x &&= (true ? x+1 : 0); x ??= 9; x", "8"),
        ("let x=0,y=0; x=1 ? y=3 : y=2; x+y", "6"),
        ("let x=0; (false ? x=1 : x=2, x)+x", "4"),
        ("let x='a'+'b'; x += (x &&= x+'c'); x", "ababc"),
        ("let x=3n; x *= (x &&= 4n); x", "12n"),
        ("'use strict'; Infinity ||= missing", "Infinity"),
        ("'use strict'; undefined &&= missing", "undefined"),
        ("false && x; let x=1", "false"), ("false ? x : 2; let x", "2"),
        ("true || (implicit=7); typeof implicit", "undefined"),
        ("let x; { let x=null; x ??= 7; } x", "undefined"),
        ("typeof (false && missing)", "boolean"), ("typeof (true ? 2 : missing)", "number"),
        ("true ? (false ? missing : 2) + 3 : 4", "5"),
        ("true ? 'a'+'b' : missing; {let s='c'+'d';}", "ab"),
        ("let x=0; true && (x++,x++,x) && ++x", "3"),
        ("let x=0; true\n? x++\n: ++x", "0"), ("1?.2:3", "0.2"),
    ):
        check(["--gc-stress", "-p", source], (expected + "\n").encode())

    for source in ("false || missing", "null ?? missing", "true ? missing : 0", "false ? 0 : missing",
                   "typeof (true && missing)", "typeof (true ? missing : 0)", "let x; x ??= missing"):
        fail(source, source.index("missing") + 1, "name is not defined", 1, "ReferenceError")
    for source in ("true && x; let x", "x ??= console.log(3); let x", "false ? 0 : x; const x=1"):
        fail(source, source.index("x") + 1, "cannot access binding before initialization", 1, "ReferenceError")
    fail("false || (1n+2)", 13, "cannot mix BigInt and Number", 1, "TypeError")
    for source in ("'use strict'; undefined ??= 5", "'use strict'; NaN ||= 5", "'use strict'; Infinity &&= 2"):
        fail(source, source.rindex("=") - 1, "assignment to read-only global", 1, "TypeError")
    for source in ("false && f.x()", "true || f.x()", "true ? 0 : f.x()", "false ? f.x() : 0"):
        program = "console.log(7); " + source
        check(["-e", program], b"7\n")
        fail(program.replace("f.x()", "/x/"), program.index("f.x()") + 1, "unsupported token", 4, "Unsupported")
    check(["-p", "console.log('a') || (console.log('b'), 0) || (console.log('c'), 7)"], b"a\nb\nc\n7\n")
    check(["-p", "let x=1; (console.log(x++),x) ? console.log(x++) : console.log(4); x"], b"1\n2\n3\n")
    check(["-p", "true ? 0 :\n  missing"], b"0\n")
    check(["-p", "false ? 0 :\n  missing"], code=1, error=b"<eval>:2:3: ReferenceError: name is not defined\n")

    # Long left spines stay iterative. Test both executing and skipping every RHS.
    for op, left, last in (("&&", "1", "2"), ("||", "1", "1"), ("??", "null", "2")):
        check(["-p", (left + op) * 10000 + "2"], (last + "\n").encode())
    check(["-p", "true?" * 128 + "1" + ":0" * 128], b"1\n")
    check(["-p", "let x=0; " + "x||=" * 128 + "7; x"], b"7\n")

    # Conversion of both literal constants precedes the first dispatch.
    # The unconditional jump in the true arm is located at the colon.
    for budget, col in enumerate((1, 6, 8, 10, 13, 13), 2):
        check(["--stats", "--work-limit", str(budget), "-p", "true ? 1 : 2"],
              code=6, error=f"<eval>:1:{col}: LimitError: work limit exceeded\n".encode(),
              stats={"work": budget, "instructions": min(5, budget - 2)})
    for budget in (8, 9):
        check(["--stats", "--work-limit", str(budget), "-p", "true ? 1 : 2"], b"1\n",
              stats={"work": 8, "instructions": 5})
    check(["--stats", "-p", "false ? missing : 2"], b"2\n", stats={"work": 9, "instructions": 4})
    check(["--stats", "-p", "false && (1n/0n)"], b"false\n", stats={"work": 15, "instructions": 3})
    check(["--stats", "--gc-stress", "-p",
           "let x=''; x ||= 'a'+'b'; x &&= (false ? missing : x+'!'); x ??= missing; x"],
          b"ab!\n", stats={"work": 41, "instructions": 26, "requests": 9, "collections": 9})
    demo = str(Path("examples/branches.js").resolve())
    output = b"North 0 C, freeze warning\nSouth 12 C, clear\nBackup reads = 1, alarms = 1\n"
    check([demo], output)
    check(["--gc-stress", "--stats", demo], output, stats={"instructions": 84, "requests": 75, "collections": 75})
