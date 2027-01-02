"""Spread arguments in calls, optional calls, methods and construction."""

from diagnostics import record


def check_call_spread(check, fail):
    # First ten handoff probes for 05.07 plus comprehensive call/construct spread cases.
    handoff = (
        "function sum(a,b,c){return a+b+c}sum(10,...[12,20])",
        "let o={base:2,add(a,b){return this.base+a+b}};o.add(...[18,22])",
        "let f=(a,b)=>a+b;f?.(...[20,22])",
        "function F(a,b){this.v=a+b}new F(...[19,23]).v",
        "function f(a,b,c){return a+(+b)+(+c)}let s='12';f(39,...s)",
        "function g(...r){return r.length+r[1]}g(...[,40])",
        "function f(a,b){return a+b}let n=0;let i={[Symbol.iterator](){return {next(){return n<2?"
        "{value:[40,2][n++],done:false}:{done:true}}}}};f(...i)",
        "let n=42;try{missing(...(n=0,[1]))}catch{n}",
        "let n=0;try{(0)(...(n=42,[1]))}catch{n}",
        "'use strict';function f(n,a){return n?f(...[n-1,a+1]):a}f(500,0)-458",
    )
    cases = (
        *handoff,
        # Direct eval with spread per ECMA-262 13.3.6.1 and indirect forms.
        "let x=1;function f(){let x=42;return eval(...['x'])}f()",
        "let x=1;function f(){let x=42;return (eval)(...['x'])}f()",
        "let x=1;function f(){'use strict';let x=42;return eval(...['x','ignored'])}f()",
        "let x=1;function f(){eval(...['var y=42']);return y}f()",
        "function F(){this.v=eval(...['new.target===F?42:0'])}new F().v",
        "let x=42;function f(){let x=1;return eval?.(...['x'])}f()",
        "let x=42;function f(){let x=1;return (0,eval)(...['x'])}f()",
        "let x=1;function f(){let x=42;return eval(...[])===undefined?x:0}f()",
        "let o={};eval(...[o,'ignored'])===o?42:0",
        "let eval=(a,b)=>a+b;eval(...[19,23])",
        "function f(eval){return eval(...[19,23])}f((a,b)=>a+b)",
        "let x=42;function f(){let x=1;return eval.call(...[null,'x'])}f()",
        "let x=42;function f(){let x=1;return eval.apply(...[null,['x']])}f()",
        # Wrapper conversions and resumption across CallSpread, CallMethodSpread and ConstructSpread.
        "('').constructor(...[{toString(){return '42'}}])==='42'?42:0",
        "('').constructor(...[{toString(){return {}},valueOf(){return '42'}},'extra'])==='42'?42:0",
        "('').constructor(...[])===''?42:0",
        "(1).constructor(...[{valueOf(){return 42}},'extra'])",
        "(1).constructor(...[])===0?42:0",
        "new ('').constructor(...[{toString(){return '42'}}]).valueOf()==='42'?42:0",
        "new (1).constructor(...[{valueOf(){return 42}},'extra']).valueOf()",
        "let f=(1).constructor;f.call(...[null,{valueOf(){return 42}},99])",
        "let f=(1).constructor;f.apply(...[null,[{valueOf(){return 42}},99]])",
        "(42).toString(...[{valueOf(){return 16}}])==='2a'?42:0",
        "(42).toString(...[undefined])==='42'?42:0",
        "(1n).constructor(...[{valueOf(){return 42n}}])===42n?42:0",
        "Symbol(...[{toString(){return 'ok'}}]).description==='ok'?42:0",
        "Symbol(...[undefined]).description===undefined?42:0",
        "try{(42).toString(...[{valueOf(){return undefined}}])}catch{42}",
        "try{new Symbol(...[{toString(){throw 99}}])}catch(e){e===99?0:42}",
        # Optional chains, grouping and short-circuiting before spread evaluation.
        "let o=null,n=42;o?.m(...(n=0,[1]))===undefined?n:0",
        "let o={m:null},n=42;o.m?.(...(n=0,[1]))===undefined?n:0",
        "let o=null,n=0;try{(o?.m)(...(n=42,[1]))}catch{n}",
        "let o={v:2,m(a,b){return this.v+a+b}};(o?.m)(...[18,22])",
        "let o={v:2,m(a,b){return this.v+a+b}};o?.m(...[18,22])",
        "let o={v:2,m(a,b){return this.v+a+b}};o?.m?.(...[18,22])",
        "let o={v:2,m(a,b){return this.v+a+b}};(o?.m)?.(...[18,22])",
        "let o={v:2,m(a,b){return {n(c){return a+b+c}}}};o?.m(...[10,12]).n(...[20])",
        "let o={m:null};o.m?.(...123)===undefined?42:0",
        "let f=null;f?.(...123)===undefined?42:0",
        "let n=0;try{(0)?.(...(n=42,[1]))}catch{n}",
        "let f=x=>({y:x});f(...[42])?.y",
        # Built-in constructors, Reflect, Object, Function, Bound and with.
        "Function(...['a','b','return a+b'])(...[19,23])",
        "new Function(...[{toString(){return 'a'}},{toString(){return 'return a+2'}}])(...[40])",
        "({})['constructor']['constructor'](...['return 42'])()",
        "new Array(...[42]).length",
        "new Array(...[19,23])[0]+new Array(...[19,23])[1]",
        "new Array(...[]).length===0?42:0",
        "Object(...[]).constructor===Object?42:0",
        "function F(a,b){this.v=a+b}let B=F.bind(null,19);new B(...[23]).v",
        "function F(a,b){return new.target===F?{v:a+b}:0}new F(...[19,23]).v",
        "function F(a,b){this.v=a+b;return 99}new F(...[19,23]).v",
        "let o={a:1};Object.assign(...[o,{b:41}]).a+o.b",
        "Object.fromEntries(...[[['a',42]]]).a",
        "Object.groupBy(...[[1,2,3],x=>x>1?'hi':'lo']).hi.length*20+2",
        "Reflect.apply(...[(a,b)=>a+b,null,[19,23]])",
        "function F(a,b){this.v=a+b}Reflect.construct(...[F,[19,23]]).v",
        "Object.prototype.toString.call(...[{get [Symbol.toStringTag](){return 'OK'}}])==='[object OK]'?42:0",
        "let a=[];a.x=2;a.f=function(y){return this.x+y};with(a){f(...[40])}",
        # Tail calls with spread, including method, apply and bound targets.
        "'use strict';let o={f(n,a){return n?this.f(...[n-1,a+1]):a}};o.f(500,0)-458",
        "'use strict';function f(n,a){return n?f.apply(...[null,[n-1,a+1]]):a}f(500,0)-458",
        "'use strict';let b;function f(x,n,a){return n?b(...[n-1,a+x]):a}b=f.bind(null,1);b(500,0)-458",
        "'use strict';function g(a,b){return a+b}function f(){try{return 1}finally{return g(...[20,22])}}f()",
        # Ordering, nesting, sparse arrays, surrogates, arguments and iterator protocol.
        "function f(a,b,c){return a+b+c}let g=(...xs)=>xs;f(...g(...[10],20,...[12]))",
        "let f=(a,b)=>a+b;({[f(...['x','y'])]:f(...[19,23])}).xy",
        "let f=(a,b)=>[a,b];let a=[10,...f(...[12,20])];a[0]+a[1]+a[2]",
        "let o={x:2},f=(a,b)=>a+b;o.x+=f(...[19,21]);o.x",
        "function f(a,b){return a+b}let a=[40],b=[2];f(...a,...b)",
        "function f(){return arguments.length}f(...[])===0?42:0",
        "let s='A🌍B';((...xs)=>xs.length*10+xs[1].length*6)(...s)",
        "function f(){return ((...a)=>a[0])(...arguments)}f(42)",
        "let log='',f=(...a)=>a.length;let i={[Symbol.iterator](){return {next(){log+='n';return {done:true}},"
        "return(){log+='r';return {}}}}};f(...i)===0&&log==='n'?42:0",
        "let log='',f=(...a)=>a.length;let i={[Symbol.iterator](){return {next(){log+='n';throw 42},"
        "return(){log+='r';return {}}}}};try{f(...i)}catch(e){e===42&&log==='n'?42:0}",
        "let i={[Symbol.iterator](){let k=0;return {next(){return k++?{done:true}:{value:eval('40'),done:false}}}}};"
        "((a,b)=>a+b)(...i,2)",
        "function g(){try{throw 1}catch{return 40}}((a,b)=>a+b)(...[2],g())",
        "let b=[,2];Object.defineProperty(Array.prototype,0,{configurable:true,get(){return 40}});"
        "let r=((x,y)=>x+y)(...b);delete Array.prototype[0];r",
        "let o={};Object.defineProperty(o,'m',{get(){return function(a,b){return a+b}}});o.m(...[19,23])",
        "let log='',k=0,f=(a,b)=>log==='INDVNDVND'?a+b:0;let i={[Symbol.iterator](){log+='I';return {next(){"
        "log+='N';let j=k++;return j<2?{get done(){log+='D';return false},get value(){log+='V';return 21}}:"
        "{get done(){log+='D';return true}}}}}};f(...i)",
        "let f=(a,b)=>a+b;let i={[Symbol.iterator](){let k=0;return {next(){return k++?{done:true}:"
        "{get value(){return f(...[20,20])},done:false}}}}};f(...i,2)",
        "let n=0;try{new (0)(...(n=42,[1]))}catch{n}",
        "let n=42;try{new missing(...(n=0,[1]))}catch{n}",
        "let n=0;try{({m:0}).m(...(n=42,[1]))}catch{n}",
        "let a=[];for(let i=0;i<512;i++)a[i]=1;function f(...xs){let s=0;for(let i=0;i<xs.length;i++)s+=xs[i];return s}"
        "f(...a)-470",
        "let a=[];for(let i=0;i<256;i++)a[i]=1;function F(...xs){let s=0;for(let i=0;i<xs.length;i++)s+=xs[i];this.v=s}"
        "new F(...a).v-214",
    )
    for source in cases:
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], b"42\n", stats={})

    # Console logging with spread, including zero-argument spread and later ReferenceError.
    check(["--stats", "--gc-stress", "-e", "console.log(1,...[2,3],4);console.log(...[])"], b"1 2 3 4\n\n", stats={})
    fail("console.log(7); console.log(...xs)", 32, "name is not defined", 1, "ReferenceError", b"7\n")

    # Strict tail call with spread keeps constant peak heap well past MAX_CALLS.
    tail_src = "'use strict';function f(n,a){return n?f(...[n-1,a+1]):a}f(1000,0)-958"
    check(["--stats", "--heap-bytes", "32768", "-p", tail_src], b"42\n", stats={})
    check(["--stats", "--gc-stress", "--heap-bytes", "32768", "-p", tail_src], b"42\n", stats={})

    # Diagnostic categories and exact source spans for spread call/construct failures.
    for prefix, suffix, message, kind in (
        ("((x)=>x)(", "...null)", "value is not iterable", "TypeError"),
        ("((x)=>x)(", "...undefined)", "value is not iterable", "TypeError"),
        ("((x)=>x)(", "...123)", "value is not iterable", "TypeError"),
        ("((x)=>x)(", "...{})", "value is not iterable", "TypeError"),
        ("((x)=>x)(", "...{[Symbol.iterator]:1})", "value is not iterable", "TypeError"),
        ("((x)=>x)(", "...{[Symbol.iterator](){return 1}})", "iterator is not an object", "TypeError"),
        ("((x)=>x)(", "...{[Symbol.iterator](){return {next:1}}})", "iterator next is not callable", "TypeError"),
        ("((x)=>x)(", "...{[Symbol.iterator](){return {next(){return 1}}}})", "iterator result is not an object", "TypeError"),
        ("new Array(", "...null)", "value is not iterable", "TypeError"),
        ("let f=0;f", "(...[1])", "value is not callable", "TypeError"),
        ("let o={m:0};o.m", "(...[1])", "value is not callable", "TypeError"),
        ("let f=0;", "new f(...[1])", "value is not a constructor", "TypeError"),
        ("let f=()=>0;", "new f(...[1])", "value is not a constructor", "TypeError"),
        ("let o={m(){}};", "new o.m(...[1])", "value is not a constructor", "TypeError"),
        ("let f=0;f", "?.(...[1])", "value is not callable", "TypeError"),
        ("", "missing(...[1])", "name is not defined", "ReferenceError"),
    ):
        fail(prefix + suffix, len(prefix) + 1, message, 1, kind)

    # Structured diagnostic stack trace for an error thrown inside a spread iterator.
    check(["--diagnostic-json", "--gc-stress", "-p",
           "function bad(){throw 42}let i={[Symbol.iterator](){return {next(){bad()}}}};((x)=>x)(...i)"],
          code=1, error=record("Uncaught", "42", [
              ("bad", 15, 20, 1, 16), ("next", 69, 70, 1, 70), ("<script>", 85, 88, 1, 86)]))

    # Work, heap and stack-slot limits all fail cleanly with zero leaked cells.
    check(["--stats", "--work-limit", "50", "-p", "((...xs)=>xs.length)(...[1,2,3,4,5])"],
          code=6, error=b"<eval>:1:22: LimitError: work limit exceeded\n", stats={})
    check(["--stats", "--heap-bytes", "32768", "-p",
           "let i={[Symbol.iterator](){let n=0;return {next(){return n++<2000?{value:n,done:false}:{done:true}}}}};"
           "((...xs)=>xs.length)(...i)"],
          code=6, error=b"<eval>:1:125: LimitError: heap byte limit exceeded\n", stats={})
    # Unpacking an argument builder past MAX_STACK_SLOTS fails cleanly at CallSpread.
    stack_limit = ("let k=127,b,z=Array(8192);function h(){}function f(x=--k?b():h(...z)){return x}"
                   "b=f.bind(null,undefined,...Array(8191));b()")
    check(["--stats", "-p", stack_limit],
          code=6, error=b"<eval>:1:63: LimitError: stack limit exceeded\n", stats={})
