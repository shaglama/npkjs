"""Property definition, observable conversion and rejection."""


def check_define_property(check, fail):
    for source in (
        "let o={},r=Object.defineProperty(o,'x',{value:42}),d=Object.getOwnPropertyDescriptor(o,'x');r===o&&"
        "!d.writable&&!d.enumerable&&!d.configurable?o.x:0",
        "let o={},r=Reflect.defineProperty(o,'x',{value:42});r&&!Reflect.defineProperty(o,'x',{value:0})?o.x:0",
        "let o={x:42};Object.defineProperty(o,'x',{enumerable:false});let d=Object.getOwnPropertyDescriptor(o,"
        "'x');!d.enumerable&&d.writable&&d.configurable?d.value:0",
        "let o={x:42};Reflect.defineProperty(o,'x',{value:undefined});Object.hasOwn(o,'x')&&o.x===undefined?42:0",
        "let k=Symbol(),o={};Object.defineProperty(o,k,{get(){return this.n},set(v){this.n=v}});o[k]=42;o[k]",
        "let o={};Object.defineProperty(o,'__proto__',{value:42});"
        "Object.getPrototypeOf(o)===Object.prototype?o.__proto__:0",
        "let n=0,k={toString(){n++;return 'x'}},d={get value(){n++;return 40}},o={};Object.defineProperty(o,k,"
        "d);o.x+n",
        "let n=0,k={toString(){n++;return 'x'}};try{Reflect.defineProperty(1,k,{})}catch{}"
        "typeof Reflect.defineProperty==='function'&&!n?42:0",
        "let n=0,k={toString(){n++;return 'x'}};try{Object.defineProperty({},k,null)}catch{n+=41}n",
        "let o={},p={get value(){return this.n},get writable(){return 1}},d=Object.create(p);d.n=40;"
        "Object.defineProperty(o,'x',d);o.x+=2",
        "let s='',d={get enumerable(){s+='e'},get configurable(){s+='c'},get value(){s+='v'},"
        "get writable(){s+='w'},get get(){s+='g'},get set(){s+='s'}};try{Reflect.defineProperty({},'x',d)}"
        "catch{s+='!'}s==='ecvwgs!'?42:0",
        "let n=0,d={get get(){n++;return 7},get set(){n+=10}};try{Object.defineProperty({},'x',d)}catch{n+=41}n",
        "let o={},d={get enumerable(){this.value=42;delete this.get;return 1},get:0};Object.defineProperty(o,"
        "'x',d);o.propertyIsEnumerable('x')?o.x:0",
        "let o={},d={get value(){Object.defineProperty(o,'x',{value:42});return 0}};!Reflect.defineProperty(o,"
        "'x',d)?o.x:0",
        "let o={},d={get value(){throw 42}};try{Reflect.defineProperty(o,'x',d)}catch(e){Object.hasOwn(o,'x')?0:e}",
        "let o={},f=Object.defineProperty.bind(0,o,'x');delete Object.defineProperty;"
        "f({get(){return eval('42')}});o.x",
        "let a=[0,1,2];Object.defineProperty(a,1,{configurable:false});!Reflect.defineProperty(a,'length',"
        "{value:0,writable:false})&&a.length===2&&!(2 in a)&&!Object.getOwnPropertyDescriptor(a,"
        "'length').writable?42:0",
        "let a=[],n=0;Object.defineProperty(a,'length',{value:{valueOf(){n++;return 40}}});a.length+n",
        "function f(x){x=40;Object.defineProperty(arguments,0,{writable:false});x=2;return arguments[0]+x}f(1)",
        "function F(a){}Object.defineProperty(F,'name',{value:'x'});Reflect.defineProperty(F,'length',"
        "{value:42})&&F.name==='x'?F.length:0",
        "let s=Object('x');Reflect.defineProperty(s,0,{value:'x'})&&!Reflect.defineProperty(s,0,{value:'y'})?42:0",
        "let o={},r=Reflect.defineProperty;Object.defineProperty(o,'x',{value:NaN});Object.defineProperty(o,"
        "'y',{value:-0});r(o,'x',{value:NaN})&&!r(o,'y',{value:0})?42:0",
        "let o={},d=Object.defineProperty,r=Reflect.defineProperty;d(o,'x',{value:42});try{d(o,'x',"
        "{writable:true})}catch{!r(o,'x',{writable:true})?o.x:0}",
        "let d=Object.defineProperty,r=Reflect.defineProperty,n=0;try{new d()}catch{n++}try{new r()}catch{n++}"
        "d?.length===3&&r?.length===3&&n===2?42:0",
        "let a=[40,1,2,3];Object.defineProperty(a,\"1\",{configurable:false});a.length=0;"
        "2 in a||3 in a?0:a.length+a[0]",
        "let a=[40,,];Object.defineProperty(a,\"length\",{writable:false});a[1]=2;a[2]=99;a.length=0;"
        "a.length===2&&!(2 in a)?a[0]+a[1]:0",
        "let a=[0,1,2];Object.defineProperty(a,\"1\",{configurable:false});try{Object.defineProperty(a,\"length\","
        "{value:0,writable:false})}catch(e){a[2]=0;a.length===2&&!(2 in a)?42:0}",
        "let a=[40];Object.defineProperty(a,\"1\",{get(){return this[0]},enumerable:true});let b={...a};"
        "b[1]+a.length",
        "function f(x){Object.defineProperty(arguments,0,{value:40});x+=2;return arguments[0]}f(1)",
        "function f(x){x=40;Object.defineProperty(arguments,0,{writable:false});x=2;return arguments[0]+x}f(1)",
        "function f(x){Object.defineProperty(arguments,0,{value:40,writable:false});let v=x;x=2;"
        "return arguments[0]===v?v+x:0}f(1)",
        "function f(x){Object.defineProperty(arguments,0,{configurable:false});"
        "try{Object.defineProperty(arguments,0,{value:0,configurable:true})}catch{x+=2;return arguments[0]}}f(40)",
        "function f(x){Object.defineProperty(arguments,0,{get(){delete this.length;this.n=1;this.length=2;"
        "return 40}});let b={...arguments};return \"n\" in b?0:b[0]+b.length}f(1)",
        "let f=Object.defineProperty,g=Reflect.defineProperty;f!==g&&f.name==='defineProperty'&&"
        "g.name===f.name&&f.length===g.length&&!('prototype' in g)&&!('prototype' in f)?42:0",
        "let f=Object.defineProperty,o={},g=Reflect.defineProperty;delete Object.defineProperty;"
        "delete Reflect.defineProperty;f.call(null,o,'x',{value:40});g.apply(0,[o,'y',{value:2}])?o.x+o.y:0",
        "let f=Object.defineProperty;f(Reflect,'defineProperty',{value:42});"
        "Object.getOwnPropertyDescriptors(Reflect).defineProperty.value===42&&"
        "!Reflect.propertyIsEnumerable('defineProperty')?42:0",
        "let f=Reflect.defineProperty;delete Object.defineProperty;f(Object,'defineProperty',{value:42});"
        "Object.defineProperty",
        "let o={},k=Symbol();let key={[Symbol.toPrimitive](h){return h==='string'?k:0}};"
        "Object.defineProperty(o,key,{value:42});o[k]",
        "let o={},n=0;try{Reflect.defineProperty(o,{toString(){throw 42}},{get get(){n++}})}catch(e){e+n}",
        "let o={},s='';try{Object.defineProperty(o,'x',{get value(){s+='v';throw 42},get get(){s+='g'}})}"
        "catch(e){s==='v'&&!Object.hasOwn(o,'x')?e:0}",
        "let o={},d={get value(){delete this.value;return {n:42}},get writable(){eval('({})');return 1}};"
        "Object.defineProperty(o,'x',d);o.x.n",
        "let o={},d={get get(){return ()=>42},get set(){return eval('v=>v')}};Reflect.defineProperty(o,'x',d);o.x",
        "let o={},p={get writable(){return true}},d={get value(){Object.setPrototypeOf(this,p);return 40}};"
        "Object.defineProperty(o,'x',d);o.x+=2",
        "let p={get value(){return 42}},d={get enumerable(){Object.setPrototypeOf(this,null);return 1},"
        "__proto__:p};let o=Object.defineProperty({},'x',d);o.x===undefined&&o.propertyIsEnumerable('x')?42:0",
        "let o={},d={get enumerable(){return {}},configurable:'yes',writable:1n,value:40};"
        "Reflect.defineProperty(o,'x',d);let q=Object.getOwnPropertyDescriptor(o,'x');o.x+=2;q.writable&&"
        "q.configurable&&q.enumerable?o.x:0",
        "let n=0,o={},d={get get(){n++;return ()=>1},get set(){n+=2;throw 39},value:1};"
        "try{Object.defineProperty(o,'x',d)}catch(e){e+n}",
        "let d={get value(){return {n:42}},get writable(){return Object.defineProperty({},'y',{value:0})}};"
        "Object.defineProperty({},'x',d).x.n",
        "let n=0,d={get value(){n++;return eval('Object.defineProperty({},0,{value:41})')}};"
        "Reflect.defineProperty(d,'x',d);d.x[0]+n",
        "let o={get x(){return 0}},d={set value(v){}};Object.defineProperty(o,'x',d);"
        "let p=Object.getOwnPropertyDescriptor(o,'x');'value' in p&&p.value===undefined&&!p.writable?42:0",
        "let o={x:42};Object.defineProperty(o,'x',{get:undefined});let d=Object.getOwnPropertyDescriptor(o,"
        "'x');!('value' in d)&&d.set===undefined&&d.enumerable?42:0",
        "let o={set x(v){throw 1}};Object.defineProperty(o,'x',{value:42});o.x",
        "let o=Object.create({set x(v){throw v}});Object.defineProperty(o,'x',{value:42});o.x",
        "let p={},o=Object.create(p);Object.defineProperty(p,'x',{value:1});Reflect.defineProperty(o,'x',"
        "{value:42})?o.x:0",
        "let o={},g=()=>42;Object.defineProperty(o,'x',{get:g});Reflect.defineProperty(o,'x',{get:g})&&"
        "!Reflect.defineProperty(o,'x',{get:()=>42})?o.x:0",
        "let o={},s=Symbol();Object.defineProperty(o,s,{value:42n});Reflect.defineProperty(o,s,{value:42n})&&"
        "!Reflect.defineProperty(o,s,{value:41n})?42:0",
        "let o={};Reflect.defineProperty(o,-0,{value:42});o['0']",
        "let a=[1,2],r=Reflect.defineProperty(a,'length',{value:0,writable:false});r&&"
        "!Reflect.defineProperty(a,0,{value:1})?42:0",
        "let a=[],n=0;Object.defineProperty(a,'length',{writable:false});let v={valueOf(){n++;return 0}};"
        "Reflect.defineProperty(a,'length',{value:v})?40+n:0",
        "let a=[40],v={valueOf(){this.valueOf=()=>1;a[0]+=2;return 1}};Object.defineProperty(a,'length',"
        "{value:v});a[0]",
        "let a=[1,2],n=0,v={valueOf(){n++;return n}};try{Reflect.defineProperty(a,'length',{value:v})}"
        "catch{a.length===2&&n===2?42:0}",
        "let a=[40],n=0,v={valueOf(){if(++n===2)throw 2;return 0}};try{Object.defineProperty(a,'length',"
        "{value:v})}catch(e){a[0]+e}",
        "let a=[],n=0,v={valueOf(){n++;return 1}};try{Object.defineProperty(a,'length',{value:v,get:undefined}"
        ")}catch{!n?42:0}",
        "let a=[],v={valueOf(){return 4294967297}};v.valueOf=function(){v.valueOf=()=>1;return 4294967297};"
        "Reflect.defineProperty(a,'length',{value:v})&&a.length===1?42:0",
        "let a=[],s=Symbol();Object.defineProperty(a,s,{get(){return this.length+40}});"
        "Object.defineProperty(a,'1',{value:1});a[s]",
        "let a=[];Object.defineProperty(a,4294967294,{value:42});a.length===4294967295&&"
        "!Reflect.defineProperty(a,'length',{value:0})?a[4294967294]:0",
        "let s=Object('ab');Reflect.defineProperty(s,'length',{value:2})&&!Reflect.defineProperty(s,0,"
        "{get:undefined})&&Reflect.defineProperty(s,2,{value:42})?s[2]:0",
        "function f(x){Object.defineProperty(arguments,'length',{get(){return 42}});return arguments.length}f(1)",
        "function f(x){let d={get value(){x=41;return x+1}};Reflect.defineProperty(arguments,0,d);return x}f(1)",
        "function f(x){Object.defineProperty(arguments,0,{get(){return 42}});x=0;return arguments[0]}f(1)",
        "function f(){'use strict';return !Reflect.defineProperty(arguments,'callee',{value:1})&&"
        "Reflect.defineProperty(arguments,'callee',{})?42:0}f()",
        "function F(){}Object.defineProperty(F,'prototype',{value:{x:42},writable:false});"
        "!Reflect.defineProperty(F,'prototype',{value:{}})?new F().x:0",
        "function F(){}Object.defineProperty(F,'name',{get(){return 'n'}});Object.defineProperty(F,'length',"
        "{get(){return 43}});let g=F.bind(null,1);g.name==='bound n'?g.length:0",
        "let o={},k={toString(){return eval(\"'a'\")}};Reflect.defineProperty(o,k,"
        "{get value(){return eval('42')}});o.a",
        "let f=Object.defineProperty;Object.defineProperty(Object.prototype,'value',{get(){return this.n},"
        "configurable:true});f({},'x',{n:42}).x",
        "let o={},g=Reflect.defineProperty.bind(null,o,'x',{value:42});Object.defineProperty(o,'run',{get:g});"
        "o.run?o.x:0",
        "let o={},p={};Object.defineProperty(p,'x',{set:Object.defineProperty.bind(null,o,'y')});"
        "p.x={value:42};o.y",
        "let d={get value(){throw 1}};try{Object.defineProperty({},'x',d)}catch{Object.defineProperty({},'x',"
        "{value:42}).x}",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    # Check these independently. Node.js v22.22.1 drops hidden mapped
    # arguments indices from its bulk result (ECMA-262 10.1.11.1).
    for source in (
        "function f(x){Object.defineProperty(arguments,0,{enumerable:false});x=42;"
        "let d=Object.getOwnPropertyDescriptors(arguments);return d[0]?.value}f(1)",
        "function f(x){delete arguments[0];Object.defineProperty(arguments,0,{});"
        "let d=Object.getOwnPropertyDescriptors(arguments);return d[0]&&!d[0].writable"
        "&&!d[0].enumerable&&!d[0].configurable&&d[0].value===undefined?42:0}f(1)",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.defineProperty(1,'x',{})", 22, "defineProperty requires an object", 1, "TypeError")
    fail("Reflect.defineProperty(null,'x',{})", 23, "defineProperty requires an object", 1, "TypeError")
    fail("Object.defineProperty({},'x',null)", 22, "property descriptor must be an object", 1, "TypeError")
    fail("Reflect.defineProperty({},'x',{get:1})", 23, "accessor must be callable or undefined", 1, "TypeError")
    fail("Object.defineProperty({},'x',{set:null})", 22, "accessor must be callable or undefined", 1, "TypeError")
    fail("Reflect.defineProperty({},'x',{get:undefined,value:1})", 23, "mixed data and accessor descriptor", 1, "TypeError")
    fail("Object.defineProperty([],'length',{configurable:true})", 22, "cannot define property", 1, "TypeError")
    fail("Reflect.defineProperty([],'length',{value:1.5})", 23, "invalid array length", 1, "RangeError")
    fail("Object.defineProperty([],'length',{value:1n})", 22, "cannot convert array length to Number", 1, "TypeError")
    fail("new Reflect.defineProperty()", 1, "value is not a constructor", 1, "TypeError")
    fail("new Object.defineProperty()", 1, "value is not a constructor", 1, "TypeError")
    fail("Object.defineProperty(Function.prototype,'caller',{})", 22, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("Reflect.defineProperty(Array.prototype,'map',{})", 23, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.defineProperty(e,'x',{})}", 42, "unsupported property access", 4, "Unsupported")
