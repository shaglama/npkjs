"""The eval function, its writable binding and call references."""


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
        fail(source, source.index("('1'") + 1, f"unsupported {mode} eval source", 4, "Unsupported")
    fail("try{eval('1',console.log(3))}catch(e){4}finally{console.log(5)}", 9,
         "unsupported direct eval source", 4, "Unsupported", b"3\n")
