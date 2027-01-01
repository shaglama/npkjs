"""The eval function, its writable binding and call references."""

from pathlib import Path


def check_eval(check, fail):
    for source, result in (
        ("typeof eval", "function"),
        (r"typeof \u0065val", "function"),
        ("eval", "[Function]"),
        ("var eval;typeof eval", "function"),
        ("let e=eval;e===eval", "true"),
        ("eval()", "undefined"),
        ("eval(undefined)", "undefined"),
        ("eval(null)", "null"),
        ("eval(false)", "false"),
        ("(eval)(-0)", "-0"),
        ("eval(NaN)", "NaN"),
        ("let e=eval;e(27)", "27"),
        ("(0,eval)(1n+2n)", "3n"),
        ("eval(eval)===eval", "true"),
        ("eval(this)===globalThis", "true"),
        ("eval(x=>x+2)(40)", "42"),
        ("eval(eval(false),true)", "false"),
        ("let e=eval;e((2n+1n),7n+9n)", "3n"),
        ("function pack(...a){return a}let a=pack(eval,0);a[1]=a[0](7,a[0]=0);a[1]", "7"),
        ("function f(eval){return eval(41)}f(x=>x+1)", "42"),
        (r"function f(\u0065val){return eval(41)}f(x=>x+1)", "42"),
        ("let i=3;let r=eval(i++,i++,i++);10*r+i", "36"),
        ("let first=eval;eval(8,eval=0)+(first===eval)", "8"),
        ("let e=eval;eval=n=>n+1;e(3)+eval(3)", "7"),
        ("let save=eval;eval=0;eval=save;eval(4)", "4"),
        ("let eval=n=>n+1;eval(3)", "4"),
        ("function eval(n){return n+1}eval(3)", "4"),
        ("function run(eval){return eval(3)}run(n=>n+1)", "4"),
        ("function run(eval){return eval('text')}run(x=>x)", "text"),
        ("function run(eval){return eval(3)}run(eval)", "3"),
        ("function f(){var eval;return typeof eval}f()", "undefined"),
        ("function f(...a){return a[0](a)===a}f(eval)", "true"),
        ("function f(...a){with(a){return (eval)(a)===a}}f()", "true"),
        ("function f(){return eval(arguments)===arguments}f(1,2)", "true"),
        ("function f(x=eval(9)){return x}f()", "9"),
        ("let e=eval;function f(){return eval===e}f()", "true"),
        ("function f(){return ()=>eval(42)}f()()", "42"),
        ("let x=0;try{eval(x++,missing)}catch(e){x+=3}x", "4"),
        ("'use strict';(eval)(2)", "2"),
        ("try{throw 7}catch(eval){typeof eval}", "number"),
        ("let eval=function(){'use strict';return this};eval()", "undefined"),
        ("let x;try{x=typeof eval;let eval}catch(e){x=1}x", "1"),
        ("function f(){return eval('1')}42", "42"),
    ):
        check(["--stats", "--gc-stress", "-p", source], (result + "\n").encode(), stats={})

    fail("eval=0;eval(1)", 12, "value is not callable", 1, "TypeError")
    fail("'use strict';eval=0", 14, "restricted target in strict mode")
    # Argument evaluation precedes the decision to compile. An exception
    # during that evaluation can prevent compilation altogether.
    check(["-p", "try{eval('1',missing)}catch(e){42}"], b"42\n")
    for source, direct in (
        ("eval('1')", True),
        ("((eval))('1')", True),
        (r"\u0065val('1')", True),
        ("let e=eval;e('1')", False),
        ("(0,eval)('1')", False),
        ("(true?eval:eval)('1')", False),
        ("(eval=eval)('1')", False),
        ("function f(...a){return a[0]('1')}f(eval)", False),
        ("function f(eval){return eval('1')}f(eval)", True),
        ("function f(...a){with(a){return eval('1')}}f()", True),
        ("eval('1',eval=3)", True),
        ("function f(){arguments.length=eval;with(arguments)return length('1')}f()", False),
        ("let e=eval;eval(e('1'))", False),
        ("function f(e){let eval=e;return (eval)('1')}f(eval)", True),
    ):
        check(["--stats", "--gc-stress", "-p", source], b"1\n", stats={})
        probe = "{let localProbe=42;" + source.replace("'1'", "'typeof localProbe'") + "}"
        check(["--stats", "--gc-stress", "-p", probe], b"number\n" if direct else b"undefined\n", stats={})
    check(["-p", "try{eval('1',console.log(3))}catch(e){4}finally{console.log(5)}"], b"3\n5\n1\n")
    check(["-p", 'eval("40+2")'], b"42\n")
    check(["-p", 'try { eval(")") } catch (e) { 7 }'], b"7\n")

    # Both the caller's strictness and a directive in the new source
    # participate. An alias starts with the default Script grammar.
    for source, result in (
        ('eval("")', "undefined"),
        ('eval(";;")', "undefined"),
        ('eval("3;let x=1")', "3"),
        ('eval("let x=2; x+=3; x")', "5"),
        ('eval("const f=n=>n?n*f(n-1):1; f(6)")', "720"),
        ('let x=50;eval("let x=1;x++");x', "50"),
        ('eval("let undefined=4;undefined")', "4"),
        ('eval("let eval=n=>n+1;eval(3)")', "4"),
        ('eval("let x=4n; y=>x+y")(38n)', "42n"),
        ('let f=eval("let x=1;()=>++x"); f()+f()', "5"),
        ('let f=eval("let x=1;()=>++x");eval("let x=90");f()', "2"),
        ('eval("let a=1;try{throw a}catch(e){a+e}finally{a++}")', "2"),
        ('eval("let x=4; x*"+(2+3))', "20"),
        ('let code="40+2";eval(code,code="(")', "42"),
        ('eval("40+2",eval("1"))', "42"),
        ('eval("this")===this', "true"),
        ('globalThis=0;(0,eval)("this")===this', "true"),
        ('function f(){return eval("this")}f()===this', "true"),
        ("""function f(){'use strict';return eval("this")}f()""", "undefined"),
        ("""function f(){'use strict';return (0,eval)("this")}f()===this""", "true"),
        ("""function f(){'use strict';return eval("()=>this")}f()()""", "undefined"),
        ('function f(...a){return a}let a=f(function(x=eval("this")){return x});a[0]()===a', "true"),
        ('function f(...a){return a}let a=f(function(){return ()=>eval("()=>this")});'
         'let g=a[0]();a[0]=0;g()()===a', "true"),
        ('function f(...a){return a}let a=f(function(){return (0,eval)("this")});a[0]()===this', "true"),
        ('eval("functionName=>functionName(40)")(x=>x+2)', "42"),
        ("""eval("(function(eval){return eval('42')})")(eval)""", "42"),
        ("""'use strict';eval("var x=7;x")+":"+typeof x""", "7:undefined"),
        ("""'use strict';eval("function f(n){return n+1}f")(41)""", "42"),
        ("""eval("'use strict';var globalThis=3;globalThis")""", "3"),
        ("""eval("'use strict';function undefined(){return 5}undefined()")""", "5"),
        ("""'use strict';(0,eval)('010')""", "8"),
        ("""'use strict';let e=eval;e('010')""", "8"),
        ("""'use strict';try{eval('010')}catch{7}""", "7"),
        ("""'use strict';try{eval('with(null){}')}catch(e){e}""", "SyntaxError: with in strict mode"),
        ("""'use strict';try{eval('eval=0')}catch(e){e}""", "SyntaxError: restricted target in strict mode"),
        ("""'use strict';try{eval('let x=0;yield')}catch{3}""", "3"),
        ("""try{(0,eval)("'use strict';010")}catch{4}""", "4"),
        ('try{eval("return 3")}catch(e){e}', "SyntaxError: return outside function"),
        ('try{eval("let x;let x")}catch{41+1}', "42"),
        ('try{eval("1n+1")}catch{8}', "8"),
        ('let n=0;try{eval("throw 7")}catch(e){n=e}finally{n++}n', "8"),
        (r"""eval("'\\uD800'")==='\uD800'""", "true"),
        (r"""eval("'\uD800'")==='\uD800'""", "true"),
        (r"""eval("'a\u0000b'")==='a\0b'""", "true"),
        ("""function f(n){return n?f(n-1):eval('1')}f(254)""", "1"),
    ):
        check(["--stats", "--gc-stress", "-p", source], (result + "\n").encode(), stats={})

    fail("function f(n){return n?f(n-1):eval('1')}f(255)", 35, "call depth limit exceeded", 6, "LimitError")
    for source, result in (
        ('function f(){eval("var y=3");return y}f()', "3"),
        ('function f(){let x=4;try{eval("var y=2;var x=1")}catch{return typeof y}}f()', "undefined"),
        ('let x=2;function f(){let x=8;(0,eval)("var y=x")}f();y', "2"),
        ('function f(){eval("function g(){return 42}");return g()}f()', "42"),
        # A declaration survives a throw, a skipped initializer and return.
        ('function f(){eval("if(false){var y=1}");return y}f()', "undefined"),
        ('function f(){try{eval("var y=40;throw 2")}catch(n){return y+n}}f()', "42"),
        ('function f(){eval("var y=40");return ()=>++y}let g=f();g();g()', "42"),
        ('function f(n){eval("var y=n");return n?y+f(n-1)+y:y}f(3)', "12"),
        ('function f(n){let g=()=>x;eval("var x=n");return g}let a=f(40),b=f(2);a()+b()', "42"),
        ('let x=3;function f(){let g=()=>x;eval("var x=7");return g}f()()*10+x', "73"),
        ('let x=7;function f(){x=eval("var x=1;3");return x}f()+":"+x', "1:3"),
        ('let f=function g(){eval("var g=42");return g};f()', "42"),
        ('let f=()=>{eval("var x=42");return x};f()+":"+typeof x', "42:undefined"),
        ('function f(){eval("var x=1");eval("var x; x+=41");return x}f()', "42"),
        (r'function f(){eval("var \\u0078=41");eval("var x; ++x");return x}f()', "42"),
        ('function f(){eval("var 雪=41");return eval("()=>++雪")}f()()', "42"),
        # Both names hash to 599395108. A hit still needs an exact spelling.
        ('function f(){eval("var v3fcvd1q=40,v23948qs=2");return ()=>v3fcvd1q+v23948qs}f()()', "42"),
        ('function f(){eval("var y=2;eval(\'var z=y+40\')");return z}f()', "42"),
        ('function f(){eval("var x=1");return eval("()=>x+=eval(\'x=7;41\')")}f()()', "42"),
        ('function f(){eval("g();function g(){y=42}var y");return y}f()', "42"),
        ('function f(){eval("function g(){return 1}function g(){return 42}");return g()}f()', "42"),
        ('function f(){eval("var g=1");eval("let x=42;function g(){return x}");return g}f()()', "42"),
        ('function f(x){eval("var x=42");return arguments[0]}f(1)', "42"),
        ('function f(x){eval("function x(){return 42}");return arguments[0]()}f(1)', "42"),
        ('function f(x=eval("var y=41"),read=()=>y){var y=1;return read()+y}f()', "42"),
        ('function f(x=41,read=()=>x){eval("var x=1");return read()+x}f()', "42"),
        ('function f(x=42){eval("var x");return x}f()', "undefined"),
        ('function f(x=eval("var x=1")){}try{f()}catch(e){e}',
         "SyntaxError: eval declaration conflicts with lexical binding"),
        ('function f(x=eval("var arguments=4")){return arguments}try{f()}catch{42}', "42"),
        ('function f(){eval("var undefined=42");return undefined}f()', "42"),
        ('function f(){eval("var eval");return typeof eval}f()', "undefined"),
        ('function f(){eval("function eval(){return 42}");return eval()}f()', "42"),
        ('let saved=eval;eval("var eval");eval===saved', "true"),
        ('let e=eval;e("var a=(function(...a){return a})(42)");a[0]', "42"),
        ('eval("var globalThis");eval("globalThis===this")', "true"),
        ('eval("function globalThis(){return 42}");eval("globalThis()")', "42"),
        ('eval("var NaN=1,Infinity=0,undefined=42");NaN!==NaN&&Infinity>0&&undefined===void 0', "true"),
        ('try{eval("var y;function Infinity(){}")}catch(e){e}', "TypeError: restricted global function"),
        ('let x;try{eval("function NaN(){};var x")}catch(e){e}',
         "SyntaxError: eval declaration conflicts with lexical binding"),
        ('let x=1;try{(0,eval)("function y(){};var x")}catch{}typeof y', "undefined"),
        ('function f(){try{throw 1}catch(x){eval("var x=2")}}try{f()}catch(e){e}',
         "SyntaxError: eval declaration conflicts with lexical binding"),
        ('function f(){try{eval("let x;eval(\'var x\')")}catch(e){return e}}f()',
         "SyntaxError: eval declaration conflicts with lexical binding"),
        ('function f(){let n=0;{const x=1;try{eval("n++;var x",n+=42)}catch{}}return n}f()', "42"),
        ('function f(...a){with(a){eval("var length=1")}return a.length+":"+length}f(1,2,3)', "1:undefined"),
        ('function f(...a){with(a){eval("function length(){return 42}")}return length()}f(1)', "42"),
        ('function f(...a){with(a){return ()=>{eval("var length=42");return length}}}f(1)()', "42"),
        ('function f(){eval("var x=1");eval("\'use strict\';var x=42");return x}f()', "1"),
    ):
        check(["--stats", "--gc-stress", "-p", source], (result + "\n").encode(), stats={})
    check(["-p", "try{eval('throw 3;()=>x',console.log(7))}catch{4}finally{console.log(5)}"], b"7\n5\n4\n")
    check(["-p", 'function run(x){return eval("x+1")}run(6)'], b"7\n")
    check(["-p", 'let x=3;function f(){let x=7;return (0,eval)("x")}f()'], b"3\n")
    # Keep a real caller cell available even when the direct site
    # never executes. A wrong link for the indirect call must be visible.
    check(["--gc-stress", "-p", 'let x=3;function f(){let x=7;if(false)eval(0);return (0,eval)("x")}f()'], b"3\n")
    check(["-p", 'eval("missing")'], code=1, error=b"<eval:1>:1:1: ReferenceError: name is not defined\n")
    check(["-p", 'function f(...a){with(a){return eval("map")}}f()'], code=4,
          error=b"<eval:1>:1:1: Unsupported: unsupported with property\n")
    check(["-p", 'eval("console.log(1)")'], b"1\nundefined\n")
    check(["-p", 'eval("var console",console.log(7))'], b"7\nundefined\n")
    check(["-p", 'eval("typeof x");let x'], code=1,
          error=b"<eval:1>:1:8: ReferenceError: cannot access binding before initialization\n")
    # Reuse the caller's live bindings, even when they only occur in
    # strings. The name index spans byte and UTF-16 sources.
    for source, result in (
        (r'let \u0078=42;eval("x")', "42"),
        (r'let x=42;eval("\\u0078")', "42"),
        ('let 雪=41;eval("++雪");雪', "42"),
        ('let 𐐀=21;eval("𐐀+𐐀")', "42"),
        ('function f(x){return eval("()=>++x")}let a=f(2),b=f(4);a()+b()+a()', "12"),
        ('function f(x){return eval("()=>++x")}let g=f(41);{let x=2;g()}', "42"),
        ('let g;for(let i=0;i<3;i++){if(i===1)g=eval("()=>i")}g()', "1"),
        ('let f=function name(){return eval("name")};f()===f', "true"),
        ('try{throw 42}catch(x){eval("x")}', "42"),
        ('function f(x){eval("arguments[0]=42");return x}f(2)', "42"),
        ('function f(x){eval("x=42");return arguments[0]}f(2)', "42"),
        ('function f(x=1){eval("x=42");return arguments[0]}f(2)', "2"),
        ('function f(x=1){var arguments;return eval("arguments[0]")}f(42)', "42"),
        ('function f(arguments){return eval("arguments")}f(42)', "42"),
        ('function f(x){return ()=>eval("arguments[0]+x")}f(21)()', "42"),
        ('function f(x=40,y=eval("x+2")){return y}f()', "42"),
        ('let x=10;function f(y=eval("x")){var x=3;return y}f()', "10"),
        ('function f(x=eval("y"),y=7){}try{f()}catch(e){e}',
         "ReferenceError: cannot access binding before initialization"),
        ('const x=1;try{eval("x=0")}catch(e){e}', "TypeError: assignment to constant binding"),
        ('"use strict";try{eval("absent=42")}catch(e){e}', "ReferenceError: name is not defined"),
        ('function f(NaN){return eval("NaN")}f(42)', "42"),
        ('function f(undefined){return eval("undefined")}f(42)', "42"),
        ('eval("NaN!==NaN&&Infinity>0&&undefined===void 0")', "true"),
        ('let x=5;eval("let x=4;x++");x', "5"),
        ('let x=5;eval("let y=4;()=>x+y")()', "9"),
        ('let x=3;function f(){let x=7;return eval("eval(\'x\')")}f()', "7"),
        ('let x=3;function f(){let x=7;return eval("(0,eval)(\'x\')")}f()', "3"),
        ('function f(x){return eval("(eval)=>eval(\'x\')")}f(42)(eval)', "42"),
        ('function f(x){return eval("let y=3;()=>eval(\'x+y\')")}f(39)()', "42"),
        ('let x=1;eval("x+=eval(\'x=41\')");x', "42"),
        ('let e=eval;eval("eval=41");e("eval+1")', "42"),
        ('function f(...a){with(a){return eval("()=>length")}}f(1,2)()', "2"),
        ('function f(...a){with(a){eval("length=1")}return a.length}f(1,2,3)', "1"),
        ('function f(){arguments.length=function(){return this};'
         'with(arguments){return eval("length()")===arguments}}f()', "true"),
        ('function f(...a){let values=42;with(a){return eval("values")}}f()', "42"),
        ('eval("globalThis=42");(0,eval)("globalThis")', "42"),
        ('eval("x=42");x', "42"),
        ('eval("fresh=eval(\'fresh=6\')+1");eval("fresh")', "7"),
        ('eval("fresh=1");eval("\'use strict\';fresh=42");eval("fresh")', "42"),
        ('eval("try{missing=unknown}catch{}");eval("typeof missing")', "undefined"),
        ('let read=eval("()=>added");eval("added=()=>42");eval("0");read()()', "42"),
        # The RHS runs before PutValue. Creating the missing global
        # there cannot resolve a strict reference selected earlier.
        ('"use strict";try{x=(0,eval)("x=2")+1}catch{}x', "2"),
        ('try{eval("\'use strict\';x=(0,eval)(\'x=2\')+1")}catch{}x', "2"),
        ('try{eval("\'use strict\';a=(0,eval)(\'a=2\')+1")}catch{}eval("a")', "2"),
    ):
        check(["--stats", "--gc-stress", "-p", source], (result + "\n").encode(), stats={})

    check(["--check", "-"], data=b"eval(')')")
    check(["-p", r"""eval("throw 'hi\\n'")"""], code=1, error=b"<eval:1>:1:1: Uncaught: hi\\x0a\n")
    check(["-p", r"""eval("'🌍';\r\n)")"""], code=1, error=b"<eval:1>:2:1: SyntaxError: expected expression\n")
    check(["-p", 'eval("0");eval("let z=z")'], code=1,
          error=b"<eval:2>:1:7: ReferenceError: cannot access binding before initialization\n")

    demo = Path("examples/sequences.js").resolve()
    output = b"n,Fibonacci,Pell\n0,0,0\n1,1,1\n2,1,2\n3,2,5\n4,3,12\n5,5,29\n6,8,70\n7,13,169\n8,21,408\n9,34,985\n"
    for flags in ([], ["--gc-stress"]):
        check(["--stats", *flags, demo], output, stats={})
        # One MiB of UTF-16 source fits. The next unit fails before it
        # can be copied or entered as a new script.
        prefix = "let s=' ';for(let i=0;i<19;i++)s+=s;"
        check(["--stats", *flags, "-p", prefix + "eval(s)"], b"undefined\n", stats={})
        check(["--stats", *flags, "-p", prefix + "eval(s+' ')"], code=6,
              error=b"<eval>:1:41: LimitError: source exceeds 1048576 bytes\n", stats={})
        # Keep the first closure alive through 200 registry insertions.
        # The loop also captures a fresh i. Retaining the last completion
        # across that copy needs more space than discarding it with void.
        start = "let f=eval('let x=1;()=>++x');for(let i=0;i<200;i++){"
        end = "eval('let y=1;()=>++y')}f()"
        check(["--stats", "--heap-bytes", "5183", *flags, "-p", start + end], code=6,
              error=b"<eval:3>:1:1: LimitError: heap byte limit exceeded\n", stats={})
        for prefix, limit in (("", 5184), ("void ", 4096)):
            counts = check(["--stats", "--heap-bytes", str(limit), *flags, "-p", start + prefix + end],
                           b"2\n", stats={})
            assert counts["peakBytes"] <= limit
            if flags:
                assert counts["collections"] == counts["requests"]
            else:
                assert counts["retries"] > 0
        # The second insertion has to reserve both the old table and
        # the replacement while the first invocation is still reachable.
        # Only the active call needs its local new.target slot.
        # The shared values function also occupies a realm root.
        source = ('function make(n){let g=()=>x+y;eval("var x=n,y=2");return g}'
                  'let read=make(40);for(let i=0;i<100;i++){void make(i)}read()')
        check(["--stats", "--heap-bytes", "10613", *flags, "-p", source], code=6,
              error=b"<eval:2>:1:1: LimitError: heap byte limit exceeded\n", stats={})
        counts = check(["--stats", "--heap-bytes", "10614", *flags, "-p", source], b"42\n",
                       stats={"peakBytes": 10614})
        if flags:
            assert counts["collections"] == counts["requests"]
