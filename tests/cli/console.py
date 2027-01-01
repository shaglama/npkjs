"""Ordinary console references, host formatting and native call timing."""

from pathlib import Path


def check_console(check, fail):
    for source, expected in (
        ("typeof console + ' ' + typeof console.log", "object function"),
        ("console.log.name + '/' + console.log.length", "log/0"),
        ("console.constructor===Object && console.log.constructor===Function", "true"),
        ("'log' in console && !('prototype' in console.log)", "true"),
        ("let log=console.log;log(42)", "42\nundefined"),
        ("console.log()", "\nundefined"),
        ("console.log(1,2)", "1 2\nundefined"),
        ("console.log('a', -0, NaN, 2n, null, true, undefined, console, console.log)",
         "a -0 NaN 2n null true undefined [Object] [Function]\nundefined"),
        (r"console.log('%s','a\0b','\uD800','雪')", "%s a\0b � 雪\nundefined"),
        ("console.log(1n<<80n, 3n**40n, -42n)", "1208925819614629174706176n 12157665459056928801n -42n\nundefined"),
        ("let i=0;console.log(i++,console.log(i++),i++);i", "1\n0 undefined 2\n3"),
        ("let log=console.log;console.log=x=>x+1;log(console.log(41))", "42\nundefined"),
        ("let o=console;console.log=function(x){return this===o?x:0};o.log(42)", "42"),
        ("let log=console.log;delete console.log;log('log' in console)", "false\nundefined"),
        ("let f=console.log;console.log=null;console.log?.(missing);f(42)", "42\nundefined"),
        ("console.log((console.log=x=>x+1,40),console.log(41))", "40 42\nundefined"),
        ("console.log((console=null,42))", "42\nundefined"),
        ("let log=console.log;delete console;log(typeof console)", "undefined\nundefined"),
        ("var console;console.log(1);delete console", "1\ntrue"),
        ("let console=Object();console.log=x=>x+1;console.log(41)", "42"),
        ("function f(console){console.log=x=>x+2;return console.log(40)}console.log(f(Object()))", "42\nundefined"),
        ("function console(){return 42}console()", "42"),
        ("function f(){eval('var console=Object();console.log=x=>x+1');return console.log(41)}console.log(f())",
         "42\nundefined"),
        ("function f(){eval('function console(){return 42}');return console()}f()", "42"),
        ("eval('console.log=x=>x+1');(0,eval)('console.log(41)')", "42"),
        ("console.log.constructor('console.log(42)')()", "42\nundefined"),
        ("Function('return console.log')()===console.log", "true"),
        ("let f=console.log;eval('delete console.log');f(42);typeof console.log", "42\nundefined"),
        ("'use strict';function f(){return console.log(42)}f()", "42\nundefined"),
        ("let i=0;try{console.log(i++,missing,i++)}catch{i}", "1"),
        ("let i=0;try{new console.log(i++)}catch{i}", "1"),
        ("let i=0;delete console.log;try{console.log(i++)}catch{i}", "1"),
    ):
        for flags in ([], ["--gc-stress", "--stats"]):
            check([*flags, "-p", source], (expected + "\n").encode(), stats={} if flags else None)

    demo = Path("examples/reporter.js").resolve()
    check(["--gc-stress", "--stats", demo],
          b"Lap 1 took 58 s, elapsed 58 s\nLap 2 took 61 s, elapsed 119 s\n"
          b"Lap 3 took 55 s, elapsed 174 s\nFinish time 174 s\n", stats={})

    for callee in ("console?.log", "console.log?.", "console?.log?.", "console['log']",
                   "(console.log)", "(console?.log)", "(0,console.log)", r"\u0063onsole.l\u006fg"):
        check(["-p", callee + "(42)"], b"42\nundefined\n")

    fail("delete console;console.log(42)", 16, "name is not defined", 1, "ReferenceError")
    fail("console.log=0;console.log(42)", 26, "value is not callable", 1, "TypeError")
    fail("console.log(1,missing,3)", 15, "name is not defined", 1, "ReferenceError")
    check(["-e", "console.log(" + ",".join(["1"] * 4096) + ")"], b"1 " * 4095 + b"1\n")
