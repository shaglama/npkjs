"""Array-like argument lists and continuations through Function.prototype.apply."""


def check_function_apply(check, fail):
    for source, expected in (
        ("let n=0;function f(x,y){return this.n+x+y}"
         "f.apply({n:39},{get length(){n++;return 2},get 0(){return n++},get 1(){return n}})", "42"),
        ("let n=0;function f(){n=9}try{f.apply(null,{length:2,get 0(){throw 42},get 1(){n=9}})}catch(e){e-n}", "42"),
        ("function f(){return arguments.length+42}f.apply(null,null)", "42"),
        ("let n=0,o={get length(){n++;return 1}};try{Function.prototype.apply.call({},null,o)}catch{42-n}", "42"),
        ("let a={__proto__:{1:2},length:{valueOf(){return eval('2.9')}},get 0(){this.length=1;return 40}};"
         "function f(x,y){return x+y}f.apply(0,a)", "42"),
        ("let n=0;function f(){n++;return 0}try{f.apply(null,'abc')}catch{42-n}", "42"),
        ("function f(){'use strict';return this===null?arguments.length+40:0}"
         "Function.prototype.call.apply(f,[null,1,2])", "42"),
        ("let a={length:1,get 0(){return {valueOf(){return eval('42')}}}};(1).constructor.apply(null,a)", "42"),
        ("let x=40;function f(){let x=1;return eval.apply(null,['x+2'])}f()", "42"),
        ("function f(a,b){return this.n+a+b}"
         "let o={length:2,get 0(){delete this[1];return 1},1:4,__proto__:{1:2}};f.apply({n:39},o)", "42"),
        ("function f(x){return this.n+x}let a={length:1,get 0(){return g.apply(null,[2])}};"
         "function g(x){return x}f.apply({n:40},a)", "42"),
        # Lazy installation, identity and ordinary prototype edits.
        ("let p=Function.prototype,a=p.apply;a.name==='apply'&&a.length===2&&a===a.apply&&"
         "a===eval.apply&&a!==p.call&&a instanceof Function&&!('prototype' in a)&&!('apply' in {...p})", "true"),
        ("let f=()=>42,o={__proto__:f};'apply' in o&&o['ap'+'ply']===f.apply", "true"),
        ("delete Function.prototype.apply&&!('apply' in eval)&&!('apply' in (()=>0))&&!!eval.call", "true"),
        ("Function.prototype.apply=()=>42;!('apply' in {...Function.prototype})&&eval.apply()", "42"),
        ("let f=()=>42;f.apply=()=>1;let a=f.apply();delete f.apply;a===1&&f.apply()", "42"),
        ("let p=Function.prototype,a=p.apply;delete p.apply;Object.prototype.apply=()=>1;"
         "let f=()=>42,x=f.apply();p.apply=a;x===1&&({...p}).apply===a&&f.apply()", "42"),
        ("let a=Function.prototype.apply;delete a.name&&delete a.length&&a.name===''&&a.length===0", "true"),
        ("let n=0;try{new Function.prototype.apply(n=42)}catch{n}", "42"),
        ("let n=0;try{(0,eval.apply)(++n,n+=41)}catch{n}", "42"),
        # Arguments are evaluated before IsCallable. An absent list is empty.
        ("function f(){'use strict';return this===undefined&&arguments.length===0}f.apply()", "true"),
        ("function f(){return this===globalThis&&arguments.length===0}f.apply(null)", "true"),
        ("let n=0;function f(){return n+arguments.length}f.apply(null,undefined,n=42)", "42"),
        ("function f(){'use strict';return this}let k=Symbol();"
         "f?.['apply']?.(k,[])===k&&1/f.apply(-0,{})===-Infinity", "true"),
        ("function f(a,b,...r){return new.target===undefined?this.n+a+b+r.length+arguments.length:0}"
         "f.apply({n:31},[2,3,9,8])", "42"),
        ("function f(x=eval('this.n')){return x+arguments[1]}f.apply({n:40},[,2])", "42"),
        ("let f=()=>this;f.apply({n:1},[])===globalThis", "true"),
        ("function f(a){arguments[0]=40;return a}function g(){arguments.x=2;"
         "return f.apply(null,arguments)+arguments.x}g(1)", "42"),
        ("function f(){return this.valueOf()+arguments.length}f.apply(40,Object('xy'))", "42"),
        ("function f(){return 40+arguments.length}function g(x,y){}f.apply(null,g)", "42"),
        # Read length once. Coercion, holes and inherited getters are observable.
        ("let n=0;function f(a,b){return a+b}let o={length:{valueOf(){n++;return {}},"
         "toString(){n++;return '2'}},0:40,get 1(){return n}};f.apply(null,o)", "42"),
        ("function f(x){return x}let n=0;try{f.apply(null,{get length(){try{throw 1}finally{throw 42}}})}"
         "catch(e){n=e}n", "42"),
        ("let p=Function.prototype,f=p.apply;function sum(x,y){return this.n+x+y}sum.a=f;"
         "let a={length:2,get 0(){delete p.apply;return sum.a({n:1},[1,1])},1:39};sum.a({n:0},a)", "42"),
        ("function f(){return arguments.length}f.apply(null,{length:-1})+f.apply(null,{length:NaN})"
         "+f.apply(null,{length:'42.9'})", "42"),
        ("let n=0;function f(x,y){return x+y+n}f.apply(0,{get [Symbol.iterator](){throw 0},"
         "get length(){n++;return {[Symbol.toPrimitive](h){n++;return h==='number'?2:0}}},0:39,1:1})", "42"),
        ("let a={__proto__:{get 1(){return this.n}},length:3,get 0(){this.n=2;return 40}};"
         "function f(x,y,z){return z===undefined&&arguments.length===3?x+y:0}f.apply(null,a)", "42"),
        ("let a=[40,,3];Array.prototype[1]=2;function f(x,y){return x+y}f.apply(null,a)", "42"),
        ("let n=0;function f(x,y){return x.n+y}f.apply(null,{length:2,get 0(){delete Function.prototype.apply;"
         "return {n:40}},get 1(){f=0;return eval('2')}})", "42"),
        ("let n=0;function f(){n++}try{f.apply(0,{get length(){throw 42},get 0(){n++}})}catch(e){e-n}", "42"),
        ("let n=0;function f(){n++}try{f.apply(0,{length:{valueOf(){throw 42}},get 0(){n++}})}catch(e){e-n}", "42"),
        ("let n=0;function f(){n++}try{f.apply(0,{length:2,get 0(){n++;throw 41},get 1(){n+=9}})}"
         "catch(e){n+=e}finally{n+=0}n", "42"),
        ("let n=0;function f(){return n}try{f.apply(0,{length:2,get 1(){throw 40}})}"
         "catch(e){n=e}f.apply(0,{length:1,get 0(){n+=2}})", "42"),
        # Forwarding, conversions and native calls can all reenter the VM.
        ("function f(x){return this.n+x}f.apply.apply(f,[{n:40},[2]])", "42"),
        ("function f(x){return this.n+x}f.apply.call(f,{n:40},[2])", "42"),
        ("let f=(1).constructor;f.call.apply(f,[null,{valueOf(){return eval('42')}}])", "42"),
        ("let n=0;try{(1).toString.apply('x',[{valueOf(){n++}}])}catch{42-n}", "42"),
        ("let n=0;try{(1).constructor.apply(null,{length:1,get 0(){n++;"
         "return {valueOf(){throw 41}}}})}catch(e){n+e}", "42"),
        ("function f(){'use strict';return this==='number'?42:0}f[Symbol.toPrimitive]=f.apply;+f", "42"),
        ("let f=()=>42;f.valueOf=f.apply;+f", "42"),
        ("let o={get [Symbol.toStringTag](){return eval(\"'42'\")}};"
         "Object.prototype.toString.apply(o,[])", "[object 42]"),
        ("let it=[].values.apply({length:1,get 0(){return eval('42')}},[]);it.next.apply(it,[]).value", "42"),
        ("Array.isArray.apply(null,[Array.apply(0,[40,2])])", "true"),
        ("function F(){}Function.prototype[Symbol.hasInstance].apply(F,[new F])", "true"),
        ("Function.apply(null,[{toString(){return eval(\"'x'\")}},'return this.n+x']).apply({n:40},[2])", "42"),
        ("function f(x){return x}f.apply(null,{length:1,get 0(){try{f.apply(null,{get length(){throw 42}})}"
         "catch(e){return e}}})", "42"),
        # Strict tail calls retain the saved result and exception handler.
        ("'use strict';function f(n){return n?f.apply(this,[n-1]):this.x}f.apply({x:42},[1000])", "42"),
        ("'use strict';function F(){this.x=42;return g.apply(null,[])}function g(){return new.target}new F().x", "42"),
        ("'use strict';function f(x){this.n=x;return 0}let o={set x(v){return f.apply(this,[v])},"
         "get x(){return f.apply(this,[this.n+1])}};let n=o.x=40;o.x;n+o.n-39", "42"),
        ("'use strict';function f(){return g.apply(null,[42])}function g(x){throw x}try{f()}catch(e){e}", "42"),
        ("'use strict';function f(x){return x()}f.apply(0,{length:1,get 0(){return Function("
         "{toString(){return 'return 42'}})}})", "42"),
        ("'use strict';let it=[].values.call({length:{valueOf(){return 1}},get 0(){return eval('42')}});"
         "function f(x){return x.value}f.apply(0,{length:1,get 0(){return it.next()}})", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    # List length does not use the bytecode's static argument count.
    wide = ("let a=Array(65537);a[0]=40;a[65536]=2;function f(x){return x+arguments[65536]}"
            "f.apply(null,a)")
    check(["--gc-stress", "--stats", "-p", wide], b"42\n", stats={})
    # Completing one list can start the same apply again. Bound the
    # cycle with work even when no more guest frames are entered.
    cycle = "let f=Function.prototype.apply,a=[f];a[1]=a;f.apply(f,a)"
    check(["--gc-stress", "--stats", "--work-limit", "5000", "-p", cycle], code=6,
          error=b"<eval>:1:52: LimitError: work limit exceeded\n", stats={"work": 5000})
    check(["--gc-stress", "-e", "console.log.apply(null,['OK',42])"], b"OK 42\n")
    fail("let a=Function.prototype.apply;a()", 33, "value is not callable", 1, "TypeError")
    fail("function f(){}f.apply(1,'x')", 22, "apply requires an array-like object", 1, "TypeError")
    for length in ("1n", "Symbol()"):
        fail("function f(){}f.apply(1,{length:" + length + "})", 22,
             "cannot convert array length to Number", 1, "TypeError")
    for length in ("Infinity", "1048576"):
        fail("function f(){}f.apply(1,{length:" + length + ",get 0(){throw 1}})", 22,
             "stack limit exceeded", 6, "LimitError")
    fail("new Function.prototype.apply", 1, "value is not a constructor", 1, "TypeError")
