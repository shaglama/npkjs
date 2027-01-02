"""Sparse array creation, elisions and initializer effects."""

from pathlib import Path


def check_arrays(check, fail):
    for source, expected in (
        ("let a=[...['ab'],,...'🌍'];a.length===3&&!(1 in a)&&a[2]==='🌍'?42:0", "42"),
        (r"let s='A🌍\uD800x\uDC00',a=[...s],b={...s};a.length===5&&a[1]==='🌍'&&a[2]==='\uD800'"
         r"&&a[3]==='x'&&a[4]==='\uDC00'&&s.length===6&&b[1]===s[1]&&b[2]===s[2]", "true"),
        ("let a=[,42];let b=[...a];0 in b?b[1]:0", "42"),
        ("Array.prototype[0]=40;let a=[...[,2]];delete Array.prototype[0];a[0]+a[1]", "42"),
        ("let a=[,...[],...[],,];a.length===2&&!(0 in a)&&!(1 in a)", "true"),
        ("let a=[,1,...[,...[40]],,true?2:0,,];a.length===7&&2 in a&&!(4 in a)?a[3]+a[5]:0", "42"),
        ("let a=0;let b=[a=40,...(a?[a+1]:[]),++a];b[1]+b[2]-b[0]", "42"),
        ("let a=[40];a[Symbol.iterator]=function(){return [this[0]+2].values()};[...a][0]", "42"),
        ("Array.prototype[Symbol.iterator]=[].keys;let a=[...Array(43)];a[42]", "42"),
        ("let a=[40,2].values();let b=[...a,...a];b.length===2?b[0]+b[1]:0", "42"),
        ("let a=[...[40,2].entries()];a[0][1]+a[1][1]", "42"),
        ("function f(x){x=40;return [...arguments]}let a=f(1,2);a[0]+a[1]", "42"),
        ("function f(x){'use strict';x=0;return [...arguments][0]}f(42)", "42"),
        ("Array.prototype[Symbol.iterator]=0;function f(){return [...arguments][0]}f(42)", "42"),
        ("let a={__proto__:[40,2]};let b=[...a];b[0]+b[1]", "42"),
        ("let a={get 0(){this[1]=2;this.length=2;return 40},length:1,[Symbol.iterator]:[].values};"
         "let b=[...a];b[0]+b[1]", "42"),
        ("let a={get 0(){this.length=0;return 42},length:3,[Symbol.iterator]:[].values};"
         "let b=[...a];b.length===1?b[0]:0", "42"),
        ("let i=0,src={[Symbol.iterator](){return {next(){this.next=0;return {done:i++>0,value:42}}}}};"
         "[...src][0]", "42"),
        ("let n=0,src={get [Symbol.iterator](){n++;return function(){if(this!==src)throw 0;return {"
         "get next(){n++;return function(){return {done:this.stop,value:(this.stop=true,40)}}}}}}};"
         "let a=[...src];n+a[0]", "42"),
        ("let n='',i={n:0,[Symbol.iterator](){return this},next(){let k=this.n++;return {"
         "get done(){n+='d';return k?{}:0},get value(){n+='v';return 42}}}};let a=[...i];n==='dvd'?a[0]:0", "42"),
        ("let n=0,src={[Symbol.iterator](){return {next(){return {done:true,get value(){throw 1}}},"
         "get return(){n++}}}};[...src];42-n", "42"),
        ("let n=0,src={[Symbol.iterator](){return {next(){return {get value(){throw 42}}},"
         "get return(){n++}}}};try{[...src,n++]}catch(e){e-n}", "42"),
        ("let i={next(){throw 42},[Symbol.iterator](){return this}},a=[0];"
         "try{a=[{x:1},...i,a[0]++]}catch(e){e+a[0]}", "42"),
        ("let n=0,i={get next(){throw 42},[Symbol.iterator](){return this},return(){n++}};"
         "try{[...i]}catch(e){e-n}", "42"),
        ("let x={};try{[...{get [Symbol.iterator](){throw x}}]}catch(e){e===x}", "true"),
        ("let a=[];a[Symbol.iterator]=()=>42;try{[...a]}catch{42}", "42"),
        ("let a=[{x:40},...{[Symbol.iterator](){try{[...null]}catch{return [2].values()}}}];a[0].x+a[1]", "42"),
        ("let a=[{x:40},...{[Symbol.iterator](){return {n:0,next(){return {done:this.n++>0,"
         "get value(){return eval('[...[2]][0]')}}}}}},0];a[0].x+a[1]", "42"),
        ("let i={n:0,next(){return {get done(){throw 42}}},[Symbol.iterator](){return this}};"
         "let a=[...[40],(()=>{try{[1,...i]}catch(e){return e-40}})()];a[0]+a[1]", "42"),
        ("let a=[...[[...[,40]]],...[[2]]];0 in a[0]?a[0][1]+a[1][0]:0", "42"),
        ("let a=[...{[Symbol.iterator](){return [{...{x:40}},2].values()}}];a[0].x+a[1]", "42"),
        ("let a={...{get x(){return [...[42]][0]}}};a.x", "42"),
        ("let a=[...{[Symbol.iterator](){return {next(){return {done:1}}}}}];a.length", "0"),
        ("function f(a=[...[40]]){return [...a,2]}let b=f();b[0]+b[1]", "42"),
        ("let a=[...([40]?.values()),...((...xs)=>xs)(2)];a[0]+a[1]", "42"),
        ("let a=[...[],...[1,2],,...[40],,];a.length===5&&!(2 in a)&&!(4 in a)?a[1]+a[3]:0", "42"),
        ("Array.isArray(Array.prototype)&&!Array.isArray({[Symbol.toStringTag]:'Array'})?42:0", "42"),
        ("let a=Array(42);a[Symbol.toStringTag]='Other';Array.isArray(a)?a.length:0", "42"),
        ("let holder={__proto__:[40]};holder[1]=2;holder.length===1?holder[0]+holder[1]:0", "42"),
        ("let p=[40],o={__proto__:p};o[0]+=2;p[0]===40&&delete o[0]?o[0]+2:0", "42"),
        ("let p=[40],o={__proto__:p};o.length=0;p.length===1&&o.length===0?o[0]+2:0", "42"),
        ("let p=[40];p.f=function(){return this[0]+this.n};let o={__proto__:p,n:2};o.f()", "42"),
        ("Array.prototype[2]=2;let o={__proto__:[40]};let c={...o};2 in o&&!(0 in c)&&!(2 in c)?o[0]+o[2]:0", "42"),
        ("let p=[42],o={__proto__:p};Array.isArray(p)&&Array.isArray(Array.prototype)&&!Array.isArray(o)?o[0]:0", "42"),
        ("Array.isArray.length===1&&Array.isArray.name==='isArray'&&Array.isArray.constructor===Function", "true"),
        ("let test=Array.isArray;test([])&&test([,,])&&test(new Array(1))&&test(Object([]))", "true"),
        ("let test=Array.isArray;!test()&&!test(null)&&!test(0)&&!test(Object(1))&&!test('x')&&!test(Array)&&!test(Symbol())", "true"),
        ("function f(...rest){return Array.isArray(rest)&&!Array.isArray(arguments)}f(42)", "true"),
        ("let n=0;Array.isArray([],n=42)?n:0", "42"),
        ("let a={get [Symbol.toStringTag](){throw 1}};Array.isArray(a)", "false"),
        ("let f=Array.isArray;delete Array.isArray&&Array.isArray===undefined&&f([])", "true"),
        ("let f=Array.isArray;Array.isArray=()=>42;f([])?Array.isArray(0):0", "42"),
        ("let C=Array;Array=0;[].constructor.isArray([])&&C.isArray([])", "true"),
        ("let o={__proto__:[42]};o.constructor.isArray(o)?0:o[0]", "42"),
        ("let p=[,],o={__proto__:p};Object.prototype[0]=42;o[0]", "42"),
        ("let p=[40],o={__proto__:p};o.length=-2;o[9]=1;o.length===-2&&p.length===1?o[0]+2:0", "42"),
        ("let p=[40],o={__proto__:p},n={valueOf(){throw 0}};o.length=n;o.length===n?p[0]+2:0", "42"),
        ("let p=[40],o={__proto__:p};o.length=2;let b={...o};delete o.length&&o.length===1?b.length+p[0]:0", "42"),
        ("let a=[,,42],o={__proto__:a};delete o[2]&&2 in o&&!(1 in o)?o[2]:0", "42"),
        ("let p=[0],o={__proto__:p};p[0]=42;p=0;eval('o[0]')", "42"),
        ("let p=[40],o={__proto__:p};o[0]+=(delete p[0],2);0 in p?0:o[0]", "42"),
        ("let k=Symbol(),p=[],o={__proto__:p};p[k]=40;o[k]+=2;p[k]===40?o[k]:0", "42"),
        ("let a=[40],o={__proto__:a,x:2};a[Symbol.toPrimitive]=function(){return this[0]+this.x};+o", "42"),
        ("let p=[40],o={__proto__:p,x:2};p.valueOf=function(){eval('Array.prototype.toString=function(){return this[0]+this.x}');return this};+o", "42"),
        ("let p=[],o={__proto__:p,t:Object.prototype.toString};o.t()", "[object Object]"),
        ("let o={__proto__:[],t:Object.prototype.toString};Array.prototype[Symbol.toStringTag]='Ticket';o.t()", "[object Ticket]"),
        ("let o={__proto__:[],x:42};Array.prototype.map=function(){return this.x};o.map()", "42"),
        ("let o={__proto__:[]};'map' in o&&Symbol.iterator in o&&'length' in o", "true"),
        ("let o={__proto__:Array.prototype};delete Array.prototype.constructor;o.constructor===Object", "true"),
        ("let o={__proto__:[40]};for(let i=0;i<256;i++)o={__proto__:o};'x' in o?0:o[0]+o.length+1", "42"),
        ("let p=[40];let o={__proto__:{__proto__:p}};p[1]=2;o?.[0]+o?.[1]", "42"),
        ("let p=[40];p.x=1;let a={x:2,__proto__:p};a.x+a[0]", "42"),
        ("let a=[2];a[4294967294]=40;let o={__proto__:a};o[4294967294n]+o['0']", "42"),
        ("Array.prototype.n=2;let a=[40],r=(...x)=>x;a.n===2?r(40)[0]+r().n:0", "42"),
        ("Array.prototype[1]=2;let a=[40,,];let b={...a};1 in b?0:a[0]+a[1]", "42"),
        ("Array.prototype.f=function(){return this[0]+2};let a=[40];a.label=1;a.f()", "42"),
        ("Array.prototype[3]=42;Array.prototype.length===4&&Array.prototype.constructor===Array?[][3]:0", "42"),
        ("Array.length===1&&Array.name==='Array'&&Array.constructor===Function&&Array.prototype.length===0", "true"),
        ("[].constructor(42).length", "42"),
        ("new Array().constructor===Array&&(new Array(40,2))[1]===2", "true"),
        ("let a=Array(4294967295);a.length===4294967295&&!(4294967294 in a)", "true"),
        ("let a=Array(42);a.length===42&&!(0 in a)&&!(41 in a)", "true"),
        ("let a=Array('42');a.length===1&&a[0]==='42'", "true"),
        ("Array(-0).length===0&&Array(42n)[0]===42n&&0 in Array(undefined)", "true"),
        ("let v={valueOf(){throw 1}};Array(v)[0]===v", "true"),
        ("let s=Symbol();Array(s)[0]===s", "true"),
        ("let a=Array(40,2);a[0]+a[1]", "42"),
        ("var Array;Array(42).length", "42"),
        ("let Array=0;[].constructor(42).length", "42"),
        ("let C=Array;Array=0;[].constructor===C", "true"),
        ("let C=Array;delete Array&&typeof Array==='undefined'&&[].constructor===C", "true"),
        ("let a=[];a.label=1;eval('Array.prototype.n=41');a.n+a.label", "42"),
        ("let a=[40];a.x=1;Array.prototype.y=1;let b={...a};'y' in b?0:b[0]+b.x+a.y", "42"),
        ("let a=[],p=Array.prototype;p[2]=40;a[2]+=2;a.length===3&&p[2]===40?a[2]:0", "42"),
        ("let a=[],p=Array.prototype;p[2]=42;delete a[2]&&2 in a&&a.length===0?a[2]:0", "42"),
        ("let a=[40],p=Array.prototype;p[0]=2;let n=a[0];delete a[0];a[0]+n", "42"),
        ("let a=[];a.y=1;Array.prototype.x=42;delete a.x&&'x' in a?a.x:0", "42"),
        ("let a=[];a.y=1;Array.prototype.x=40;a.x+=2;Array.prototype.x===40?a.x:0", "42"),
        ("Object.prototype.x=1;Array.prototype.x=42;let a=[];a.label=1;a.x", "42"),
        ("Object.prototype[0]=1;Array.prototype[0]=42;let a=[];a[0]", "42"),
        ("let p=Array.prototype;p[4294967294]=42;let a=[];a.length===0?a[4294967294n]:0", "42"),
        ("let a=[];a.x=40;Array.prototype.map=function(){return this.x+2};a.map()", "42"),
        ("let a=[];a.x=40;Array.prototype[Symbol.toPrimitive]=function(){return this.x+2};+a", "42"),
        ("let a=[40];a.x=2;Array.prototype.valueOf=function(){return this[0]+this.x};+a", "42"),
        ("let a=[40];a.valueOf=function(){eval('Array.prototype.toString=()=>42');return this};+a", "42"),
        ("Array.prototype[Symbol.toStringTag]='Shared';let a=[];a.f=Object.prototype.toString;a.f()", "[object Shared]"),
        ("Array.prototype.n=40;let a=[];a.x=2;with(a){n+=x}a.n", "42"),
        ("Array.prototype.n=40;let a=[];with(a){n+=(delete Array.prototype.n,2)}a.n", "42"),
        ("Array.prototype.f=function(){return this[0]};let a=[42];with(a){f()}", "42"),
        ("Array.prototype.map=42;with([]){map}", "42"),
        ("with([]){constructor(42).length}", "42"),
        ("delete Array.prototype.constructor;[].constructor===Object", "true"),
        ("let p=Array.prototype;Array.prototype=[];Array.prototype===p", "true"),
        ("let p=Array.prototype;p[1]=42;let a=[1,2];a.length=0;a[1]", "42"),
        ("let p=Array.prototype;p.tag=Object.prototype.toString;p.tag()", "[object Array]"),
        ("let a=[];a.tag=Object.prototype.toString;a.tag()", "[object Array]"),
        ("let n=0;try{Array((n=42,0.5))}catch{n}", "42"),
        ("let a=[];a[4294967295]=42;a.length===0?a[4294967295]:0", "42"),
        ("let a=[40];a['01']=2;a.length===1?a[0]+a['01']:0", "42"),
        ("let a=[40];a.x=2;a.length=0;let b={...a};'0' in b?0:b.x+40", "42"),
        ("let a=[40],k=Symbol();a[k]=2;let b={...a};b[0]+b[k]", "42"),
        ("function f(...a){a.other=2;return a[0]+a.other}f(40)", "42"),
        ("let a=[40];a.f=function(){return this[0]+2};a.f()", "42"),
        ("let a=[];a[-0]=40;a['-0']=2;a.length===1?a[0]+a['-0']:0", "42"),
        ("let a=[];a['00']=1;a['1e0']=1;a['1.0']=40;a.length+a['00']+a['1e0']+a['1.0']", "42"),
        ("let a=[];a[-1]=40;a[1.5]=2;a.length+a['-1']+a['1.5']", "42"),
        ("let a=[];a[NaN]=40;a[Infinity]=2;a.NaN+a.Infinity+a.length", "42"),
        ("let a=[];a[null]=40;a[false]=1;a[undefined]=1;a.null+a.false+a.undefined", "42"),
        ("let a=[];a[4294967295n]=2;a[4294967294n]=40;a.length===4294967295?"
         "a[4294967295]+a[4294967294]:0", "42"),
        ("let a=[];a['4294967295']=42;a[4294967294]=0;a.length=0;"
         "4294967294 in a?0:a[4294967295n]", "42"),
        ("let a=[];a[-1n]=42;a[-1]", "42"),
        ("let a=[],k=Symbol('x');a[k]=42;a[Symbol('x')]=1;let b={...a};"
         "delete a[k]&&!(k in a)&&k in b?b[k]:0", "42"),
        ("let a=[];a.x=undefined;let b={...a};delete a.x;!('x' in a)&&'x' in b&&b.x===undefined", "true"),
        ("let a=[];a.x=40;a[2]=1;delete a[2];a.length=0;a.x+=2;a?.x", "42"),
        ("let a=[];a.x=42;a.x||=missing;a.x??=missing;delete a.x;a.x??=42", "42"),
        ("let a=[];a.self=a;let b={...a};b.self===a&&a.self===a", "true"),
        ("let a=[];a.map=function(){return this===a?42:0};a.map()", "42"),
        ("let a=[];a[Symbol.toStringTag]='Named';a.tag=Object.prototype.toString;a.tag()", "[object Named]"),
        ("let a=[42];Object.prototype.valueOf=function(){return this[0]};+a", "42"),
        ("let a=[42];Object.prototype[Symbol.toPrimitive]=function(){return this[0]};+a", "42"),
        ("let a=[42];Object.prototype.valueOf=function(){this.toString=()=>42;return this};+a", "42"),
        ("let a=[42];a.valueOf=function(){return this[0]};+a", "42"),
        ("let a=[42];a.toString=function(){return this[0]};''+a", "42"),
        ("let a=[42],k=[];k[Symbol.toPrimitive]=function(h){return h==='string'?'x':'y'};a[k]=a[0];a.x", "42"),
        ("let a=[],n=0,k={toString(){n++;return 'x'}};a.x=40;a[k]+=(delete a.x,1);a.x+n", "42"),
        ("let a=[],n=0,k={toString(){throw ++n}};try{a[k]=(n=41)}catch(e){e}", "42"),
        ("let a=[];Object.prototype.z=40;a.x=2;delete a.z&&'z' in a&&!('z' in {__proto__:null,...a})?a.z+a.x:0", "42"),
        ("let a=[,];Object.prototype[0]=40;let b={__proto__:null,...a};a[0]+=2;!(0 in b)&&0 in a?a[0]:0", "42"),
        ("let a=[40];Object.prototype[0]=2;let x=a[0];delete a[0];0 in a?x+a[0]:0", "42"),
        ("let a=[];Object.prototype[7]=1;a[4]=42;4 in a&&a.length===5?a[4]:0", "42"),
        ("let a=[];a.x=40;with(a){x+=2}a.x", "42"),
        ("let a=[];Object.prototype.x=40;with(a){x+=2}a.x", "42"),
        ("let a=[];a.x=41;let f;with(a){f=()=>++x}f()", "42"),
        ("let a=[];a.x=40;with(a){x+=(delete x,eval('2'))}a.x", "42"),
        ("let a=[];a.x=40;with(a){eval('x+=2')}a.x", "42"),
        # The saved environment survives deletion on the right side.
        ("let a=[],x=8;a.x=40;with(a){x+=(delete a.x,2)}x===8?a.x:0", "42"),
        ("let a=[],x=7;a.x=40;with(a){try{(function(){'use strict';x+=(delete a.x,2)})();0}"
         "catch(e){'x' in a?0:x+35}}", "42"),
        ("let a=[],x=7;a.x=40;with(a){try{eval(\"'use strict';x+=(delete a.x,2)\");0}"
         "catch(e){'x' in a?0:x+35}}", "42"),
        ("let a=[];Object.prototype.x=1;a.x=40;with(a){(function(){'use strict';x+=(delete a.x,2)})()}a.x", "42"),
        ("let a=[40];a.f=function(){return this[0]+2};with(a){f()}", "42"),
        ("let a=[],x=42;a.x=1;with(a){delete x;x}", "42"),
        ("let a=[],at=42;a.at=0;with(a){at}", "42"),
        ("let a=[];a.x=41n;with(a){++x}a.x===42n", "true"),
        ("let a=[];a.map=42;with(a){map}", "42"),
        ("([,42])[1]", "42"),
        ("let a=[,undefined,];a.length===2&&!(0 in a)&&1 in a?42:0", "42"),
        ("let a=[1,2,3];a.length=1;a.length=3;2 in a?0:42", "42"),
        ("let a=[];a[4294967294]=42;a.length===4294967295?a[4294967294]:0", "42"),
        ("[]", "[Array]"),
        ("[].length", "0"),
        ("[,].length", "1"),
        ("[,,].length", "2"),
        ("[42,].length", "1"),
        ("[42,,].length", "2"),
        ("[,,42,,].length", "4"),
        ("[,][0]", "undefined"),
        ("let a=[,,];a[0]=undefined;0 in a&&!(1 in a)&&a.length===2", "true"),
        ("let a=[,42];delete a[1]&&!(1 in a)&&a.length===2", "true"),
        ("let a=[,,42];delete a.length", "false"),
        ("let a=[1];try{a.length=0.5}catch{}a[0]+a.length", "2"),
        ("let a=[42];a.length={valueOf(){return 1}};a[0]", "42"),
        ("let a=[,42];let b={...a};0 in b||'length' in b?0:b[1]", "42"),
        ("let a=[,undefined];let b={...a};0 in b||!(1 in b)?0:42", "42"),
        ("let a=[];a[0]=a;a[0]===a", "true"),
        ("let Array=()=>0;let f=()=>[];f()!==f()", "true"),
        ("let n=0,a=[++n,,++n,++n];a[0]*100+a[2]*10+a[3]", "123"),
        ("[1+2,[,40],{a:[2]}][1][1]+[,,{x:2}][2].x", "42"),
        ("let a=[40, function(){return this[0]+2}];a[1]()", "42"),
        ("function f(x=[,42]){return x[1]}f()", "42"),
        ("function f(x,y){return x[1]+y[0]}f([,40],[2])", "42"),
        ("let f=x=>[,x];let a=f(42);f(0)[1]=1;a[1]", "42"),
        ("let a=[(()=>[42])(),,[,]];a[0][0]+a[2].length-1", "42"),
        ("let a=[true?[40]:[],null?.x,0||2];a[0][0]+a[2]", "42"),
        ("let t={};t.x=[,t.y=40,2];t.x[1]+t.x[2]", "42"),
        ("let k=[{[40+2]:42}];k[0][42]", "42"),
        ("let a={get x(){return [,42]}};[a.x][0][1]", "42"),
        ("let a;let b=[,(a=[42]),,a[0]];b[1]===a?b[3]:0", "42"),
        ("let a=[42],n=0;try{a=[++n,missing,++n]}catch{}a[0]+n-1", "42"),
        ("let n=0;try{[n++,{get x(){throw 41}}.x,n++]}catch(e){n+e}", "42"),
        ("let a=[{x:40},,eval('[,2]')];a[0].x+a[2][1]", "42"),
        ("let a=[,,42];let b=eval('[,a]');b[1][2]", "42"),
        ("let a=[0];try{a=[,eval('throw 42')]}catch(e){e+a[0]}", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], (expected + "\n").encode(), stats={})
    # A long run of holes costs no additional guest storage or runtime
    # instructions. Initializing a dense array also reserves just once.
    for source in ("[]", "[42]", "[1,2]"):
        stats = check(["--gc-stress", "--stats", "-p", source], b"[Array]\n",
                      stats={"requests": 1, "collections": 1})
        prefix = "[" + "," * 16384
        check(["--gc-stress", "--stats", "-p", prefix + source[1:]], b"[Array]\n", stats=stats)
    dense = ",".join(map(str, range(4096)))
    check(["--gc-stress", "--stats", "-p", f"[{dense}][4095]"], b"4095\n", stats={"requests": 1})
    for size in ("-1", "0.5", "NaN", "Infinity", "4294967296"):
        fail(f"Array({size})", 6, "invalid array length", 1, "RangeError")
        fail(f"new Array({size})", 1, "invalid array length", 1, "RangeError")
    fail("new Array.isArray([])", 1, "value is not a constructor", 1, "TypeError")
    fail("({__proto__:[]}).map", 17, "unsupported array prototype property", 4, "Unsupported")
    fail("Array.prototype.map", 16, "unsupported array prototype property", 4, "Unsupported")
    fail("[1 2]", 4, "expected ']'")
    fail("([,x]=a)", 7, "name is not defined", 1, "ReferenceError")
    check(["-p", "let x,a=[1,42];([,x]=a);x"], b"42\n")
    check(["--check", "-"], data=b"([,])=>0")
    check(["-p", "(([,])=>42)([1,2])"], b"42\n")
    fail("(([,])=>42)(null)", 3, "value is not iterable", 1, "TypeError")
    fail("[,missing]", 3, "name is not defined", 1, "ReferenceError")
    for source in ("null", "undefined", "42", "({})", "()=>0", "{[Symbol.iterator]:0}"):
        fail("[..." + source + "]", 2, "value is not iterable", 1, "TypeError")
    fail("[...{[Symbol.iterator](){return 42}}]", 2, "iterator is not an object", 1, "TypeError")
    fail("[...{[Symbol.iterator](){return {next:0}}}]", 2, "iterator next is not callable", 1, "TypeError")
    fail("[...{[Symbol.iterator](){return {next(){return null}}}}]", 2,
         "iterator result is not an object", 1, "TypeError")
    fail("[...{[Symbol.iterator](){return 'x'}}]", 2, "iterator is not an object", 1, "TypeError")
    # The step result need never allocate after this point. A suspended
    # spread must still make finite progress against the work budget.
    endless = "let i={next(){return this},[Symbol.iterator](){return this}};[...i]"
    for flags in ([], ["--gc-stress"]):
        check(["--work-limit", "4096", "--stats", *flags, "-p", endless], code=6, stats={},
              error=f"<eval>:1:{endless.index('...')+1}: LimitError: work limit exceeded\n".encode())
    fail("console.log(1);[,...0]", 18, "value is not iterable", 1, "TypeError", b"1\n")
    fail("let a=[];a.x=1;delete a.x;a.x()", 30, "value is not callable", 1, "TypeError")
    fail("let a=[];a.x=1;+a", 16, "unsupported object conversion", 4, "Unsupported")
    fail("let a=[];a[Symbol.unscopables]={};with(a){length}", 43, "unsupported with unscopables", 4, "Unsupported")
    fail("let a=[],x=42;a.x=40;with(a){(function(){'use strict';x+=(delete a.x,2)})()}",
         56, "name is not defined", 1, "ReferenceError")
    fail("let a=[];a.map", 11, "unsupported array prototype property", 4, "Unsupported")

    demo = Path("examples/routes.js").resolve()
    expected = (b"Market -> Pier -> Orchard = 3\n"
                b"Market -> Pier = 3\n"
                b"Market -> Pier -> Orchard -> Museum = 5\n"
                b"Island is unreachable\n")
    for flags in ([], ["--gc-stress"]):
        check(["--stats", *flags, demo], expected, stats={})
