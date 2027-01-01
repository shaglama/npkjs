"""Optional property access, calls and deletion, including grouped references."""

from pathlib import Path


def check_optional(check, fail):
    for source, expected in (
        ("null?.x.y[missing](missing)", "undefined"),
        ("null?.[missing.x]?.(missing.y())", "undefined"),
        ("thing=Object();thing.n=42;thing?.n", "42"),
        ("undefined?.[missing]?.(missing).x", "undefined"),
        ("let n=0;function f(){n++;return null}f()?.[n++].x(n++);n", "1"),
        ("let n=0;null?.(n++).x[n++];n", "0"),
        ("let o=Object();o.x=42;o?.x", "42"),
        (r"let o=Object();o.x=42;o?.\u0078", "42"),
        ("let o=Object();o[7]=42;o?.[7n]", "42"),
        ("let o=Object();o.x=42;o?.[null?.[missing]??'x']", "42"),
        ("let o=Object();o.x=o;o?.x.x?.x===o", "true"),
        ("let o=Object();o.x=null;o?.x?.y.z", "undefined"),
        ("let o=Object();o.x=0;o?.x??42", "0"),
        ("let o=Object();o.x=1;(o?.x)?42:0", "42"),
        ("let v=0;v||=null?.x??42;v", "42"),
        ("let o=Object();o.n=40;o.n+=null?.m(0)??2;o.n", "42"),
        ("let o=Object();o.n=40;o.n+=o.m?.(missing)??2;o.n", "42"),
        ("let o=Object();o.n=40;o.k='n';o[o?.k]+=2;o.n", "42"),
        ("let o=Object();o.a=o;(o?.a).n=42;o.n", "42"),
        ("let o=Object();o.m=function(){return this};o?.m()===o", "true"),
        ("let o=Object();o.m=function(){return this};(o?.m)()===o", "true"),
        ("let o=Object();o.m=function(){return this};((o?.m))?.()===o", "true"),
        ("let o=Object();o.m=function(){return this};o?.['m']?.()===o", "true"),
        ("let o=Object();o.m=function(){'use strict';return this};(0,o?.m)?.()", "undefined"),
        ("let o=Object();let alias=o;o.m=function(){return this};o.m?.(o=null)===alias", "true"),
        ("let o=Object();o.m=function(x){return x??42};o?.m(o.missing?.(missing))", "42"),
        ("let o=Object();o.m=function(){return this};o?.m()?.m?.().m()===o", "true"),
        ("let n=0;try{(null?.m)(n++)}catch{n+41}", "42"),
        ("let n=0;(null?.m)?.(n++);n", "0"),
        ("let n=0;try{false?.(n++)}catch{n+41}", "42"),
        ("let n=0;try{0?.(n++)}catch{n+41}", "42"),
        ("let n=0;try{(null?.x)[n++]}catch{n+41}", "42"),
        ("let n=0;try{null?.m(n++)}finally{n+=42}n", "42"),
        ("let o=Object();o.x=42;function f(x=o?.x){return x}f()", "42"),
        ("function f(...xs){return xs?.[0]?.()??42}f(null)", "42"),
        ("function f(){return arguments?.length}f(1,2)", "2"),
        ("function f(){arguments.length=function(){return this};let a=arguments;"
         "with(a){return length?.()===a}}f()", "true"),
        ("function f(){arguments.length=null;with(arguments){return length?.(missing)}}f()", "undefined"),
        ("let x=42;function f(){let x=1;return eval?.('x')}f()", "42"),
        ("let x=42;function f(){let x=1;return (eval)?.('x')}f()", "42"),
        ("let x=42;function f(){let x=1;return eval(\"eval?.('x')\")}f()", "42"),
        ("let x=42;function f(){let x=1;return eval('x')+eval?.('x')-1}f()", "42"),
        ("function f(eval){return eval?.(41)}f(n=>n+1)", "42"),
        ("let x=42;let o=Object();o.m=eval;function f(){let x=0;return (o?.m)('x')}f()", "42"),
        ("let o=Object();o.m=Function;o?.m?.('return 42')()", "42"),
        ("let o=Object();o.m=Object;new (o?.m)()!==o", "true"),
        ("let n=0;delete null?.[n++]&&n===0", "true"),
        ("delete (null?.m?.().x)", "true"),
        ("let o=Object();o.n=42;delete (o?.n)&&!('n' in o)", "true"),
        ("let o=Object();o.m=()=>o;o.n=1;delete o.m?.().n&&!('n' in o)", "true"),
        ("let o=Object();o.m=()=>1;delete o?.m()&&'m' in o", "true"),
        ("let o=Object();delete o.m?.().n", "true"),
        ("delete Object?.prototype", "false"),
        ("'use strict';delete null?.x", "true"),
        ("'use strict';function f(n){return n?f?.(n-1):42}f(2000)", "42"),
        ("'use strict';let o=Object();o.m=function(n){return n?(this?.m)?.(n-1):42};o.m(2000)", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", source], (expected + "\n").encode())

    for source in ("missing?.x", "missing?.[0]", "missing?.()", "missing.x?.()", "delete missing?.x", "typeof missing?.x"):
        fail(source, source.index("missing") + 1, "name is not defined", 1, "ReferenceError")
    fail("x?.y;let x", 1, "cannot access binding before initialization", 1, "ReferenceError")
    for source in ("(null?.x).y", "Object()?.x.y"):
        fail(source, source.index(".y") + 1, "cannot read property of null or undefined", 1, "TypeError")
    fail("(null?.m)()", 10, "value is not callable", 1, "TypeError")
    fail("delete (null?.x).y", 17, "cannot delete property of null or undefined", 1, "TypeError")
    fail("'use strict';delete Object?.prototype", 27, "cannot delete non-configurable property", 1, "TypeError")
    check(["-p", "null" + "?.length" * 4096], b"undefined\n")

    demo = str(Path("examples/stations.js").resolve())
    check(["--gc-stress", "--stats", demo],
          b"pier = 0\nhill = offline\nlake = offline\npier = 7\nSamples used = 2\n", stats={})
