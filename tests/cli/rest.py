"""Rest parameter grammar, argument tails and indexed operations."""

from pathlib import Path


def check_rest(check, fail):
    check(["--gc-stress", "-p", "function f(x,...xs){return xs.length} f(1,2,3)"], b"2\n")
    for prefix, suffix, reason in (
        ("function f(...x", ",){}", "rest parameter must be last"),
        ("function f(a,...x", ",y){}", "rest parameter must be last"),
        ("function f(...x", "=1){}", "rest parameter cannot have a default"),
        ("function f(...", "){}", "expected binding identifier"),
        ("function f(...", "...xs){}", "expected binding identifier"),
        ("function f(a,...", "a){}", "duplicate binding"),
        ("function f(a,", r"\u0061,...xs){}", "duplicate binding"),
        ("function f(...x){let ", "x}", "duplicate binding"),
        ("function f(a=1,...x){const ", "x=0}", "duplicate binding"),
        ("function f(...xs){", "'use strict'}", "strict directive with non-simple parameters"),
        ("'use strict';function f(...", "arguments){}", "invalid binding in strict mode"),
    ):
        fail(prefix + suffix, len(prefix) + 1, reason)

    for source, expected in (
        ("function f(...a){return a.length} f()", "0"),
        ("function f(x,y,...a){return a.length} f(9)", "0"),
        ("function f(x,...a){return a.length} f(9,undefined,)", "1"),
        ("function f(...a){var a;return a[0]} f(42)", "42"),
        ("function f(...a){function a(){return 4}return a()} f(9)", "4"),
        ("function f(a=1,...xs){var xs;return a+xs[0]} f(undefined,5)", "6"),
        ("function f(a=1,...xs){function xs(){return 4}return xs()} f()", "4"),
        ("function f(g=function(){return xs},...xs){var xs;xs=0;return g} f(undefined,9)()[0]", "9"),
        ("function f(g=function(){return xs},...xs){xs=8;return g} f()()", "8"),
        ("function f(...arguments){return arguments[1]} f(2,7)", "7"),
        ("function f(x,...xs){return x===xs[0]} function g(){} f(g,g)", "true"),
        ("'use strict';function f(...xs){return xs[1]} f(null,5n)", "5n"),
        (r"let f=function(...\u0078){return x.\u006cength};f(1,2)", "2"),
        ("let f=function(/*a*/... /*b*/ args){return args[0]}; f(-0)", "-0"),
        ("function f(...xs){let n=0;for(let i=0;i<xs.length;i++)n+=xs[i];return n}f(1,2,3,4)", "10"),
        ("function f(...xs){return function(i){return xs[i]}} let g=f('a'+'b','c'+'d');g(0)+g(1)", "abcd"),
        ("function f(...xs){return xs[0]('a'+'b')} f(function(s){return s+'c'})", "abc"),
        ("function f(a=(function(){return 3})(),...xs){return xs[0]+xs[1]()} "
         "f(undefined,'x'+'y',function(){return 7})", "xy7"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})
    prefix = "function f(a="
    for expr in ("xs", "xs.length", "xs[0]"):
        fail(prefix + expr + ",...xs){} f(undefined,1)", len(prefix) + 1,
             "cannot access binding before initialization", 1, "ReferenceError")

    make = "function collect(...a){return a} "
    for source, expected in (
        ("collect()", "[Array]"),
        ("typeof collect(1)", "object"),
        ("collect()===collect()", "false"),
        ("let a=collect(1); let b=a; b===a", "true"),
        ("let a=collect(4); a[0]=a; a[0]===a", "true"),
        ("let a=collect(4); a[1]", "undefined"),
        ("let a=collect(4); a[-0]", "4"),
        ("let a=collect(3,5); a['1']+a[0n]", "8"),
        ("let a=collect(4); a['len'+'gth']", "1"),
        ("let a=collect(4); a[0]+=a[0]=8; a[0]", "12"),
        ("let a=collect(1); a[1]=++a[0]; a.length*100+a[1]*10+a[0]", "222"),
        ("let a=collect(8n); let y=a[0]--; y*10n+a[0]", "87n"),
        ("let a=collect('2'); (a[0])++ + a[0]", "5"),
        ("let a=collect(); a[2]=a[0]=9; a.length*10+a[2]", "39"),
        ("let a=collect(1,2,3); a.length=1; a.length=3; typeof a[1]", "undefined"),
        ("let a=collect(1,2); a.length='1'; a[0]+a.length", "2"),
        ("let a=collect(1,2); typeof (a.length='1')", "string"),
        ("let a=collect(1,2); a.length-- + a.length", "3"),
        ("let a=collect(); a.length=4294967295; a[4294967294]", "undefined"),
        ("let a=collect(); a[4294967294]=7; a[1]=9; a[7]=4; a.length", "4294967295"),
        ("let a=collect(); a[9]=1; a[2]=3; a[4]=5; a[2]*100+a[4]*10+a[9]", "351"),
        ("let a=collect(0); a[4]=9; a[1]=5; a.length=4; a.length=9; a[4]", "undefined"),
        ("let a=collect(3); a[0] ||= missing", "3"),
        ("let a=collect(0); a[0] &&= missing", "0"),
        ("let a=collect(0); a[0] ??= missing", "0"),
        ("let a=collect(); a[0] ??= collect(3); a[0][0]", "3"),
        ("let a=collect(2); a[0] += (a[1] ??= 3); a[0]*10+a[1]", "53"),
        ("let a=collect(1); a.length ||= missing", "1"),
        ("let a=collect(); a.length ||= 2; a.length", "2"),
        ("let a=collect(3); let old=a; a[0]+=(a=collect(7))[0]; old[0]*10+a[0]", "107"),
        ("let a=collect(5); let i=0; a[i++] += (i++,collect(3)[0]); a[0]*10+i", "82"),
        ("let a=collect(3); let i=0; function get(){++i;return a}get()[0] *= get()[0]; a[0]*10+i", "92"),
        ("let a=collect(1); let b=collect(4); a[0] += b[0] ||= missing; a[0]", "5"),
        ("let a=collect(); a[1]=function(){return a}; a[1]()===a", "true"),
        ("let a=collect('a'+'b'); a[0]+=(a=null,collect('c'+'d')[0])", "abcd"),
        ("collect(1)[0] += (function(){return collect(8)[0]})()", "9"),
        ("let a=collect(collect(1)); a[0][0]=collect(2); a[0][0][0]", "2"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", make + source], (expected + "\n").encode(), stats={})

    for suffix, reason, category in (
        ("=-1", "invalid array length", "RangeError"),
        ("=4294967296", "invalid array length", "RangeError"),
        ("=0.5", "invalid array length", "RangeError"),
        ("=NaN", "invalid array length", "RangeError"),
        ("=Infinity", "invalid array length", "RangeError"),
        ("=2n", "cannot convert array length to Number", "TypeError"),
    ):
        prefix = make + "collect(2).length"
        fail(prefix + suffix, len(prefix) + 1, reason, 1, category)
    prefix = make + "collect(1)"
    for key in ("4294967295", "1.5", "NaN", "-1", "'01'", "'-0'", "'other'"):
        fail(prefix + "[" + key + "]", len(prefix) + 1, "unsupported property key", 4, "Unsupported")
    fail(prefix + "[collect()]", len(prefix) + 1, "unsupported object conversion", 4, "Unsupported")
    fail(prefix + ".other", len(prefix) + 1, "unsupported property key", 4, "Unsupported")
    check(["-e", "console.log(7);function f(...a){return a.other}"], b"7\n")
    fail("let f=function(){}; f.length", 22, "unsupported property access", 4, "Unsupported")
    fail("function f(...x){return +x} f()", 25, "unsupported object conversion", 4, "Unsupported")

    seq = ",".join(map(str, range(4096)))
    check(["--gc-stress", "--stats", "-p", make + f"let a=collect({seq});a.length+a[4095]"], b"8191\n", stats={})

    # Each callback captures an array which in turn holds the callback.
    cycle = ("function make(...a){a[1]=function(){return a[0]};return a} "
             "let n=0;for(let i=0;i<1000;++i)n+=make(i)[1]();n")
    for flags in ([], ["--gc-stress"]):
        stats = check(["--heap-bytes", "4096", "--stats", *flags, "-p", cycle], b"499500\n", stats={})
        if stats["peakBytes"] > 4096 or (not flags and not stats["retries"]):
            raise AssertionError(("rest collection", flags, stats))

    demo = str(Path("examples/median.js").resolve())
    check(["--stats", "--gc-stress", demo], b"Morning median = 11 ms\nEvening median = 13 ms\n", stats={})
