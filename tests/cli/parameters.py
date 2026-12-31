"""Default argument order, separate environments and parameter lifetime."""


def check_parameters(check, fail):
    check(["--gc-stress", "-p", "function f(x=2,y=x+1){return y} f()"], b"3\n")
    fail("function f(x=y,y=2){} f()", 14,
         "cannot access binding before initialization", 1, "ReferenceError")

    for source, expected in (
        ("function f(x=7){return x} f(undefined)", "7"),
        ("function f(x=7){return x} f(null)", "null"),
        ("function f(x=7){return x} f(-0)", "-0"),
        ("function f(x=7){return x} f(false)", "false"),
        ("function f(x=7){return x} f('')", ""),
        ("function f(x=7){return x} f(NaN)", "NaN"),
        ("function f(x=7){return x} f(0n)", "0n"),
        ("function f(x=7){return x} f(void 0)", "7"),
        ("function f(a,b=a,c,){return a+b+c} f(2,undefined,4)", "8"),
        ("function f(a=1,b,c=2){return typeof b} f()", "undefined"),
        ("function f(x=(2,3),y=x?x+1:5){return y} f()", "4"),
        ("function f(x=missing,y=x||4){return y} f(0)", "4"),
        ("function f(x=x){return x} f(1)", "1"),
        ("function f(x=1,y=(x+=2),z=x){return x+y+z} f()", "9"),
        ("function f(a=2,b=++a){var a;return a*10+b} f()", "33"),
        ("function f(a=3,b=(a=5)){if(false){var a}return a} f()", "5"),
        ("let a=9;function f(x=a){var a=1;return x}f()", "9"),
        ("let x=9;function f(a=x){let x=2;return a} f()", "9"),
        ("let x=7;function f(a=function(){return x}){function x(){return 2}return a()+x()} f()", "9"),
        ("function f(a=typeof hidden){function hidden(){}return a}f()", "undefined"),
        ("function f(a=2,b=function(){return a}){var a=5;return b()*10+a} f()", "25"),
        ("function f(a=2,b=function(){return a}){a=5;return b()*10+a} f()", "55"),
        ("function f(a=2,b=function(){return a}){function a(){return 5}var a;return b()*10+a()} f()", "25"),
        ("function f(a=2,b=function(){return a}){var a;function a(){return 5}return b()*10+a()} f()", "25"),
        ("function f(a=1,b=function(){return ++a}){var a; a=4; return b} let c=f(); c()*10+c()", "23"),
        ("function f(a=function(){return b},b=3){return a} f()()", "3"),
        ("function f(a=function(){return b},b=3){var b=5;return a} f()()", "3"),
        ("function f(a=function(){return a}){return a} let g=f();g()===g", "true"),
        ("function f(a=function(){}){return a} f()!==f()", "true"),
        ("function f(a=1,b=function(){return ++a}){return b} let g=f(),h=f();g();g()*10+h()", "32"),
        ("function f(a=function g(x=6){return x?x*g(x-1):1}){return a()} f()", "720"),
        ("function f(n,x=n===0?1:n*f(n-1)){return x} f(5)", "120"),
        ("let f=function self(a=self){return a}; let g=f; f=null; g()===g", "true"),
        ("function f(arguments=3){var arguments;return arguments}f()", "3"),
        ("function f(a=2){ {let a=3;} return a }f()", "2"),
        ("function f(a=1){'other';return a} f()", "1"),
        (r"function f(a=1){'use\x20strict';return a} f()", "1"),
        ("'use strict';function f(a=1){return a} f()", "1"),
        ("function f(a=1){0; 'use strict'; return a}f()", "1"),
        ("function f(a=1){('use strict'); return a}f()", "1"),
        ("let n=0; function f(x=++n){return x} f(); f(42); f(); n", "2"),
        ("let x=5;function f(n=(x+=1)){return n} x+=f(); x", "11"),
        ("function f(x=2n**80n,y=x+1n){return y-x} f()", "1n"),
        # Nested calls in an earlier default must keep every later actual alive.
        ("function text(){return 'a'+'b'} function f(x=text(),y){return x+y}f(undefined,'c'+'d')", "abcd"),
        ("function f(a=(function(){return 4})(),b){return a+b()} f(undefined,function(){return 3})", "7"),
        ("function f(a=1,b=function(){return ++a}){return function(){return b()+a}} f()()", "4"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    for prefix, suffix in (
        ("function f(x=", "x){} f()"),
        ("let y=9; function f(x=typeof ", "y,y=1){} f()"),
        ("function f(x=", "y,y){} f(undefined,3)"),
        ("function f(x=(y", "=2),y=3){} f()"),
        ("function f(a=function(){return ", "b},b=a()){} f()"),
        ("function f(a=(function(){return ", "a})()){} f()"),
        ("let f=function self(self=", "self){}; f()"),
    ):
        fail(prefix + suffix, len(prefix) + 1, "cannot access binding before initialization", 1, "ReferenceError")
    fail("function f(a=x){var x}f()", 14, "name is not defined", 1, "ReferenceError")
    check(["--gc-stress", "-p", "function f(a=arguments){return a===arguments} f()"], b"true\n")
    fail("console.log(7); function f(a=this){} f(1)", 30, "unsupported token", 4, "Unsupported")
    for prefix, suffix in (
        ("function f(a,", "a,b=1){}"),
        ("function f(a=1,", r"\u0061){}"),
        ("function f(a=1){let ", "a}"),
        ("if(false){function f(a=1){const ", "a=2}}"),
    ):
        fail(prefix + suffix, len(prefix) + 1, "duplicate binding")
    for prefix in ("function f(a=1){", "'use strict'; function f(a=1){",
                   "let f=function(a=1){'another';", "function outer(){'use strict';return function(a=2){"):
        fail(prefix + "'use strict'}" + ("}" if "outer" in prefix else ""), len(prefix) + 1,
             "strict directive with non-simple parameters")

    # All actuals are evaluated before any defaults. A failed default
    # stops the remaining expressions and prevents entry to the body.
    check(["--gc-stress", "-p", "function f(x=console.log(3),y=console.log(4),z=console.log(5)){return z}"
           "f(console.log(1),undefined,(console.log(2),0))"], b"1\n2\n3\n4\n0\n")
    prefix = "function f(a=console.log(1),b="
    fail(prefix + "missing,c=console.log(3)){console.log(4)}f()", len(prefix) + 1,
         "name is not defined", 1, "ReferenceError", b"1\n")

    fail("function f(x=/abc/){}", 14, "unsupported token", 4, "Unsupported")
    for source in ("function f(x=1/2){}", "function f(x='a' in b){}", "function f(x={p:2}){}",
                   "for(let f=function(a='x' in o){};;)break", "function f(a=1){function g(){'use strict'}}"):
        check(["--check", "-"], data=source.encode())
    start = "let f=" + "function(x=" * 128
    check(["--check", "-"], data=(start + "1" + "){}" * 128).encode())
    fail(start + "function(x=1){}" + "){}" * 128, len(start + "function(x="), "statement nesting exceeds 128",
         6, "LimitError")
    params = ",".join(f"x{i}={i}" for i in range(2048))
    check(["--gc-stress", "-p", f"function wide({params}){{return x2047}} wide()"], b"2047\n")

    # Depth counts an active invocation even before its body starts.
    check(["--gc-stress", "--stats", "-p",
           "function step(n=0,v=n===255?42:step(n+1)){return v} step()"], b"42\n", stats={})
    check(["--gc-stress", "--stats", "-p", "function loop(x=loop()){} loop()"], code=6,
          error=b"<eval>:1:21: LimitError: call depth limit exceeded\n", stats={})

    # Retire both captured environments repeatedly under heap pressure.
    factory = ("function make(a=2,read=function(){return a},x=read()){var a;++a;"
               "return function(){return read()*100+a*10+x}} "
               "let n=0;for(let i=0;i<1000;++i)n+=make()();n")
    for flags in ([], ["--gc-stress"]):
        stats = check(["--heap-bytes", "4096", "--stats", *flags, "-p", factory], b"232000\n", stats={})
        if stats["peakBytes"] > 4096 or (not flags and not stats["retries"]):
            raise AssertionError(("parameter collection", flags, stats))
