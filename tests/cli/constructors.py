"""Construction, conversion, parsing and scope of generated functions."""

from pathlib import Path


def check_constructors(check, fail):
    for source, result in (
        ('Function("x","return x+1")(5)', "6"),
        ('new Function("x","return x+1")(41)', "42"),
        ('Function()()', "undefined"),
        ('(new Function)()', "undefined"),
        ('typeof Function', "function"),
        ('var Function;Function("return 42")()', "42"),
        ('function Function(n){return n+1}Function(41)', "42"),
        ('function f(Function){return Function(41)}f(n=>n+1)', "42"),
        ('let Function=42;Function', "42"),
        ('let F=Function;F("return Function")()===F', "true"),
        ('let F=Function;Function=42;F("return Function")()', "42"),
        ('let F=Function;let g=F((Function=42,"return Function"));g()', "42"),
        ('Function()!==Function()', "true"),
        ('eval("Function")===Function', "true"),
        ('Function("return eval")()===eval', "true"),
        ('eval("Function=41");eval("++Function")', "42"),
        ('Function("eval=42")();Function("return eval")()', "42"),
        ('eval("var Function");eval("typeof Function")', "function"),
        ('function f(){eval("function Function(){return 42}");return Function()}f()', "42"),
        ('function f(...a){return new a[0]("return 42")()}f(Function)', "42"),
        ('function f(...a){return a[0]("return this")()===globalThis}f(Function)', "true"),
        ('let f=Function("return this[1]");function pack(...a){return a}pack(f,42)[0]()', "42"),
        ('let x=42;function make(x){return Function("return x")}make(7)()', "42"),
        ('let x=42;function make(x){return eval("Function(\'return x\')")}make(7)()', "42"),
        ('let x=42;function make(x){return Function("return eval(\'x\')")}make(7)()', "42"),
        ('let x=42;function make(eval){let x=3;return eval("x")}make(Function("return eval")())', "3"),
        ('let x=42;function make(){let x=3;return Function("x","return Function(\'return x\')()")}make()(2)', "42"),
        ('let anonymous=42;Function("return anonymous")()', "42"),
        ('Function("return typeof anonymous")()', "undefined"),
        ('let x=42;let f;try{throw 2}catch(x){f=Function("return x")}f()', "42"),
        ('let length=42;function f(...a){with(a){return Function("return length")()}}f(1)', "42"),
        ('let f=Function("return x");eval("var x=42");f()', "42"),
        ('Function("fresh=41")();Function("return ++fresh")()', "42"),
        ('let n=0;let f=Function("n++;return n");let before=n;f();before*10+f()', "2"),
        ('Function("eval(\'var x=42\');return x")()+":"+typeof x', "42:undefined"),
        ('let f=new Function("n","return n>1?n*f(n-1):1");f(5)', "120"),
        ('Function("x","return ()=>++x")(41)()', "42"),
        ('Function("x=40","y=x+2","return y")()', "42"),
        ('Function("x","...xs","return x+xs[1]")(40,3,2)', "42"),
        ('Function("x","x","return x")(1,42)', "42"),
        ('Function("x","arguments[0]=42;return x")(2)', "42"),
        ('Function("x //","y","return x //")(42,1)', "42"),
        ('Function("x/*","*/","return x")(42)', "42"),
        ('"use strict";Function("return 010")()', "8"),
        ('"use strict";Function("return this===globalThis")()', "true"),
        ('Function("\'use strict\';return this===undefined")()', "true"),
        ('Function("𐐀","return 𐐀+1")(41)', "42"),
        (r"""Function("return '\uD800'")()==='\uD800'""", "true"),
        ('let n=0;try{Function((n++,")"),(n++,42))}catch{}n', "2"),
        ('let n=0;try{Function("x",missing)}catch{n=42}n', "42"),
        ('let n=0;try{new (3)(n=42)}catch{}n', "42"),
        ('try{new (()=>1)()}catch(e){e}', "TypeError: value is not a constructor"),
        ('try{new eval("1")}catch(e){e}', "TypeError: value is not a constructor"),
    ):
        check(["--stats", "--gc-stress", "-p", source], (result + "\n").encode(), stats={})

    for source, want in (
        ("let a=Object();a.toString=()=> 'return 42';Function(a)()", "42"),
        ("let p=Object(),b=Object(),s='';p.toString=()=>{throw 1};b.toString=()=>s+='b';"
         "try{Function(p,(s+='r',b))}catch{}s", "r"),
        ("let a=Object();a.text='return 42';a.toString=function(){'use strict';"
         "return arguments.length?missing:this.text};new Function(a)()", "42"),
        ("let b=Object(),F=Function;b.toString=()=> 'return 42';Function=0;F(b)()", "42"),
        ("let b=Object();b.toString=()=> 'return 42';let a=Object();a.make=Function;"
         "a.run=function(f){return f()};a.run(a.make(b))", "42"),
        ("let b=Object();b.toString=()=> 'return 42';let a=Object();a.f=Function;new a.f(b)()", "42"),
        ("let b=Object();b.toString=()=> 'return 42';Function?.(b)()", "42"),
        ("let a=Object();a.toString=()=>missing;Function(a,(a.toString=()=> 'x','return x'))(42)", "42"),
        ("let p=Object(),b=Object(),s='';p.toString=()=>{s+='p';return 'x'};"
         "b.toString=()=>{s+='b';return 'return x+1'};Function(p,b)(41)+s", "42pb"),
        ("let p=Object(),b=Object();p.toString=()=>{b.toString=()=> 'return x';return 'x'};"
         "b.toString=()=>missing;Function(p,b)(42)", "42"),
        ("let p=Object(),s='';p.toString=()=>{s+='p';return 'x'};"
         "try{new Function(p,missing)}catch{}s", ""),
        ("let a=Object();a.toString=()=>a;a.valueOf=()=> 'return 42';new Function(a)()", "42"),
        ("let a=Object();a.toString=0;a.valueOf=()=> 'return 42';Function(a)()", "42"),
        ("let a=Object();a.valueOf=()=>missing;a.toString=()=>42n;Function(a)()", "undefined"),
        ("let a=Object();a.toString=()=> 'x';Function(a,undefined,'return x')(42)", "42"),
        ("let a=Object(),n=0;a.toString=()=>++n===1?'x':'return x+1';Function(a,a)(41)", "42"),
        ("let a=Object();a.toString=()=> 'return 42';"
         "let b=Object();b.toString=()=>Function('return 1')()===1?a.toString():'';Function(b)()", "42"),
        ("let p=Object(),b=Object();p.toString=()=> 'n'+'ame';"
         "b.toString=()=>eval(\"'return '+'name'\");Function(p,b)(42)", "42"),
        ("let a=Object();a.toString=()=> 'return 42';let x=0;function make(){let x=7;"
         "a.toString=()=> 'return x';return Function(a)}let f=make();x=42;f()", "42"),
        ("let b=Object();b.toString=()=> 'return 42';let a=Object();a.x=1;a.x+=Function(b)()-1;a.x", "42"),
        ("let a=Object();a.toString=()=>{throw a};let n=0;"
         "try{try{new Function(a)}finally{n++}}catch(e){if(e===a)n+=41}n", "42"),
        ("let a=Object();a.toString=()=>{throw 42};try{Function(')',a)}catch(e){e}", "42"),
        ("let p=Object(),b=Object(),n=0;p.toString=()=>{n+=40;return 'x'};"
         "b.toString=()=>{n+=2;return 'return }'};try{new Function(p,b)}catch{n}", "42"),
        ("let a=Object(),b=Object();a.toString=()=>{try{Function(b)}catch{return 'return 42'}};"
         "b.toString=()=>{throw 9};Function(a)()", "42"),
        ("'use strict';let a=Object(),b=Object();a.toString=()=>Function(b);"
         "a.valueOf=()=> 'return 42';b.toString=()=> 'return 1';Function(a)()", "42"),
        ("'use strict';let a=Object(),b=Object();a.valueOf=()=>Function(b);"
         "a.toString=()=>42;b.toString=()=> 'return 1';+a", "42"),
        ("'use strict';let a=Object(),b=Object();a.toString=()=>Function(b);"
         "b.toString=()=>{throw 41};try{Function(a)}catch(e){b.toString=()=> 'return 1';e+Function(b)()}", "42"),
        ("'use strict';let a=Object();a.toString=()=> 'return 42';"
         "function make(){try{throw 1}finally{return Function(a)}}make()()", "42"),
        ("'use strict';let a=Object();a.toString=()=> 'return 42';"
         "function f(n){return n?(f(n-1),42):Function(a)}f(255)", "42"),
    ):
        for flags in (["--stats"], ["--stats", "--gc-stress"]):
            check([*flags, "-p", source], (want + "\n").encode(), stats={})

    # More arguments than the call depth bound. Reuse one object in
    # all slots and require one conversion for each occurrence.
    source = ("let n=0,p=Object();p.toString=()=>{n++;return 'x'};Function("
              + "p," * 512 + "'return 42')()+n")
    check(["--gc-stress", "--stats", "-p", source], b"554\n",
          stats={"work": 12616, "instructions": 4119, "requests": 1081, "collections": 1081})

    for primitive in ("42n", "1.5", "true", "null", "undefined"):
        check(["--stats", "--gc-stress", "-p", f"Function({primitive})()"], b"undefined\n", stats={})
    # Construction retains its caller at the depth where the tail call above succeeds.
    source = ("'use strict';let a=Object();a.toString=()=> 'return 42';"
              "function f(n){return n?(f(n-1),42):new Function(a)}f(255)")
    fail(source, source.index("new Function") + 1, "call depth limit exceeded", 6, "LimitError")
    # Tail calls into Function can suspend multiple conversions at the same frame depth.
    source = "'use strict';let a=Object();a.toString=()=>Function(a);try{Function(a)}catch{42}"
    fail(source, source.index("Function(a)") + 9, "call depth limit exceeded", 6, "LimitError")
    source = "let a=Object();a.toString=()=>a;a.valueOf=()=>a;Function(a)"
    fail(source, source.index("Function(a)") + 9, "cannot convert object to primitive value", 1, "TypeError")
    # Function objects still lack their own source representation.
    fail('Function(")",Function,console.log(1))', 9, "unsupported object conversion", 4, "Unsupported", b"1\n")
    fail("function f(){} new f()", 16, "unsupported object construction", 4, "Unsupported")
    for args, message in (
        ('"/*","*/ ) {"', "unterminated block comment"),
        ('"x) {return 1} //","return 3"', "expected end of parameter list"),
        ('"a","return }"', "unexpected '}'"),
        ('"x","let x"', "duplicate binding"),
        ('"x","x","\'use strict\'"', "duplicate binding"),
        ('"eval","\'use strict\'"', "invalid binding in strict mode"),
        ('"x=42","\'use strict\'"', "strict directive with non-simple parameters"),
        ('"a=)","/*"', "expected expression"),
        ('"x","/*"', "unterminated block comment"),
        ('42n,"return 1"', "expected binding identifier"),
    ):
        check(["--gc-stress", "-p", "try{new Function(" + args + ")}catch(e){e}"],
              ("SyntaxError: " + message + "\n").encode())

    # The complete UTF-16 source includes punctuation and line breaks.
    overhead = len("function anonymous(\n) {\n\n}")
    padding = b" " * (524288 - overhead)
    check(["--stats", "--gc-stress", "-"], b"function\n",
          data=b'console.log(typeof Function("' + padding + b'"))', stats={})
    check(["--stats", "--gc-stress", "-"], code=6,
          data=b'console.log(typeof Function("' + padding + b' "))', stats={},
          error=b"<stdin>:1:28: LimitError: source exceeds 1048576 bytes\n")

    demo = Path("examples/differences.js").resolve()
    check(["--stats", "--gc-stress", demo],
          b"0  1  8  27  64  125\n1  7  19  37  61\n6  12  18  24\n6  6  6\n", stats={})
