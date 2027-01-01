"""OrdinaryToPrimitive lookup order, guest calls and saved references."""


def check_conversion(check, fail):
    for source, want in (
        ("let a=Object();a.n=41;a.valueOf=function(){return this.n};a+1", "42"),
        ("let a=Object();a.valueOf=()=>a;a.toString=()=>a;try{+a}catch{42}", "42"),
        ("let a=Object(),n=0;a.valueOf=()=>{throw 1};a.toString=()=>++n;try{+a}catch{}n", "0"),
        ("let a=Object();a.valueOf=()=>1;a+(a.valueOf=()=>41,1)", "42"),
        ("let a=Object();a.valueOf=()=>{a.toString=()=>42;return a};a.toString=()=>0;+a", "42"),
        ("let a=Object();a.valueOf=0;a.toString=()=>42;+a", "42"),
        ("let a=Object();a.valueOf=()=>undefined;a.toString=()=>42;a+1", "NaN"),
        ("let a=Object();a.valueOf=()=>null;a.toString=()=>42;+a", "0"),
        ("let a=Object();a.valueOf=()=>-0;1/a", "-Infinity"),
        ("let a=Object();a.valueOf=()=>41n;let old=a++;old===41n&&a===42n", "true"),
        ("let a=Object();a.n=Object();a.n.valueOf=()=> '41';++a.n", "42"),
        ("let a=Object();a.valueOf=()=>42n;try{+a}catch{a==42}", "true"),
        ("let a=Object();a.valueOf=()=>true;a==1&&false!=a&&a!=null", "true"),
        ("let a=Object();a.valueOf=()=>missing;!a||a==null||a==Object()||a===1||a!=a", "false"),
        ("let a=Object();a.valueOf=()=>missing;typeof a+(!a)+void a", "objectfalseundefined"),
        ("let a=Object(),b=Object();a.valueOf=()=>{b.valueOf=()=>2;return 40};a+b", "42"),
        ("let a=Object(),b=Object();a.valueOf=()=>{throw 1};b.valueOf=()=>missing;try{a<b}catch(e){e}", "1"),
        ("let a=Object(),b=Object();a.valueOf=()=>eval(\"'a'+'b'\");b.valueOf=()=>eval(\"'c'\");a+b", "abc"),
        ("let a=Object(),b=Object();a.valueOf=()=>+b;b.valueOf=()=>41;a+1", "42"),
        ("let a=Object(),b=Object();a.valueOf=()=>{try{return +b}catch(e){return e}};"
         "b.valueOf=()=>{throw 41};a+1", "42"),
        ("let a=Object();a.valueOf=()=>{try{throw 2}finally{return 41}};a+1", "42"),
        ("let a=Object(),n=0;a.valueOf=()=>{try{throw 40}finally{n++}};"
         "try{try{+a}finally{n++}}catch(e){e+n}", "42"),
        ("let a=Object();a.valueOf=()=>{throw a};try{+a}catch(e){e.valueOf=()=>42;+a}", "42"),
        ("let a=Object();a.valueOf=function f(n){'use strict';if(n===undefined)n=400;"
         "return n?f(n-1):42};+a", "42"),
        ("let a=Object();a.valueOf=Function;a.toString=()=>42;+a", "42"),
        ("let a=Object();a.valueOf=eval;a.toString=()=>42;a+1", "NaN"),
        ("let a=Object();a.valueOf=Object;a.toString=()=>42;+a", "42"),
        ("this+''", "[object Object]"),
        ("let a=Object();a.valueOf()===a&&a.toString()==='[object Object]'", "true"),
        ("let f=Object.prototype.toString;f()", "[object Undefined]"),
        ("let f=Object.prototype.valueOf;try{f()}catch{42}", "42"),
        ("Object.prototype.valueOf.name+Object.prototype.toString.length", "valueOf0"),
        ("try{new Object.prototype.valueOf()}catch{42}", "42"),
        ("let a=Object();Object.prototype.valueOf=function(){return this===a?42:0};+a", "42"),
        ("let a=Object();delete Object.prototype.toString;try{a+1}catch{42}", "42"),
        ("let a=Object();a.toString=()=>missing;console.log(a);a", "[Object]\n[Object]"),
    ):
        for flags in ([], ["--gc-stress", "--stats"]):
            check([*flags, "-p", source], (want + "\n").encode(), stats={} if flags else None)

    setup = ("let a=Object(),k=Object(),s='';a.x=40;"
             "k.toString=function(){s+='k';return this===k?'x':'y'};k.valueOf=()=>missing;")
    for expr, want in (
        ("a[k]+2", "42"),
        ("a?.[k]", "40"),
        ("a.x=function(){return this===a?42:0};a[k]()", "42"),
        ("a.x=function(){return this===a?42:0};(a?.[k])()", "42"),
        ("k in a", "true"),
        ("delete a[k];s+('x' in a)", "kfalse"),
        ("a[k]=(s+='r',42);s+a.x", "rk42"),
        ("a[k]=(k.toString=()=> 'y',42);a.y", "42"),
        # GetValue stores the converted key back into the Reference.
        ("a[k]+=(s+='r',k.toString=()=> 'y',2);s+a.x", "kr42"),
        ("a[k]++;s+a.x", "k41"),
        ("a[k]&&=(s+='r',42);s+a.x", "kr42"),
        ("a[k]||=missing;s+a.x", "k40"),
        ("k.toString=()=>k;k.valueOf=()=> 'x';a[k]+2", "42"),
        ("k.toString=()=>0;function f(...xs){return xs[k]}f(42)", "42"),
        ("k.toString=()=> 'length';function f(){return arguments[k]}f(1,2)", "2"),
        ("try{null[k]}catch{}try{null[k]=1}catch{}try{k in 1}catch{}s", ""),
        ("k.toString=()=>{throw 1};try{a[k]+=(s+='r',1)}catch{}s", ""),
        ("k.toString=()=>{throw 1};try{a[k]=(s+='r',1)}catch{}s", "r"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", setup + expr], (want + "\n").encode())

    for expr, site in (("+a", "+"), ("a in b", "in"), ("b[a]=2", "["), ("b[a]++", "[")):
        prefix = "let a=Object(),b=Object();a.toString=()=>a;a.valueOf=()=>a;"
        fail(prefix + expr, len(prefix) + expr.index(site) + 1,
             "cannot convert object to primitive value", 1, "TypeError")
    fail("let a=Object();a.valueOf=()=>+a;try{+a}catch{0}", 30,
         "call depth limit exceeded", 6, "LimitError")
