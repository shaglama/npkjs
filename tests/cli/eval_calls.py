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
        mode = "direct" if direct else "indirect"
        check(["--stats", "--gc-stress", "-p", source], b"1\n", stats={})
        guard = source.replace("'1'", "'outer'")
        fail(guard, guard.index("('outer'") + 1, f"unsupported {mode} eval lookup", 4, "Unsupported")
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
    for body in ("var x=1", "if(false){var x}", "function x(){}"):
        fail(f'eval("{body}")', 5, "unsupported non-strict eval declaration", 4, "Unsupported")
    fail("try{eval('throw 3;()=>x',console.log(7))}catch{4}finally{console.log(5)}", 9,
         "unsupported direct eval lookup", 4, "Unsupported", b"7\n")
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
        source = "let f=eval('let x=1;()=>++x');for(let i=0;i<200;i++){eval('let y=1;()=>++y')}f()"
        counts = check(["--stats", "--heap-bytes", "4096", *flags, "-p", source], b"2\n", stats={})
        if flags:
            assert counts["collections"] == counts["requests"]
        else:
            assert counts["retries"] > 0
