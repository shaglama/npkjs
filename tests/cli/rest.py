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

    # ArraySetLength converts the original object twice. The first
    # assignment returns the object, the second fails before shrinking.
    for source, expected in (
        ("function f(...a){let n=0,k=Object();k.valueOf=()=>{n++;return 1};"
         "return (a.length=k)===k?n*10+a.length:0}f(1,2,3)", "21"),
        ("function f(...a){let n=0,k=Object();k.valueOf=()=>++n;"
         "try{a.length=k}catch{return n*10+a.length}}f(1,2,3)", "23"),
        # Tail replacement can start Function source conversion at the
        # same depth as the pending length conversion. Fall back twice.
        ("'use strict';function f(...a){let k=Object(),p=Object(),n=0;p.toString=()=> 'return 42';"
         "k.valueOf=()=>Function(p);k.toString=()=>++n===1?1:eval('1');"
         "a.length=k;return a[0]+n}f(40,7)", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    make = "function collect(...a){return a} "
    # Keep the target and the original value across both lookups. Only
    # publish the length after user code has finished editing the array.
    setup = make + "let a=collect(40,5,6),n=0,k=Object();"
    for source, expected in (
        ("k.valueOf=function(){this.valueOf=()=>1;return 4294967297};"
         "a['length']=k;a.length===1&&!(1 in a)&&a[0]===40", "true"),
        ("k.valueOf=()=>++n===1?NaN:-0;a.length=k;1/a.length", "Infinity"),
        ("k.valueOf=()=>++n===1?-1:4294967295;a.length=k;a.length", "4294967295"),
        ("k.valueOf=()=>k;k.toString=function(){delete this.valueOf;this.toString=()=>1;return '1.9'};"
         "a.length=k;a.length", "1"),
        ("k.valueOf=()=>{if(++n===2)a[10]=7;return 3};a.length=k;a.length===3&&!(10 in a)", "true"),
        ("k.valueOf=()=>{if(++n===1)a.length=0;return 3};a.length=k;a.length===3&&!(0 in a)", "true"),
        ("let b=a;k.valueOf=function(){a=collect();k=0;return 1};k.x=42;"
         "(a.length=k).x+a.length+b.length", "43"),
        ("let q=Object();q.toString=()=>{n=n*10+2;return 'len'+'gth'};"
         "k.valueOf=()=>{n=n*10+3;return 1};a[q]=(n=1,k);n*10+a.length", "12331"),
        ("let q=Object();q.toString=()=>{throw 42};k.valueOf=()=>++n;"
         "try{a[q]=k}catch(e){e+n}", "42"),
        ("k.valueOf=()=>{++n;return 1};a.length||=k;a.length??=k;"
         "a.length&&=k;a.length=0;a['length']||=k;n*10+a.length", "41"),
        ("k.valueOf=()=>{++n;return 1};let b;with(a){b=length=k}b===k?n*10+a.length:0", "21"),
        ("k.valueOf=()=>{throw 7};let x=Object();x.length=a[0]=k;"
         "function f(){with(arguments){length=k}return arguments.length}x.length===k&&a[0]===k&&f()===k", "true"),
        ("let j=Object();j.valueOf=()=>{n++;return 1};k.valueOf=()=>{a.length=j;return 2};"
         "a.length=k;n*10+a.length", "42"),
        ("k.valueOf=()=>{if(++n===2)throw k;return 0.5};"
         "try{try{a.length=k}finally{a[1]=40}}catch(e){e===k?a[1]+n:0}", "42"),
        ("k.valueOf=()=>{n++;throw k};try{a.length=k}catch(e){e===k?n*10+a.length:0}", "13"),
        ("k.valueOf=()=>{n++;return 1n};try{a.length=k}catch{n*10+a.length}", "13"),
        ("k.valueOf=()=>++n===1?1:2n;try{a.length=k}catch{a.length=2;n*10+a.length}", "22"),
        ("k.valueOf=()=>{if(++n===2){a[3]=42;return 2}return 1};"
         "try{a.length=k}catch{a[3]}", "42"),
        ("k.valueOf=()=>++n===1?'1':eval('1');(a.length=k)===k&&a.length===1?a[0]+n:0", "42"),
        ("let p=Object();p.toString=()=> 'return 1';k.valueOf=()=>{++n;return Function(p)()};"
         "a.length=k;a[0]+n", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", setup + source], (expected + "\n").encode(), stats={})

    for method, reason, category in (
        ("()=>++n", "invalid array length", "RangeError"),
        ("()=>++n===1?-1:0", "invalid array length", "RangeError"),
        ("()=>++n===1?1:1n", "cannot convert array length to Number", "TypeError"),
        ("()=>1n", "cannot convert array length to Number", "TypeError"),
        ("()=>k;k.toString=()=>k", "cannot convert object to primitive value", "TypeError"),
    ):
        prefix = setup + "k.valueOf=" + method + ";a['length']"
        fail(prefix + "=k", len(prefix) + 1, reason, 1, category)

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
        check(["-p", prefix + "[" + key + "]"], b"undefined\n")
        check(["--gc-stress", "-p", make + f"let a=collect(1);a[{key}]=41;a[{key}]+a.length"], b"42\n")
    fail(prefix + "[collect()]", len(prefix) + 1, "unsupported object conversion", 4, "Unsupported")
    check(["-p", prefix + ".other"], b"undefined\n")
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
