"""Calls that can replace a strict activation and calls that must retain it."""

from pathlib import Path


def check_tail_calls(check, fail):
    series = '"use strict";function sum(n,a){if(n===0)return a;return sum(n-1,a+n)}sum(10000,0)'
    check(["--heap-bytes", "1024", "-p", series], b"50005000\n")
    fail('"use strict";function sum(n){if(n===0)return 0;return n+sum(n-1)}sum(256)',
         60, "call depth limit exceeded", 6, "LimitError")

    # The caller stays live until the callee and all arguments are ready.
    # Arithmetic, stores, tests and other argument evaluations still need
    # a continuation. The existing non-strict limit also applies here.
    for expr in ("1+@", "@+1", "@?1:2", "@&&1", "@||1", "@??1", "(@,1)",
                 "n=@", "n&&=@", "g(@)", "void @", "!@"):
        body = expr.replace("@", "f(n-1)")
        source = "'use strict';function g(x){return x}function f(n){if(!n)return 1;return " + body + "}f(256)"
        fail(source, source.index("f(n-1)") + 2, "call depth limit exceeded", 6, "LimitError")
    for body in ("try{return @}catch{}", "try{return @}finally{}",
                 "try{throw n}catch(e){return @}finally{}", "try{try{}finally{return @}}catch{}"):
        source = "'use strict';function f(n){if(!n)return 42;" + body.replace("@", "f(n-1)") + "}f(256)"
        fail(source, source.index("f(n-1)") + 2, "call depth limit exceeded", 6, "LimitError")

    # At the maximum depth exactly one frame can still be replaced.
    prefix = "'use strict';function f(n){return n ? 1+f(n-1) : "
    for last in ("g()", '(0,eval)("42")'):
        check(["-p", prefix + last + "}function g(){return 42}f(255)"], b"297\n")
    fail(prefix + 'eval("42")}f(255)', 54, "call depth limit exceeded", 6, "LimitError")
    fail(prefix + 'new Function("return 42")}f(255)', 50, "call depth limit exceeded", 6, "LimitError")
    check(["-p", "'use strict';function f(n){return n ? (f(n-1),42) : Function('return 42')}f(255)"], b"42\n")

    # These must all exceed the ordinary depth bound without retaining
    # even one of the intervening calls in each repeating group.
    for expr in ("@", "((@))", "true? (true ? @ : 0) : 1", "false?0:@", "false||@",
                 "true&&@", "null??@", "(n,n+1,@)", "(()=>@)()", "(0,f)(n-1)"):
        body = expr.replace("@", "f(n-1)")
        check(["--gc-stress", "-p", "'use strict';let f=n=>n?(" + body + "):42;f(512)"], b"42\n")
    for body in ("try {throw n} catch(e) {return f(e-1)}", "try{throw n}finally{return f(n-1)}",
                 "try{throw 1}finally{try{throw 2}finally{return f(n-1)}}",
                 "while(n){return f(n-1)}", "switch(n%2){case 1:return f(n-1);default:return f(n-1)}"):
        check(["--gc-stress", "-p", "'use strict';function f(n){if(!n)return 42;" + body + "}f(512)"], b"42\n")

    for source, result in (
        # A protected return preserves the original handlers. A return
        # from a finalizer overrides the saved flow in that frame alone.
        ('"use strict";let c=0;function f(){try{return g()}finally{c++}}function g(){return 41}f()+c', "42"),
        ('"use strict";function g(){throw 1}function f(){try{return g()}catch{return 42}}try{f()}catch{0}', "42"),
        ("'use strict';function f(){try{throw 7}finally{return g()}}function g(){return 22}"
         "function h(){try{throw 41}finally{f()}}try{h()}catch(e){e+1}", "42"),
        ("'use strict';function f(){try{throw 1}finally{return g()}}function g(){throw 42}"
         "try{f()}catch(e){e}", "42"),
        # The replacement may add, exchange or drop a method receiver.
        ("'use strict';function g(a=this[1],b=()=>a,...rest){return b()+rest[0]+arguments.length}"
         "function f(...a){return (a[0])(void 0,void 0,2)}f(g,37)", "42"),
        ("'use strict';function b(...a){return a}function f(...a){return this[1](a[0])}"
         "function g(n){return this[2]+n}b(f,g,35)[0](7)", "42"),
        ("'use strict';function b(...a){return a}function f(){return g()}"
         "function g(){return this===undefined}b(f)[0]()", "true"),
        ("function g(a){arguments[0]++;return a}function f(){'use strict';return g(41)}f()", "42"),
        ("function f(){'use strict';return g()}function g(){return this===globalThis}f()", "true"),
        # Escaping cells and older method pairs, targets, defaults and
        # argument lists remain rooted while the new call is active.
        ("'use strict';function f(n){let x=n;return n ? f(n-1,()=>x) : arguments[1]()}f(400)", "1"),
        ("'use strict';function f(...a){return a[0](a[1])}function g(x){return this[1]+x}"
         "let n=10;n+=f(g,16);n", "42"),
        ("'use strict';function f(n){return n?f(n-1):2}function g(a=f(300),b){return a+b}"
         "function h(...a){return a}h(g)[0](void 0,40)", "42"),
        ("'use strict';function box(...a){return a}function f(n){return n?f(n-1):2}"
         "let a=box(19);a[0]+=box(function(x){return this[1]+x},21)[0](f(300));a[0]", "42"),
        # The actual target determines whether eval needs the caller.
        ("'use strict';function f(x){return eval('x')}f(42)", "42"),
        ("'use strict';function f(x){return (0,eval)('typeof x')}f(42)", "undefined"),
        ("eval=function(n){'use strict';return n?f(n):42};function f(x){'use strict';return eval(x-1)}f(500)", "42"),
        ("'use strict';let f=eval('(n=>n?g(n-1):42)');function g(n){return f(n)}g(1000)", "42"),
        ("""'use strict';let go=Function("f,n","'use strict';return n?f(n-1):42");"""
         "function f(n){return go(f,n)}f(512)", "42"),
        ("'use strict';function f(...a){return a[0]('return 42')}f(Function)()", "42"),
        ("'use strict';function f(...a){return a[0]('42')}f(eval)", "42"),
        ("'use strict';function f(){return Function(')')}try{f()}catch{42}", "42"),
        ("'use strict';function f(){return (0,eval)('throw 4')}try{f()}catch(e){e+38}", "42"),
    ):
        check(["--gc-stress", "--stats", "-p", source], (result + "\n").encode(), stats={})

    # Moving the call operands is paid work. Reuse cannot evade the
    # shared budget or turn an infinite loop into a catchable failure.
    for flags in ([], ["--gc-stress"]):
        check(["--stats", *flags, "--work-limit", "5003", "-p", "'use strict';function f(){return f()}f()"],
              code=6, error=b"<eval>:1:35: LimitError: work limit exceeded\n",
              stats={"work": 5003, "instructions": 2497})
        source = "'use strict';function f(n){return n?f(n-1):42}f(400)"
        check(["--stats", *flags, "--work-limit", "5236", "-p", source], b"42\n",
              stats={"work": 5236, "instructions": 3211})
    demo = Path("examples/circle.js").resolve()
    check(["--heap-bytes", "12288", "--stats", str(demo)],
          b"Squares in a quarter circle = 78539847\nApproximate pi = 3.14159388\n", stats={"peakBytes": 11864, "instructions": 607948})
