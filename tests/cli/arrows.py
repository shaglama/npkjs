"""Arrow parameters, concise bodies and lexical captures."""

from pathlib import Path


def check_arrows(check, fail):
    check(["-p", "let f=x=>x+1;f(41)"], b"42\n")
    fail("(x,x)=>x", 4, "duplicate binding")
    check(["--gc-stress", "-p", "function outer(x){return ()=>arguments[0]}outer(4)()"], b"4\n")
    check(["--gc-stress", "-p",
           "function f(){return ()=>()=>this}function run(...a){return a[0]()()()===a}run(f)"], b"true\n")

    for source, expected in (
        ("typeof (()=>1)", "function"),
        ("(()=>1)===(()=>1)", "false"),
        ("(async=>async+1)(2)", "3"),
        (r"(\u0078=>x)(9)", "9"),
        ("((x,y,)=>x+y)(3,4)", "7"),
        ("(x=>{x+1})(2)", "undefined"),
        ("(()=>{return\n3})()", "undefined"),
        ("(()=>{return 3,4})()", "4"),
        ("(x=>(x++,x))(7)", "8"),
        ("let f=x=>y=>x+y; f(7)(8)", "15"),
        ("let f=x=>x?y=>y+1:y=>y-1;f(false)(7)", "6"),
        ("(true?x=>x:y=>0)(4)", "4"),
        ("(x=>x,()=>7)()", "7"),
        ("let n=1; ((x=n++,y=n++)=>x+y)()+n", "6"),
        ("let x=8;((a=x)=>{var x=3;return a})()", "8"),
        ("((x=()=>y,y=3)=>x())()", "3"),
        ("((x=1,f=()=>x)=>{var x=5;return f()+x})()", "6"),
        ("((x=(a,b)=>a+b,y=x(1,2),...rest)=>y+rest.length)(undefined,undefined,8,9)", "5"),
        ("((x=1,y=2,...xs)=>{xs[1]=x+y;return xs[1]+xs.length})()", "5"),
        ("let g=n=>n===0?1:n*g(n-1);g(6)", "720"),
        ("let f;for(let i=0;i<4;++i){if(i===1)f=()=>i}f()", "1"),
        ("let f=()=>{let n=0;return ()=>++n};let x=f(),y=f();x()*100+y()*10+x()", "112"),
        ("(()=>this)()===this", "true"),
        ("'use strict';(()=>()=>this)()()===globalThis", "true"),
        ("let f=()=>this;globalThis=3;f()===this", "true"),
        ("function outer(){'use strict';return ()=>()=>this}outer()()()", "undefined"),
        ("function f(){return ()=>{'use strict';return this}} f()()===this", "true"),
        ("function f(){return ()=>function(){'use strict';return this}}f()()()", "undefined"),
        ("function f(...a){return a[0](3)}f(x=>this===globalThis)", "true"),
        ("function f(...a){return a[0](3)}f(function(){return (x=this)=>x[1]},9)()", "9"),
        ("function pack(...a){return a}function make(){return ()=>()=>this}"
         "let a=pack(make),b=pack(a[0]());b[0]()()===a", "true"),
        ("function pack(...a){return a}function make(f=()=>this){return f}"
         "let a=pack(make);a[0]()()===a", "true"),
        ("function pack(...a){return a}function make(f=()=>this,g=()=>arguments){var arguments;"
         "return ()=>f()[1]+g()[2]}pack(make,9)[0](undefined,undefined,4)()", "13"),
        ("function make(x){return ()=>()=>this[1]+arguments[0]+(++x)}"
         "function pack(...a){return a}let f=pack(make,7)[0](4);f()()", "16"),
        ("(()=>typeof arguments)()", "undefined"),
        ("let arguments=5;(()=>()=>arguments)()()", "5"),
        ("function f(){return (arguments=2)=>()=>arguments}f(9)()()", "2"),
        ("function f(x){return ()=>{var arguments;return typeof arguments}}f(7)()", "undefined"),
        ("function f(x){return ()=>{let arguments=4;return ()=>arguments}}f(7)()()", "4"),
        ("function f(){return ()=>function(){return arguments[0]}}f(8)()(9)", "9"),
        ("function f(x){return ()=>{arguments[0]=7;return x}} f(1)()", "7"),
        ("function f(x){'use strict';return ()=>{arguments[0]=7;return x}} f(1)()", "1"),
        ("function f(x=4){return ()=>{x=7;return arguments[0]}}f(2)()", "2"),
        ("function f(x){return ()=>arguments[0]+=++x}let g=f(3);g()+g()", "22"),
        ("function f(){let g=()=>arguments;arguments=7;return g}f()()", "7"),
        ("function f(x,g=()=>arguments){var arguments=5;return g} f(6)()[0]", "6"),
        ("function f(x){return (a=arguments[0])=>()=>a} f(7)()()", "7"),
        ("function f(x){return ()=>()=>arguments[0]} f(1)(2)(3)", "1"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    fail(r"(x,\u0078)=>x", 4, "duplicate binding")
    fail("(x)=>{let x}", 11, "duplicate binding")
    fail("(...x,)=>x", 6, "rest parameter must be last")
    fail("(...x=1)=>x", 6, "rest parameter cannot have a default")
    fail("((a))=>a", 2, "invalid arrow parameter")
    fail("1+x=>x", 4, "invalid arrow parameters")
    fail("eval=>{'use strict'}", 1, "invalid binding in strict mode")
    fail("(x=1)=>{'use strict'}", 9, "strict directive with non-simple parameters")
    fail("a:while(1){let f=()=>{break a}}", 29, "unknown label")
    fail("let f=()=>{continue}", 12, "continue outside loop")
    fail("let f=x=>{return x}()", 20, "expected ';' between statements")
    fail("async(x)=>x", 1, "unsupported async function", 4, "Unsupported")
    for pattern, arg in (("({x})=>x", "{x:42}"), ("([x])=>x", "[42]")):
        check(["--check", "-"], data=pattern.encode())
        check(["-p", f"({pattern})({arg})"], b"42\n")
    fail("(({x})=>x)(null)", 3, "cannot destructure null or undefined", 1, "TypeError")
    fail("(()=>arguments)()", 6, "name is not defined", 1, "ReferenceError")
    fail("((a=(()=>b)(),b=3)=>a)()", 10, "cannot access binding before initialization", 1, "ReferenceError")
    fail("let f=()=>x;f();let x=2", 11, "cannot access binding before initialization", 1, "ReferenceError")
    for head in ("x", "()", "(x,y)", "(a,...r)"):
        for gap in ("\n", "\r\n", "\u2028", "\u2029", "/*\n*/"):
            col = 3 if gap.startswith("/*") else 1
            check(["--check", "-"], data=(head + gap + "=>0").encode(), code=1,
                  error=f"<stdin>:2:{col}: SyntaxError: line break before arrow\n".encode())
    for source in ("(x,y)", "(x=1,y=x)", "f((x,y)=>x+y)", "`a${x=>x}`", "x=>({x})",
                   "for(let f=x=>('x' in x);;)break", "for(let f=(x='x' in a)=>x;;)break"):
        check(["--check", "-"], data=source.encode())
    check(["--check", "-"], data=b"x=>" * 128 + b"x")
    fail("x=>" * 129 + "x", 388, "expression nesting exceeds 128", 6, "LimitError")
    fail("()=>{return " * 129 + "1" + "}" * 129, 1542, "statement nesting exceeds 128", 6, "LimitError")
    params = ",".join(f"x{i}={i}" for i in range(2048))
    check(["--gc-stress", "-p", f"(({params})=>x2047)()"], b"2047\n")

    cycle = ("function make(x){return ()=>()=>this[1]+arguments[0]+(++x)}function pack(...a){return a}"
             "let n=0;for(let i=0;i<1000;++i){let a=pack(make,i);let g=a[0](4);a=0;n+=g()()}n")
    for flags in ([], ["--gc-stress"]):
        # The original values method retained by the realm takes the
        # live set past 16 cells. Exercise both sides of the new limit.
        check(["--stats", *flags, "--heap-bytes", "5343", "-p", cycle], code=6, stats={},
              error=b"<eval>:1:150: LimitError: heap byte limit exceeded\n")
        stats = check(["--stats", *flags, "--heap-bytes", "5344", "-p", cycle], b"508500\n",
                      stats={"peakBytes": 5344})
        if (flags and stats["requests"] != stats["collections"]) or (not flags and not stats["retries"]):
            raise AssertionError(("arrow collection", flags, stats))
    check(["--gc-stress", "--stats", str(Path("examples/pipeline.js").resolve())],
          ("0 °C = 32 °F = 273.15 K\n25 °C = 77 °F = 298.15 K\n50 °C = 122 °F = 323.15 K\n"
           "75 °C = 167 °F = 348.15 K\n100 °C = 212 °F = 373.15 K\n").encode(), stats={})
