"""Explicit receivers and arguments through Function.prototype.call."""


def check_function_call(check, fail):
    for source, expected in (
        ("function f(x){'use strict';return this===null?x:0}f.call(null,42)", "42"),
        ("function f(){return this===globalThis?42:0}f.call(null)", "42"),
        ("function f(){return typeof this==='object'?this.valueOf():0}f.call(42)", "42"),
        ("function f(x){return this.n+x}let c=f.call;c.call(f,{n:40},2)", "42"),
        ("let x=40;function f(){let x=1;return eval.call(null,'x+2')}f()", "42"),
        ("let n=0,o={m:Function.prototype.call};try{o.m(n=40,n+=2)}catch{n}", "42"),
        # These reads, writes, presence tests and deletes can each be first.
        ("let p=Function.prototype,c=p.call;c.name==='call'&&c.length===1&&c===c.call&&"
         "c===Object.call&&c===eval.call&&c instanceof Function&&!('prototype' in c)&&!('call' in {...p})", "true"),
        ("let f=()=>42,o={__proto__:f};'call' in o&&o['ca'+'ll']===f.call", "true"),
        ("function f(){return 42}f.call=()=>1;let n=f.call();delete f.call;n===1&&f.call()", "42"),
        ("delete Function.prototype.call&&!('call' in eval)&&!('call' in (()=>0))", "true"),
        ("Function.prototype.call=()=>42;let f=()=>1;!('call' in {...Function.prototype})&&f.call()", "42"),
        ("let p=Function.prototype,c=p.call;delete p.call;Object.prototype.call=()=>1;"
         "let f=()=>42,a=f.call();p.call=c;a===1&&({...p}).call===c&&f.call()", "42"),
        ("function f(x){return this.n+x}f.call({n:40},(delete Function.prototype.call,eval('2')))", "42"),
        ("let c=Function.prototype.call,f=()=>42;f.x=c;delete Function.prototype.call;f.x()", "42"),
        ("let c=Function.prototype.call;delete c.name&&delete c.length&&c.name===''&&c.length===0", "true"),
        ("Function.prototype.call()", "undefined"),
        ("let c=Function.prototype.call,v=0;try{new c(v=42)}catch{v}", "42"),
        ("function f(){'use strict';return this===undefined&&arguments.length===0}f.call()", "true"),
        ("function f(){return this===globalThis&&arguments.length===0}f.call(undefined)", "true"),
        ("function f(){'use strict';return this}f?.['call']?.(false)===false&&1/f.call(-0)===-Infinity", "true"),
        ("function f(){'use strict';return this}let k=Symbol();f.call(k)===k&&f.call(42n)===42n", "true"),
        ("function f(x=this){return ()=>x===this&&eval('this.valueOf()')}f.call(42)()", "42"),
        ("function f(){return this}f.call(42)!==f.call(42)&&f.call('x').valueOf()==='x'", "true"),
        ("function f(){return ()=>this}let read=f.call(42);read.call(null).valueOf()", "42"),
        ("let f=()=>this;f.call({})===globalThis", "true"),
        ("let c=Function.prototype.call;function f(x=eval('this.n')){return x+arguments[1]}"
         "c.call(f,{n:40},undefined,2)", "42"),
        ("function f(a,b,...r){return new.target===undefined?this.n+a+b+r.length+arguments.length:0}"
         "f.call({n:31},2,3,9,8)", "42"),
        ("function f(a){arguments[0]++;return this.x+a}f.call({x:40},1)", "42"),
        ("function f(x){return this.n+x}let c=f.call;c.call(c,c,f,{n:40},2)", "42"),
        ("let n=0;function f(){throw this.n}try{f.call({n:40})}catch(e){n=e}finally{n+=2}n", "42"),
        ("let n=0;function f(){}try{(0,f.call)(n=1,missing)}catch{n+41}", "42"),
        # Forward to native methods that can suspend and reenter the VM.
        ("Object.prototype.toString.call(null)", "[object Null]"),
        ("Object.prototype.toString.call()", "[object Undefined]"),
        ("let o={n:42,get [Symbol.toStringTag](){return eval(\"this.n+''\")}};"
         "Object.prototype.toString.call(o)", "[object 42]"),
        ("let o={get [Symbol.toStringTag](){throw 42}};try{Object.prototype.toString.call(o)}catch(e){e}", "42"),
        ("function F(){}Function.prototype[Symbol.hasInstance].call(F,new F)", "true"),
        ("let it=[].values.call({length:1,get 0(){return eval('42')}});it.next.call(it).value", "42"),
        ("Array.isArray.call(null,Array.call(0,40,2))", "true"),
        ("Function.call(null,{toString(){return eval(\"'x'\")}},'return this.n+x').call({n:40},2)", "42"),
        ("let c=Function.prototype.call;c.call((1).constructor,null,{valueOf(){return eval('42')}})", "42"),
        ("(0).toString.call(42,{valueOf(){return eval('2')}})", "101010"),
        ("let n=0;try{(0).toString.call('bad',{valueOf(){n=1}})}catch{42-n}", "42"),
        ("let n=0;try{(0).constructor.call(null,{valueOf(){throw 42}},n++)}catch(e){e+n-1}", "42"),
        ("Symbol.keyFor(Symbol.for.call(null,{toString(){return 'ok'}}))", "ok"),
        ("function f(){'use strict';return this==='number'?42:0}f[Symbol.toPrimitive]=f.call;+f", "42"),
        ("let f=()=>42;f.valueOf=f.call;+f", "42"),
        ("try{0 instanceof {[Symbol.hasInstance]:Function.prototype.call}}catch{42}", "42"),
        # Tail replacement keeps the outer result type and handler site.
        ("'use strict';function f(n){return n?f.call(this,n-1):this.x}f.call({x:42},1000)", "42"),
        ("'use strict';function F(){this.x=42;return g.call(null)}function g(){return new.target}new F().x", "42"),
        ("'use strict';function f(x){this.n=x;return 0}let o={set x(v){return f.call(this,v)},"
         "get x(){return f.call(this,this.n+1)}};let n=o.x=40;o.x;n+o.n-39", "42"),
        ("'use strict';function f(){return (1).constructor.call(null,{valueOf(){return eval('42')}})}f()", "42"),
        ("'use strict';function f(){return Function.call(null,{toString(){return 'return 42'}})}f()()", "42"),
        ("'use strict';function f(){return Object.prototype.toString.call({get [Symbol.toStringTag](){"
         "return eval(\"'ok'\")}})}f()", "[object ok]"),
        ("'use strict';function f(){return g.call(null,42)}function g(x){throw x}try{f()}catch(e){e}", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    # Forwarding is iterative even when the chain exceeds the frame limit.
    chain = "let c=Function.prototype.call;function f(x){return this.n+x}c.call(" + "c," * 512 + "f,{n:40},2)"
    check(["--gc-stress", "--stats", "-p", chain], b"42\n", stats={})
    check(["--gc-stress", "-e", "console.log.call(null,'OK',42)"], b"OK 42\n")
    fail("let c=Function.prototype.call;c()", 32, "value is not callable", 1, "TypeError")
    fail("Function.prototype.call.call({})", 29, "value is not callable", 1, "TypeError")
    fail("Function.prototype.call.call()", 29, "value is not callable", 1, "TypeError")
    fail("function F(){}F.prototype=Function.prototype;new F().call()", 58, "value is not callable", 1, "TypeError")
    fail("new Function.prototype.call", 1, "value is not a constructor", 1, "TypeError")
