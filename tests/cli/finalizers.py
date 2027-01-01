"""Pending completions across finally, abrupt overrides and cleanup scopes."""

from pathlib import Path


def check_finalizers(check, fail):
    check(["-p", "function f(){try{return 1}finally{throw 2}}try{f()}catch(e){e}"], b"2\n")
    fail("function f(){try{return 1}finally{throw 2}}f()", 35, "2", 1, "Uncaught")
    check(["-p", "try{7}finally{8}"], b"7\n")

    for source, expected in (
        ("42;try{}finally{3}", "undefined"),
        ("try{7;let x}catch(e){2}finally{}", "7"),
        ("try{throw 3}catch(e){e+1}finally{7}", "4"),
        ("try{throw 3}catch{}finally{7}", "undefined"),
        ("try{try{4}finally{throw 3}}catch{}", "undefined"),
        ("for(let i=0;i<1;i++)try{4}finally{inner:{break inner}}", "4"),
        ("try{1n+2n}finally{9n**30n}", "3n"),
        ("try{'a'+'b'}finally{'x'+'y'}", "ab"),
        ("try{try{throw -0}finally{3}}catch(e){1/e}", "-Infinity"),
        ("try{try{throw undefined}finally{3}}catch(e){e===undefined}", "true"),
        ("try{try{throw 1}catch(e){throw e+2}finally{9}}catch(e){e}", "3"),
        ("try{try{throw 1}catch(e){missing}finally{9}}catch(e){e}", "ReferenceError: name is not defined"),
        ("let e=1;try{throw 2}catch(e){e++}finally{e+=5}e", "6"),
        ("let f;try{throw 1}catch(e){f=()=>++e}finally{let e=7;f()}f()", "3"),
        ("let f;try{}finally{f=g;let x=3;function g(){return ++x}}f()+f()", "9"),
        ("function f(){try{return 1}finally{return 2}}f()", "2"),
        ("function f(){try{return 1}finally{return}}f()", "undefined"),
        ("function f(){try{missing}finally{return 3}}f()", "3"),
        ("function f(){try{throw 2}catch(e){return e}finally{return 7}}f()", "7"),
        ("function f(){try{return 2}finally{try{throw 8}catch(e){e}finally{5}}}f()", "2"),
        ("function f(){try{return 2}finally{try{return 3}finally{throw 4}}}try{f()}catch(e){e}", "4"),
        ("function f(){try{return 2}finally{try{throw 4}finally{return 3}}}f()", "3"),
        ("function f(){try{try{return 8}catch{}}finally{return 9}}f()", "9"),
        ("function f(){try{return 3}finally{for(;;){break}}}f()", "3"),
        ("function f(){outer:{try{return 1}finally{break outer}}return 2}f()", "2"),
        ("function f(x){try{return x}finally{++x}}f(4)", "4"),
        ("function f(x){try{return ()=>x}finally{let g=()=>++x;g()}}f(4)()", "5"),
        ("function f(x){try{throw ()=>x}finally{++x}}try{f(4)}catch(g){g()}", "5"),
        ("function f(x){try{return arguments}finally{++x}}f(4)[0]", "5"),
        ("function pack(...a){return a}let a=pack(function(x){try{return ()=>this[1]+arguments[0]}"
         "finally{++this[1];++x}},3);a[0](5)()", "10"),
        ("function f(){try{return 2}finally{try{missing}catch(e){return ()=>e}}}f()()",
         "ReferenceError: name is not defined"),
        ("function f(){try{1n/0n}catch(e){throw e}finally{let x=()=>3;x()}}try{f()}catch(e){e}",
         "RangeError: BigInt division by zero"),
        ("let v;try{missing}catch(e){v=e}try{try{throw v}finally{let g=()=>3;g()}}catch(e){e===v}", "true"),
        ("let n='';function f(){try{try{throw 2}finally{n+='a'}}finally{n+='b'}}try{f()}catch(e){n+e}", "ab2"),
        ("function f(n){try{return n}finally{if(n)f(n-1)}}f(255)", "255"),
        ("let n=0;function f(k){try{return k?f(k-1):4}finally{++n}}f(255)+n", "260"),
        ("let n=0;function f(x=missing){}try{try{f()}finally{n++}}catch(e){n+=typeof e==='object'}n", "2"),
        ("let n=0;function f(){try{throw 7}finally{n++}}try{n+=f()}catch(e){n+=e}n", "8"),
        ("function pack(...a){return a}function f(){try{return 3}finally{try{missing}catch{}}}"
         "let a=pack(function(x){return this[1]+x},2);a[1]+=a[0](f());a[1]", "7"),
        ("let n=0;try{while(++n<3){continue}for(;;){break}n+=4}finally{n*=2}n", "14"),
        ("let n=0;outer:for(let i=0;i<4;++i){try{if(i===2)break outer;continue}finally{n+=i}}n", "3"),
        ("let n=0;outer:for(let i=0;i<4;++i){try{break}finally{++n;continue outer}}n", "4"),
        ("let n=0;outer:for(let i=0;i<2;++i){try{try{continue outer}finally{n++}}finally{n+=2}}n", "6"),
        ("let n=0;outer:for(let i=0;i<3;++i){try{throw i}catch(e){n+=e;continue outer}finally{n*=2}}n", "8"),
        ("let n=0;for(;;){try{throw 2}finally{n++;break}}n", "1"),
        ("outer:{try{7;break outer}finally{8}}", "7"),
        ("outer:{try{7;break outer}finally{8;break outer}}", "8"),
        ("outer:{try{7;break outer}finally{break outer}}", "undefined"),
        ("let n=0;try{switch(1){case 1:++n;break}n+=4}finally{n*=2}n", "10"),
        ("let n=0;switch(1){case 1:try{++n;break}finally{n*=2}default:n+=9}n", "2"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    fail("try{missing}finally{console.log(8)}", 5, "name is not defined", 1, "ReferenceError", b"8\n")
    fail("try{1}finally{typeof x;let x}", 22, "cannot access binding before initialization", 1, "ReferenceError")
    fail("try{throw 1}catch(e){throw 2}finally{missing}", 38, "name is not defined", 1, "ReferenceError")
    fail("try{throw 1}catch(e){throw 2}finally{throw 3}", 38, "3", 1, "Uncaught")
    fail("function g(){throw 8}function f(){try{return 2}finally{g()}}f()", 14, "8", 1, "Uncaught")
    fail("console.log(1);try{throw 2}finally{if(0)for(let x of y){}}", 41, "unsupported statement", 4, "Unsupported")
    fail("function f(){return f()}try{f()}finally{console.log(3)}", 22, "call depth limit exceeded", 6, "LimitError")
    check(["--work-limit", "298", "-p", "try{for(;;){}}finally{console.log(3)}"], code=6,
          error=b"<eval>:1:12: LimitError: work limit exceeded\n")
    check(["--gc-stress", "--stats", "--heap-bytes", "439", "-p", "try{missing}finally{}"],
          code=1, error=b"<eval>:1:5: ReferenceError: name is not defined\n", stats={"peakBytes": 439})
    check(["--gc-stress", "--stats", "--heap-bytes", "438", "-p", "try{missing}finally{}"],
          code=6, error=b"<eval>:1:20: LimitError: heap byte limit exceeded\n", stats={})

    nested = "try{" * 128 + "throw 4" + "}finally{}" * 127 + "}catch(e){e}finally{}"
    check(["--gc-stress", "-p", nested], b"4\n")
    pending = "try{7}finally{" * 128 + "8" + "}" * 128
    check(["--gc-stress", "-p", pending], b"7\n")
    for source, result in (
        ("let n=0;function f(x){try{return ()=>x}finally{++x}}for(let i=0;i<1000;++i)n+=f(i)();n", b"500500\n"),
        ("let n=0;for(let i=0;i<1000;++i){try{try{missing}finally{++n}}catch{}}n", b"1000\n"),
    ):
        for flags in ([], ["--gc-stress"]):
            stats = check(["--stats", *flags, "--heap-bytes", "2560", "-p", source], result, stats={})
            if stats["peakBytes"] > 2560 or (not flags and not stats["retries"]):
                raise AssertionError(("finalizer collection", flags, stats))

    check(["--gc-stress", "--stats", str(Path("examples/checkout.js").resolve())],
          b"In stock: 10\nCancelled: short by 2\nIn stock: 1\nBought: 9\n", stats={})
