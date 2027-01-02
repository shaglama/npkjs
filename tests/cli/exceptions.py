"""Throw completions, protected regions and catch environments."""

from pathlib import Path


def check_exceptions(check, fail):
    check(["-p", "try{throw 7}catch(e){e+1}"], b"8\n")
    fail("console.log(7); throw 0", 17, "0", 1, "Uncaught", b"7\n")
    fail("try{throw 1}catch(e){}e", 23, "name is not defined", 1, "ReferenceError")

    for source, expected in (
        ("42;try{}catch{}", "undefined"),
        ("42;try{let x}catch(e){1}", "undefined"),
        ("try{1;2;let x}catch{console.log(4)}", "2"),
        ("42;try{3;throw 7}catch{}", "undefined"),
        ("try{throw 7}catch(e){e;let x}", "7"),
        ("try{throw undefined}catch(e){e===undefined}", "true"),
        ("try{throw -0}catch(e){1/e}", "-Infinity"),
        ("try{throw NaN}catch(e){e!==e}", "true"),
        ("try{throw 1n+2n}catch(e){e}", "3n"),
        ("try{throw 'a'+'b'}catch(e){e+'c'}", "abc"),
        ("let e=1;try{throw e+2}catch(e){e=7}e", "1"),
        ("try{throw 3}catch(e){var x=++e}x", "4"),
        ("try{throw 3}catch(e){{let e=6;e++}e}", "3"),
        ("try{throw 3}catch(e){f();function f(){return e}}", "3"),
        ("function f(){try{throw 3}catch(arguments){return ()=>arguments}}f(7)()", "3"),
        ("function f(){try{return 9}catch(e){return 0}}f()", "9"),
        ("function f(){try{throw 3}catch(e){return e*2}}f()", "6"),
        ("function f(){try{throw 3}catch(e){e}}f()", "undefined"),
        ("try{try{throw 1}catch(e){throw e+1}}catch(e){e+2}", "4"),
        ("try{try{throw 1}catch{throw 2}}catch{7}", "7"),
        ("let n=0;try{throw ++n,++n}catch(e){n+e}", "4"),
        ("let n=0;try{throw ++n;n+=10}catch{n+=2}n", "3"),
        ("let n=0;try{for(;;){try{++n;break}catch{n=9}}throw n}catch(e){e}", "1"),
        ("let n=0;outer:for(let i=0;i<6;++i){try{if(i%2)continue outer;throw i}"
         "catch(e){if(e===4)break outer;n+=e}}n", "2"),
        ("outer:{try{7;break outer}catch(e){9}}", "7"),
        ("outer:{try{throw 1}catch(e){5;break outer}}", "5"),
        ("function f(){throw 3}try{switch(3){case f():1}}catch(e){e}", "3"),
        ("function f(){throw 4}function g(x=f(),y=5){}let n=2;try{n+=g()}catch(e){n+=e}n", "6"),
        ("function f(x=y,y=2){return 3}try{f()}catch(e){typeof e}", "object"),
        ("function fail(){throw 3}function f(...a){return a}let x=f(fail,4);"
         "try{x[1]+=x[0](x[1]=8)}catch(e){x[1]+=e}x[1]", "11"),
        ("function fail(){throw 4}function rescue(){try{fail()}catch(e){return e}}"
         "function f(...a){return a}let x=f(function(v){return this[1]+v},3);x[1]+=x[0](rescue());x[1]", "10"),
        ("let f;try{let x=3;throw ()=>++x}catch(e){f=()=>e()}f()+f()", "9"),
        ("let f;try{throw 3}catch(e){f=()=>++e}f()+f()", "9"),
        ("let a,b;for(let i=0;i<2;i++){try{throw i}catch(e){if(i)a=()=>e;else b=()=>e}}a()-b()", "1"),
        ("let g;function fail(x){throw ()=>++x}function run(x=fail(4)){}"
         "try{run()}catch(e){g=()=>e()}g()+g()", "11"),
        ("function make(...a){throw a}try{make(5)}catch(e){e[0]+=7;e[0]}", "12"),
        ("function f(x){throw arguments}try{f(7)}catch(e){e[0]}", "7"),
        ("let f=()=>7;try{throw f}catch(e){f===e}", "true"),
        ("let v;try{missing}catch(e){v=e}try{missing}catch(e){v===e}", "false"),
        ("let v;try{1n+2}catch(e){v=e}try{throw v}catch(e){v===e}", "true"),
        ("try{try{throw 1}catch(e){missing}}catch(e){typeof e}", "object"),
        ("try{throw 1n/0n}catch(e){e}", "RangeError: BigInt division by zero"),
        ("try{1n**-1n}catch(e){e}", "RangeError: negative BigInt exponent"),
        ("try{1n+3}catch(e){e}", "TypeError: cannot mix BigInt and Number"),
        ("try{null[0]}catch(e){e}", "TypeError: cannot read property of null or undefined"),
        ("try{null[0]=2}catch(e){e}", "TypeError: cannot set property of null or undefined"),
        ("try{0(1)}catch(e){e}", "TypeError: value is not callable"),
        ("try{const x=1;x++}catch(e){e}", "TypeError: assignment to constant binding"),
        ("function f(...a){a.length=-1}try{f()}catch(e){e}", "RangeError: invalid array length"),
        ("'use strict';try{missing=3}catch(e){e}", "ReferenceError: name is not defined"),
        ("try{typeof x;let x}catch(e){e}", "ReferenceError: cannot access binding before initialization"),
        ("function f(n){if(n)return f(n-1);throw 9}try{f(255)}catch(e){e}", "9"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    for expr, display in (("-0", "-0"), ("null", "null"), ("undefined", "undefined"), ("123n", "123n"),
                          ("'雪'", "雪"), ("this", "[globalThis]"), ("()=>1", "[Function]"),
                          (r"'a\0b\n\t\r\x1b\x7f'", r"a\x00b\x0a\x09\x0d\x1b\x7f")):
        fail("throw " + expr, 1, display, 1, "Uncaught")
    fail("try{throw 1}catch(e){throw e+1}", 22, "2", 1, "Uncaught")
    fail("try{missing}catch(e){throw e}", 5, "name is not defined", 1, "ReferenceError")
    fail("try{0(1)}catch(e){throw e}", 6, "value is not callable", 1, "TypeError")
    fail("try{0n/0n}catch(e){throw e}", 7, "BigInt division by zero", 1, "RangeError")
    fail("try{throw;}catch{}", 10, "expected expression")
    fail("try{throw 1}catch(e){let e}", 26, "duplicate binding")
    fail("try{throw 1}catch(e){function e(){}}", 31, "duplicate binding")
    check(["--check", "-"], data=b"try{throw 5}catch({x}){}")
    check(["-p", "try{throw {x:42}}catch({x}){x}"], b"42\n")
    check(["-p", "try{throw 5}catch({x}){x}"], b"undefined\n")
    fail("try{throw null}catch({x}){}", 22, "cannot destructure null or undefined", 1, "TypeError")
    fail("console.log(7);try{throw 2}finally{}", 20, "2", 1, "Uncaught", b"7\n")
    check(["-p", "try{(x=>x)[2]}catch(e){1}"], b"undefined\n")
    fail("try{missing}catch(e){e.x}", 23, "unsupported property access", 4, "Unsupported")
    fail("function f(){return f()}try{f()}catch(e){1}", 22, "call depth limit exceeded", 6, "LimitError")
    check(["--work-limit", "310", "-p", "try{for(;;){}}catch{console.log(3)}"], code=6,
          error=b"<eval>:1:12: LimitError: work limit exceeded\n")
    check(["--gc-stress", "--stats", "--heap-bytes", "439", "-p", "try{missing}catch(e){e}"],
          b"ReferenceError: name is not defined\n", stats={"peakBytes": 439})
    check(["--gc-stress", "--stats", "--heap-bytes", "438", "-p", "try{missing}catch(e){e}"],
          code=6, error=b"<eval>:1:13: LimitError: heap byte limit exceeded\n", stats={})
    nested = "try{" * 128 + "throw 4" + "}catch(e){throw e}" * 127 + "}catch(e){e}"
    check(["--gc-stress", "-p", nested], b"4\n")
    fail("try{" + nested + "}catch{}", 517, "statement nesting exceeds 128", 6, "LimitError")
    for source, result in (
        ("let n=0;function f(x){throw ()=>++x}for(let i=0;i<1000;++i){try{f(i)}catch(e){n+=e()}}n", b"500500\n"),
        ("let n=0;for(let i=0;i<1000;++i){try{missing}catch(e){n+=typeof e==='object'}}n", b"1000\n"),
    ):
        for flags in ([], ["--gc-stress"]):
            stats = check(["--stats", *flags, "--heap-bytes", "2560", "-p", source], result, stats={})
            if stats["peakBytes"] > 2560 or (not flags and not stats["retries"]):
                raise AssertionError(("exception collection", flags, stats))

    check(["--gc-stress", "--stats", str(Path("examples/orders.js").resolve())],
          b"Order 1 (5) filled, 7 left\nOrder 2 (9) rejected, only 7 left\n"
          b"Order 3 (0) rejected, quantity must be positive\nOrder 4 (3) filled, 4 left\n"
          b"Order 5 (4) filled, 0 left\n", stats={})
