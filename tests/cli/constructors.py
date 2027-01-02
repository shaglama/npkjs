"""Guest construction and the creation, conversion and scope of generated functions."""

from pathlib import Path


def check_constructors(check, fail):
    check_new_target(check, fail)
    check_instances(check, fail)
    # Resolve the target only once. Evaluate arguments before reading
    # its prototype and before rejecting a non-constructor.
    for source, result in (
        ("function F(){}let a=new F,b=new F();a!==b&&a.constructor===F&&b.constructor===F", "true"),
        ("function F(x){this.x=x}new F(42).x", "42"),
        ("let o={x:40,F:function(x){this.x=x}};let a=new o.F(2);o.x+a.x", "42"),
        ("let n=0,F=function A(x){this.x=x};let o={get k(){n++;return F}};"
         "new o.k((F.prototype={n:40},++n)).n+n", "42"),
        ("function F(x){this.x=x}let f=F;let a=new f((f=()=>0,42));a.constructor===F?a.x:0", "42"),
        ("function F(){}let n=0;try{new F((F.prototype=0,missing))}catch{n=42}n", "42"),
        ("let n=0;try{new ({m(){}}).m(n=42)}catch{}n", "42"),
        ("function F(){this.x=42}F.prototype=null;let a=new F();a.constructor===Object?a.x:0", "42"),
        ("function F(){}let p=Object.prototype;Object=42;F.prototype=0;let a=new F;p.x=42;a.x", "42"),
        ("function F(){this.x=40}let old=F.prototype;old.n=2;let a=new F;F.prototype={n:7};a.x+a.n", "42"),
        ("function F(x){this.x=x;return 0}F.prototype={n:2};let a=new F(40);a.x+a.n", "42"),
        ("function F(){}F.prototype=[40,0];let a=new F;a[0]+a.length", "42"),
        ("function F(){}function G(){}G.x=42;F.prototype=G;let a=new F;typeof a==='object'?a.x:0", "42"),
        ("function F(){}F.prototype={get n(){return this.x},set n(x){this.x=x}};let a=new F;a.n=42;a.n", "42"),
        ("function F(){this.n=42}F.prototype={set n(v){this.x=v}};new F().x", "42"),
        ("function F(){this.x=40;return {x:42}}new F().x", "42"),
        ("function F(){return [42]}new F()[0]", "42"),
        ("function F(){return function(){return 42}}new F()()", "42"),
        ("function F(){return Object(42)}new F().valueOf()", "42"),
        ("function F(){return arguments}new F(42)[0]", "42"),
        ("function F(x){arguments[0]=42;this.x=x}new F(0).x", "42"),
        ("function F(x=this,...r){x.n=r[0]+r.length}new F(undefined,41).n", "42"),
        ("function F(x=()=>this){this.x=42;return x}let read=new F();read().x", "42"),
        ("function F(a=eval('this')){a.x=42}new F().x", "42"),
        ("function F(){this.x=40;return ()=>eval('this.x+2')}new F()()", "42"),
        ("function F(a){if(a)return new F();this.x=42}new F(true).x", "42"),
        ("function F(){return function G(x){this.x=x}}new new F()(42).x", "42"),
        ("let F=eval('(function(x){this.x=x})');new F(42).x", "42"),
        ("let F=Function('x','this.x=x');new F(42).x", "42"),
        ("let p;function F(){p=this;throw this}try{new F}catch(e){p===e}", "true"),
        ("let n=0;function F(){n++}try{new F(missing)}catch{n}", "0"),
        ("function F(a=missing){}try{new F()}catch{42}", "42"),
        ("function F(){try{return {x:0}}finally{this.x=42;return 1}}new F().x", "42"),
        ("function F(){try{throw 1}finally{return {x:42}}}new F().x", "42"),
        ("function F(){try{return {}}finally{throw 42}}try{new F()}catch(e){e}", "42"),
        ("'use strict';function F(){this.x=42;return g(512)}function g(n){return n?g(n-1):0}new F().x", "42"),
        ("'use strict';let o={g(){return this}};function F(){return o.g()}new F()===o", "true"),
        ("'use strict';let o={x:0,m(){return this.x}};function F(){this.x=42;return o.m()}new F().x", "42"),
        ("'use strict';function F(){this.x=42;try{throw 0}finally{return g()}}function g(){return 0}new F().x", "42"),
        ("'use strict';function F(){this.x=42;return (0,eval)('1')}new F().x", "42"),
        ("'use strict';function F(){return Function('return 42')}new F()()", "42"),
        ("'use strict';function F(){return g()}function g(){throw 42}try{new F()}catch(e){e}", "42"),
        ("'use strict';let o={get [Symbol.toStringTag](){return 'tag'}};"
         "function F(){this.x=42;return o.toString()}new F().x", "42"),
    ):
        for flags in (["--stats"], ["--stats", "--gc-stress"]):
            check([*flags, "-p", source], (result + "\n").encode(), stats={})
    for value in ("undefined", "null", "false", "42", "'value'", "42n", "Symbol()"):
        source = f"function F(){{this.x=42;return {value}}}new F().x"
        check(["--stats", "--gc-stress", "-p", source], b"42\n", stats={})

    source = "function F(){return new F()}new F()"
    fail(source, source.index("new F") + 1, "call depth limit exceeded", 6, "LimitError")
    source = ("function F(){}function g(x){F.prototype=arguments;arguments.n=2;let o=new F;"
              "x=40;return o instanceof F&&o instanceof Object&&!(o instanceof Array)?o[0]+o.n:0}g(1)")
    check(["--gc-stress", "-p", source], b"42\n")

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
          stats={"work": 12637, "instructions": 4119, "requests": 1082, "collections": 1082})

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


def check_new_target(check, fail):
    # Validate against the enclosing function even for dead code. Only
    # the exact unescaped spelling of the meta-property is permitted.
    outside = "new.target outside function"
    wrong_name = "expected 'target' after new."
    for source, mark, message in (
        ("new.target", "new", outside),
        ("if(false){new.target}", "new", outside),
        ("(()=>()=>new.target)", "new", outside),
        ("(x=new.target)=>x", "new", outside),
        ("function F(){new.other}", "other", wrong_name),
        ("function F(){new.}", "}", wrong_name),
        (r"function F(){new.t\u0061rget}", "t\\", wrong_name),
        (r"function F(){n\u0065w.target}", "n\\", "escaped reserved word"),
        ("function F(){new.target=1}", "=", "invalid assignment target"),
        ("function F(){++new.target}", "++", "invalid assignment target"),
        ("function F(){(new.target)--}", "--", "invalid assignment target"),
    ):
        col = source.index(mark) + 1
        fail(source, col, message)
        check(["--check", "-"], data=source.encode(), code=1,
              error=f"<stdin>:1:{col}: SyntaxError: {message}\n".encode())
    for source in ("eval('new.target')", "(()=>eval('new.target'))()",
                   "function F(){return (0,eval)('new.target')}new F",
                   "function F(){return eval?.('new.target')}new F"):
        check(["--check", "-"], data=source.encode())
        check(["-p", source], code=1, error=f"<eval:1>:1:1: SyntaxError: {outside}\n".encode())

    for source, result in (
        ("function F(){return new.target}F()", "undefined"),
        ("function F(){return new.target}new F===F", "true"),
        ("function F(x=new.target){this.n=x===F?42:0}new F().n", "42"),
        ("function F(x=()=>this,y=new.target){x().n=y===F?42:0}new F().n", "42"),
        ("function F(x=new.target,y=()=>this){y().n=x===F?42:0}new F().n", "42"),
        ("function F(){return new /*a*/ .\n target}new F===F", "true"),
        ("function F(){return typeof new.target}F()", "undefined"),
        ("function F(){return delete new.target}F()", "true"),
        ("function F(){return new.target/2}F()", "NaN"),
        ("function F(){return new.target?.name}F()", "undefined"),
        ("function F(){this.n=new.target['name']==='F'?42:0}new F().n", "42"),
        ("function F(){return new.target?new.target():{n:42}}new F().n", "42"),
        ("function F(n){if(n)return new new.target();this.n=42}new F(1).n", "42"),
        ("function F(){new.target.n=42}new F;F.n", "42"),
        ("let F=function Original(){return new.target},G=F;new F(F=null)===G", "true"),
        ("let o={m(){return new.target},get n(){return new.target}};o.m()===o.n&&o.n===undefined", "true"),
        ("function F(){with([42])return new.target}new F===F", "true"),
        ("function F(){return ()=>()=>new.target}let read=new F;read()()===F&&F()()()===undefined", "true"),
        ("function F(){return function G(){return new.target}}let G=new F;G()===undefined&&new G===G", "true"),
        ("'use strict';function g(){return new.target}function F(){this.n=42;return g()}new F().n", "42"),
        ("'use strict';function F(){return (()=>new.target)()}new F()===F", "true"),
        ("function F(){return eval('new.target')}F()", "undefined"),
        ("function F(x=eval('new.target')){return x}new F()===F", "true"),
        ("function F(){return ()=>new.target}let read=new F;F=null;read().name==='F'?42:0", "42"),
        ("function F(){return eval('()=>new.target')}let read=new F;F=null;eval('0');read().name", "F"),
        ("function F(){return eval('()=>eval(\"new.target\")')}F()()", "undefined"),
        ("function F(){return eval('()=>new.target')}let f=F();function G(){this.n=f()===undefined?42:0}new G().n", "42"),
        ("function F(){return eval('()=>new.target')}let read=new F;read()===F?42:0", "42"),
        ("function F(x=()=>eval('new.target')){return x}let read=new F;read()===F?42:0", "42"),
        ("function F(){return eval(\"eval('new.target')\")}new F()===F", "true"),
        ("function F(){return eval(\"()=>eval('new.target')\")}let read=new F;read()===F", "true"),
        ("function F(){return eval('()=>this.constructor===new.target')}new F()()", "true"),
        ("function F(){return eval('(function(){return new.target})()')}F()", "undefined"),
        ("function F(){try{return (0,eval)('new.target')}catch{return {n:42}}}new F().n", "42"),
        ("let F=Function('return new.target');new F()===F?42:0", "42"),
        ("let F=Function('x=new.target','return ()=>x');new F()()===F&&F()()===undefined", "true"),
        ("function F(){return Function('return new.target')()}new F()!==F", "true"),
    ):
        check(["--check", "-"], data=source.encode())
        for flags in (["--stats"], ["--stats", "--gc-stress"]):
            check([*flags, "-p", source], (result + "\n").encode(), stats={})


def check_instances(check, fail):
    # Compare live prototype identities, never the public constructor
    # property. The RHS can even replace its prototype after the LHS.
    for source, result in (
        ("function F(){}let a=new F;a.constructor=null;a instanceof F&&a instanceof Object", "true"),
        ("function F(){}F.prototype instanceof F", "false"),
        ("function F(){}let a=new F,p=F.prototype;F.prototype={};"
         "let b=new F;!(a instanceof F)&&b instanceof F&&(a instanceof (F.prototype=p,F))", "true"),
        ("function F(){}F.prototype={__proto__:null};let a=new F;a instanceof F&&!(a instanceof Object)", "true"),
        ("function F(){}function G(){}F.prototype=new G;let a=new F;a instanceof F&&a instanceof G", "true"),
        ("function F(){}F.prototype=[];let a=new F;a instanceof F&&a instanceof Array&&a instanceof Object", "true"),
        ("function F(){}F.prototype=()=>0;let a=new F;a instanceof F&&a instanceof Function", "true"),
        ("function F(){}F.prototype=null;1 instanceof F", "false"),
        ("let f=()=>0;f.prototype=Object.prototype;({}) instanceof f", "true"),
        ("Object instanceof Function&&Function instanceof Object&&Function instanceof Function", "true"),
        ("Function.prototype instanceof Object&&!(Function.prototype instanceof Function)", "true"),
        ("[] instanceof Object&&[] instanceof Array&&!(Array.prototype instanceof Array)", "true"),
        ("function f(...a){return a instanceof Array&&arguments instanceof Object}f()", "true"),
        ("try{missing}catch(e){e instanceof Object}", "true"),
        ("({__proto__:null}) instanceof Object", "false"),
        ("Object(Symbol()) instanceof Symbol&&Object(1n) instanceof (1n).constructor", "true"),
        ("let n=0;function a(){n=40;return {}}function b(){n+=2;return Object}a() instanceof b()?n:0", "42"),
        ("let n=0;try{missing instanceof (n=1,Object)}catch{n}", "0"),
        ("let x={valueOf(){throw 1}},o={[Symbol.toPrimitive](){throw 2},"
         "[Symbol.hasInstance](a){return a===x&&this===o&&arguments.length===1}};x instanceof o", "true"),
        ("let o={get [Symbol.hasInstance](){return x=>x===42}};42 instanceof o?42:0", "42"),
        ("let p={get [Symbol.hasInstance](){return eval('x=>x.n===this.n')}};"
         "({n:42}) instanceof {__proto__:p,n:42}?42:0", "42"),
        ("let n=0,k=Symbol.hasInstance,p={get [k](){++n;delete p[k];return function(x){n+=this.y;return x}}};"
         "let o={__proto__:p,y:41};1 instanceof o?n:0", "42"),
        ("let o={get [Symbol.hasInstance](){throw 42}};try{0 instanceof o}catch(e){e}", "42"),
        ("let a={x:40},o={[Symbol.hasInstance](){throw 2}};try{a.x+=0 instanceof o}catch(e){a.x+e}", "42"),
        ("let o={[Symbol.hasInstance](x){return x instanceof Array}};[] instanceof o", "true"),
        ("'use strict';function f(){return 0 instanceof {[Symbol.hasInstance](){return {valueOf(){throw 1}}}}}f()===true", "true"),
        ("let h=Function.prototype[Symbol.hasInstance];h.name==='[Symbol.hasInstance]'&&h.length===1"
         "&&h===Array[Symbol.hasInstance]&&h instanceof Function&&h({})===false", "true"),
        ("let k=Symbol.hasInstance;function F(){}F[k](new F)&&F[k]()===false&&F[k]===Object[k]", "true"),
        ("let k=Symbol.hasInstance,o={[k]:Function.prototype[k]};0 instanceof o", "false"),
        ("let k=Symbol.hasInstance;Object[k]=0;delete Object[k]&&k in Object&&!(delete Function.prototype[k])", "true"),
        ("let k=Symbol.hasInstance,p={[k]:()=>1},o={__proto__:p,[k]:undefined};try{1 instanceof o}catch{42}", "42"),
        ("let n=0;({valueOf(){++n;return 2}}) instanceof {[Symbol.hasInstance]:(0).constructor}?n:0", "1"),
        ("let x=0;function f(x){return 'x' instanceof {[Symbol.hasInstance]:eval}}f(42)", "false"),
        ("'return 42' instanceof {[Symbol.hasInstance]:Function}", "true"),
        ("function F(){}let o=eval('new F');o instanceof F&&o instanceof Object?42:0", "42"),
        ("let a={x:0},f=x=>x?42:0;f(a.x=({}) instanceof Object)", "42"),
        ("function F(){}let a=new F;Object=0;Function=0;Symbol=0;a instanceof F", "true"),
        ("let x=0;try{({}) instanceof (()=>0)}catch{x=40}finally{x+=2}x", "42"),
    ):
        for flags in (["--stats"], ["--stats", "--gc-stress"]):
            check([*flags, "-p", source], (result + "\n").encode(), stats={})

    for value in ("false", "0", "-0", "0n", "NaN", "''", "null", "undefined", "Symbol()", "'0'", "[]"):
        source = f"0 instanceof {{[Symbol.hasInstance]:()=>{value}}}"
        expected = b"true\n" if value in ("Symbol()", "'0'", "[]") else b"false\n"
        check(["--gc-stress", "-p", source], expected)
    for source, message in (
        ("0 instanceof 1", "right operand of instanceof is not an object"),
        ("0 instanceof null", "right operand of instanceof is not an object"),
        ("0 instanceof {}", "right operand of instanceof is not callable"),
        ("0 instanceof {[Symbol.hasInstance]:null}", "right operand of instanceof is not callable"),
        ("0 instanceof {[Symbol.hasInstance]:0}", "Symbol.hasInstance is not callable"),
        ("function F(){}F.prototype=0;new F instanceof F", "instanceof prototype is not an object"),
        ("({}) instanceof (()=>0)", "instanceof prototype is not an object"),
    ):
        fail(source, source.index("instanceof") + 1, message, 1, "TypeError")
    source = "'use strict';delete Function.prototype[Symbol.hasInstance]"
    fail(source, source.index("[") + 1, "cannot delete non-configurable property", 1, "TypeError")
    fail("new Function.prototype[Symbol.hasInstance]", 1, "value is not a constructor", 1, "TypeError")
