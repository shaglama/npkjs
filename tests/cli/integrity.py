"""Extensibility, sealed descriptors and frozen data across object kinds."""


def check_integrity(check, fail):
    for source in (
        "let o={};Object.isExtensible(o)&&Reflect.isExtensible(o)&&!Object.isSealed(o)&&!Object.isFrozen(o)"
        "?42:0",
        "let o={};Object.preventExtensions(o)===o&&!Reflect.isExtensible(o)&&Object.isSealed(o)"
        "&&Object.isFrozen(o)?42:0",
        "let o={x:40};Reflect.preventExtensions(o);o.y=0;o.x+=2;!('y' in o)&&!Object.isSealed(o)?o.x:0",
        "let o=Object.preventExtensions({});try{(function(){'use strict';o.x=1})()}catch{!('x' in o)?42:0}",
        "let o=Object.preventExtensions({x:42});delete o.x;!Reflect.defineProperty(o,'x',{value:0})"
        "&&!Reflect.set(o,'x',0)?42:0",
        "let o={},p=o.__proto__;Reflect.preventExtensions(o)&&Reflect.setPrototypeOf(o,p)"
        "&&!Reflect.setPrototypeOf(o,null)?42:0",
        "let o=Object.preventExtensions({});try{o.__proto__=null}catch{o.__proto__===Object.prototype?42:0}",
        "let p={set x(v){this.n=v}},o=Object.preventExtensions({__proto__:p,n:0});Reflect.set(p,'x',42,o)"
        "?o.n:0",
        "let o=Object.preventExtensions({x:40});Object.assign(o,{x:42});try{Object.assign(o,{y:0})}catch{o.x}",
        "let o=Object.seal({x:1});o.x=42;Object.isSealed(o)&&!Object.isFrozen(o)&&!Reflect.deleteProperty(o,"
        "'x')?o.x:0",
        "let o={x:42};Object.seal(o)===o&&!Reflect.defineProperty(o,'x',{enumerable:false})"
        "&&Object.freeze(o)===o&&Object.isFrozen(o)?o.x:0",
        "let n=0,o={get x(){throw 1},set x(v){n=v}};Object.freeze(o);o.x=42;Object.isFrozen(o)"
        "&&Object.isSealed(o)?n:0",
        "let k=Symbol(),o={[k]:42};Object.freeze(o);let d=Object.getOwnPropertyDescriptor(o,k);!d.writable"
        "&&!d.configurable&&!Reflect.set(o,k,0)?o[k]:0",
        "let o=Object.create(null);Object.defineProperty(o,'x',{value:42});Object.preventExtensions(o);"
        "Object.isFrozen(o)&&Object.isSealed(o)?o.x:0",
        "let a=[,40];Object.seal(a);a[1]+=2;!Reflect.set(a,0,0)&&!Reflect.set(a,'length',0)&&a.length===2"
        "?a[1]:0",
        "let a=Array(1000000);Object.freeze(a);!Reflect.set(a,0,0)&&!Reflect.set(a,'length',1)"
        "&&Object.isFrozen(a)?42:0",
        "let a=Object.preventExtensions([42]);a.length=3;!Reflect.set(a,1,1)&&a.length===3?a[0]:0",
        "let a=[];a.extra=42;Object.freeze(a);Object.isFrozen(a)&&!Reflect.set(a,'extra',0)"
        "&&!Reflect.deleteProperty(a,'extra')?a.extra:0",
        # A sealed empty array still has a writable length. Check independently of Node.
        "let a=Object.seal([]);!Object.isFrozen(a)&&Reflect.set(a,'length',42)?a.length:0",
        "function f(x){Object.freeze(arguments);x=0;return Object.isFrozen(arguments)?arguments[0]:0}f(42)",
        "function f(x){Object.seal(arguments);x=42;return !Object.isFrozen(arguments)"
        "&&Object.isSealed(arguments)?arguments[0]:0}f(0)",
        "function f(){'use strict';Object.freeze(arguments);"
        "if(Object.isFrozen(arguments)){try{arguments.callee}catch{return 42}}return 0}f()",
        "let s=Object('hi');Object.preventExtensions(s);Object.isFrozen(s)&&s[1]==='i'?42:0",
        "function F(){this.n=42}Object.freeze(F);!Reflect.set(F,'prototype',{})&&Object.isFrozen(F)"
        "?new F().n:0",
        "let f=(()=>42).bind(null);Object.freeze(f);Object.isFrozen(f)?f():0",
        "let p=Object.freeze(Object.prototype);Object.isFrozen(p)&&typeof p.__lookupGetter__==='function'"
        "&&typeof p.toLocaleString==='function'?42:0",
        "let o=Object.freeze(Object);o.isFrozen(o)&&!Reflect.deleteProperty(o,'entries')"
        "&&o.entries({x:42})[0][1]===42?42:0",
        "let r=Object.preventExtensions(Reflect);!r.isExtensible(r)&&r.ownKeys({x:1})[0]==='x'?42:0",
        "Object.freeze(42)===42&&Object.seal(null)===null&&Object.preventExtensions(undefined)===undefined"
        "&&Object.isFrozen('x')&&!Object.isExtensible(1)&&Object.isSealed(false)?42:0",
        "let n=0;try{Reflect.isExtensible(1)}catch{n++}try{Reflect.preventExtensions(null)}cat"
        "ch{n++}typeof Reflect.isExtensible==='function'?n+40:0",
        # Node also skips the write lock when freezing a previously
        # non-extensible array with no elements.
        "let a=Object.preventExtensions(Array(3));Object.freeze(a);!Reflect.set(a,'length',42)"
        "&&!Object.getOwnPropertyDescriptor(a,'length').writable?42:0",
        # Identity, primitive results, method attributes and reentry.
        "Object.seal()===undefined&&Object.freeze()===undefined&&Object.preventExtensions()===undefined"
        "&&Object.isFrozen()&&Object.isSealed()&&!Object.isExtensible()?42:0",
        "let s=Symbol();Object.freeze(s)===s&&Object.isFrozen(s)&&Object.isSealed(42n)"
        "&&!Object.isExtensible(42n)&&Object.is(Object.seal(-0),-0)?42:0",
        "let o={valueOf(){throw 1},toString(){throw 2}};Object.preventExtensions(o)===o"
        "&&Reflect.preventExtensions(o)&&Object.seal(o)===o&&Object.freeze(o)===o?42:0",
        "let r=Reflect;r.preventExtensions!==Object.preventExtensions&&r.isExtensible!==Object.isExtensible"
        "&&r.preventExtensions.length===1&&r.isExtensible.name==='isExtensible'?42:0",
        "let d=Object.getOwnPropertyDescriptor(Object,'freeze');d.writable&&d.configurable&&!d.enumerable"
        "&&d.value.length===1&&d.value.name==='freeze'?42:0",
        "let o={n:42},f=Object.freeze.bind(0,o);delete Object.freeze;f()===o&&Object.isFrozen(o)?o.n:0",
        "let f=Reflect.preventExtensions,o={};delete Reflect.preventExtensions;f.apply(0,[o])"
        "&&!Object.isExtensible(o)&&!('preventExtensions' in Reflect)?42:0",
        "let o={};Object.defineProperty(o,'lock',{set:Object.freeze});let t={n:42};"
        "(o.lock=t)===t&&Object.isFrozen(t)?t.n:0",
        "let o={get x(){return eval('42')}};Object.freeze(o);o.x",
        "let n=0,o={get x(){throw 42}};Object.seal(o);Object.freeze(o);"
        "Object.isFrozen(o)&&Object.isSealed(o)?42:0",
        "let o={x:42};try{Object.defineProperty(o,'x',{get value(){Object.freeze(o);return 0}})}"
        "catch{Object.isFrozen(o)?o.x:0}",
        "let o={};Reflect.set(o,{toString(){Object.preventExtensions(o);return 'x'}},1)?0:42",
        # Sealed data stays writable. A frozen property can accept a
        # SameValue redefinition but still refuses an ordinary assignment.
        "let o=Object.freeze({x:42});Reflect.defineProperty(o,'x',{value:42})&&!Reflect.set(o,'x',42)?o.x:0",
        "let o=Object.freeze({x:-0,y:NaN});!Reflect.defineProperty(o,'x',{value:0})"
        "&&Reflect.defineProperty(o,'y',{value:NaN})?42:0",
        "let o=Object.seal({x:42});Object.defineProperty(o,'x',{writable:false});Object.isFrozen(o)?o.x:0",
        "let o=Object.preventExtensions({x:42});!Object.isSealed(o)&&!Object.isFrozen(o)&&delete o.x"
        "&&Object.isSealed(o)&&Object.isFrozen(o)?42:0",
        "let o={};Object.defineProperty(o,'x',{value:42,configurable:true});Object.seal(o);"
        "Object.isFrozen(o)&&!o.propertyIsEnumerable('x')?o.x:0",
        "let o=Object.freeze({x:{n:1}});o.x.n=42;Object.isExtensible(o.x)?o.x.n:0",
        "let p={x:42},o=Object.freeze(Object.create(p));delete p.x;Object.isFrozen(o)&&!('x' in o)?42:0",
        "let p={x:0},o=Object.seal({x:1});Reflect.set(p,'x',42,o)&&!Reflect.set(p,'y',0,o)?o.x:0",
        "let p=Object.freeze({x:1}),o={x:42};!Reflect.set(p,'x',0,o)?o.x:0",
        "let s=Symbol(),o={[s]:1};Object.seal(o);o[s]=42;!Reflect.deleteProperty(o,s)?o[s]:0",
        "let s=Symbol(),n=0,o={set [s](v){n=v}};Object.freeze(o);Reflect.set(o,s,42)&&Object.isFrozen(o)?n:0",
        "let o=Object.freeze({});Object.getPrototypeOf(o)===Object.prototype"
        "&&Object.setPrototypeOf(o,Object.prototype)===o?42:0",
        "let o=Object.seal({x:42}),p=Object.getPrototypeOf(o);try{o.__proto__={}}catch{o.__proto__===p?o.x:0}",
        "let o=Object.preventExtensions({x:42});try{o.__defineGetter__('y',()=>0)}catch{o.x}",
        "let o=Object.freeze({x:42});try{o.__defineSetter__('x',()=>0)}catch{o.x}",
        # Sparse storage, promoted names, length conversion and mapping.
        "let a=Object.freeze([,42]);Object.isFrozen(a)&&!(0 in a)&&!Reflect.set(a,0,0)?a[1]:0",
        "let a=[];a[4294967294]=42;Object.freeze(a);!Reflect.set(a,'length',0)"
        "&&Object.isFrozen(a)&&a.length===4294967295?a[4294967294]:0",
        "let a=[];a.x=1;Object.preventExtensions(a);a.x=42;!Reflect.set(a,'y',7)&&!Reflect.set(a,0,0)?a.x:0",
        "let s=Symbol(),a=[];a[s]=1;Object.seal(a);a[s]=42;!Reflect.deleteProperty(a,s)?a[s]:0",
        "let a=Object.freeze([42]);let v={valueOf(){throw 0}};a.length=v;"
        "!Reflect.set(a,'length',v)&&a.length===1?a[0]:0",
        "let a=Object.freeze([42]),n=0,v={valueOf(){n++;return 1}};Reflect.defineProperty(a,'length',{value:v})"
        "&&n===2?a[0]:0",
        "let n=0,a=[];Object.defineProperty(a,0,{set(v){n=v},configurable:true});Object.freeze(a);"
        "a[0]=42;Object.isFrozen(a)?n:0",
        "let a=Object.seal([42,,]);!Reflect.set(a,'length',0)&&a.length===1?a[0]:0",
        "function f(x){x=42;Object.freeze(arguments);x=0;arguments[0]=1;return arguments[0]}f(1)",
        "function f(x){Object.seal(arguments);arguments[0]=42;return x}f(0)",
        "function f(x){delete arguments[0];Object.freeze(arguments);x=42;"
        "return Object.isFrozen(arguments)&&!(0 in arguments)?x:0}f(1)",
        "function f(){let a=arguments;a.z=42;delete a.length;a.length=0;Object.freeze(a);"
        "return !Reflect.set(a,'length',1)&&Object.isFrozen(a)?a.z:0}f()",
        "function f(){let a=Object.freeze(arguments);return a.callee===f&&!Reflect.set(a,'callee',0)"
        "&&!Reflect.deleteProperty(a,Symbol.iterator)?42:0}f()",
        "function f(){'use strict';let a=Object.seal(arguments);return Object.isSealed(a)"
        "&&a[Symbol.iterator]===Array.prototype.values&&!Reflect.deleteProperty(a,'callee')?42:0}f()",
        # Deferred intrinsics must be usable after their owner closes.
        "let p=Object.preventExtensions(Object.prototype);!Object.isExtensible(p)"
        "&&typeof p.__lookupGetter__==='function'&&p.__proto__===null?42:0",
        "let p=Function.prototype;Object.preventExtensions(p);p[Symbol.hasInstance].call(Object,{})"
        "&&typeof p.bind==='function'&&typeof p.apply==='function'?42:0",
        "let a=Object.preventExtensions(Array.prototype);!Reflect.isExtensible(a)&&a.values===a[Symbol.iterator]?42:0",
        "let g=Object.preventExtensions(this);!Object.isExtensible(g)&&g.Reflect.get({x:42},'x')",
        "let g=Object.freeze(this);Object.isFrozen(g)&&!g.Reflect.deleteProperty(g,'Reflect')?42:0",
        "let o={};o.self=o;Object.freeze(o);o.self===o&&Object.isFrozen(o)?42:0",
        "let a=[,1];Object.seal(a);Object.freeze(a);!Reflect.set(a,'length',4)"
        "&&!Reflect.set(a,1,2)&&!Reflect.set(a,0,7)&&Object.isFrozen(a)?42:0",
        "let r=Reflect;delete r.set;Object.freeze(r);!('set' in r)&&Object.isFrozen(r)"
        "&&r.get({x:42},'x')===42?42:0",
        "let c=Object;delete c.keys;c.z=42;c.seal(c);!('keys' in c)&&c.isSealed(c)&&typeof c.values==='function'?c.z:0",
        "let c=Object;c.entries=42;c.freeze(c);!Reflect.set(c,'entries',0)?c.entries:0",
        "function F(a,b){}Object.seal(F);F.prototype={n:42};!Reflect.deleteProperty(F,'name')"
        "&&!Reflect.deleteProperty(F,'length')&&F.length===2?new F().n:0",
        "function F(x){}Object.preventExtensions(F);let p=F.prototype;p.n=42;"
        "p.constructor===F&&!Reflect.set(F,'x',1)?new F().n:0",
        "let f=()=>42;delete f.name;Object.freeze(f);!Object.hasOwn(f,'name')&&Object.isFrozen(f)?f():0",
        "let s=Object('ab');s.x=42;Object.freeze(s);Object.isFrozen(s)&&s[0]==='a'&&!Reflect.set(s,0,'a')?s.x:0",
        "let k=Symbol(),o=Object(k);Object.freeze(o);Object.isFrozen(o)&&o.valueOf()===k?42:0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    for owner, methods in (
            ("Object", ("freeze", "seal", "isSealed", "isFrozen", "isExtensible", "preventExtensions")),
            ("Reflect", ("isExtensible", "preventExtensions"))):
        for name in methods:
            call = owner + "." + name
            fail("new " + call + "()", 1, "value is not a constructor", 1, "TypeError")
            if owner == "Reflect":
                for arg in ("", "undefined", "null", "42", "true", "1n", "'x'", "Symbol()"):
                    fail(call + "(" + arg + ")", len(call) + 1, "Reflect target must be an object", 1, "TypeError")
    for proto in ("Array.prototype", "Function.prototype"):
        for method in ("Object.freeze", "Object.seal"):
            fail(method + "(" + proto + ")", len(method) + 1, "unsupported intrinsic descriptor", 4, "Unsupported")
        for method in ("Object.isFrozen", "Object.isSealed"):
            fail(method + "(Object.preventExtensions(" + proto + "))", len(method) + 1,
                 "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.freeze(e)}", 34, "unsupported property access", 4, "Unsupported")
    for stmt, col in (("let o=Object.preventExtensions({});o.x=42", 50),
                      ("let o=Object.freeze({x:1});o.x=42", 42), ("let a=Object.freeze([1]);a[0]=42", 40),
                      ("let a=Object.freeze([]);a.length=1", 39), ("let a=Object.seal([1]);a.length=0", 38)):
        fail("'use strict';" + stmt, col, "assignment to read-only property", 1, "TypeError")
    fail("'use strict';let x=Object.seal({n:42});delete x.n", 48, "cannot delete non-configurable property",
         1, "TypeError")
    fail("Object.assign(Object.freeze({x:1}),{x:2})", 14, "cannot assign property", 1, "TypeError")
    fail("Object.defineProperty(Object.preventExtensions({}),'x',{value:42})", 22, "cannot define property",
         1, "TypeError")
    fail("Object.setPrototypeOf(Object.seal({}),null)", 22, "cannot set prototype", 1, "TypeError")
