"""Script, plain call and indexed method receivers."""


def check_receivers(check, fail):
    check(["--gc-stress", "-p", "function f(){return this} f()===this"], b"true\n")
    check(["--gc-stress", "-p", "function f(){'use strict';return this} f()"], b"undefined\n")
    check(["--gc-stress", "-p", "function f(...a){return (a[0])()===a} f(function(){return this})"], b"true\n")
    fail("this()", 5, "value is not callable", 1, "TypeError")

    # Top-level strict code still sees the global receiver. Assignment,
    # lexical shadowing and declarations affect the name independently.
    for source, expected in (
        ("'use strict';this===globalThis", "true"),
        ("typeof this", "object"),
        ("typeof globalThis", "object"),
        ("let a=this;globalThis=3;this===a&&globalThis===3", "true"),
        ("'use strict';globalThis=undefined;this===globalThis", "false"),
        ("var globalThis;function read(){return globalThis}read()===this", "true"),
        ("var globalThis=5;function f(){return globalThis}f()+1", "6"),
        ("let globalThis=0;this===globalThis", "false"),
        ("function globalThis(){return this} globalThis()===this", "true"),
        (r"this===glob\u0061lThis", "true"),
        ("function f(globalThis){return this===globalThis} f(1)", "false"),
        ("function f(){return this}function g(){return this}f()===g()", "true"),
        ("'use strict';function f(a=this){return a}f()", "undefined"),
        ("function f(){'use strict';return function(){return this}}f()()", "undefined"),
        ("function f(){return this}function g(){'use strict';return f()}g()===this", "true"),
        ("function f(){return this}globalThis=2;f()===this", "true"),
        ("function f(){'use strict';return typeof this}f()", "undefined"),
        ("function f(x=this,y=x){return x===y&&y===this}f()", "true"),
        ("function f(){return this}let b=f();f()===b&&b===globalThis", "true"),
        # Parentheses preserve the reference. Other operators detach the value.
        ("function f(...a){return ((a[0]))()===a} f(function(){'use strict';return this})", "true"),
        ("function f(...a){return (0,a[0])()===this} f(function(){return this})", "true"),
        ("function f(...a){return (true?a[0]:0)()}f(function(){'use strict';return this})", "undefined"),
        ("function f(...a){return (a[0]||0)()}f(function(){'use strict';return this})", "undefined"),
        ("function f(...a){let g;return (g=a[0])()===a}f(function(){return this})", "false"),
        ("function f(...a){return (a[0]??=1)()===a}f(function(){return this})", "false"),
        ("function f(...a){return a[0]()()===a}f(function(){return function(){return this}})", "false"),
        ("function f(...a){return a[0](2,3)}f(function(x,y){return this[1]+x*y},4)", "10"),
        ("function f(...a){return a[0](a=null)} f(function(){return this.length})", "1"),
        ("function f(...a){return a[0](a[0]=9)} f(function(){return this[0]})", "9"),
        ("function f(...a){return a[0](a.length=0)} f(function(){return this.length})", "0"),
        ("function f(...a){let i=0;return a[i++]()+i}f(function(){return this[1]},7)", "8"),
        ("function f(...a){return a[0](a[1]())}f(function(x){return this===x},function(){return this})", "true"),
        ("function f(...a){return a[0](a[1]())}f(function(x){return this[2]+x},function(){return this[2]},3)", "6"),
        ("function f(...a){return a[0]().length}f(function(){return this},0)", "2"),
        ("function f(...a){return a[0]()===a}f(function(x=this){return x})", "true"),
        ("function f(...a){return a[0]()}f(function(x=this[1](),y=this){return x===y},function(){return this})", "true"),
        ("function f(...a){return a[0]()}f(function(x=this[1](),...r){return x+this[2]+r.length},"
         "function(){return this[2]},7)", "14"),
        ("function f(...a){return a[0]()}f(function(x=this,...r){return function(){return x}})()[1]", "undefined"),
        ("function f(...a){return a[0]()===a}f(function(x=this){return function(){return x}}())", "false"),
        ("function f(...a){return a[0]()}f(function(n=6){return n?this[0](n-1):this.length},5)", "2"),
        ("function f(...a){return a[0]()} f(function(){let x=this;return function(){return ++x[1]}},2)()", "3"),
        ("function f(...a){return a[0](a[1]=8)+a[1]}f(function(x){return this[1]+=x},1)", "32"),
        # Indexed arguments objects can themselves be shared with parameters.
        ("function f(x){arguments[0]();return x}f(function(){this[0]=9})", "9"),
        ("function f(x){'use strict';arguments[0]();return typeof x}f(function(){this[0]=9})", "function"),
        ("function f(x){return arguments[0]()===arguments}f(function(){return this})", "true"),
        ("function f(){arguments.length=function(){return this};return (arguments.length)()===arguments}f()", "true"),
        ("function f(){let a=arguments;a.length=function(){return this};return a['length']()===a}f()", "true"),
        ("function f(){return arguments}globalThis=f(function(){return this});globalThis[0]()===globalThis", "true"),
        ("function f(...a){return a}let a=f(f(function(){return this},7));a[0][0]()===a[0]", "true"),
        ("function f(...a){return a}let a=f(function(){return 4},3);a[1]+=a[0](a[1]++);a[1]", "7"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    check(["--stats", "-p", "false&&this"], b"false\n", stats={"requests": 0})
    check(["--stats", "-p", "this===this"], b"true\n", stats={"requests": 1})
    fail("this=1", 5, "invalid assignment target")
    fail("function f(){return this.x}f()", 25, "unsupported token", 4, "Unsupported")
    fail("this.length", 5, "unsupported property access", 4, "Unsupported")
    fail("function f(){return this[0]()}f()", 25, "unsupported property access", 4, "Unsupported")
    fail("undefined.length", 10, "cannot read property of null or undefined", 1, "TypeError")
    fail("let a;function f(...xs){a=xs}f(1);a[0](console.log(3))", 39,
         "value is not callable", 1, "TypeError", b"3\n")
    for expr, action, output in (
        ("this.length++", "read", b""),
        ("this[console.log(1)](console.log(2))", "read", b"1\n"),
        ("this[console.log(1)]+=console.log(2)", "read", b"1\n"),
        ("this[console.log(1)]=console.log(2)", "set", b"1\n2\n"),
    ):
        fail("function f(){'use strict';" + expr + "}f()", 31,
             f"cannot {action} property of null or undefined", 1, "TypeError", output)

    # A long chain reuses the receiver slot after each return.
    chain = "function pack(...a){return a}let a=pack(function(){return this});a" + "[0]()" * 1024
    check(["--gc-stress", "--stats", "--heap-bytes", "4096", "-p", chain + "===a"], b"true\n", stats={})

    # Reentry can grow the operand stack. With no remaining local
    # reference to the array, each method must root its original receiver.
    depth = "function pack(...a){return a}function fn(n){return n?this[0](n-1):this[1]}pack(fn,7)"
    check(["--stats", "--gc-stress", "-p", depth + "[0](255)"], b"7\n", stats={})
    check(["--stats", "--gc-stress", "-p", depth + "[0](256)"], code=6, stats={},
          error=b"<eval>:1:61: LimitError: call depth limit exceeded\n")
    loop = ("function pack(...a){return a} function read(x=this){return this[1]+x[1]}"
            "let n=0;for(let i=0;i<1000;++i){let a=pack(read,i);n+=a[0](a=undefined)}n")
    for flags in ([], ["--gc-stress"]):
        stats = check(["--heap-bytes", "4096", "--stats", *flags, "-p", loop], b"999000\n", stats={})
        if stats["peakBytes"] > 4096 or stats["collections"] < 2:
            raise AssertionError(("method receiver collection", flags, stats))
