"""Reflect calls, argument list effects and explicit new targets."""


def check_reflect_calls(check, fail):
    for source in (
        "let r=Reflect;r.apply.length===3&&r.apply.name==='apply'&&r.construct.length===2&&r.construct."
        "name==='construct'?42:0",
        "let a=Reflect.apply;delete Reflect.apply;a(function(x){return this.n+x},{n:40},[2])",
        "let a=Reflect.apply;a.call(0,function(){'use strict';return this},42,[])",
        "function f(x,y){return x+y}Reflect.apply(f,null,{length:2,0:40,__proto__:{1:2}})",
        "let a={get length(){return {valueOf(){return 2.9}}},get 0(){this[1]=2;"
        "return 40}};Reflect.apply((x,y)=>x+y,null,a)",
        "let n=0,l={get length(){n++;return 2},get 0(){n+=2;throw 39},get 1(){n=0}};"
        "try{Reflect.apply(()=>0,0,l)}catch(e){e===39?n+e:0}",
        "let n=0,l={get length(){n=7;return 0}};try{Reflect.apply(0,0,l)}catch{"
        "typeof Reflect.apply==='function'&&!n?42:0}",
        "let n=0,a=Reflect.apply;if(a){for(let i=0;i<3;i++)try{a(()=>0,null,[null,undefined,'x'][i])}catch{n+=14}}n",
        "function add(x,y){return this.n+x+y}let b=add.bind({n:38},2);Reflect.apply(b,{n:0},[2])",
        "let n=40;function f(){let n=0;return Reflect.apply(eval,null,['n+2'])}f()",
        "let a=Reflect.apply;Reflect.apply(a,0,[(x,y)=>x+y,0,[40,2]])",
        "let a=Reflect.apply.bind(0,Object.freeze,0);let o={x:42};a([o]);Object.isFrozen(o)?o.x:0",
        "function F(x){this.x=x;this.t=new.target}let o=Reflect.construct(F,[42]);o.t===F&&o instanceof F?o.x:0",
        "function F(x){this.x=x;this.t=()=>new.target}function G(){}let o=Reflect.construct(F,"
        "[42],G);o.t()===G&&o instanceof G&&!(o instanceof F)?o.x:0",
        "function F(x=new.target){this.f=()=>eval('x===new.target')}function G(){}Reflect.construct(F,[],G).f()?42:0",
        "function F(){return {x:42}}function G(){}let o=Reflect.construct(F,[],G);o instanceof G?0:o.x",
        "function F(){this.x=42;return 1}function G(){}G.prototype=null;let o=Reflect.construct(F,"
        "[],G);Object.getPrototypeOf(o)===Object.prototype?o.x:0",
        "function F(){}function G(){}let a={length:1,get 0(){G.prototype={x:42}}};Reflect.construct(F,a,G).x",
        "let n=0,l={get length(){n=1}};try{Reflect.construct(()=>0,l)}catch{"
        "typeof Reflect.construct==='function'&&!n?42:0}",
        "let n=0,l={get length(){n=1}};try{Reflect.construct(Object,l,undefined)}catch{"
        "typeof Reflect.construct==='function'&&!n?42:0}",
        "function F(){}let c=Reflect.construct,n=0;if(c){try{c(F,null)}catch{n+=40}try{c(F,[],()=>0)}catch{n+=2}}n",
        "function F(a,b,c){this.x=a+b+c;this.t=new.target}let b=F.bind(null,30).bind(null,"
        "10),o=Reflect.construct(b,[2]);o.t===F?o.x:0",
        "function F(){this.t=new.target}let b=F.bind(null),c=b.bind(null);Reflect.construct(c,[],b).t===F?42:0",
        "function F(x){this.x=x;this.t=new.target}function G(){}let o=Reflect.construct(F.bind(0,"
        "42),[],G);o.t===G&&o instanceof G?o.x:0",
        "function F(){this.t=new.target}let b=F.bind(null);let o=Reflect.construct(F,[],b);"
        "o.t===b&&Object.getPrototypeOf(o)===Object.prototype?42:0",
        "let n=0;function F(x){this.x=n+x}let b=F.bind(null);Object.defineProperty(b,'prototype',{get(){n+=2;"
        "return {}}});let a={length:1,get 0(){n=30;return 10}};Reflect.construct(F,a,b).x",
        "let n=0;function F(){n=1}let b=F.bind(null);Object.defineProperty(b,'prototype',{get(){throw 42}"
        "});try{Reflect.construct(F,[],b)}catch(e){!n&&e===42?42:0}",
        "function G(){}let a=Reflect.construct(Array,[40,2],G);Array.isArray(a)&&a instanceof G?a[0]+a[1]:0",
        "function G(){}G.prototype={n:42};let x={},o=Reflect.construct(Object,[x],G);o!==x&&o.n",
        "function G(){}let f=Reflect.construct(Function,['return 42'],G);"
        "Object.getPrototypeOf(f)===G.prototype?f():0",
        "let c=Reflect.construct;delete Reflect.construct;function F(x){this.x=x}Reflect.apply(c,null,[F,[42]]).x",
        "let n=0;function F(x){n=x}let l={length:1,get 0(){throw 40}};try{Reflect.construct(F,"
        "l)}catch(e){if(e===40)n=e}Reflect.construct(F,[n+2]);n",
        # Public properties and saved methods. Reflect.apply remains
        # distinct from the inherited Function.prototype.apply.
        "let r=Reflect,d=Object.getOwnPropertyDescriptor(r,'apply');d.value===r.apply&&d.writable"
        "&&d.configurable&&!d.enumerable&&r.apply!==r.apply.apply&&!('prototype' in r.apply)?42:0",
        "let r=Reflect,d=Object.getOwnPropertyDescriptor(r,'construct');d.value===r.construct&&d.writable"
        "&&d.configurable&&!d.enumerable&&r.construct instanceof Function&&!('prototype' in r.construct)?42:0",
        "let r=Reflect,a=r.apply,c=r.construct;r.apply=0;delete r.construct;"
        "a(c,null,[Array,[42]]).length",
        "let r=Object.freeze(Reflect);r.apply(r.construct,0,[Array,[42]]).length",
        "let r=Reflect;delete r.apply;r.apply=42;Object.getOwnPropertyNames(r)[12]==='apply'?r.apply:0",
        # Array-like reads, implicit calls and argument conversion.
        "let a=Reflect.apply;function f(){return a((x,y)=>x+y,null,arguments)}f(40,2)",
        "let a=Reflect.apply;function f(){return arguments.length+42}a(f,null,{length:-9})",
        "let n=0;Reflect.apply((x,y)=>x+y,0,{length:2,get 0(){delete this[1];return 40},1:0,"
        "__proto__:{get 1(){return eval('2')}}})",
        "let o={length:1,0:42,get [Symbol.iterator](){throw 0}};Reflect.apply(x=>x,0,o)",
        "let n=0;Reflect.apply(x=>x+n,0,[40],n+=2)",
        "let n=0;try{Reflect.apply(()=>0,null,{get length(){throw 42},get 0(){n=7}})}catch(e){e-n}",
        "function f(x){return this.n+x}Reflect.apply(Function.prototype.call,f,[{n:40},2])",
        "function f(x){return this.n+x}Reflect.apply(Function.prototype.apply,f,[{n:40},[2]])",
        "let r=Reflect.apply;Function.prototype.apply=0;r(r,0,[(x,y)=>x+y,0,[40,2]])",
        "function f(x){return this.n+x}let call=Function.prototype.call.bind(Reflect.apply);"
        "call(null,f,{n:40},[2])",
        "Reflect.apply((0).constructor,0,[{valueOf(){return eval('42')}}])",
        "let it=[].values.call({length:1,get 0(){return eval('42')}});Reflect.apply(it.next,it,[]).value",
        "let f=Reflect.apply.bind(0,function(x){return this.n+x},{n:40},[2]);"
        "Object.defineProperty({},'x',{get:f}).x",
        "let o={n:0};let f=Reflect.apply.bind(null,function(x){this.n=x},o);"
        "Object.defineProperty(o,'x',{set:f});o.x=[42];o.n",
        "let o={};let b=Reflect.construct.bind(null,function F(x){o.n=x});"
        "Object.defineProperty(o,'x',{set:b});let l=[42];(o.x=l)===l?o.n:0",
        "let a=Reflect.apply.bind(null,()=>42,0,[]);let o={valueOf:a};+o",
        "let x=0;function f(){'use strict';return Reflect.apply((x)=>x+2,0,[40])}f()",
        "'use strict';function F(){this.n=42;return Reflect.apply(g,null,[])}"
        "function g(){return new.target}new F().n",
        "'use strict';function f(){return Reflect.apply(g,null,[42])}"
        "function g(x){throw x}try{f()}catch(e){e}",
        # Explicit targets, throwing arguments and observable parent reads.
        "function F(x){this.n=x}let c=Reflect.construct.bind(null,F);c([42]).n",
        "function F(){this.n=42}let b=F.bind(null);b.prototype={n:0};let o=Reflect.construct(b,[]);"
        "o instanceof F&&Object.getPrototypeOf(o)===F.prototype?o.n:0",
        "function F(){this.t=new.target}let b=F.bind(null),c=b.bind(null);"
        "let o=Reflect.construct(b,[],c);o.t===c&&Object.getPrototypeOf(o)===Object.prototype?42:0",
        "let s={};function F(x){this.n=x}let b=F.bind(s,42);let o=Reflect.construct(b,[]);"
        "!('n' in s)&&o instanceof b?o.n:0",
        "function F(){this.t=new.target;this.c=arguments.callee}function G(){}"
        "let o=Reflect.construct(F,[],G);o.t===G&&o.c===F?42:0",
        "function F(x=new.target){return ()=>x}function G(){}Reflect.construct(F,[],G)()===G?42:0",
        "function F(){this.n=eval('new.target.n')}let b=F.bind(null);b.n=42;Reflect.construct(F,[],b).n",
        "function F(){this.t=()=>new.target}function G(){}let o=Reflect.construct(F,[],G);"
        "G.prototype=null;o.t()===G?42:0",
        "function F(){}let b=F.bind(null);Object.setPrototypeOf(b,{get prototype(){return {n:this.x}}});"
        "b.x=42;Reflect.construct(F,[],b).n",
        "function F(){}let b=F.bind(null),n=0;Object.defineProperty(b,'prototype',"
        "{get(){n++;return eval('({x:41})')}});Reflect.construct(F,[],b).x+n",
        "function F(){throw 0}let b=F.bind(null);Object.defineProperty(b,'prototype',{get(){throw 0}});"
        "try{Reflect.construct(F,{get length(){throw 42}},b)}catch(e){e}",
        "let n=0;function F(){}let k=(()=>0).bind(null);k.prototype={};"
        "try{Reflect.construct(F,{get length(){n++}},k)}catch{42-n}",
        "let n=0,o={f(){}};o.f.prototype={};try{Reflect.construct(o.f,{get length(){n++}})}catch{42-n}",
        "let n=0;try{Reflect.construct(Reflect.construct,{get length(){n++}})}catch{42-n}",
        "function F(){}function G(){}let a={get length(){return {valueOf(){return eval('1')}}},"
        "get 0(){G.prototype={n:42}}};Reflect.construct(F,a,G).n",
        "function F(){this.x=1}function G(){}let a=Reflect.construct(F,[],G);"
        "Object.getPrototypeOf(a)===G.prototype&&a.constructor===G?42:0",
        # These constructors throw on invocation but can supply the
        # prototype for another target. List effects precede the throw.
        "let n=0;try{Reflect.construct(Symbol,{get length(){n=42;return 0}})}catch{n}",
        "let c=(1n).constructor;try{Reflect.construct(c,{get length(){throw 42}})}catch(e){e===42?42:0}",
        "let b=Symbol.bind(null);Object.defineProperty(b,'prototype',{get(){throw 0}});"
        "try{Reflect.construct(Symbol,[],b)}catch(e){e===0?0:42}",
        "let o=Reflect.construct(Object,[],Symbol);Object.getPrototypeOf(o)===Symbol.prototype?42:0",
        "function F(){}let c=(1n).constructor;Object.getPrototypeOf(Reflect.construct(F,[],c))===c.prototype?42:0",
        "function G(){}function F(n){if(n)return Reflect.construct(F,[n-1],G);this.n=new.target===G?42:0}"
        "Reflect.construct(F,[255],G).n",
        "function F(n){if(n)return Reflect.construct(F,[n-1]);this.n=42}Reflect.construct(F,[255]).n",
        "function F(){'use strict';this.n=42;return Reflect.apply(()=>0,0,[])}"
        "function G(){}Reflect.construct(F,[],G).n",
        "let o={};function F(x){o.n=x}function G(){}let s=Reflect.construct.bind(null,F,[42],G);"
        "Object.defineProperty(o,'x',{set:s});o.x=0;o.n",
        # Native constructors differ on when to read newTarget.prototype.
        "let o={n:42};Reflect.construct(Object,[o],Object)===o?o.n:0",
        "function F(){}F.prototype=1;let o=Reflect.construct(Object,[42],F);"
        "Object.getPrototypeOf(o)===Object.prototype&&o.valueOf()===o?42:0",
        "function F(){}F.prototype=0;let a=Reflect.construct(Array,[42],F);"
        "Object.getPrototypeOf(a)===Array.prototype?a.length:0",
        "let b=Object.bind(null);Object.defineProperty(b,'prototype',{get(){throw 42}});"
        "try{Reflect.construct(Array,[-1],b)}catch(e){e}",
        "function F(){}F.prototype={n:2};let a=Reflect.construct(Array,[40],F);"
        "Array.isArray(a)&&a instanceof F?a.length+a.n:0",
        "let b=Object.bind(null),n=0;Object.defineProperty(b,'prototype',{get(){return {x:n}}});"
        "let o=Reflect.construct((1).constructor,[{valueOf(){n=2;return 40}}],b);"
        "(1).valueOf.call(o)+o.x",
        "let b=Object.bind(null);Object.defineProperty(b,'prototype',{get(){throw 0}});"
        "try{Reflect.construct(('').constructor,[Symbol()],b)}catch(e){e===0?0:42}",
        "function G(){}G.prototype={v:40};let s=Reflect.construct(('').constructor,['ok'],G);"
        "s[0]==='o'&&s instanceof G?s.v+s.length:0",
        "function G(){}G.prototype=1;let n=Reflect.construct((1).constructor,[42],G);"
        "Object.getPrototypeOf(n)===Object.getPrototypeOf(1)?+n:0",
        "function G(){}let t=Reflect.construct(true.constructor,[1],G);"
        "t instanceof G&&true.valueOf.call(t)?42:0",
        "let b=Object.bind(null),n=0;Object.defineProperty(b,'prototype',{get(){n+=2;return {}}});"
        "let f=Reflect.construct(Function,[{toString(){n=40;return 'return 0'}}],b);n+f()",
        "let b=Object.bind(null),n=0;Object.defineProperty(b,'prototype',{get(){n++;return {}}});"
        "try{Reflect.construct(Function,['}'],b)}catch{42-n}",
        "function F(){}F.prototype=null;let f=Reflect.construct(Function,['return 42'],F);"
        "Object.getPrototypeOf(f)===Function.prototype?f():0",
        "function F(){}let b=F.bind(null);Object.defineProperty(b,'prototype',{get(){"
        "return Reflect.construct(Object,[{n:42}])}});Reflect.construct(F,[],b).n",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    # The list size can exceed a bytecode operand. Bound recursive
    # list expansion even if it never needs to enter a guest frame.
    wide = "let a=Array(65537);a[0]=40;a[65536]=2;"
    for source in ("function F(x){this.x=x+arguments[65536]}Reflect.construct(F,a).x",
                   "function F(x){return x+arguments[65536]}Reflect.apply(F,null,a)"):
        check(["--gc-stress", "--stats", "-p", wide + source], b"42\n", stats={})
    check(["--gc-stress", "-p", "'use strict';function f(n){return n?Reflect.apply(f,this,[n-1]):this.x}"
           "Reflect.apply(f,{x:42},[1000])"], b"42\n")
    cycle = "let f=Reflect.apply,a=[f,null];a[2]=a;f(f,null,a)"
    check(["--gc-stress", "--stats", "--work-limit", "5000", "-p", cycle], code=6,
          error=b"<eval>:1:40: LimitError: work limit exceeded\n", stats={"work": 5000})
    for method, col, prefix in (("Reflect.apply", 14, "Object,null,"), ("Reflect.construct", 18, "Object,")):
        fail("new " + method + "()", 1, "value is not a constructor", 1, "TypeError")
        for suffix in ("", "null", "undefined", "false", "1", "1n", "Symbol()", "'x'"):
            fail(method + "(" + prefix[:-1] + ("," + suffix if suffix else "") + ")", col,
                 "Reflect requires an array-like object", 1, "TypeError")
        for length in ("Infinity", "1048576"):
            fail(method + "(" + prefix + "{length:" + length + ",get 0(){throw 1}})", col,
                 "stack limit exceeded", 6, "LimitError")
        for length in ("1n", "Symbol()"):
            fail(method + "(" + prefix + "{length:" + length + "})", col,
                 "cannot convert array length to Number", 1, "TypeError")
    for args in ("", "0,0,[]", "{},null,null"):
        fail("Reflect.apply(" + args + ")", 14, "value is not callable", 1, "TypeError")
    for args in ("", "0,[]", "Symbol,[]", "(1n).constructor,[]", "(()=>1).bind(null),[]",
                 "Object,{},undefined", "Object,null,0", "Object,[],Reflect.apply"):
        fail("Reflect.construct(" + args + ")", 18, "value is not a constructor", 1, "TypeError")
    fail("Reflect.construct(Array,[-1],Object)", 18, "invalid array length", 1, "RangeError")
    fail("let f=Reflect.construct;function F(){f(F,[])}f(F,[])", 39,
         "call depth limit exceeded", 6, "LimitError")
    fail("function F(){}let b=F.bind(null);Object.defineProperty(b,'prototype',{get(){"
         "return Reflect.construct(F,[],b)}});Reflect.construct(F,[],b)", 101,
         "call depth limit exceeded", 6, "LimitError")
