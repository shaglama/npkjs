"""Bound receiver, argument order and constructor delegation."""


def check_function_bind(check, fail):
    for source, expected in (
        ("function f(x,y){return this.n+x+y}let g=f.bind({n:39},1);g.call({n:0},2)", "42"),
        ("function f(a,b,c){return this.n+a+b+c}let g=f.bind({n:35},1).bind({n:0},2);g.apply(null,[4])", "42"),
        ("function f(a,b,c=0){}let g=f.bind(null,1),h=g.bind(null,2);"
         "g.length===1&&h.length===0&&h.name==='bound bound f'&&!('prototype' in h)?42:0", "42"),
        ("function f(a){}delete f.name;delete f.length;let g=f.bind(null);g.name==='bound '&&g.length===0?42:0", "42"),
        ("function f(){'use strict';return this===null?42:0}f.bind(null).apply({},[])", "42"),
        ("function f(){return this}let g=f.bind(42);g()!==g()&&g().valueOf()", "42"),
        ("let f=()=>this,g=f.bind({});g()===globalThis?42:0", "42"),
        ("function f(x=eval('this.n')){return x+arguments[1]}let g=f.bind({n:40},undefined);f=0;g(2)", "42"),
        ("let x=40;function f(){let x=0;return eval.bind(null,'x+2')()}f()", "42"),
        ("let n=0;try{Function.prototype.bind.call({},n=42)}catch{n}", "42"),
        ("let n=0,f=(()=>0).bind(null);try{new f(n=42)}catch{n}", "42"),
        ("function F(x,y){this.n=new.target===F?x+y:0}let G=F.bind({},40).bind({},2);new G().n", "42"),
        ("function F(){return {n:42}}let G=F.bind({});new G().n", "42"),
        ("function F(){}let G=F.bind(null);G.prototype={n:0};F.prototype={n:42};"
         "let x=new G;x instanceof G&&x instanceof F?x.n:0", "42"),
        ("let a=Array.bind(null,40),x=new a(2);Array.isArray(x)&&x instanceof a?x[0]+x[1]:0", "42"),
        ("let n=(1).constructor.bind(null,{valueOf(){return eval('42')}});n()", "42"),
        ("function F(x){this.x=x}let o={x:0},B=F.bind(o,42);"
         "let a=new B();o.x===0&&a instanceof F&&a instanceof B?a.x:0", "42"),
        # Lazy method installation and ordinary public properties.
        ("let p=Function.prototype,b=p.bind;b.name==='bind'&&b.length===1&&b===b.bind&&b===eval.bind"
         "&&b!==b.call&&b instanceof Function&&!('prototype' in b)&&!('bind' in {...p})", "true"),
        ("let f=()=>42,o={__proto__:f};'bind' in o&&o['bi'+'nd']===f.bind", "true"),
        ("delete Function.prototype.bind&&!('bind' in eval)&&!('bind' in (()=>0))&&!!eval.apply", "true"),
        ("Function.prototype.bind=()=>42;!('bind' in {...Function.prototype})&&eval.bind()", "42"),
        ("function f(){return 42}f.bind=()=>1;let a=f.bind();delete f.bind;a===1&&f.bind()()", "42"),
        ("function f(){return this.n}let b=f.bind((delete Function.prototype.bind,{n:42}));b()", "42"),
        ("let g=(function f(){}).bind(1);g instanceof Function&&typeof g==='function'"
         "&&Object.prototype.toString.call(g)==='[object Function]'&&!('name' in {...g})", "true"),
        ("let g=(function f(a,b){}).bind(null,2);delete g.length;delete g.name;g.length===0&&g.name===''", "true"),
        ("'use strict';let g=(function f(a,b){}).bind(null,2);"
         "try{g.name='x'}catch{g.name==='bound f'&&g.length===1}", "true"),
        ("let f=({['🌍'](){}})['🌍'];f.bind(0).name==='bound 🌍'", "true"),
        ("let f=({['\\ud800'](){}})['\\ud800'];f.bind(0).name==='bound \\ud800'", "true"),
        ("let k=Symbol('x'),m=({[k](){}})[k].bind(null);m.name==='bound [x]'", "true"),
        ("let f=()=>1,g=f.bind(null);f!==g&&g!==f.bind(null)&&!('prototype' in g)", "true"),
        ("let n=0;try{(0,eval.bind)(n=1,n+=41)}catch{n}", "42"),
        # Bound values stay live across table edits, eval, argument
        # aliasing, nested bind and changes to the invocation receiver.
        ("function f(a){return ++a+arguments[0]}let g=f.bind(null,20);g()===42&&g()", "42"),
        ("function f(a,...r){return this.n+a+r[0]+r[1]+arguments.length}"
         "let g=f.bind({n:33},1).bind(null,2);({g}).g(3)", "42"),
        ("function f(){return this===globalThis&&arguments.length===0}f.bind()()", "true"),
        ("function f(){'use strict';return this}let b=f.bind(-0);1/b.call({})===-Infinity", "true"),
        ("function f(){'use strict';return this}let k=Symbol();f.bind(k)()===k&&f.bind(42n)()===42n", "true"),
        ("function f(){return ()=>this}let g=f.bind({x:42})().bind({x:0});g().x", "42"),
        ("function f(x){return this.n+x.n}let o={n:40},v={n:2},g=f.bind(o,v);"
         "g.self=g;g.x=g;delete g.x;f=o=v=null;eval('g.self()')", "42"),
        ("function f(x){return this.n+x}let g=f.bind({n:40});g.x=g;let c={...g};delete g.x;c.x(2)", "42"),
        ("let g=Function('x','return this.n+x').bind({n:40},2);g()", "42"),
        ("function f(a){return arguments.callee===f&&a}f.bind(null,42)()", "42"),
        ("let f=(function f(x){return x}).bind(null,42);f.valueOf=f;+f", "42"),
        ("let f=(function(x){return x}).bind(null,42);+{[Symbol.toPrimitive]:f}", "42"),
        # Each direction of forwarding can itself start a suspended call.
        ("function f(x){return this.n+x}let g=f.call.bind(f,{n:40});g(2)", "42"),
        ("function f(x){return this.n+x}let g=f.apply.bind(f,{n:40},{get length(){return 1},"
         "get 0(){return eval('2')}});g()", "42"),
        ("function f(x){return this.n+x}f.bind.bind(f,{n:40})(2)()", "42"),
        ("function f(x){return this.n+x}f.bind.apply(f,[{n:40},2])()", "42"),
        ("function f(x){return this.n+x}Function.prototype.bind.call(f,{n:40},2)()", "42"),
        ("let f=(1).constructor.bind(null);f.apply(null,[{valueOf(){return eval('42')}}])", "42"),
        ("let n=0,f=(42).toString.bind('bad',{valueOf(){n++}});try{f()}catch{42-n}", "42"),
        ("let f=(42).toString.bind(42,{valueOf(){return eval('2')}});f()", "101010"),
        ("let f=Object.prototype.toString.bind({get [Symbol.toStringTag](){"
         "return eval(\"'42'\")}});f()", "[object 42]"),
        ("let f=Function.bind(null,{toString(){return eval(\"'x'\")}});f('return x')(42)", "42"),
        ("let it=[].values.call({length:{valueOf(){return 1}},get 0(){return eval('42')}});"
         "let next=it.next.bind(it);next().value", "42"),
        ("let n=0,g=(1).constructor.bind(0,{valueOf(){n++;throw 41}});try{g()}catch(e){n+e}", "42"),
        ("let f=eval.bind(null,'this.n');let o={n:42,f};o.f()===undefined", "true"),
        # new.target substitution, prototype delegation and tails.
        ("function F(x){this.n=x;return 1}let B=F.bind(null,42);F.prototype=1;new B().n", "42"),
        ("function F(){return ()=>eval('new.target')}let B=F.bind(null);new B()()===F&&B()()===undefined", "true"),
        ("let f=(()=>1).bind(0);f.prototype={};try{new f()}catch{42}", "42"),
        ("function F(){}let B=F.bind(0),x=new B;F.prototype={};"
         "!(x instanceof B)&&!(x instanceof F)&&new B instanceof F", "true"),
        ("function F(){}let G=F.bind({}).bind(null);let x=new F;"
         "Function.prototype[Symbol.hasInstance].call(G,x)&&x instanceof G", "true"),
        ("let f=(()=>1).bind(0);try{({}) instanceof f}catch{1 instanceof f?0:42}", "42"),
        ("let B=Function.bind(null,'n','return n');new B()(42)", "42"),
        ("let B=(1).constructor.bind(null,{valueOf(){return eval('42')}});new B().valueOf()", "42"),
        ("'use strict';function f(n){return n?g(n-1):this.n}let g=f.bind({n:42});g(1000)", "42"),
        ("'use strict';function F(){this.n=42;return g()}let g=(()=>0).bind(null);new F().n", "42"),
        ("'use strict';function f(x){this.n=x;return 0}let o={set x(v){return g(v)}},g=f.bind(o);"
         "let n=o.x=21;n+o.n", "42"),
        ("'use strict';function f(){return g()}let g=(x=>{throw x}).bind(0,42);try{f()}catch(e){e}", "42"),
        ("'use strict';let fn=(x=>x).bind(null,42);function f(x){return x}"
         "f.apply(0,{length:1,get 0(){return fn()}})", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    # Walking a bound chain does not consume a guest frame per link.
    chain = ("function F(x,y){this.n=x+y}let g=F.bind(null,40);"
             "for(let i=0;i<300;i++){g=g.bind(null);delete g.name}"
             "let o=new g(2);o instanceof g&&o.n")
    check(["--gc-stress", "--stats", "-p", chain], b"42\n", stats={})
    check(["--gc-stress", "-p", "eval.bind(null)"], b"[Function]\n")
    check(["--gc-stress", "-e", "console.log.bind(null,'OK')(42)"], b"OK 42\n")
    fail("let b=Function.prototype.bind;b()", 32, "value is not callable", 1, "TypeError")
    fail("Function.prototype.bind.call({})", 29, "value is not callable", 1, "TypeError")
    fail("let b=(()=>1).bind(0);new b()", 23, "value is not a constructor", 1, "TypeError")
    fail("new Function.prototype.bind", 1, "value is not a constructor", 1, "TypeError")
