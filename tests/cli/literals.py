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
    ):
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], (result + "\n").encode(), stats={})
    fail("({__proto__:0,__proto__:1})", 15, "duplicate __proto__ property")
    fail("({x})", 3, "name is not defined", 1, "ReferenceError")
    fail("({get x(){return 1}})", 3, "unsupported property definition", 4, "Unsupported")
    fail("({f(){return 1}})", 3, "unsupported property definition", 4, "Unsupported")
    fail("({a:1,...o})", 7, "unsupported token", 4, "Unsupported")
    fail("({__proto__:function(){}})", 12, "unsupported literal prototype", 4, "Unsupported")

    demo = Path("examples/expression-tree.js").resolve()
    for flags in ([], ["--gc-stress"]):
        check(["--stats", *flags, demo], b"(6 * (3 + 4)) = 42\n(6 * (3 + 5)) = 48\n", stats={})
