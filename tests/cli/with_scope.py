"""Non-strict object environment records over indexed objects."""


def check_with(check, fail):
    check(["-p", "function run(...a){with(a){return length}}run(3,4)"], b"2\n")
    fail("with(null){}", 1, "cannot enter with on null or undefined", 1, "TypeError")
    fail("'use strict';with(null){}", 14, "with in strict mode")
    fail("with(undefined){}", 1, "cannot enter with on null or undefined", 1, "TypeError")
    fail("with('abc'){}", 1, "unsupported with object", 4, "Unsupported")
    fail("with(this){}", 1, "unsupported with object", 4, "Unsupported")
    fail("function f(...a){with(a){length=1.2}}f()", 32, "invalid array length", 1, "RangeError")
    fail("function f(...a){with(a){return none}}f()", 33, "name is not defined", 1, "ReferenceError")
    fail("function f(...a){with(a){return length()}}f()", 39, "value is not callable", 1, "TypeError")
    fail("function f(...a){with(a){return typeof length;let length}}f()", 40,
         "cannot access binding before initialization", 1, "ReferenceError")

    fail("function run(...a){with(a){return length(console.log(1))}}run()", 41,
         "value is not callable", 1, "TypeError", b"1\n")

    # An unavailable but visible member cannot silently use an outer name.
    for key in ("push", "map", "join", "toString", "valueOf"):
        fail(f"function f(...a){{with(a){{return {key}}}}}let {key}=7;f()", 33,
             "unsupported with property", 4, "Unsupported")
    check(["-p", "function f(...a){with(a){return constructor}}let constructor=7;f()===Array"], b"true\n")

    for key in ("at", "copyWithin", "entries", "fill", "find", "findIndex", "findLast", "findLastIndex",
                "flat", "flatMap", "includes", "keys", "toReversed", "toSorted", "toSpliced", "values"):
        source = f"let {key}=6;function f(...a){{with(a){{return ++{key}}}}}f()+{key}"
        check(["--gc-stress", "-p", source], b"14\n")

    for source, expected in (
        ("try{with(null){1}}catch{42}", "42"),
        ("function f(...a){return a} 4;with(f(1)){}", "undefined"),
        ("function f(...a){return a} 4;with(f(1)){length;var y}", "1"),
        ("function f(...a){return a} 4;outer:with(f()){5;break outer}", "5"),
        ("function f(...a){with(a)return length}f(2,3,4)", "3"),
        (r"function f(...a){with(a){return l\u0065ngth}}f(2,3)", "2"),
        ("function f(...a){with(a){return typeof length}}f()", "number"),
        ("function f(...a){with(a){return typeof missing}}f()", "undefined"),
        ("function f(...a){with(a){return length}}f(1,2);let length=7", "2"),
        ("function f(...a){with(a){let length=9;return length}}f(1)", "9"),
        ("function f(...a){with(a){try{throw 8}catch(length){return length}}}f(1)", "8"),
        ("function f(...a){var length=7;with(a){var length=4}return length*10+a.length}f()", "74"),
        ("function f(...a){with(a){length='1';return a[1]}}f(1,2)", "undefined"),
        ("function f(...a){with(a){return length++*10+(--length)}}f(1,2)", "22"),
        ("function f(...a){with(a){length||=5;length&&=2;length??=9;return a.length}}f()", "2"),
        ("function f(...a){with(a){return length||=missing}}f(1)", "1"),
        ("function f(...a){let b=a;with(a){length+=(a=null,2)}return b.length}f(1)", "3"),
        ("function f(...a){let x=2;with(a){x+=(x=5)}return x}f()", "7"),
        ("function f(...a){with(a){born=7}}f();born", "7"),
        ("function f(...a){with(a){return ()=>length++}}let g=f(4);g()*10+g()", "12"),
        ("function f(...a){with(a){return (x=length)=>x}}f(1,2)()", "2"),
        ("function f(...a){with(a){return function(x=length){return x}}}f(1,2)()", "2"),
        ("function f(...a){with(a){return function length(){return typeof length}}}f()()", "function"),
        ("function f(...a){with(a){return ()=>()=>length}}f(1,2)()()", "2"),
        ("function f(...a){with(a){return ()=>arguments[0]}}f(7)()", "7"),
        ("function f(...a){with(a){return ()=>this}}f(1,2)()===this", "true"),
        ("function f(...a){with(a){if(1){function g(){return length}return g}}}f(1,2)()", "2"),
        ("function f(...a){with(a){let length=42;with(arguments){return length}}}f(1)", "1"),
        ("function f(...a){with(a){return ()=>{let v;with(arguments){return v=length}}}}f(1,2)()", "2"),
        ("function f(...a){with(a){return function(){'use strict';return ++length}}}f(1,2)()", "3"),
        ("function run(eval,...a){with(a){return eval(3)}}run(n=>n+1)", "4"),
        ("function f(...a){let map=9;with(arguments){return map}}f(1,2)", "9"),
        ("function f(){with(arguments){return callee===f}}f()", "true"),
        ("function f(){with(arguments){callee=42}return arguments.callee}f()", "42"),
        ("function f(){let callee=42;with(arguments){delete callee;return callee}}f()", "42"),
        ("function f(x=1){with(arguments){return delete callee}}f()", "false"),
        ("function f(x=1){with(arguments){try{return callee}catch{return 42}}}f()", "42"),
        ("function f(x=1){let i=0;with(arguments){try{callee=(i=40)}catch{return i+2}}}f()", "42"),
        ("function f(...a){let callee=9;with(a){return callee}}f(1,2)", "9"),
        ("function f(...a){with(a){return function(){return arguments[0]}}}f(7)(8)", "8"),
        ("function f(x){with(arguments){arguments[0]=7;return x+length}}f(1)", "8"),
        ("function f(x=0){with(arguments){arguments[0]=7;return x+length}}f(1)", "2"),
        ("function f(...a){let x=4;with(a){return ()=>length+=x}}let g=f(1,2);g()+g()", "16"),
        ("let length=7;function g(){return length}function f(...a){with(a){return g()}}f(1)", "7"),
        ("function g(){'use strict';return this}function f(...a){with(a){return g()}}f()", "undefined"),
        ("function g(){return this}function f(...a){with(a){return g()===this}}f()", "true"),
        ("function f(){let a=arguments;a.length=function(){return this===a};with(a){return (length)()}}f()", "true"),
        ("function f(){let a=arguments;a.length=function(){'use strict';return this};"
         "with(a){return (0,length)()}}f()", "undefined"),
        ("function f(){let a=arguments;a.length=function(x){return this.length+x};"
         "with(a){return length(length=3)}}f()", "6"),
        ("function f(...a){with(a){with(arguments){return length}}}f(2,3)", "2"),
        ("function f(...a){with(a){with(arguments){length=4}return length*10+arguments.length}}f(1)", "14"),
        ("function f(...a){let n=0;with((n++,a)){a=null;return n*10+length}}f(1,2)", "12"),
        ("function f(...a){let length=7;try{with(a){throw length}}catch(e){return e+length}}f(1)", "8"),
        ("function f(...a){let length=7;with(a){try{return ()=>length}finally{length++}}}f(1)()", "2"),
        ("function f(...a){let length=7;outer:for(let i=0;i<3;i++){with(a){length++;"
         "if(i<2)continue outer;break outer}}return length*10+a.length}f(1)", "74"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    prefix = "function pack(...a){return a}let a=pack(1,2),x=42;"
    check(["--gc-stress", "--stats", "-p", prefix + "with(a)" * 128 + "x+length"], b"44\n", stats={})
    fail(prefix + "with(a)" * 129 + "x+length", 954, "statement nesting exceeds 128", 6, "LimitError")

    source = ("function f(...a){with(a){return ()=>length++}}let sum=0;"
              "for(let i=0;i<1000;i++){let step=f(1,2);sum+=step()+step()}sum")
    for flags in ([], ["--gc-stress"]):
        counters = check([*flags, "--heap-bytes", "4096", "--stats", "-p", source], b"5000\n", stats={})
        if (not flags and not counters["retries"]) or (flags and counters["collections"] != counters["requests"]):
            raise AssertionError(counters)
