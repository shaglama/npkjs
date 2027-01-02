"""for...in enumeration, prototype chains, shadowing and abrupt exits."""

from diagnostics import record


def check_for_in(check, fail):
    # Four remaining for-in handoff probes from roadmap/STATUS.md#next-for-0507.
    handoff = (
        "let o={a:40,b:2},s=0;for(let k in o)s+=o[k];s",
        "let p={a:40,b:2},o=Object.create(p);Object.defineProperty(o,'b',{value:99,enumerable:false});"
        "let s=0;for(let k in o)s+=o[k];s+2",
        "let p={a:40,b:100},o=Object.create(p);let s=0;for(let k in o){s+=o[k];if(k==='a')delete p.b}s+2",
        "let n=42;for(let k in null)n=0;for(let k in undefined)n=0;n",
    )
    cases = (
        *handoff,
        # Lexical TDZ during RHS evaluation and fresh per-iteration bindings.
        "let x={a:1},ok=0;try{for(let x in x){}}catch{ok=42}ok",
        "let x={a:1},ok=0;try{for(const x in x){}}catch{ok=42}ok",
        "let x={a:1},ok=0;try{for(let x in {v:typeof x}){}}catch{ok=42}ok",
        "let x={a:1},ok=0;try{for(let x in eval('x')){}}catch{ok=42}ok",
        "let x={a:1},ok=0;try{for(let x in (eval('var x=2'),{a:1})){}}catch{ok=42}ok",
        "let x={a:1},f,ok=0;for(let x in (f=()=>x,{a:1})){}try{f()}catch{ok=42}ok",
        "let fns=[],o={a:10,b:32};for(let k in o)fns[fns.length]=()=>k;o[fns[0]()]+o[fns[1]()]",
        "let fns=[],o={a:19,b:23};for(const k in o)fns[fns.length]=()=>k;o[fns[0]()]+o[fns[1]()]",
        "let ok=0;try{for(const k in {a:1}){k='b'}}catch{ok=42}ok",
        # var, bare identifier, parenthesized, member, with and zero-iteration LHS skipping.
        "let s=0;for(var k in {a:10,b:32})s+={a:10,b:32}[k];s===42&&k==='b'?42:0",
        "var v=42;for(var v in null){}v",
        "var v=42;for(var v in undefined){}v",
        "var v=42;for(var v in {}){}v",
        "for(g in {a:1,b:2}){}g==='b'&&globalThis.g==='b'?42:0",
        "let o={};for((o.k) in {a:1,b:2}){}o.k==='b'?42:0",
        "let a=[],i=0;for(a[i++] in {x:1,y:2}){}a.length===2&&a[0]==='x'&&a[1]==='y'?42:0",
        "let hits=0,o={};for((hits++,o).k in null){}for((hits++,o).k in undefined){}for((hits++,o).k in {}){}hits===0?42:0",
        "let a=[10,20];a.x=1;with(a){for(var x in {ab:1}){}}a.x==='ab'&&x===undefined?42:0",
        "let o={set x(v){throw 42}};try{for(o.x in {a:1}){}}catch(e){e}",
        "'use strict';let ok=0;try{for(noSuchVar in {a:1}){}}catch{ok=42}ok",
        # ECMA-262 14.7.5.9 property enumeration order and shadowing.
        "let o={p1:1,p2:2,p3:3};o.p4=4;o[2]=2;o[0]=0;o[1]=1;delete o.p1;delete o.p3;o.p1=1;"
        "let r='';for(let k in o)r+=k+',';r==='0,1,2,p2,p4,p1,'?42:0",
        "let o={a:1,b:2};Object.defineProperty(o,'a',{value:11});let r='';for(let k in o)r+=k;"
        "let a=[];Object.defineProperty(a,'a',{get(){},enumerable:true,configurable:true});a.b=2;"
        "Object.defineProperty(a,'a',{get(){}});let r2='';for(let k in a)r2+=k;r==='ab'&&r2==='ab'?42:0",
        "let o={p1:1,p2:2,p3:3},r='';for(let k in o){if(k==='p1')o.p4=4;r+=k}r==='p1p2p3'?42:0",
        "let p={p4:4},o={p1:1,p2:2,p3:3};Object.setPrototypeOf(o,p);let r='';for(let k in o)r+=k;r==='p1p2p3p4'?42:0",
        "let s=Symbol('sym'),p={[s]:1,b:2},o=Object.create(p);o[s]=9;o.a=40;"
        "let r=0;for(let k in o)r+=o[k];r",
        "let p2={b:99,c:2},p1=Object.create(p2);Object.defineProperty(p1,'b',{value:0,enumerable:false});"
        "let o=Object.create(p1);o.a=40;let s=0;for(let k in o)s+=o[k];s",
        # Mid-loop mutations per ECMA-262 14.7.5.9.1: deletions, enumerability flips, prototype changes.
        "let o={a:40,b:99,c:2},s=0;for(let k in o){s+=o[k];if(k==='a')delete o.b}s",
        "let p={b:2},o=Object.create(p);o.a=40;Object.defineProperty(o,'b',{value:99,enumerable:false,configurable:true});"
        "let s=0;for(let k in o){s+=o[k];if(k==='a')delete o.b}s",
        "let p={a:40,b:99},o=Object.create(p);Object.defineProperty(o,'b',{value:0,enumerable:false,configurable:true});"
        "let s=0;for(let k in o){s+=o[k];if(k==='a')delete o.b}s+2",
        "let p={b:99},o=Object.create(p);o.a=40;o.b=1;"
        "let s=0;for(let k in o){s+=o[k];if(k==='a')Object.defineProperty(o,'b',{enumerable:false})}s+2",
        "let o={a:40};Object.defineProperty(o,'b',{value:2,enumerable:false,configurable:true});"
        "let s=0;for(let k in o){s+=o[k];if(k==='a')Object.defineProperty(o,'b',{enumerable:true})}s",
        "let p={a:99,b:2},o=Object.create(p);o.a=40;let s=0;for(let k in o){s+=o[k];if(k==='a')delete o.a}s",
        "let p1={x:99},p2={y:2},o=Object.create(p1);o.a=40;let s=0;for(let k in o){s+=o[k];Object.setPrototypeOf(o,p2)}s",
        "let o=Object.create(null);o.a=40;let s=0;for(let k in o){s+=o[k];Object.setPrototypeOf(o,{a:99,b:2})}s",
        "let o={a:40,b:2},r='';for(let k in o){r+=k;if(k==='a'){delete o.b;o.b=99}}r==='ab'?42:0",
        # Primitives, Strings (UTF-16 indices), wrappers, arrays, arguments, functions and globalThis.
        "let r='';for(let k in 'A🌍B')r+=k;r==='0123'?42:0",
        "let s=Object('ab');s[5]=42;s.z=1;let r='';for(let k in s)r+=k;r==='015z'?s[5]:0",
        "let s=Object('ab'),c=Object.create(s);c[0]='x';let r='';for(let k in c)r+=k;r==='01'?42:0",
        "let r='';for(let k in 42)r+=k;for(let k in true)r+=k;for(let k in 1n)r+=k;for(let k in Symbol())r+=k;r===''?42:0",
        "(1).constructor.prototype.numKey=40;let s=0;for(let k in 7)s+=(7)[k];"
        "delete (1).constructor.prototype.numKey;s+2",
        "let a=[10,,32];a.extra=0;let s=0,r='';for(let k in a){r+=k+',';s+=a[k]}r==='0,2,extra,'&&s===42?42:0",
        "let a=[10,,20];Array.prototype[1]=12;let s=0;for(let k in a)s+=a[k];delete Array.prototype[1];s",
        "let a=[40];for(let k in a){if(k==='0')Array.prototype.late=2}"
        "let s=0;for(let k in a)s+=a[k];delete Array.prototype.late;s",
        "Object.prototype.map=99;Object.prototype.values=99;Object.prototype.length=99;"
        "let r='';for(let k in [42])r+=k;delete Object.prototype.map;delete Object.prototype.values;"
        "delete Object.prototype.length;r==='0'?42:0",
        "let a=[40];Array.prototype.hi=2;let s=0;for(let k in a)s+=a[k];delete Array.prototype.hi;s",
        "function f(a,b){let s=0;for(let k in arguments)s+=arguments[k];return s}f(19,23)",
        "Object.prototype.callee=99;Object.prototype.length=99;"
        "function f(a){'use strict';let r='';for(let k in arguments)r+=k;return r}"
        "let r=f(1);delete Object.prototype.callee;delete Object.prototype.length;r==='0'?42:0",
        "function f(a){delete arguments.length;arguments.length=2;let s=0;for(let k in arguments)s+=arguments[k];return s}f(40)",
        "function F(){}F.a=40;F.b=2;let s=0;for(let k in F)s+=F[k];s",
        "Object.prototype.length=99;Object.prototype.name=99;Object.prototype.prototype=99;"
        "Object.prototype.call=99;Object.prototype.assign=99;"
        "function F(){}let r='';for(let k in F)r+=k;for(let k in Object)r+=k;"
        "delete Object.prototype.length;delete Object.prototype.name;delete Object.prototype.prototype;"
        "delete Object.prototype.call;delete Object.prototype.assign;r==='assign'?42:0",
        "Object.prototype.assign=42;Object.x=1;let r='';for(let k in Object){r+=k;if(k==='x')delete Object.assign}"
        "delete Object.x;delete Object.prototype.assign;r==='xassign'?42:0",
        "Object.z=1;Object.defineProperty(Object,'assign',{enumerable:true});"
        "let r='';for(let k in Object)r+=k;delete Object.z;Object.defineProperty(Object,'assign',{enumerable:false});"
        "r==='assignz'?42:0",
        "var gv1=40;function gv2(){return 2}let s=0;for(let k in globalThis){"
        "if(k==='gv1')s+=globalThis[k];if(k==='gv2')s+=globalThis[k]()}s",
        "Object.prototype.Reflect=99;let found=0;for(let k in globalThis){if(k==='Reflect')found=1}"
        "delete Object.prototype.Reflect;found===0?42:0",
        # Abrupt exits, nested loops, try/finally, no IteratorClose, tail calls, completions and KeySet growth.
        "let c=0;Object.prototype.return=()=>{c++;return {}};let r='';for(let k in {a:1,b:2}){r+=k;break}"
        "delete Object.prototype.return;r==='a'&&c===0?42:0",
        "let r='';outer:for(let a in {x:1,y:2}){for(let b in {m:1,n:2}){r+=a+b;if(b==='m')continue outer;}}"
        "r==='xmym'?42:0",
        "let r='';outer:for(let a in {x:1,y:2}){for(let b in {m:1,n:2}){r+=a+b;if(a==='x'&&b==='n')break outer;}}"
        "r==='xmxn'?42:0",
        "let log='';for(let k in {a:1,b:2}){try{log+=k;if(k==='a')continue;break}finally{log+='f'}}log==='afbf'?42:0",
        "function f(){let log='';try{for(let k in {a:1,b:2})return k}finally{log+='F'}return log}f()==='a'?42:0",
        "function f1(){try{return 40}finally{for(let k in {a:1})k}}"
        "function f2(){try{return 99}finally{for(let k in {a:2})return 2}}f1()+f2()",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c++;return {}}};"
        "outer:for(let x of i){for(let k in {a:1,b:2}){break outer}}c===1?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c++;return {}}};"
        "outer:for(let k in {a:1,b:2}){for(let x of i){break outer}}c===1?42:0",
        "'use strict';function f(n,a){if(n===0)return a;for(let k in {x:1})return f(n-1,a+1)}f(500,0)-458",
        "'use strict';function f(n,a){if(n===0)return a;try{throw 1}finally{for(let k in {x:1})return f(n-1,a+1)}}f(500,0)-458",
        "function A(){this.v=20;for(let k in {a:1})return 99}function B(){this.v=0;for(let k in {a:1})return {v:22}}"
        "(new A()).v+(new B()).v",
        "eval('1;for(let k in {a:1,b:2}){42;continue}')===42&&eval('1;for(let k in {a:1,b:2}){if(k===\"a\"){42;break}}')===42"
        "&&eval('1;for(let k in null){99}')===undefined&&eval('1;for(let k in {}){99}')===undefined?42:0",
        # KeySet growth past multiple doubling thresholds (8 -> 16 -> 32 -> 64 -> 128) and prototype dedup.
        "let p={},o=Object.create(p);for(let i=0;i<100;i++){p['k'+i]=1;o['k'+i]=2;p['p'+i]=3}"
        "let n=0;for(let k in o)n++;n===200?42:0",
        # Deep prototype chain (64 objects) and non-interned concatenated keys.
        "let p={k0:1},cur=p;for(let i=1;i<64;i++){let c=Object.create(cur);c['k'+i]=1;cur=c}"
        "let n=0;for(let k in cur)n++;n===64?42:0",
    )
    for source in cases:
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], b"42\n", stats={})

    # Diagnostics and exact source spans for for-in failures.
    for prefix, suffix, message, kind in (
        ("let x={a:1};for(let x in ", "x){}", "cannot access binding before initialization", "ReferenceError"),
        ("'use strict';for(", "noSuch in {a:1}){}", "name is not defined", "ReferenceError"),
        ("const k=1;for(", "k in {a:1}){}", "assignment to constant binding", "TypeError"),
    ):
        fail(prefix + suffix, len(prefix) + 1, message, 1, kind)
    fail("let e;try{missing}catch(x){e=x}for(let k in e){}", 32, "unsupported property access", 4, "Unsupported")

    # Structured JSON stack trace for throws inside for-in body and LHS setter.
    check(["--diagnostic-json", "--gc-stress", "-p",
           "function f(){for(let k in {a:1}){throw 42}}f()"],
          code=1, error=record("Uncaught", "42", [
              ("f", 33, 38, 1, 34), ("<script>", 44, 45, 1, 45)]))
    check(["--diagnostic-json", "--gc-stress", "-p",
           "let o={set x(v){throw 42}};function f(){for(o.x in {a:1}){}}f()"],
          code=1, error=record("Uncaught", "42", [
              ("x", 16, 21, 1, 17), ("f", 45, 46, 1, 46), ("<script>", 61, 62, 1, 62)]))

    # Resource limits fail cleanly during enumeration with zero leaked cells.
    check(["--stats", "--work-limit", "4000", "-p",
           "let o={a:1};for(let k in o){let n={};n['k'+k]=1;Object.setPrototypeOf(o,n);o=n}"],
          code=6, error=b"<eval>:1:13: LimitError: work limit exceeded\n", stats={})
    check(["--stats", "--heap-bytes", "32768", "-p",
           "let s='0123456789';for(let i=0;i<8;i++)s+=s;for(let k in s){}"],
          code=6, error=b"<eval>:1:45: LimitError: heap byte limit exceeded\n", stats={})
    check(["--stats", "-p",
           "function f(){for(let k in {a:1})f()}f()"],
          code=6, error=b"<eval>:1:34: LimitError: call depth limit exceeded\n", stats={})
