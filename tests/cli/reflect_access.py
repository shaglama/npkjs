"""Reflect property operations with distinct targets and receivers."""


def check_reflect_access(check, fail):
    for source in (
        # Lookup, key coercion and deletion, including reentrant edits.
        "let p={x:42},o=Object.create(p);Reflect.get(o,'x')===42&&Reflect.has(o,'x')&&!Object.hasOwn(o,'x')?42:0",
        "let o={get x(){return this.n}},r={n:42};Reflect.get(o,'x',r)",
        "let o={get x(){'use strict';return this}};Reflect.get(o,'x',undefined)===undefined&&Reflect.get(o,'x',"
        "null)===null?Reflect.get(o,'x',42):0",
        "let k=Symbol(),p={get [k](){return this.x+2}},o=Object.create(p);Reflect.get(o,k,{x:40})",
        "let n=0,o={get x(){n++;throw 1}};Reflect.has(o,'x')&&Reflect.deleteProperty(o,'x')&&!n&&!Reflect.has(o,"
        "'x')?42:0",
        "let o={},k={[Symbol.toPrimitive]:function(h){o.x=h==='string'?42:0;return 'x'}};Reflect.get(o,k)",
        "let o={x:42},n=0,k={toString(){n++;return 'x'}};Reflect.has(o,k)&&Reflect.get(o,k)===42&&"
        "Reflect.deleteProperty(o,k)&&n===3?42:0",
        "let o={x:0},p={x:42},k={toString(){delete o.x;Object.setPrototypeOf(o,p);return 'x'}};Reflect.get(o,k)",
        "let n=0,k={toString(){n++;throw 0}};try{Reflect.get(1,k)}catch{typeof Reflect.get===\"function\"&&n===0?42:0}",
        "let f=Reflect.get.bind(null,{x:42});delete Reflect.get;f('x')",
        "let o={x:42},g=Reflect.get;Reflect=0;g.call(null,o,'x')",
        "'use strict';let o=Object.defineProperty({},'x',{value:42});!Reflect.deleteProperty(o,'x')&&"
        "Reflect.deleteProperty(o,'y')?o.x:0",
        "let s=Object('abc');Reflect.has(s,0)&&!Reflect.deleteProperty(s,0)&&Reflect.get(s,'length')===3?42:0",
        "let a=[,42];Reflect.has(a,1)&&!Reflect.has(a,0)&&Reflect.deleteProperty(a,1)&&a.length===2&&"
        "!Reflect.has(a,1)?42:0",
        "let a=[,],p={get 0(){return this.n}};Object.setPrototypeOf(a,p);Reflect.get(a,0,{n:42})",
        "function f(x){x=42;let n=Reflect.get(arguments,0);return Reflect.deleteProperty(arguments,0)&&"
        "!Reflect.has(arguments,0)?n:0}f(0)",
        "let k=Symbol(),o=Object.defineProperty({},k,{get(){return eval('this.n')}});Reflect.get(o,k,{n:42})",
        # The lookup target and the destination of a write may differ.
        "let p={x:0},o={};Reflect.set(p,'x',42,o)&&p.x===0?o.x:0",
        "let p={set x(v){this.n=v+2}},o={};Reflect.set(p,'x',40,o)&&!Object.hasOwn(o,'x')?o.n:0",
        "let n=0,p={set x(v){'use strict';n=this+v}};Reflect.set(p,'x',2,40)?n:0",
        "let p={x:1},o={set x(v){throw 0}};!Reflect.set(p,'x',42,o)&&!Reflect.set(p,'x',42,1)?42:0",
        "let p=Object.defineProperty({},'x',{value:1}),o={x:42};!Reflect.set(p,'x',0,o)?o.x:0",
        "let a=[],r=[];Reflect.set(a,2,42,r)&&r.length===3&&!a.length?r[2]:0",
        "let a=[40,0,1];Object.defineProperty(a,1,{configurable:false});!Reflect.set(a,'length',0)&&!(2 in a)?"
        "a[0]+a.length:0",
        "let a=[40],n=0,v={valueOf(){n++;return 1}};Reflect.set({},'length',v,a)&&n===2?a[0]+n:0",
        "let p=[1],o={},v={valueOf(){throw 1}};Reflect.set(p,'length',v,o)&&o.length===v?42:0",
        "let p={set x(v){throw v}},o={};try{Reflect.set(p,'x',42,o)}catch(e){e}",
        "let p={},o={},k={toString(){Object.defineProperty(o,'x',{value:42});return 'x'}};Reflect.set(p,k,0,o)?0:o.x",
        "let o={},f=Reflect.set.bind(null,o,'x');delete Reflect.set;f(42)?o.x:0",
        # Metadata, saved references and lazy method slots.
        "let r=Reflect;r.get.length===2&&r.has.length===2&&r.set.length===3&&r.deleteProperty.length===2?42:0",
        "let r=Reflect;Object.getOwnPropertyDescriptor(r,'get').value===r.get&&r.get.name==='get'&&"
        "r.has.name==='has'&&r.deleteProperty.name==='deleteProperty'&&r.set.name==='set'?42:0",
        "let r=Reflect;r.deleteProperty(r,'set')&&!r.has(r,'set')&&!Object.hasOwn(r,'set')&&r.get(r,"
        "'set')===undefined?42:0",
        "let r=Reflect,s=r.set;r.set=null;s(r,'set',s)&&r.set===s&&!r.propertyIsEnumerable('set')?42:0",
        "let g=Reflect.get,r=Reflect;Reflect.deleteProperty(this,'Reflect')&&!r.has(this,'Reflect')&&r.set(this,"
        "'Reflect',r)&&Reflect.get===g?42:0",
        "let r=Reflect,s=r.set,g=r.get;s({},'has',42,r)&&g(r,'has')===42&&!r.propertyIsEnumerable('has')?42:0",
        "let r=Reflect;r.set({},'apply',42,Function.prototype)&&"
        "!Function.prototype.propertyIsEnumerable('apply')?Function.prototype.apply:0",
        # Argument order, missing arguments and abrupt completion.
        "let o={undefined:42};Reflect.has(o)&&Reflect.get(o)===42&&Reflect.deleteProperty(o)&&Reflect.set(o)&&"
        "Reflect.has(o)&&o.undefined===undefined?42:0",
        "let n=0,k={toString(){n++;throw 1}};try{Reflect.set(null,k,n+=20,n+=22,n+=0)}catch{n}",
        "let n=0,k={toString(){throw 1}};let fs=[Reflect.get,Reflect.has,Reflect.set,Reflect.deleteProperty];"
        "for(let i=0;i<4;i++){let f=fs[i];try{f({},k)}catch(e){n+=e}}n===4?42:0",
        "let n=0,k={toString(){n++;return 'x'}};let fs=[Reflect.get,Reflect.has,Reflect.set,"
        "Reflect.deleteProperty];for(let i=0;i<4;i++){let f=fs[i];try{f(2,k)}catch{n+=10}}n+2",
        "let o={get x(){throw 42}};try{Reflect.get(o,'x')}catch(e){e}",
        "let o={get x(){return 0}},r={};!Reflect.set(o,'x',1,r)&&!('x' in r)?42:0",
        "let o={set x(v){throw v}};Reflect.get(o,'x')===undefined?42:0",
        "let o={get x(){return this.n},n:42};Reflect.get.apply(null,[o,'x'])",
        "let n=0,o={set x(v){'use strict';n+=this===undefined?40:this===null?2:0}};Reflect.set(o,'x',0,"
        "undefined)&&Reflect.set(o,'x',0,null)?n:0",
        "let o={set x(v){this.n=v;return false}},r={};Reflect.set(o,'x',42,r)?r.n:0",
        "let o={set x(v){this.n=v;return false}},r=Object.create(o);Reflect.set(r,'x',42)&&!Object.hasOwn(r,"
        "'x')?r.n:0",
        "let p={get x(){return this.n}},r={get n(){return Reflect.get({n:42},'n')}};Reflect.get(p,'x',r)",
        "let k=Symbol(),p={set [k](v){this.n=v.n}},o={},key={[Symbol.toPrimitive](h){return h==='string'?k:0}};"
        "Reflect.set(p,key,{n:42},o)?o.n:0",
        "let o={},k={toString(){return eval(\"'x'\")}};Reflect.set(o,k,{n:42})?o.x.n:0",
        # Bound calls, implicit accessors and native setters that coerce.
        "let o={},r={};Object.defineProperty(o,'x',{get:Reflect.get.bind(null,{n:42},'n'),"
        "set:Reflect.set.bind(null,r,'n')});o.x=o.x;r.n",
        "let o={},r={};Object.defineProperty(o,'x',{get:Reflect.has.bind(null,r,'a'),"
        "set:Reflect.deleteProperty.bind(null,r)});r.a=42;let n=o.x?r.a:0;o.x='a';!o.x?n:0",
        "let n=0,o=Object.defineProperty({},'x',{set:(0).constructor});Reflect.set(o,'x',{valueOf(){n++;"
        "return 1}})&&n===1?42:0",
        "let o=Object.defineProperty({},'x',{set:''.constructor});try{Reflect.set(o,'x',"
        "{toString(){throw 42}})}catch(e){e}",
        "let o={},b=Reflect.set.bind(null,o,'x'),p=Object.defineProperty({},'y',{set:b});Reflect.set(p,'y',42)?o.x:0",
        "let r={x:42},p=Object.defineProperty({},'y',{get:Reflect.get.bind(null,r,'x')});Reflect.get(p,'y')",
        # Inherited indices, array length conversion and partial writes.
        "let a=[],p={set 0(v){this.n=v}},r={};Object.setPrototypeOf(a,p);Reflect.set(a,0,42,r)&&!a.length?r.n:0",
        "let a=[,],p=[42];Object.setPrototypeOf(a,p);Reflect.deleteProperty(a,0)&&Reflect.has(a,0)&&"
        "!Object.hasOwn(a,0)?Reflect.get(a,0):0",
        "let a=[];Object.defineProperty(a,0,{get(){return this.n},set(v){this.n=v}});let r={};Reflect.set(a,0,"
        "42,r)?Reflect.get(a,0,r):0",
        "let a=Object.defineProperty([],0,{set(v){throw v}});!Reflect.set({},0,42,a)?42:0",
        "let a=[42];Object.defineProperty(a,'length',{writable:false});!Reflect.set({},'length',"
        "{valueOf(){throw 0}},a)&&!Reflect.set({},1,0,a)?a[0]:0",
        "let a=[],v={valueOf(){throw 0}},o=Object.defineProperty({},'length',{value:3});!Reflect.set(o,'length',"
        "v,a)&&!a.length?42:0",
        "let a=[42],n=0,v={valueOf(){n++;Object.defineProperty(a,'length',{writable:false});return 1}};"
        "Reflect.set(a,'length',v)&&n===2?a[0]:0",
        "let a=[40,1],n=0,p={},v={valueOf(){n++;Object.defineProperty(p,'length',{value:0});return 1}};"
        "Reflect.set(p,'length',v,a)&&a.length===1?a[0]+n:0",
        "let a=[42],n=0,v={valueOf(){if(++n===2)throw a[0];return 0}};try{Reflect.set(a,'length',"
        "v)}catch(e){a.length===1?e:0}",
        "let a=[42];Reflect.set(a,'length','1')&&Reflect.get(a,'length',null)===1&&!Reflect.deleteProperty(a,"
        "'length')?a[0]:0",
        "let a=[];Reflect.set(a,4294967294,42)&&a.length===4294967295?Reflect.get(a,4294967294):0",
        "let a=[];Reflect.set({},4294967295,42,a)&&!a.length?Reflect.get(a,'4294967295'):0",
        "let o=Object('xy');!Reflect.set(o,0,'z')&&!Reflect.set({},1,'z',o)&&!Reflect.deleteProperty(o,"
        "'length')&&Reflect.get(o,1,false)==='y'?42:0",
        # Mapped arguments, function metadata and property attributes.
        "function f(x){return Reflect.set({},0,42,arguments)?x:0}f(1)",
        "function f(x){let y=arguments;delete y[0];return Reflect.set(y,0,2)?x+y[0]:0}f(40)",
        "function f(x){let y=arguments;Object.defineProperty(y,'length',{set(v){this.n=v}});"
        "return Reflect.set(y,'length',42)?y.n:0}f(1)",
        "function f(){'use strict';return Reflect.has(arguments,'callee')&&!Reflect.deleteProperty(arguments,"
        "'callee')?42:0}f()",
        "function f(x){}let r={};!Reflect.set(f,'length',42,r)&&!Reflect.set({},'name','x',f)&&"
        "Reflect.deleteProperty(f,'name')&&Reflect.set({},'name',42,f)?f.name:0",
        "function f(){}let o={};Reflect.set(f,'prototype',42,o)&&f.prototype!==42?o.prototype:0",
        "function f(){}let p={x:42};Reflect.set({},'prototype',p,f)?new f().x:0",
        "let p={},o=Object.defineProperty({},'x',{value:1,writable:true});Reflect.set(p,'x',42,o)&&"
        "!o.propertyIsEnumerable('x')&&!Reflect.deleteProperty(o,'x')?o.x:0",
        "'use strict';let r={};!Reflect.set({x:1},'x',42,undefined)&&!Reflect.set({get x(){}},'x',42,r)?42:0",
        "let k=Symbol(),o={[k]:42};Reflect.has(o,k)&&!Reflect.has(o,Symbol())&&Reflect.deleteProperty(o,k)&&"
        "!Reflect.has(o,k)?42:0",
        "let a=[];Reflect.set(a,2n,42)&&Reflect.has(a,2)&&Reflect.deleteProperty(a,'2')&&!Reflect.has(a,2n)?42:0",
        "let o={},r={};Object.defineProperty(o,'x',{set(v){this.n=Reflect.get(v,'n')}});Reflect.set.apply(null,"
        "[o,'x',{n:42},r])?r.n:0",
        # Use the methods themselves as nested accessors.
        "let a=[42],p={get length(){throw 0},set length(v){this.n=v}};Reflect.set(p,'length',1,a)&&"
        "a.length===1&&a.n===1?a[0]:0",
        "let p=Object.defineProperty({},'x',{set:Reflect.set}),r={};Reflect.set(p,'x',r)&&Object.hasOwn(r,"
        "'undefined')?42:0",
        "let r={},o=Object.defineProperty({},'x',{set:Reflect.get});r.undefined=42;Reflect.set(o,'x',r)?"
        "r.undefined:0",
        "let n=0,o={};Object.defineProperty(o,'x',{set:Reflect.has});o.x={get undefined(){n++}};n+42",
        "let o=Object.defineProperty({},'x',{get:Reflect.get});try{o.x}catch{42}",
        "let o={};Object.defineProperty(o,'x',{set:Reflect.deleteProperty});let r={undefined:1};o.x=r;"
        "!('undefined' in r)?42:0",
        "let o=Object.create(null);Reflect.set(o,'__proto__',42)&&Reflect.getPrototypeOf(o)===null?"
        "Reflect.get(o,'__proto__'):0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    for name in ("get", "has", "set", "deleteProperty"):
        call = "Reflect." + name
        fail("new " + call + "()", 1, "value is not a constructor", 1, "TypeError")
        for args in ("()", "(0)", "(null)", "(undefined)", "(false)", "('a')", "(Symbol())", "(1n)"):
            fail(call + args, len(call) + 1, "Reflect target must be an object", 1, "TypeError")
    fail("Reflect.set([],'length',1.5)", 12, "invalid array length", 1, "RangeError")
    fail("Reflect.set({},'length',{valueOf(){return -1}},[])", 12, "invalid array length", 1, "RangeError")
    fail("Reflect.set([],'length',Symbol())", 12, "cannot convert array length to Number", 1, "TypeError")
    fail("Reflect.set([],'length',1n)", 12, "cannot convert array length to Number", 1, "TypeError")
    fail("Reflect.get([],'map')", 12, "unsupported array prototype property", 4, "Unsupported")
    fail("Reflect.get(Function.prototype,'caller')", 12, "unsupported property access", 4, "Unsupported")
    fail("Reflect.set(Function.prototype,'arguments',1)", 12, "unsupported property access", 4, "Unsupported")
    fail("Reflect.deleteProperty(Array.prototype,'map')", 23, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("Reflect.set({},'map',42,Array.prototype)", 12, "unsupported intrinsic descriptor", 4, "Unsupported")
    # Bound native accessors can recurse without adding guest frames.
    fail("let o={};Object.defineProperty(o,'x',{get:Reflect.get.bind(null,o,'x')});o.x",
         75, "call depth limit exceeded", 6, "LimitError")
    fail("let o={};Object.defineProperty(o,'x',{set:Reflect.set.bind(null,o,'x')});Reflect.set(o,'x',1)",
         85, "call depth limit exceeded", 6, "LimitError")
