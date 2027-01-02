"""Statement results, transfers, lexical lifetime and bounded iteration."""
from pathlib import Path


def check_control(check, fail):
    check(["-p", "let n=0; for (let i=0; i<4; i++) { if (i===1) continue; n+=i } n"], b"5\n")
    check(["--work-limit", "100", "-p", "for (;;) {}"], code=6,
          error=b"<eval>:1:1: LimitError: work limit exceeded\n")
    cases = (
        ("1; {}", "1"), ("1; empty:;", "1"), ("1; outer: {break outer}", "1"),
        ("1; if(false) 2", "undefined"), ("1; if(true);", "undefined"),
        ("1; if (false) 2; else {3; let x}", "3"),
        ("if (true) if(0) 1; else 2", "2"), ("if ('') 1; else if(1n) 2; else 3", "2"),
        ("if (0n) missing; else if (NaN) missing; else 5", "5"),
        ("let y; if (false) y=missing; else y=true; y", "true"),
        ("if(false) {var v=1;} v", "undefined"), ("if(true) {var v=1;} v", "1"),
        ("let x=1; if(true) {const x=3; x} x", "1"),
        ("let i=0; while(i<4) ++i", "4"), ("let i=0; do i++\nwhile (i<3)", "2"),
        ("1; while(false) 2", "undefined"), ("1; do {} while(0)", "undefined"),
        ("let x=4; for(x=2; false; x++);", "undefined"),
        ("let i=0; for(;;) { ++i; if(i===2)break; } i", "2"),
        ("for (let i=0; i<4; i++) i", "3"), ("for(var j=0;j<4;++j); j", "4"),
        ("let i=0; for(i=1;i<4;i++){} i", "4"),
        ("let i=0; for(; i<5; ) { ++i; continue; } i", "5"),
        ("let i=0; do { ++i; continue; } while (i<4); i", "4"),
        ("let i=0; do { ++i; break; } while (missing); i", "1"),
        ("let x=0; for(; x<3; x+=1, x+=1) continue; x", "4"),
        ("let sum=0; for(let i=0,j=6;i<j;i++,j--)sum+=i*j; sum", "13"),
        ("let x=4; for(let x=0;x<2;x++){let y=x; y++} x", "4"),
        ("let x=0;for(let i=0;i<3;i++) {let i=10; x+=i} x", "30"),
        ("let i=0,s=''; while(i++<3){let x; s+=typeof x; x=7} s", "undefinedundefinedundefined"),
        ("while(true){7;break}", "7"), ("1;while(true){7;if(true)break}", "undefined"),
        ("let i=0; while(i++<3){let x='a'+'b'; x+i}", "ab3"),
        ("let i=0; while((i++, 'x'+'y', i<3)){ 'value'+i; }", "value2"),
        ("a:b:while(true){7;break a;}", "7"), ("a:{2; b:{3; break a} 4}", "3"),
        ("let i=0; a:b:for(;i<4;i++){continue a} i", "4"),
        (r"let i=0; a:while(i<2){i++;continue \u0061;} i", "2"),
        ("let i=0; go:for(;;){{let j=i; if(++i<3)continue go;break go;}} i", "3"),
        ("let i=0; top:do{for(;;){i++;continue top}}while(i<3);i", "3"),
        ("let i=0; while(i++<4) {here:{7; break here;} break;}", "7"),
        ("let x=1; a:{ let x=2; b:{ let x=3; break a; } } x", "1"),
        ("let n=0; outer:for(let i=0;i<4;i++){for(let j=0;j<3;j++){"
         "if(i===1)continue outer; if(i===3)break outer; n+=1;}} n", "6"),
        ("1;switch(2){}", "undefined"), ("1;switch(2){case 1:1}", "undefined"),
        ("switch(2){default:4;break;case 2:5}", "5"),
        ("switch(3){case 1:1;default:4;case 2:5}", "5"),
        ("switch(1){case 1:7;case 2:break;default:9}", "7"),
        ("switch(1){case 1:2;case missing:3;break;}", "3"),
        ("switch(1n){case 1:2;break;case 1n:3}", "3"),
        ("switch(-0){case 0:7;break;default:1}", "7"),
        ("switch(NaN){case NaN:7;break;default:1}", "1"),
        ("switch(false){case 0:7;break;case false:1}", "1"),
        ("switch('a'+'b'){case 'd'+'d':1;break;case 'a'+'b': 'c'+'d';break;default: 3;}", "cd"),
        ("let x=1;switch(x){case 1:let x=3;x;break;default:x;}", "3"),
        ("switch(1){case 1:let x=5;case 2:x}", "5"),
        ("let i=0; switch(i++){case 0:i+=1;default:i+=3;case 7:i++;} i", "6"),
        ("let x=2; switch(x){case 1:switch(0){default:7}break;case 2:9;break;} x+1", "3"),
        ("let x=0; for(let i=0;i<4;i++) {switch(i){case 1:continue;case 2:break;default:x+=10} x++} x", "23"),
        ("let s=''; outer:for(let i=0;i<3;i++){let z='a'+'b';"
         "switch(i){case 1:continue outer; default:s+=z;}} s", "abab"),
        ("let n=0; while(n<3){n++; switch(n){case 1:break; case 2:continue; default:n++;}} n", "4"),
        ("let n=0; stop: {switch(0){case 0: for(;;){ n++; break stop; }} n+=2} n", "1"),
        ("for(let x=0n; x<5n; ++x) {const y=x*x; y}", "16n"),
    )
    for source, expected in cases:
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--work-limit", "4096", "-p", source], (expected + "\n").encode())

    # Only selected tests run. Body fallthrough skips later tests, and a
    # middle default is selected only after exhausting the remaining tests.
    for key, expected in ((1, b"1\nA\na\nd\nb\n"), (2, b"2\nA\nB\nb\n"), (3, b"3\nA\nB\nd\nb\n")):
        check(["--gc-stress", "-e", f"switch((console.log({key}),{key}))" + """{
            case (console.log('A'), 1): console.log('a')
            default: console.log('d')
            case (console.log('B'), 2): console.log('b')
        }"""], expected)
    check(["-p", "let i=0;for(console.log('init');(console.log('test'),i<2);console.log('step'),i++)"
           "{console.log(i);continue} i"], b"init\ntest\n0\nstep\ntest\n1\nstep\ntest\n2\n")
    for source, col in (("for(let i=i;false;);", 11), ("let x=2; switch(x){case x: 2; break; case 1: let x=2;}", 25),
                        ("switch(1){case 0: let x=3; break; default: x;}", 44)):
        fail(source, col, "cannot access binding before initialization", 1, "ReferenceError")
    fail("for(let i=0;i<1;i++); i", 23, "name is not defined", 1, "ReferenceError")
    fail("let i=0; for(;i<3;i++){console.log(i); if(i===1)missing;}", 49, "name is not defined",
         1, "ReferenceError", b"0\n1\n")
    fail("if(false)continue;", 10, "continue outside loop")
    fail("if(false)switch(0){default:; default:;}", 30, "duplicate default clause")
    for body in ("if(0)f.x();", "while(0)f.x();", "while(1){break; f.x()}", "for(;false;f.x());", "switch(1){case 2:f.x()}"):
        source = "console.log(7); " + body
        check(["-e", source], b"7\n")
        fail(source.replace("f.x()", "/x/"), source.index("f.x()") + 1, "unsupported token", 4, "Unsupported")
    check(["-p", "if(true)" * 128 + "7;"], b"7\n")
    too_deep = "".join(f"a{i}:" for i in range(128)) + "while(false);"
    check(["-p", too_deep], code=6,
          error=f"<eval>:1:{len(too_deep)}: LimitError: statement nesting exceeds 128\n".encode())
    check(["-p", "out:" + "{" * 127 + "break out;" + "}" * 127], b"undefined\n")

    flags = ["--stats", "--gc-stress"]
    check([*flags, "--work-limit", "100", "-p", "for (;;) {}"], code=6, stats={"work": 100, "instructions": 78},
          error=b"<eval>:1:1: LimitError: work limit exceeded\n")
    check([*flags, "--work-limit", "37", "-p", "while(true){}"], code=6, stats={"work": 37, "instructions": 30},
          error=b"<eval>:1:12: LimitError: work limit exceeded\n")
    source = "let i=0; while(i++<3){let x='a'+'b'; x+i}"
    exact = check([*flags, "-p", source], b"ab3\n", stats={"work": 101, "instructions": 67, "requests": 17})
    for extra in (0, 1):
        check([*flags, "--heap-bytes", str(exact["peakBytes"] + extra), "--work-limit", str(101 + extra),
               "-p", source], b"ab3\n", stats=exact)
    check([*flags, "--work-limit", "100", "-p", source], code=6, stats={"instructions": 67},
          error=f"<eval>:1:{len(source)+1}: LimitError: work limit exceeded\n".encode())

    check([*flags, "--heap-bytes", str(exact["peakBytes"] - 1), "-p", source], code=6,
          stats={"instructions": 37}, error=b"<eval>:1:39: LimitError: heap byte limit exceeded\n")

    # Captured independently with Node.js. Both modes must render the
    # whole picture byte for byte and release all guest values.
    demo = str(Path("examples/mandelbrot.js").resolve())
    image = Path("tests/cli/mandelbrot.txt").read_bytes()
    check([demo], image)
    check([*flags, demo], image, stats={"requests": 29169, "collections": 29169})
