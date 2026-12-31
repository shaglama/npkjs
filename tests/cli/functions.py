"""Ordinary function syntax, calls, captured bindings and frame lifetime."""
from pathlib import Path


def check_functions(check, fail):
    check(["--gc-stress", "-p", "function fact(n){if(n<2)return 1;return n*fact(n-1)} fact(5)"], b"120\n")
    fail("let f=0; f(console.log(1))", 11, "value is not callable", 1, "TypeError", b"1\n")
    for source in (
        "const f = function(n){return n*n}",
        "(function fact(n){return n ? n*fact(n-1) : 1})(5)",
        "let f = function again(again){return again}, g = function again(){let again}",
        "function outer(x){return function(y){return function(z){return x+y+z}}}",
        "let f = function(a,a,){return a}; with(obj){}",
        "let f = function(){'use strict';return 1}; with(obj){}",
        "label: while (0) x = function(){ label: {break label} }",
        "let f = function(){} / 2, g = function(){}\n/3",
        "`${function(){return 1}}`",
        "`${function(){} / 2} ${function f(){return `${f}`}}`",
        "new function(){}(1); f(function(x){}, function(){})",
        "for(let i=0, f=function(){return i}; i<2; ++i) f()",
        "({k:function self(){return self}}); [function(){},function f(){}]",
        "switch (function(){}) {case function f(){return f}:break}",
        "for(x=function(){return 'a' in b};;) break",
    ):
        check(["--check", "-"], data=source.encode())

    for prefix, suffix, reason in (
        ("function ", "(){}", "expected binding identifier"),
        ("let f = function ", "if(){}", "invalid binding identifier"),
        ("let f = function ", "eval(){'use strict'}", "invalid binding in strict mode"),
        ("(function(", "arguments){'use strict'})", "invalid binding in strict mode"),
        ("let f=function(a,", r"\u0061){'use strict'}", "duplicate binding"),
        ("'use strict'; void function(a,", "a){}", "duplicate binding"),
        ("if(false) f = function(x){return; let ", "x}", "duplicate binding"),
        ("let f = function(){'use strict';", "with(o){}}", "with in strict mode"),
        ("loop: while(0) f = function(){break ", "loop}", "unknown label"),
        ("while (0) f = function(){", "continue}", "continue outside loop"),
        ("switch(1){case 1:f=function(){", "break}}", "break outside loop or switch"),
        ("let f = function(){return 1}; ", "return 2", "return outside function"),
        ("(function(){})", "=1", "invalid assignment target"),
        ("let f = function(){return ({a", "=1})}", "invalid shorthand initializer"),
    ):
        fail(prefix + suffix, len(prefix) + 1, reason)
    fail("x = function*(){}", 5, "unsupported generator", 4, "Unsupported")
    fail("x = function(a=1){}", 15, "unsupported parameter default", 4, "Unsupported")
    # Check all scopes before executing any preceding effects.
    for prefix in ("let f = function(){", "function f(){", "if(false) {function f(){"):
        source = "console.log(1); " + prefix + "debugger}" + ("}" if prefix.startswith("if") else "")
        fail(source, source.index("debugger") + 1, "unsupported statement", 4, "Unsupported")
    fail("({x=1,y:function(){return 0}}=obj)", 30, "unsupported assignment pattern", 4, "Unsupported")

    # Returning from expression grammar to statement grammar carries the
    # active depth, even when the function is nested inside a group.
    for start, end, limit in (("let f=function(){", "}", 128), ("let f=(function(){", "})", 64)):
        check(["--check", "-"], data=(start * limit + ";" + end * limit).encode())
        fail(start * (limit + 1) + ";" + end * (limit + 1), len(start) * (limit + 1) + 1,
             "statement nesting exceeds 128", 6, "LimitError")
    check(["--check", "-"], data=b"f(" + b"function(){return x}," * 4096 + b"x);")

    # Instance identity, independent factory invocations, call order,
    # declaration instantiation and returns through nested records.
    cases = (
        ("1; function f(){}", "1"),
        ("f(3); function f(x){return x*x}", "9"),
        ("function f(){return 1} var f; function f(){return 2} f()", "2"),
        ("function f(a){var a; return a} f(3)", "3"),
        ("function f(a,a){return a} f(3)", "undefined"),
        ("function f(a,a){return a} f(3,4,5)", "4"),
        ("function f(a){var a=5; return a} f(3)", "5"),
        ("function f(a){return a(); function a(){return 6}} f(3)", "6"),
        ("function f(a){return function(){return a}} f(10)()", "10"),
        ("function f(){1; 2; return} f()", "undefined"),
        ("function f(){1; if(true) 42} f()", "undefined"),
        ("function f(){return\n12} f()", "undefined"),
        ("function f(arguments){return arguments} f(8)", "8"),
        ("function f(){let arguments=5; return arguments} f(8)", "5"),
        ("function Symbol(x){return x} Symbol(1)", "1"),
        ("function f(){return ++extra} extra=1; f()", "2"),
        ("function f(){let x=3; return function(){return x}} let x=9; f()()", "3"),
        ("function f(){return g();function g(){return 3}} f()", "3"),
        ("function even(n){return !n||odd(n-1)} function odd(n){return n>0&&even(n-1)} even(8)", "true"),
        ("let f=function fact(n){return n<2?1:n*fact(n-1)}; let g=f; f=0; g(6)", "720"),
        ("let f=function inner(){inner=3; return inner}; f()===f && typeof inner", "undefined"),
        ("(function self(self){return self})(12)", "12"),
        ("(function self(){let self=3; return self})()", "3"),
        ("(function(){return function(){return 7}})()()", "7"),
        ("(function(){return 1})===function(){return 1}", "false"),
        ("function f(){} f", "[Function]"),
        ("function f(){} typeof f", "function"),
        ("function f(){} !!f && f==f && f!=null && f!==1", "true"),
        ("function f(){} switch(f){case f: 9; break}", "9"),
        ("function f(){return function(){}} f() !== f()", "true"),
        ("function f(){return function(){return 3}} (true?f:missing)()()", "3"),
        ("function sum(a,b){return a+b} sum((1,2),3,)", "5"),
        ("let x=5; function g(){x=8; return x} x+=g(); x", "13"),
        ("let x; function g(){x=8; return 2} x??=g(); x", "2"),
        ("let x='a'+'b'; function change(){x='c';return 'd'+'e'} x+=change()", "abde"),
        ("function f(n){if(!n)return 0;let x=n; x+=f(n-1);return x} f(20)", "210"),
        ("function f(n){if(!n)return 0n;return 2n**64n+f(n-1)} f(5)", "92233720368547758080n"),
        ("function f(n){if(n===1)return 1; return f(n-1)+f(n-1)} f(6)", "32"),
        ("let read; function pair(n){read=function(){return n};return function(){++n}}"
         "let bump=pair(3); bump(); bump(); read()", "5"),
        ("function factory(x){return function(){return ++x}} let a=factory(1),b=factory(9);"
         "a(); b(); a()*100+b()", "311"),
        ("function factory(x){return function(){return function(){return ++x}}}"
         "let mid=factory(2);mid()()+mid()()", "7"),
        ("function f(n,read){let v=n;return n?f(0,function(){return v}):read()} f(7)", "7"),
        ("function f(n){while(n){switch(n){case 3:{let x=4;return function(){return x+n}}}n--}} f(4)()", "7"),
        ("let f; {f=read; let x=8; function read(){return x}} f()", "8"),
        ("'use strict';switch(1){case 1:f();break;case 2:function f(){return 2}}", "2"),
        ("let a,b; for(let i=0;i<2;i++){function read(){return i} if(i)a=read;else b=read} b()*10+a()", "1"),
        ("let a,b; for(var i=0;i<2;i++){if(i)a=function(){return i};else b=function(){return i}}"
         "b()*10+a()", "22"),
        ("let a; for(let i=0,first=function(){return i};i<1;i++){a=first; i=3} a()", "0"),
        ("let a,b; outer:for(let i=0,j=3;i<2;i++,j++){{if(!i){a=function(){return i+j};"
         "continue outer} b=function(){return i+j}}} a()*10+b()", "35"),
        ("let a; for(let i=0;i<2;){if(!i)a=function(){return i};++i;continue}a()", "1"),
        ("let a,b; for(let i=0;i<2;(b=function(){return i},i++)){if(i)break;a=function(){return i}}"
         "a()*10+b()", "1"),
        ("let a; for(let i=0;i<2;i++){let x=i; if(!i)a=function(){return ++x}} a()+a()", "3"),
        ("let f=function g(){return function(){return g}};f()()===f", "true"),
    )
    for source, value in cases:
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (value + "\n").encode(), stats={})

    check(["--gc-stress", "-p", "function f(x){return x} (console.log(1),f)"
           "((console.log(2),7),console.log(3))"], b"1\n2\n3\n7\n")
    check(["--gc-stress", "-p", "let f=function(x){return x};f((f=0, 42))"], b"42\n")
    check(["--gc-stress", "-p", "let f=function(){};console.log(f); f()"], b"[Function]\nundefined\n")
    check(["--gc-stress", "-p", "function f(x){return x} f(" + "7," * 4096 + ")"], b"7\n")
    check(["--gc-stress", "-p", "function f(){return f} typeof f" + "()" * 1024], b"function\n")
    for prefix, suffix, message, kind in (
        ("", "missing(console.log(1))", "name is not defined", "ReferenceError"),
        ("function f(){return typeof ", "x} f();let x", "cannot access binding before initialization", "ReferenceError"),
        ("function f(){'use strict';y", "=2} f()", "name is not defined", "ReferenceError"),
        ("let f=function self(){'use strict';self", "=1};f()", "assignment to constant binding", "TypeError"),
        ("function f(){const x=4;return function(){x", "++}}f()()", "assignment to constant binding", "TypeError"),
        ("function ", "undefined(){}", "restricted global function", "TypeError"),
    ):
        fail(prefix + suffix, len(prefix) + 1, message, 1, kind)
    for prefix in ("function f(){return ", "var arguments=7; function f(){return ", "function f(){var arguments;"):
        fail(prefix + "arguments} f()", len(prefix) + 1, "unsupported arguments object", 4, "Unsupported")
    fail("console.log(3); f(...x)", 19, "unsupported token", 4, "Unsupported")
    for op in ("+1", "++", "==1", "<1"):
        fail("function f(){} f" + op, 17, "unsupported object conversion", 4, "Unsupported")
    for token in ("this", "eval('1')", "Function('')", "f?.()"):
        fail("console.log(1);function f(){return " + token + "}", 36, "unsupported token", 4, "Unsupported")
    fail("function f(){this}function f(){}f()", 14, "unsupported token", 4, "Unsupported")
    depth = "function f(n){if(!n)return 42; return f(n-1)}"
    check(["--stats", "--gc-stress", "-p", depth + "f(255)"], b"42\n", stats={})
    check(["--stats", "--gc-stress", "-p", depth + "f(256)"], code=6, stats={},
          error=b"<eval>:1:40: LimitError: call depth limit exceeded\n")
    demo = str(Path("examples/hanoi.js").resolve())
    check(["--stats", "--gc-stress", demo],
          b"1. Disk 1   A -> C\n2. Disk 2   A -> B\n3. Disk 1   C -> B\n4. Disk 3   A -> C\n"
          b"5. Disk 1   B -> A\n6. Disk 2   B -> C\n7. Disk 1   A -> C\n", stats={})

    # The corresponding core fixture injects each allocation failure.
    capture = ("function make(x){let a,b;for(let i=0;i<2;i++){function add(){return x+i}"
               "if(i)a=add;else b=add}return function(){return a()+b()}}make(20)()")
    flags = ["--gc-stress", "--stats", "--heap-bytes"]
    check([*flags, "2971", "-p", capture], code=6, stats={},
          error=b"<eval>:1:46: LimitError: heap byte limit exceeded\n")
    for size in ("2972", "2973"):
        check([*flags, size, "-p", capture], b"41\n",
              stats={"peakBytes": 2972, "work": 125, "instructions": 89, "requests": 30, "collections": 30})
