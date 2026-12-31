"""Ordinary function grammar, strict signatures and context boundaries."""


def check_functions(check, fail):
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
    fail("console.log(1); let f = function(){return 1}", 25,
         "unsupported function expression", 4, "Unsupported")
    fail("({x=1,y:function(){return 0}}=obj)", 30, "unsupported assignment pattern", 4, "Unsupported")

    # Returning from expression grammar to statement grammar carries the
    # active depth, even when the function is nested inside a group.
    for start, end, limit in (("let f=function(){", "}", 128), ("let f=(function(){", "})", 64)):
        check(["--check", "-"], data=(start * limit + ";" + end * limit).encode())
        fail(start * (limit + 1) + ";" + end * (limit + 1), len(start) * (limit + 1) + 1,
             "statement nesting exceeds 128", 6, "LimitError")
    check(["--check", "-"], data=b"f(" + b"function(){return x}," * 4096 + b"x);")
