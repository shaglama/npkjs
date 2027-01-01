"""Own key order, enumerable reads and writes through Object.assign."""


def check_enumeration(check, fail):
    for source in (
        # Ordered keys, symbols and dense output.
        "let s=Symbol(),o={[s]:0,b:1,10:2,2:3,a:4};let k=Reflect.ownKeys(o);k.length===5&&k[0]==='2'&&"
        "k[1]==='10'&&k[2]==='b'&&k[3]==='a'&&k[4]===s?42:0",
        "let s=Symbol(),o=Object.create({a:0});o[s]=0;Object.defineProperty(o,'x',{value:42});"
        "let k=Object.getOwnPropertyNames(o);k.length===1?o[k[0]]:0",
        "let a=Symbol(),b=Symbol(),o={[a]:0,x:2,[b]:40};delete o[a];o[a]=2;"
        "let k=Object.getOwnPropertySymbols(o);k.length===2&&k[0]===b&&k[1]===a?o[b]+o[a]:0",
        "let o={x:0,y:42,z:2};delete o.x;o.x=3;let k=Object.keys(o);k.length===3&&k[2]==='x'?o[k[0]]:0",
        "let a=[,42];a.x=1;let k=Reflect.ownKeys(a);k.length===3&&k[0]==='1'&&k[1]==='length'&&k[2]==='x'?"
        "a[k[0]]:0",
        "let f=function(a,b){}.bind(null,0);f.x=42;let k=Object.getOwnPropertyNames(f);k.length===3&&"
        "k[0]==='length'&&k[1]==='name'?f[k[2]]:0",
        "function f(x){x=42;let k=Reflect.ownKeys(arguments);return k.length===4&&k[0]==='0'&&k[1]==='length'&&"
        "k[2]==='callee'&&k[3]===Symbol.iterator?arguments[k[0]]:0}f(0)",
        "let k=Object.getOwnPropertyNames('xy');k.length===3&&k[0]==='0'&&k[1]==='1'&&k[2]==='length'?42:0",
        "let o={get x(){throw 0},[Symbol()]:1};let k=Object.keys(o);k.length===1&&k[0]==='x'?42:0",
        "let r=Reflect;r.set;r.extra=0;delete r.get;r.get=0;let k=Reflect.ownKeys(r);k[0]==='apply'&&"
        "k[1]==='construct'&&k[2]==='defineProperty'&&k[3]==='deleteProperty'&&"
        "k[k.length-3]==='extra'&&k[k.length-2]==='get'&&"
        "k[k.length-1]===Symbol.toStringTag?42:0",
        "let r=Reflect,f=r.ownKeys.bind(null,{x:42});delete r.ownKeys;f()[0]==='x'&&!Object.hasOwn(r,'ownKeys')?"
        "42:0",
        # Recheck each descriptor after the previous getter.
        "let n=0,o={get x(){delete this.y;this.z=0;return ++n},y:2};let a=Object.values(o);a.length===1&&n===1?"
        "a[0]+41:0",
        "let o={get x(){Object.defineProperty(this,'y',{enumerable:true});return 40}};Object.defineProperty(o,"
        "'y',{configurable:true,value:2});let a=Object.entries(o);a.length===2&&a[1][0]==='y'?a[0][1]+a[1][1]:0",
        "let o={get x(){delete this.y;this.y=2;return 40},y:0,[Symbol()]:10};let a=Object.values(o);"
        "a.length===2?a[0]+a[1]:0",
        "let o={get x(){return eval('this.n+2')},n:40},a=Object.entries(o);Array.isArray(a)&&"
        "Array.isArray(a[0])&&a[0][0]==='x'?a[0][1]:0",
        "let s='a💡',a=Object.entries(s);a.length===3&&a[2][0]==='2'&&a[1][1]+a[2][1]==='💡'?42:0",
        "let n=0;try{Object.values({get x(){n++;throw 41},get y(){n++}})}catch(e){n+e}",
        "let a=[,40];a.x=2;let o=Object.create({y:1});o.a=a;let v=Object.values(o);v.length===1?v[0][1]+v[0].x:0",
        # Assign uses setters and keeps earlier writes on failure.
        "let o={};Object.assign(o,null,{x:40},undefined,{y:2})===o?o.x+o.y:0",
        "let k=Symbol(),o={};let p={a:0,[k]:40};Object.defineProperty(p,'x',{value:0});Object.assign(o,p,{a:2});"
        "!('x' in o)?o[k]+o.a:0",
        "let p={set x(v){this.n=v+2}},o=Object.create(p);Object.assign(o,{x:40});!Object.hasOwn(o,'x')?o.n:0",
        "let p={get x(){delete this.y;this.z=0;return 42},y:1},o=Object.assign({},p);!('y' in o)&&!('z' in o)?"
        "o.x:0",
        "let p={x:40,y:0},o={set x(v){p.y=2;this.n=v}};Object.assign(o,p);o.n+o.y",
        "let o=Object.defineProperty({},'y',{value:2});try{Object.assign(o,{x:40,y:0,z:3})}catch{!('z' in o)?"
        "o.x+o.y:0}",
        "let o={};try{Object.assign(o,{x:42,get y(){throw 1},z:2})}catch(e){e===1&&!('z' in o)?o.x:0}",
        "let k=Symbol(),s='',o={set [k] (v){s+='s'},set b(v){s+='b'},set 1(v){s+='1'}};Object.assign(o,{[k]:0,"
        "b:1,1:2});s==='1bs'?42:0",
        "let o=Object.assign(1,'ab',{n:40});o[0]==='a'&&o[1]==='b'?o.n+2:0",
        "let s=Object.assign.bind(null,{});delete Object.assign;s({get x(){return eval('42')}}).x",
        # Hidden and sparse properties and the array index boundary.
        "let o=Object.create(null);Object.defineProperty(o,'x',{value:42});let k=Object.getOwnPropertyNames(o);"
        "k.length===1&&!Object.keys(o).length?o[k[0]]:0",
        "let k=Symbol(),o={[k]:1};Object.defineProperty(o,k,{enumerable:false});"
        "let a=Object.getOwnPropertySymbols(o);Object.values(o).length===0&&a.length===1&&a[0]===k?42:0",
        "let o={a:1};let a=Object.keys(o),b=Object.keys(o);a[0]='b';Array.isArray(b)&&b[0]==='a'&&a!==b&&"
        "o.a===1?42:0",
        "let o={x:42},a=Object.entries(o),b=Object.entries(o);a[0][1]=1;b[0]!==a[0]&&o.x===42?b[0][1]:0",
        "let k=Object.getOwnPropertyNames({b:1,4294967295:0,4294967294:0,'01':0,0:0});k[0]==='0'&&"
        "k[1]==='4294967294'&&k[2]==='b'&&k[3]==='4294967295'&&k[4]==='01'?42:0",
        "let a=[];a[4294967294]=42;let k=Object.keys(a);k.length===1&&k[0]==='4294967294'?a[k[0]]:0",
        "let a=[];a.length=4294967295;let k=Reflect.ownKeys(a);k.length===1&&k[0]==='length'&&"
        "Object.values(a).length===0?42:0",
        "let a=[1,2];Object.defineProperty(a,0,{enumerable:false});let k=Object.keys(a);k.length===1&&"
        "k[0]==='1'&&Object.getOwnPropertyNames(a).length===3?42:0",
        "let a=[,42];Array.prototype[0]=0;let v=Object.values(a);delete Array.prototype[0];v.length===1?v[0]:0",
        "let a=[];Object.defineProperty(Array.prototype,0,{set(){throw 0},configurable:true});"
        "let v=Object.entries({x:42});delete Array.prototype[0];v[0][1]",
        # String units, arguments and functions.
        "let o=Object('a');o.z=42;let k=Reflect.ownKeys(o);k[0]==='0'&&k[1]==='length'&&k[2]==='z'?"
        "Object.values(o)[1]:0",
        "let a=Object.keys('ab'),b=Object.values('ab');a.length===2&&a[1]==='1'&&b[0]==='a'&&b[1]==='b'?42:0",
        "!Object.entries(1n).length&&!Object.values(Symbol()).length&&!Object.getOwnPropertyNames(true).length&&"
        "!Object.getOwnPropertySymbols('x').length?42:0",
        "function f(a){'use strict';let k=Object.getOwnPropertyNames(arguments);return k.length===3&&"
        "k[2]==='callee'&&Object.keys(arguments).length===1?Object.values(arguments)[0]:0}f(42)",
        "function f(x){let a=arguments;a.z=1;delete a.length;a.length=9;let k=Reflect.ownKeys(a);"
        "return k[1]==='callee'&&k[2]==='z'&&k[3]==='length'&&k[4]===Symbol.iterator?42:0}f(0)",
        "function f(x){let a=arguments;Object.defineProperty(a,1,{get(){x=42;return 0},enumerable:true});"
        "let b=Object.entries(a);return b[0][1]+x}f(0)",
        "function f(){}let a=Object.getOwnPropertyNames(f);a[0]==='length'&&a[1]==='name'&&"
        "a[a.length-1]==='prototype'?42:0",
        "let f=()=>0;f.z=42;delete f.name;Object.defineProperty(f,'name',{value:0});let k=Reflect.ownKeys(f);"
        "k[0]==='length'&&k[1]==='z'&&k[2]==='name'?f[k[1]]:0",
        # Deferred methods keep their positions until deleted.
        "let p=Function.prototype;p.call;p.z=0;delete p.bind;p.bind=42;let a=Reflect.ownKeys(p);a[5]==='apply'&&"
        "a[6]==='call'&&a[8]==='z'&&a[9]==='bind'&&a[10]===Symbol.hasInstance?p.bind:0",
        "let p=Function.prototype,a=Object.getOwnPropertySymbols(p);a.length===1&&a[0]===Symbol.hasInstance?42:0",
        "let p=Function.prototype;p.x=42;Object.keys(p).length===1?Object.entries(p)[0][1]:0",
        "let c=Object;c.values;c.keys;c.x=1;delete c.assign;c.assign=42;let a=c.getOwnPropertyNames(c);"
        "a[0]==='length'&&a[3]==='getOwnPropertyDescriptor'&&a[a.length-2]==='x'?c[a[a.length-1]]:0",
        "let r=Reflect;delete r.setPrototypeOf;r.a=0;r.setPrototypeOf=42;let a=Object.getOwnPropertyNames(r);"
        "a[a.length-2]==='a'&&a[a.length-1]==='setPrototypeOf'&&"
        "Object.getOwnPropertyNames(Object)[0]==='length'?42:0",
        "let r=Reflect;delete this.Reflect;this.last=1;this.Reflect=r;let a=Object.getOwnPropertyNames(this);"
        "a[a.length-1]==='Reflect'&&Object.getOwnPropertyNames(Object)[1]==='name'?42:0",
        "let p=Object.prototype;p.x=42;let k=Object.keys(p);k.length===1?p[k[0]]:0",
        "let a=Object.getOwnPropertyNames(Reflect),s=Object.getOwnPropertySymbols(Reflect);"
        "a[0]==='apply'&&a[1]==='construct'&&a[2]==='defineProperty'&&s.length===1&&s[0]===Symbol.toStringTag?42:0",
        # Snapshots, nested builders and abrupt completion.
        "let o={get x(){throw 0},[Symbol()]:1};Reflect.ownKeys(o).length===2&&"
        "Object.getOwnPropertyNames(o)[0]==='x'&&Object.getOwnPropertySymbols(o).length===1?42:0",
        "let n=0,o={get x(){Object.defineProperty(this,'y',{enumerable:false});return 42},get y(){n++;throw 1}};"
        "let v=Object.values(o);!n&&v.length===1?v[0]:0",
        "let o={get x(){delete this.y;return 42},y:0};Object.setPrototypeOf(o,{get y(){throw 0}});"
        "let a=Object.entries(o);a.length===1?a[0][1]:0",
        "let p={x:40,get y(){return this.x+2}},o=Object.create(p);o.z=42;Object.values(o).length===1?"
        "Object.entries(o)[0][1]:0",
        "let o={get x(){return Object.entries({y:{n:40}})},get z(){return eval('2')}};let a=Object.values(o);"
        "a[0][0][1].n+a[1]",
        "let o={get x(){try{Object.entries({get y(){throw 1}})}catch(e){return e+41}}};Object.values(o)[0]",
        "let o={get x(){return [...[40,2]]}};let a=[...Object.values(o)];a[0][0]+a[0][1]",
        "let a=[40,1,2];Object.defineProperty(a,0,{get(){this.length=1;return 42}});let v=Object.values(a);"
        "v.length===1?v[0]:0",
        "let n=0,o={get [Symbol()](){n++;throw 0},z:42};let a=Object.entries(o);!n&&a.length===1?a[0][1]:0",
        "let o={},k=Symbol();Object.defineProperty(o,k,{get(){throw 0}});Object.assign(o,{x:42});"
        "Object.assign({},o).x",
        "let o={};Object.defineProperty(o,'x',{get(){throw 1}});let v=Object.values(o);!v.length&&"
        "Object.assign({},o).x===undefined?42:0",
        "let a=Object.entries({set x(v){throw 0}});a.length===1&&a[0][0]==='x'&&a[0][1]===undefined?42:0",
        # Boxing, source order, inherited setters and partial writes.
        "let o={x:42};Object.assign(o)===o&&Object.assign(o,null,undefined)===o?o.x:0",
        "let o=Object.assign({},'abc',null,'xy');o[0]==='x'&&o[1]==='y'&&o[2]==='c'?42:0",
        "let o=Object.assign(Object.create(null),{['__proto__']:42});Object.getPrototypeOf(o)===null?o.__proto__:0",
        "let a={get x(){b.y=2;return 40}},b={},r=Object.assign({},a,b);r.x+r.y",
        "let p={get x(){this.y=2;return 40}},o=Object.assign({},p,p);o.x+o.y",
        "let p={x:1},o=Object.assign({},p,{x:42});Object.keys(o).length===1?o.x:0",
        "let p={x:40,y:2},o={set x(v){this.n=v;delete p.y}};Object.assign(o,p);!('y' in o)?o.n+2:0",
        "let o={set x(v){this.n=v;throw 2}};try{Object.assign(o,{x:40,y:0})}catch(e){!('y' in o)?o.n+e:0}",
        "let a=[40,1,2];Object.defineProperty(a,1,{configurable:false});try{Object.assign(a,{length:0,"
        "y:1})}catch{!('y' in a)&&!(2 in a)?a.length+a[0]:0}",
        "let a=[40,0],n=0,v={valueOf(){return ++n===1?1:eval('1')}};Object.assign(a,{length:v});a.length===1?"
        "a[0]+n:0",
        "let a=[],o=Object.assign(a,{2:42});o===a&&a.length===3?a[2]:0",
        "function f(x){Object.assign(arguments,{0:42});return x}f(0)",
        "let o={set x(v){this.n=Object.values(v)[0]}},p={get x(){return {n:eval('42')}}};Object.assign(o,p).n",
        "let o={},p={set x(v){o.n=v;return false}};Object.assign(p,{x:42});o.n",
        "let n=0,p=Object.defineProperty({},'x',{set:(0).constructor});Object.assign(p,{x:{valueOf(){n++;"
        "return 0}}});n+41",
        # Nested native calls, dynamic compilation and growth.
        "let o={},p=Object.defineProperty({},'x',{set:Reflect.set.bind(null,o,'n')});Object.assign(p,{x:42});o.n",
        "let o={},p=Object.defineProperty({},'x',{get:Object.values.bind(null,{x:42}),enumerable:true});"
        "Object.assign(o,p).x[0]",
        "let k=Symbol(),o={},p={get x(){this[k]=0;return 42}};Object.assign(o,p);!(k in o)?o.x:0",
        "let o=Object.create({set x(v){this.n=v+1}}),p={x:41};let r={...p};Object.assign(o,p);r.x===41&&"
        "!Object.hasOwn(o,'x')?o.n:0",
        "let n=0,r=Object.assign({},null,2n,false,Symbol(),undefined,{get x(){n++;return 41}});r.x+n",
        "let x={},o=Object.assign(x,{get a(){return {n:40}}},{get b(){return eval('2')}});x===o?o.a.n+o.b:0",
        "let k=Symbol(),x={n:40},o={get a(){return this.n+2},[k]:42,n:40};let f=Object.entries.bind(null,o);"
        "delete Object.entries;f()[0][1]",
        "let o={};for(let i=0;i<128;++i)o[i]={n:i};o.last=42;let a=Object.entries(o);o=null;a.length===129&&"
        "a[127][1].n===127?a[128][1]:0",
        "let r=[],o={};for(let i=0;i<128;++i)o[i]={n:i};Object.assign(r,o);o=null;r.length===128?r[42].n:0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    for name in ("keys", "values", "entries", "getOwnPropertyNames", "getOwnPropertySymbols", "assign"):
        call = "Object." + name
        fail("new " + call + "()", 1, "value is not a constructor", 1, "TypeError")
        for args in ("()", "(null)", "(undefined)"):
            fail(call + args, len(call) + 1, "cannot convert null or undefined to object", 1, "TypeError")
    fail("new Reflect.ownKeys()", 1, "value is not a constructor", 1, "TypeError")
    for arg in ("", "null", "undefined", "false", "3", "1n", "Symbol()", "'abc'"):
        fail("Reflect.ownKeys(" + arg + ")", 16, "Reflect target must be an object", 1, "TypeError")
    for call in ("Reflect.ownKeys", "Object.getOwnPropertyNames", "Object.getOwnPropertySymbols"):
        fail(call + "(Array.prototype)", len(call) + 1, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.keys(e)}", 32, "unsupported property access", 4, "Unsupported")
    fail("Object.assign('a','b')", 14, "cannot assign property", 1, "TypeError")
    fail("Object.assign({get x(){}},{x:1})", 14, "cannot assign property", 1, "TypeError")
    fail("Object.assign([],{length:-1})", 14, "invalid array length", 1, "RangeError")
    fail("Object.assign([],{length:1n})", 14, "cannot convert array length to Number", 1, "TypeError")
    fail("let o={get x(){return Object.values(o)}};Object.values(o)", 36,
         "call depth limit exceeded", 6, "LimitError")
    fail("let o={set x(v){Object.assign(o,{x:v})}};Object.assign(o,{x:1})", 30,
         "call depth limit exceeded", 6, "LimitError")
