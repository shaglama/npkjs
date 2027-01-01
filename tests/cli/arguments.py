"""Ordinary function arguments objects, snapshots and live parameter aliases."""


def check_arguments(check, fail):
    check(["--gc-stress", "-p", "function f(x){arguments[0]=7;return x} f(1)"], b"7\n")
    check(["--gc-stress", "-p", "function f(x){'use strict';arguments[0]=7;return x} f(1)"], b"1\n")
    fail("function f(x=arguments, arguments){} f()", 14,
         "cannot access binding before initialization", 1, "ReferenceError")

    for source, expected in (
        # Only a supplied last occurrence of a sloppy simple parameter maps.
        ("function f(x){x=4;return arguments[0]} f(1)", "4"),
        ("function f(x){x=4;return arguments[0]} f()", "undefined"),
        ("function f(x){x=4;return arguments[0]} f(undefined)", "4"),
        ("function f(x){arguments[0]=4;return x} f()", "undefined"),
        ("function f(x){arguments[0]=4;return x} f(undefined)", "4"),
        ("function f(x,x){arguments[0]=9;return x} f(1,2)", "2"),
        ("function f(x,x){arguments[0]=9;return x} f(1)", "undefined"),
        ("function f(x,x){x=9;return arguments[0]} f(1)", "1"),
        ("function f(x,x){arguments[1]=9;return x} f(1)", "undefined"),
        ("function f(x,x){arguments[1]=9;return x} f(1,2)", "9"),
        (r"function f(x,y,\u0078){++x;++y;return arguments[0]*100+arguments[1]*10+arguments[2]}f(1,2,3)", "134"),
        ("function f(x){function x(){}return arguments[0]===x} f(5)", "true"),
        ("function f(x){function x(){}arguments[0]=7;return x} f(5)", "7"),
        ("function f(x){function x(){}return arguments[0]} f()", "undefined"),
        ("function f(x,x){function x(){}return typeof arguments[0]+typeof arguments[1]} f(1,2)", "numberfunction"),
        ("function f(x){var x=9;return arguments[0]} f(1)", "9"),
        ("function f(x){let n=0;arguments[n++]+=++x;return n*10+x} f(2)", "15"),
        ("function f(x){arguments[0] ??= 7;return x} f(null)", "7"),
        ("function f(x){x=3;return arguments[0] ||= missing} f(0)", "3"),
        ("function f(x){let before=arguments[0]++;return before*10n+x} f(2n)", "23n"),
        ("function f(x){x=arguments;return arguments[0]===x} f(2)", "true"),
        # Strict functions, defaults and rest use independent values.
        ("'use strict';function f(x){x=7;return arguments[0]} f(1)", "1"),
        ("function outer(){'use strict';return function(x){arguments[0]=7;return x}} outer()(1)", "1"),
        ("function f(x=2){arguments[0]=7;return x} f(1)", "1"),
        ("function f(x,y=2){arguments[0]=7;return x} f(1,3)", "1"),
        ("function f(x,...xs){arguments[0]=7;return x} f(1)", "1"),
        ("function f(...xs){arguments[0]=7;xs[1]=5;return xs[0]*10+arguments[1]}f(1,2)", "12"),
        ("function f(a=arguments[1],...xs){return a+xs[0]}f(undefined,7)", "14"),
        ("function f(a=(arguments[1]=9),b){return b}f(undefined,4)", "4"),
        ("function f(a=(arguments[1]=9),...xs){return xs[0]}f(undefined,4)", "4"),
        ("function f(a=arguments.length){return a}f()", "0"),
        ("function f(a=arguments.length){return a}f(undefined,1)", "2"),
        ("function f(x=3){return arguments[0]}f(undefined)", "undefined"),
        ("function f(a=arguments){var arguments;return a===arguments}f()", "true"),
        ("function f(a=arguments){var arguments=0;return a.length}f(undefined,2)", "2"),
        ("function f(a=arguments){function arguments(){}return typeof a+typeof arguments}f()", "objectfunction"),
        ("function f(a=arguments){let arguments=4;return a.length+arguments}f(undefined,2)", "6"),
        ("function f(a=1){var arguments;return arguments.length}f(3)", "1"),
        ("function f(a=(arguments=7)){var arguments;return arguments}f()", "7"),
        # The binding belongs to the innermost ordinary call unless shadowed.
        ("typeof arguments", "undefined"),
        ("let arguments=3;function f(){return arguments.length}f(4,5)", "2"),
        ("function f(arguments){return arguments}f(3)", "3"),
        ("function f(arguments=4,a=arguments){var arguments;return a+arguments}f()", "8"),
        ("function f(...arguments){return arguments.length}f(1,2,3)", "3"),
        ("function f(){function arguments(){return 7}return arguments()}f()", "7"),
        ("function f(){var arguments=4;return arguments}f()", "4"),
        ("function f(){let n=arguments.length;{let arguments=8;n+=arguments}return n}f(1)", "9"),
        ("function f(){let a=arguments;arguments=3;return a.length+arguments}f(2)", "4"),
        ("function f(){return function(){return arguments[0]}}f(3)(8)", "8"),
        ("function f(arguments){return function(){return arguments[0]}}f(3)(8)", "8"),
        ("let f=function arguments(){return arguments.length};f(3)", "1"),
        (r"function f(x){\u0061rguments[0]=8;return x}f(3)", "8"),
        ("function f(){return arguments}f()===f()", "false"),
        ("function f(n){if(n>0)f(n-1);return arguments[0]}f(10)", "10"),
        # Mutating length and inserting indices never changes the mapping.
        ("function f(){return typeof arguments}f()", "object"),
        ("function f(){return arguments.length}f(undefined,undefined,)", "2"),
        ("function f(x){arguments[7]=8;return arguments.length}f(1)", "1"),
        ("function f(x){arguments.length=0;x=7;return arguments[0]}f(1)", "7"),
        ("function f(x){arguments.length=0;arguments[0]=7;return x}f(1)", "7"),
        ("function f(){arguments.length='3';return typeof arguments.length}f()", "string"),
        ("function f(){arguments.length=3n;return ++arguments.length}f()", "4n"),
        ("function f(){arguments.length=arguments;return arguments.length===arguments}f()", "true"),
        ("function f(){let a=arguments;a[4294967294]=8;return a.length+a[4294967294]}f(2)", "9"),
        ("function f(x){arguments[2]=8;arguments['length']=-1;arguments['0']=7;return x+arguments.length}f(1)", "6"),
        ("function f(x){arguments[0n]=7;return x}f(2)", "7"),
        ("function f(){return arguments[0](arguments[1])}f(function(x){return x+1},3)", "4"),
        # Escaping both sides exercises cells with no active record.
        ("let set;function f(x){set=function(y){x=y};return arguments}let a=f(1);set('a'+'b');a[0]", "ab"),
        ("let get;function f(x){get=function(){return x};return arguments}let a=f(1);a[0]='a'+'b';get()", "ab"),
        ("function f(x){let a=arguments;return function(){a[0]+=1;return x}}let g=f(3);g()*10+g()", "45"),
        ("function f(x){let a=arguments;a[3]=function(){return x};return a}let a=f(1),b=f(2);"
         "a[0]=9;b[0]=8;a[3]()*10+b[3]()", "98"),
        ("function f(x){let a=arguments;return function(){x+=1;return a[0]}}let g=f(3);g()", "4"),
        ("function f(x){let a=arguments;return function(){a[0]=7;return x}}let g=f(2);g()", "7"),
        ("function f(x){'use strict';let a=arguments;return function(){a[0]=7;return x}}f(2)()", "2"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    for op in ("=3", "++", " += 2"):
        fail("function f(){'use strict';arguments" + op + "}", 27, "restricted target in strict mode")
    fail("function f(x){return arguments[0]()}f(2)", 34, "value is not callable", 1, "TypeError")
    fail("function f(){return arguments.callee}f()", 30, "unsupported property key", 4, "Unsupported")
    fail("function f(){return arguments['callee']}f()", 30, "unsupported property key", 4, "Unsupported")

    # A callback closes over a parameter and survives in a new entry of
    # its arguments object. The indexed read follows the callback's write.
    cycle = ("function make(x){let a=arguments;a[2]=function(){return ++x};return a}"
             "let n=0;for(let i=0;i<1000;++i){let a=make(i);a[2]();n+=a[0]}n")
    for flags in ([], ["--gc-stress"]):
        stats = check(["--heap-bytes", "4096", "--stats", *flags, "-p", cycle], b"500500\n", stats={})
        if stats["peakBytes"] > 4096 or (not flags and not stats["retries"]):
            raise AssertionError(("arguments collection", flags, stats))

    params = ",".join(f"x{i}" for i in range(512))
    actuals = ",".join(map(str, range(512)))
    check(["--stats", "--gc-stress", "-p",
           f"function wide({params}){{arguments[511]++;return x511}} wide({actuals})"], b"512\n", stats={})
    # Repeating a single spelling leaves one cell at the last position.
    duplicates = ",".join(["x"] * 4096)
    check(["--stats", "--gc-stress", "-p",
           f"function wide({duplicates}){{x=7;return arguments[0]}} wide(1)"], b"1\n", stats={})
