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

    for primitive in ("42n", "1.5", "true", "null", "undefined"):
        check(["--stats", "--gc-stress", "-p", f"Function({primitive})()"], b"undefined\n", stats={})
    # All argument expressions run before the first conversion. Until
    # object conversion is implemented it must stop before parsing.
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
