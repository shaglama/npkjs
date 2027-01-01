"""Array and String iterator identities, live cursors and resumable reads."""


def check_iterators(check, fail):
    for source, expected in (
        ("let i='🌍x'[Symbol.iterator]();i.next().value==='🌍'&&i.next().value==='x'&&i.next().done", "true"),
        ("let m='x'[Symbol.iterator],a={m,toString(){return '42'}};let i=a.m();+(i.next().value+i.next().value)", "42"),
        ("let m=''[Symbol.iterator],i='a'[Symbol.iterator]();m.length===0&&m.name==='[Symbol.iterator]'"
         "&&m.constructor===Function&&i.next.name==='next'&&i.next.length===0&&i.next.constructor===Function", "true"),
        ("let k=Symbol.iterator,i='a'[k](),j=[].values();i[k]===j[k]&&i[k]()===i&&i.next!==j.next", "true"),
        ("let j=[].entries(),i='x'[Symbol.iterator]();i[Symbol.iterator]===j[Symbol.iterator]", "true"),
        ("let a='x'[Symbol.iterator](),b=Object('x')[Symbol.iterator]();a!==b&&a.next===b.next"
         "&&a.next().value===b.next().value&&a.toString()==='[object String Iterator]'", "true"),
        ("let i=''[Symbol.iterator](),a=i.next(),b=i.next();a!==b&&a.done&&b.done&&'value' in a&&b.value===undefined", "true"),
        ("let i='x'[Symbol.iterator](),v=i.next(),d=i.next();let a={...v},b={...d};"
         "a.value==='x'&&!a.done&&b.done&&'value' in b&&b.value===undefined", "true"),
        ("let i='ab'[Symbol.iterator]();i.next();let a=[...i];a.length===1&&a[0]==='b'&&i.next().done", "true"),
        ("let i='42'[Symbol.iterator]();i.x=1;delete i.x;+(i.next().value+i.next().value)", "42"),
        (r"let s='\ud800\ud800\udc00\udfff',a=[...s];a.length===3&&a[0]===s[0]"
         r"&&a[1]==='\ud800\udc00'&&a[2]===s[3]", "true"),
        (r"let a=[...'\udc00\ud800'];a.length===2&&a[0]==='\udc00'&&a[1]==='\ud800'", "true"),
        (r"let s='\ud800'+'\udc00';[...s].length===1&&[...s][0]===s", "true"),
        (r"let a=[...'a\u0301\0🌍'];a.length===4&&a[2]==='\0'&&a[3].length===2", "true"),
        ("let k=Symbol.iterator,p=''.constructor.prototype;p[k]=function(){'use strict';"
         "return [this==='x'?42:0].values()};[...'x'][0]", "42"),
        ("let k=Symbol.iterator,m=''[k],p=''.constructor.prototype;delete p[k];"
         "let o={m,toString(){return '4'}};try{[...'x']}catch{+o.m().next().value+38}", "42"),
        ("let k=Symbol.iterator;let a=Object('x');a[k]=()=>[42].values();[...a][0]", "42"),
        ("let k=Symbol.iterator;Array.prototype[k]=0;[...Object('🌍')][0]==='🌍'", "true"),
        ("let k=Symbol.iterator,o={[k]:''[k],get toString(){return function(){return this.x}},x:'42'};"
         "let i=o[k]();o.x='00';let a=[...i];+(a[0]+a[1])", "42"),
        ("let k=Symbol.iterator,n=0,o={[k]:''[k],[Symbol.toPrimitive](h){++n;return h==='string'?42:0}};"
         "let a=[...o];n===1?+(a[0]+a[1]):0", "42"),
        ("let x={[Symbol.iterator]:''[Symbol.iterator],toString(){return eval(\"'🌍42'\")}};"
         "let a=[...x];+(a[1]+a[2])", "42"),
        ("let k=Symbol.iterator,o={[k]:''[k],toString(){return {}},valueOf(){return [...'42'][0]}};[...o][0]", "4"),
        ("let k=Symbol.iterator,o={[k]:''[k],get [Symbol.toPrimitive](){throw 42}};try{[...o]}catch(e){e}", "42"),
        ("let k=Symbol.iterator,o={[k]:''[k],toString(){return Symbol()}};try{[...o]}catch{42}", "42"),
        ("let k=Symbol.iterator,o={[k]:''[k],toString(){'use strict';return [42].values().next()},valueOf(){return '42'}};"
         "let a=[...o];+(a[0]+a[1])", "42"),
        ("let k=Symbol.iterator,o={[k]:''[k],toString(){'use strict';return Function({toString(){return 'return 1'}})},"
         "valueOf(){return '42'}};let a=[...o];+(a[0]+a[1])", "42"),
        ("let i='12'[Symbol.iterator]();i.valueOf=i.next;+i;i.next().value", "2"),
        ("let k=Symbol.iterator,p=(42).constructor.prototype;p[k]=''[k];let a=[...42];+(a[0]+a[1])", "42"),
        ("let i='x'[Symbol.iterator](),o={__proto__:i};try{o.next()}catch{i.next().value}", "x"),
        ("let i='x'[Symbol.iterator](),j=[].values();i.next();i.next();j.next();i.f=j.next;j.f=i.next;"
         "let n=0;try{i.f()}catch{n++}try{j.f()}catch{n++}n", "2"),
        ("[].values===[1][Symbol.iterator]&&[].values===Array.prototype.values", "true"),
        ("let i=[].entries(),j=[].keys();i!==j&&i.next===j.next&&i.next===[].values().next", "true"),
        ("let i=[].values();i[Symbol.iterator]()===i&&i[Symbol.iterator]===([].keys())[Symbol.iterator]", "true"),
        ("let f=[].values()[Symbol.iterator],o={f};o.f()===o&&f()===undefined", "true"),
        ("let i=[].values();i.toString()", "[object Array Iterator]"),
        ("let f=[].values;f.name==='values'&&f.length===0&&f.constructor===Function", "true"),
        ("let i=[].keys(),f=i[Symbol.iterator];i.next.name==='next'&&f.name==='[Symbol.iterator]'&&f.length===0", "true"),
        ("let a=[40],it=a.values();let x=it.next().value;a[1]=2;x+it.next().value", "42"),
        ("let a=[40],it=a[Symbol.iterator]();let x=it.next().value;a.length=0;let done=it.next().done;"
         "a[0]=1;done&&it.next().done?x+2:0", "42"),
        ("let a=[40,2],i=a.values(),j=a.values();i.next();i.next().value+j.next().value", "42"),
        ("let i=[,42].values(),r=i.next();!r.done&&'value' in r&&r.value===undefined?i.next().value:0", "42"),
        ("let a=[1,3,2],i=a.values();i.next();delete a[1];a[2]=42;i.next().value===undefined?i.next().value:0", "42"),
        ("let i=[,2].values();Array.prototype[0]=40;let x=i.next().value;delete Array.prototype[0];x+i.next().value", "42"),
        ("let a=[,2],i=a.values();Object.prototype[0]=40;i.next().value+i.next().value", "42"),
        ("let i=Array(4294967295).keys();i.next().value===0&&i.next().value===1", "true"),
        ("let i=[,41].entries(),a=i.next().value,b=i.next().value;a!==b&&Array.isArray(a)&&a.length===2"
         "&&a[0]===0&&1 in a&&a[1]===undefined&&i.next().done?b[0]+b[1]:0", "42"),
        # ECMA-262 `23.1.5.2.1 steps 5 and 10. Node 22.22.1 calls the
        # length getter again on an exhausted non-array source.
        ("let n=0,i={get length(){if(n++)throw 1;return 0},v:[].values}.v();i.next().done&&i.next().done&&n===1", "true"),
        ("let i=[].values(),r=i.next(),s=i.next(),o={...s};r!==s&&r.done&&o.done&&'value' in o&&o.value===undefined", "true"),
        ("let r=[42].values().next();r.done=1;let x=r.value;delete r.value&&r.done&& !('value' in r)?x:0", "42"),
        ("let i=[42].values();i.x=1;let c={...i};delete i.x&&c.x===1&&!('next' in c)&&!('source' in c)?i.next().value:0", "42"),
        ("let i=[42].values();i.next=0;delete i.next;i.next().value", "42"),
        ("let a=[42],p=Array.prototype;delete p.values&& !('values' in a)?a[Symbol.iterator]().next().value:0", "42"),
        ("let a=[42],p=Array.prototype;delete p[Symbol.iterator]&& !(Symbol.iterator in a)?a.values().next().value:0", "42"),
        ("let a=[42],p=Array.prototype;p.values=0;let i=a[Symbol.iterator]();Array=0;i.next().value", "42"),
        ("let i=eval('[42].values()');eval('i.next().value')", "42"),
        ("let values=42,keys=0;with([1]){values+keys}", "42"),
        ("let a={__proto__:[40,0],1:2},i=a.values();i.next().value+i.next().value", "42"),
        ("let a={length:'1.9',0:42,v:[].values},i=a.v(),r=i.next();i.next().done?r.value:0", "42"),
        ("let a={length:Infinity,0:42,v:[].values};a.v().next().value", "42"),
        ("let a={length:-1,0:42,v:[].values},i=a.v(),r=i.next();a.length=1;r.done&&i.next().done", "true"),
        ("let n=0,a={get length(){return ++n},get 0(){return 40},1:2,v:[].values},i=a.v();"
         "n===0?i.next().value+i.next().value:0", "42"),
        ("let a={get length(){return {valueOf(){return eval('1')}}},get 0(){return eval('42')},v:[].values};"
         "a.v().next().value", "42"),
        ("let i={length:1,get 0(){throw 1},v:[].keys}.v();i.next().value", "0"),
        ("let p={get 0(){this.length=1;return this.x}},o={__proto__:p,length:2,x:42,v:[].values},i=o.v();"
         "let v=i.next().value;i.next().done&&o.length===1?v:0", "42"),
        ("let i={length:2,get 0(){return i.next().value+2},1:40,v:[].values}.v();let x=i.next().value;i.next().done?x:0", "42"),
        ("let i={length:2,get 0(){throw 40},1:2,v:[].values}.v();try{i.next()}catch(e){e+i.next().value}", "42"),
        ("let n=0,i={get length(){if(!n++)throw 2;return 1},0:40,v:[].values}.v();try{i.next()}catch(e){e+i.next().value}", "42"),
        ("let o={length:1n,0:42,v:[].values},i=o.v();try{i.next()}catch{o.length=1;i.next().value}", "42"),
        ("let i={length:1,get 0(){'use strict';return [42].values().next()},v:[].values}.v();i.next().value.value", "42"),
        ("let i={length:1,get 0(){'use strict';return Function({toString(){return 'return 42'}})},v:[].values}.v();"
         "i.next().value()", "42"),
        ("let i={length:1,get 0(){return 42},v:[].values}.v(),o={get x(){return i.next().value}};({...o}).x", "42"),
        ("let i=[42].values(),a={valueOf(){return i.next().value}};+a", "42"),
        # The native next call can itself be a conversion hook. A nonprimitive
        # result must resume the outer conversion with its second candidate.
        ("let i=[1,42].values();i.valueOf=i.next;+i;i.next().value", "42"),
        ("let i=[40].values();i.toString=i.next;i.valueOf=()=>i.next().done?'return 42':'return 0';"
         "let x={length:1,get 0(){'use strict';return Function(i)},m:[].values};x.m().next().value()", "42"),
        ("let a=[40],i=a.values(),n=0;let x=i.next((a[1]=2,++n));n===1?x.value+i.next().value:0", "42"),
        ("let a={get [Symbol.toStringTag](){return ['42'].values().next().value}};a.toString()", "[object 42]"),
        ("let S=''.constructor.prototype;S.v=[].values;let i='ab'.v();i.next().value+i.next().value", "ab"),
        ("let i=[42].values(),o={__proto__:i};try{o.next()}catch{i.next().value}", "42"),
        ("let i=[42].values(),o={next:i.next,[Symbol.toStringTag]:'Array Iterator'};try{o.next()}catch{i.next().value}", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], (expected + "\n").encode(), stats={})
    fail("let m='x'[Symbol.iterator];m()", 29, "cannot iterate null or undefined", 1, "TypeError")
    fail("let n=''[Symbol.iterator]().next;n()", 35, "incompatible String Iterator receiver", 1, "TypeError")
    fail("let i=[].values();i.n=''[Symbol.iterator]().next;i.n()", 53, "incompatible String Iterator receiver", 1, "TypeError")
    fail("let f=[].values;f()", 18, "cannot iterate null or undefined", 1, "TypeError")
    fail("let f=[].values().next;f()", 25, "incompatible Array Iterator receiver", 1, "TypeError")
    fail("({next:[].keys().next}).next()", 29, "incompatible Array Iterator receiver", 1, "TypeError")
    fail("let a={length:1n,v:[].values};a.v().next()", 41, "cannot convert array length to Number", 1, "TypeError")
    for target in ("Array.prototype.values", "Array.prototype.entries", "([].keys().next)", "([].values()[Symbol.iterator])",
                   "(''[Symbol.iterator])", "(''[Symbol.iterator]().next)"):
        fail(f"new {target}()", 1, "value is not a constructor", 1, "TypeError")
