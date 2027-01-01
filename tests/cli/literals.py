"""Object literal creation, key order and abrupt evaluation."""

from pathlib import Path


def check_literals(check, fail):
    for source, result in (
        ("({}).toString()", "[object Object]"),
        ("let x=2;({base:40,x}).base+x", "42"),
        ("let k=Symbol();({[k]:42})[k]", "42"),
        ("let p=Object();p.value=42;({__proto__:p}).value", "42"),
        ("let o=Object(),k=Object();k.toString=()=>{o.t=40;return 'x'};({[k]:o.t+2}).x", "42"),
        ("let k={toString:()=>{throw 42}};try{({[k]:missing})}catch(e){e}", "42"),
        ("let a={x:42};try{a={x:1,y:missing}}catch{}a.x", "42"),
        ("let Object=()=>{throw 0};({}).toString()", "[object Object]"),
        ("let a;function f(){return {n:0}}a=f();a.n=1;f().n", "0"),
        ("let f=()=>({a:{x:40},b:{n:2}});f().a.x+f().b.n", "42"),
        ("let a={x:1};a.x=2;delete a.x&& !('x' in a)", "true"),
        ("let n=0;({x:++n,x:++n,['x']:++n}).x", "3"),
        (r"let \u0078=42;({\u{78}}).x", "42"),
        (r"({\u0069f:40,'\u0078':2}).if+({x:2}).x", "42"),
        (r"({'\0🌍\ud800':42})['\0🌍\ud800']", "42"),
        ("({0b101010:1,0x2an:2,4.2e1:42})[42n]", "42"),
        ("({9007199254740993n:42,1e300:1})['9007199254740993']", "42"),
        ("({[false]:40,[null]:2}).false+({[null]:2}).null", "42"),
        ("({[-0]:42})[0]", "42"),
        ("let a=Symbol('k'),b=Symbol('k');let o={[a]:40,[b]:2};o[a]+o[b]", "42"),
        ("let k=Symbol(),b=Object(k);({[b]:42})[k]", "42"),
        ("let a={x:40,f:function(n){return this.x+n}};a.f(2)", "42"),
        ("let f=(o={n:42})=>o.n;f()", "42"),
        ("let x=40;function f(n){return {x,n}}f(2).x+f(2).n", "42"),
        ("let x=40;eval('({x,n:2})').x+Function('return {n:2}')().n", "42"),
        ("let x={get:0,set:1,async:2,default:40};x.async+x.default", "42"),
        ("({[true?'x':'z']:null?.bad??42}).x", "42"),
        ("let n=0;false&&{[missing]:n++};true||{n:++n};n", "0"),
        ("let o={};o.x={n:40};o.x.n+=({a:2}).a;o.x.n", "42"),
        ("let t=Symbol.toStringTag;({[t]:'Cart'}).toString()", "[object Cart]"),
        ("let s=Symbol.toPrimitive,k={[s]:h=>h==='string'?'x':'z'};({[k]:42}).x", "42"),
        ("let k={toString:()=>eval(\"'ba'+'se'\")};({[k]:eval('({x:42})')}).base.x", "42"),
        ("let k={toString:()=>k,valueOf:()=>k},n=42;try{({[k]:++n})}catch{n}", "42"),
        ("let n=0;function bad(){throw 42}try{({x:bad(),[++n]:0})}catch(e){e+n}", "42"),
        ("let __proto__=42;({__proto__}).__proto__", "42"),
        ("({__proto__:null,['__proto__']:42}).__proto__", "42"),
        ("let p={x:42};let a={x:1,__proto__:p};delete a.x;a.x", "42"),
        (r"({'__pr\x6fto__':{x:42}}).x", "42"),
        (r"({__pr\u006fto__:{x:42}}).x", "42"),
        ("'toString' in {__proto__:null}", "false"),
        ("let n=40;let a={__proto__:n++};'toString' in a?n+1:0", "42"),
        ("let p={f:function(){return this.x}};({__proto__:p,x:42}).f()", "42"),
        ("let p=Object('abc');({__proto__:p,0:42})[0]", "42"),
        ("let p=Object('abc');({__proto__:p})[1]", "b"),

        # Methods and property accessors.
        ("({get x(){return 42}}).x", "42"),
        ("let n=0;let a={set x(v){n=v}};a.x=42;n", "42"),
        ("({n:40,add(x){return this.n+x}}).add(2)", "42"),
        ("let k=Symbol();({get [k](){return 42}})[k]", "42"),
        ("let get=20,set=22;let a={get,set};a.get+a.set", "42"),
        ("({get(){return 40},set(){return 2},async(){return this.get()+this.set()}}).async()", "42"),
        ("let a={get\nif(){return 40},'a'(){return 2}};a.if+a.a()", "42"),
        (r"({\u0067et(){return 42}}).get()", "42"),
        ("({arguments(){'use strict';return 42}}).arguments()", "42"),
        ("let m=42;({m(){return m}}).m()", "42"),
        ("({__proto__:null,__proto__(){return 42}}).__proto__()", "42"),
        ("({get __proto__(){return this.x},__proto__:{x:42}}).__proto__", "42"),
        ("let a={set 42n(v){this.n=v},get 4.2e1(){return this.n}};a[42]=42;a[42]", "42"),
        ("let a={get x(){return 1},set x(v){this.n=v},get x(){return this.n}};a.x=42;a.x", "42"),
        ("let a={set x(v){throw 0},get x(){return this.n},set x(v){this.n=v}};a.x=42;a.x", "42"),
        ("let a={get x(){throw 0},x(){return 42}};a.x()", "42"),
        ("let a={set x(v){throw 1},x:42};a.x=40;a.x+2", "42"),
        ("let a={get x(){return 1},x:0,set x(v){}};a.x", "undefined"),
        ("let a={set x(v){throw 1},x(){},get x(){return 42}};a.x=0;a.x", "42"),
        ("let a={get x(){return 42}};delete a.x&& !('x' in a)", "true"),
        ("let a={get x(){delete this.x;this.x=40;return 2}};a.x+a.x", "42"),
        ("'use strict';let a={get x(){return 42}};try{a.x=0}catch{a.x}", "42"),
        ("let a={set x(v){return 0}};a.x=42", "42"),
        ("let a={set sink(v){'use strict';v.n=42;return this.tail(2000)},"
         "tail(n){'use strict';if(n)return this.tail(n-1);return {}}};(a.sink={}).n", "42"),
        ("let n=40;let p={get valueOf(){delete p.valueOf;return eval('()=>n+2')}},a={__proto__:p};+a", "42"),
        ("let n=0,o={m(){n=0}};try{new o.m(n=42)}catch{n}", "42"),
        ("let a={set x(v=42){this.n=v}};a.x=undefined;a.n", "42"),
        ("let p={get x(){return this.n},set x(v){this.n=eval('v')}},o={__proto__:p,n:40};o.x+=2;o.x", "42"),
        ("let a={get x(){throw 42}};try{a.x=0;a.x}catch(e){e}", "42"),
        ("let a={set x(v){throw v}};try{a.x=42}catch(e){e}", "42"),
        ("let a={get x(){return this.m},m(){return this.n},n:42};a.x?.()", "42"),
        ("let a={get x(){return ()=>this.n},n:42};a.x()", "42"),
        ("let a={m(x,){return x}};a.m(42)", "42"),
        ("let a={m(x){arguments[0]=42;return x}};a.m(1)", "42"),
        ("let a={n:40,m(x=this.n,...r){return ()=>x+r[1]}};a.m(undefined,1,2)()", "42"),
        ("let a={m(){'use strict';return this}},f=a.m;f()", "undefined"),
        ("let m=({m(){throw 0}}).m;try{new m()}catch(e){typeof e}", "object"),
        ("function f(x){return {m(){return x}}}let a=f(20),b=f(22);a.m!==b.m&&a.m()+b.m()", "42"),
        ("let a=eval('({m(){return this.n}})');a.n=42;a.m()", "42"),
        ("Function('return {get x(){return 42}}')().x", "42"),
        ("let n=0,k={toString(){n++;return 'x'}};let a={[k](){return n},[k]:n+40};a.x", "42"),
        ("let k={toString(){throw 42}},n=0;try{({get [k](){},[++n](){}})}catch(e){e+n}", "42"),
        ("let a={get [Symbol.toPrimitive](){return this.f},f(){return this.n},n:42};+a", "42"),
        ("let a={get [Symbol.toStringTag](){return eval(\"'X'\")}};a.toString()", "[object X]"),
    ):
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], (result + "\n").encode(), stats={})
    fail("({__proto__:0,__proto__:1})", 15, "duplicate __proto__ property")
    fail("({x})", 3, "name is not defined", 1, "ReferenceError")
    for head, tail, col in (("({m(x=", "){}})", 390), ("({get x(){return ", "}})", 1099),
                            ("({set x(v=", "){}})", 650)):
        fail(head * 150 + "0" + tail * 150, col, "statement nesting exceeds 128", 6, "LimitError")
    fail("({get x(a){}})", 9, "getter must have no parameters")
    for params in ("", "...a", "v,w", "v,"):
        fail("({set x(" + params + "){}})", 9 if params in ("", "...a") else 10,
             "setter must have one parameter")
    fail("({m(a,a){}})", 7, "duplicate binding")
    fail(r"({m(a,\u0061){}})", 7, "duplicate binding")
    fail("({set x(v=1){'use strict'}})", 14, "strict directive with non-simple parameters")
    fail("({m(arguments){'use strict'}})", 5, "invalid binding in strict mode")
    fail("outer:while(1){({m(){break outer}})}", 28, "unknown label")
    fail("while(1){({m(){break}})}", 16, "break outside loop or switch")
    fail("({get *x(){}})", 7, "expected ':'")
    fail("({get x:1})", 8, "expected '('")
    fail(r"({g\u0065t x(){}})", 12, "expected ':'")
    fail("({*m(){}})", 3, "unsupported method", 4, "Unsupported")
    fail("({async m(){}})", 3, "unsupported async method", 4, "Unsupported")
    fail("({m(){return super.x}})", 14, "unsupported token", 4, "Unsupported")
    fail("({a:1,...o})", 7, "unsupported token", 4, "Unsupported")
    fail("({__proto__:function(){}})", 12, "unsupported literal prototype", 4, "Unsupported")

    demo = Path("examples/expression-tree.js").resolve()
    for flags in ([], ["--gc-stress"]):
        check(["--stats", *flags, demo], b"(6 * (3 + 4)) = 42\n(6 * (3 + 5)) = 48\n", stats={})
