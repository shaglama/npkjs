"""Object.prototype delegation, the prototype accessor and legacy accessors."""


def check_object_prototype(check, fail):
    for source in (
        "let o={toString(){return this.n},n:42};o.toLocaleString()",
        "let n=0,o={get toString(){n++;return function(){return this.x+n}},x:41};o.toLocaleString()",
        "let o={toString(){return {n:42}}};Object.prototype.toLocaleString.call(o).n",
        "let o={n:42,toString(){return eval('this.n')}};Object.prototype.toLocaleString.apply(o,[0,1])",
        "let f=Object.prototype.toLocaleString.bind({toString(){return arguments.length?0:42}});"
        "delete Object.prototype.toLocaleString;f(1)",
        "let p={get toString(){throw 42}},o=Object.create(p);try{o.toLocaleString()}catch(e){e}",
        "let f=Object.prototype.toLocaleString;f.call(42)==='42'&&f.call('abc')==='abc'&&f.call(true)==='true'"
        "?42:0",
        "let p=(0).constructor.prototype;p.toString=function(){'use strict';return this};"
        "Object.prototype.toLocaleString.call(42)===42?42:0",
        "let f=Object.prototype.toLocaleString,n=0;"
        "try{f.call({toString:0})}catch{n++}try{f.call(null)}catch{n++}typeof f==='function'?n+40:0",
        "let p=Object.prototype,d=Object.getOwnPropertyDescriptor(p,'toLocaleString');d.configurable"
        "&&!d.enumerable&&d.writable&&d.value.length===0?42:0",
        "let p={n:42},o=Object.create(p);o.__proto__===p&&Object.prototype.__proto__===null?o.n:0",
        "let o={},p={x:42};o.__proto__=p;!Object.hasOwn(o,'__proto__')&&Object.getPrototypeOf(o)===p?o.x:0",
        "let o={};o.__proto__=1;Object.getPrototypeOf(o)===Object.prototype&&!Object.hasOwn(o,'__proto__')?42:0",
        "let o={};o.__proto__=null;Object.getPrototypeOf(o)===null&&!('__proto__' in o)?42:0",
        "let p={},o=Object.create(p);try{p.__proto__=o}catch{Object.getPrototypeOf(p)===Object.prototype?42:0}",
        "let g=Object.getOwnPropertyDescriptor(Object.prototype,'__proto__').get;g.call(1)"
        "===(0).constructor.prototype?42:0",
        "let p={x:42},o={};Reflect.set(Object.prototype,'__proto__',p,o)"
        "&&Reflect.get(Object.prototype,'__proto__',o)===p?o.x:0",
        "let p={x:42},s={['__proto__']:p},a=Object.assign({},s),b={...s};a.x===42"
        "&&!Object.hasOwn(a,'__proto__')&&Object.hasOwn(b,'__proto__')&&Object.getPrototypeOf(b)"
        "===Object.prototype?42:0",
        "let o={n:42},g=function(){return this.n};o.__defineGetter__('x',g);o.__lookupGetter__('x')===g"
        "&&o.propertyIsEnumerable('x')?o.x:0",
        "let o={},s=function(v){this.n=v};o.__defineSetter__('x',s);o.x=42;o.__lookupSetter__('x')===s?o.n:0",
        "let p={},o=Object.create(p),g=function(){throw 0};p.__defineGetter__('x',g);o.__lookupGetter__('x')"
        "===g&&o.__lookupSetter__('x')===undefined?42:0",
        "let p={get x(){throw 1}},o=Object.create(p);Object.defineProperty(o,'x',{value:42});"
        "o.__lookupGetter__('x')===undefined?o.x:0",
        "let k=Symbol(),o={};o.__defineGetter__(k,function(){return this.n+2});"
        "o.__defineSetter__(k,function(v){this.n=v});o[k]=40;o[k]",
        "let n=0,o={},k={toString(){n++;return 'x'}};"
        "try{o.__defineGetter__(k,0)}catch{typeof o.__defineGetter__==='function'&&n===0?42:0}",
        "let o={},k={[Symbol.toPrimitive] (h){return h==='string'?'x':'wrong'}};o.__defineGetter__(k,()=>42);o.x",
        "let o={};o.__defineGetter__('x',()=>42);let d=Object.getOwnPropertyDescriptor(o,'x');d.configurable"
        "&&d.enumerable&&d.set===undefined?d.get():0",
        "let a=[];a.__defineGetter__(2,()=>42);a.length===3&&a.__lookupGetter__('2')"
        "===Object.getOwnPropertyDescriptor(a,2).get?a[2]:0",
        "let f=Object.prototype.__lookupGetter__,g=function(){return 42},p={};"
        "Object.defineProperty(p,'x',{get:g});let o=Object.create(p),k={toString(){return eval(\"'x'\")}};"
        "f.call(o,k)===g?o.x:0",
        # Keep the original receiver even through a getter and a bound call.
        "let o={n:42,get toString(){delete this.toString;return function(){return this.n}}};o.toLocaleString()",
        "let o={n:41,toString(){this.n++;return 'X'}};"
        "Object.defineProperty(o,Symbol.toStringTag,{get:Object.prototype.toLocaleString});"
        "Object.defineProperty(o,'x',{set:Object.prototype.toString});(o.x=2)===2?o.n:0",
        "let o={n:41,toString(){this.n++;return 0}};Object.defineProperty(o,'x',{set:o.toLocaleString});"
        "(o.x=2)===2?o.n:0",
        "let o={get [Symbol.toStringTag](){return 'X'}};Object.defineProperty(o,'x',{get:o.toLocaleString});"
        "o.x==='[object X]'?42:0",
        "let n=0,p=(0).constructor.prototype;Object.defineProperty(p,'toString',{get(){'use strict';"
        "n=this===42?2:0;return function(){'use strict';return this===42?40+n:0}}});"
        "Object.prototype.toLocaleString.call(42)",
        "let o={toString(){throw 42}};try{o.toLocaleString()}catch(e){e}",
        "let o={toString:()=>undefined};o.toLocaleString()===undefined?42:0",
        "let s=Symbol(),o={toString(){return s}};o.toLocaleString()===s?42:0",
        "let f=function(){return this.n}.bind({n:42}),o={get toString(){return f}};o.toLocaleString(0)",
        "let o={n:42,get toString(){return eval('()=>this.n')}};o.toLocaleString()",
        "let l=Object.prototype.toLocaleString;delete Object.prototype.toString;try{l.call({})}catch{42}",
        "let o={toString:Function.prototype.call};function f(){return 42}f.toString=o.toString;"
        "Object.prototype.toLocaleString.call(f)",
        "let o={toString(){return 42}};Object.defineProperty(o,'x',{get:Object.prototype.toLocaleString});o.x",
        "let o={toString(){return 42}};let p={toString(){return o.toLocaleString()}};p.toLocaleString()",
        # The prototype setter is a normal inherited accessor. Replacing
        # or deleting its descriptor changes both read and write behavior.
        "let p=Object.prototype,d=Object.getOwnPropertyDescriptor(p,'__proto__');"
        "d.get.name==='get __proto__'&&d.set.name==='set __proto__'&&d.get.length===0&&d.set.length===1"
        "&&d.configurable&&!d.enumerable&&!('value' in d)&&!('writable' in d)?42:0",
        "let o={},p={x:42};(o.__proto__=p)===p&&o.__proto__===p?o.x:0",
        "let o={};o.__proto__=null;o.__proto__=42;Object.getPrototypeOf(o)===null?o.__proto__:0",
        "let a=[42],p={};a.__proto__===Array.prototype&&(a.__proto__=p)===p&&a.__proto__===p?a[0]:0",
        "function f(){return arguments.__proto__===Object.prototype?42:0}f()",
        "let o={},d=Object.getOwnPropertyDescriptor(Object.prototype,'__proto__');"
        "d.set.call(o,{n:42})===undefined&&d.set.call(1,{})===undefined?o.n:0",
        "let p=Object.prototype;let d=Object.getOwnPropertyDescriptor(p,'__proto__');"
        "delete p.__proto__;let o={};d.set.call(o,{n:42});d.get.call(o).n",
        "let p=Object.prototype;delete p.__proto__;let o={};o.__proto__=42;"
        "Object.hasOwn(o,'__proto__')&&Object.getPrototypeOf(o)===p?o.__proto__:0",
        "let p=Object.prototype;Object.defineProperty(p,'__proto__',{value:42});({}).__proto__",
        "let p=Object.prototype;p.__proto__=null;try{p.__proto__={}}catch{p.__proto__===null?42:0}",
        "let p=Object.prototype;let g=p.__lookupGetter__('__proto__'),s=p.__lookupSetter__('__proto__');"
        "let o={};s.call(o,{x:42});g.call(o).x",
        "let o={};Reflect.set(Object.prototype,'__proto__',{},42)&&Reflect.get(Object.prototype,'__proto__',"
        "'a')==='a'.constructor.prototype?42:0",
        # Accessor lookup must neither execute getters nor walk through
        # data properties or a descriptor missing the requested half.
        "let g=()=>42,o={};o.__defineSetter__('x',function(v){this.n=v});o.__defineGetter__('x',g);"
        "o.x=1;o.n===1&&o.__lookupGetter__('x')===g?o.x:0",
        "let o={x:0};o.__defineGetter__('x',()=>42)===undefined&&o.__lookupSetter__('x')===undefined?o.x:0",
        "let p={set x(v){throw 0}},o={__proto__:p,get x(){return 42}};"
        "o.__lookupSetter__('x')===undefined?o.x:0",
        "let o={},g=function(){return this.n};o.__defineGetter__(undefined,g);o.n=42;"
        "o.__lookupGetter__()===g?o.undefined:0",
        "let o={},s=Symbol(),g=()=>42,k={[Symbol.toPrimitive](){return s}};o.__defineGetter__(k,g);"
        "o.__lookupGetter__(s)===g?o[s]:0",
        "let o={},g=function(){return this.n},p={};p.__defineGetter__('x',g);"
        "let k={toString(){o.__proto__=p;return 'x'}};o.n=42;o.__lookupGetter__(k)===g?o.x:0",
        "let o={get x(){return 0}},k={toString(){delete o.x;return 'x'}};"
        "o.__lookupGetter__(k)===undefined?42:0",
        "let o={},g=function(){return this.n},k={toString(){g=null;return 'x'}};"
        "o.__defineGetter__(k,g);o.n=42;o.x",
        "let n=0,k={toString(){n++;throw 42}};try{({}).__defineSetter__(k,()=>0)}catch(e){n===1?e:0}",
        "let n=0,k={toString(){n++;return 'x'}};try{Object.prototype.__lookupGetter__.call(null,k)}"
        "catch{n===0?42:0}",
        "let o=Object.create(null);Object.prototype.__defineGetter__.call(o,'__proto__',()=>42);"
        "Object.getPrototypeOf(o)===null?o.__proto__:0",
        "let a=[];a.__defineSetter__(2,function(v){this.n=v});a[2]=42;a.length===3?a.n:0",
        "function f(x){arguments.__defineGetter__(0,()=>42);x=1;return arguments[0]}f(2)",
        "function f(x){arguments.__defineSetter__(0,v=>x=v);arguments[0]=42;return x}f(2)",
        "let a=[,],p=[];p.__defineGetter__(0,()=>42);a.__proto__=p;"
        "a.__lookupGetter__(0)===p.__lookupGetter__(0)?a[0]:0",
        "let p=''.constructor.prototype;p.__defineGetter__(0,()=>0);"
        "'a'.__lookupGetter__(0)===undefined&&''.__lookupGetter__(0)()===0?42:0",
        "let f=function(){};f.__lookupGetter__('prototype')===undefined&&f.__lookupGetter__('name')"
        "===undefined&&f.__lookupGetter__('length')===undefined?42:0",
        "let p=Object.prototype;let g=p.__defineGetter__.bind(42,'x');g(()=>0)===undefined"
        "&&(42).__lookupGetter__('x')===undefined?42:0",
        "let o={};o.__defineGetter__('x',Object.prototype.valueOf);o.x===o?42:0",
        "let a=[];with(a){__defineGetter__('x',()=>42)}a.x",
        "let toLocaleString=42;delete Object.prototype.toLocaleString;"
        "function f(){with(arguments){return toLocaleString}}f()",
        # Public key order is independent of the lazy installation order.
        "let p=Object.prototype;p.toLocaleString;p.__lookupSetter__;let a=Reflect.ownKeys(p);"
        "a.length===12&&a[1]==='__defineGetter__'&&a[4]==='__lookupGetter__'&&a[10]==='__proto__'"
        "&&a[11]==='toLocaleString'?42:0",
        "let p=Object.prototype;p.extra=0;delete p.__proto__;p.__proto__=42;let k=Reflect.ownKeys(p);"
        "k[11]==='extra'&&k[12]==='__proto__'?p[k[12]]:0",
        "let p=Object.prototype,d=Object.getOwnPropertyDescriptors(p);Object.hasOwn(d,'__proto__')"
        "&&d.__proto__.get===p.__lookupGetter__('__proto__')&&d.__defineSetter__.value.length===2"
        "&&d.__lookupGetter__.value.length===1?42:0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("({toString:0}).toLocaleString()", 30, "value is not callable", 1, "TypeError")
    fail("Object.prototype.toLocaleString.call(null)", 37, "cannot read property of null or undefined", 1, "TypeError")
    fail("let f=Object.prototype.toLocaleString;f()", 40, "cannot read property of null or undefined", 1, "TypeError")
    fail("let o={};o.__proto__=o", 11, "cannot set prototype", 1, "TypeError")
    fail("Object.prototype.__proto__={}", 17, "cannot set prototype", 1, "TypeError")
    for name in ("toLocaleString", "__defineGetter__", "__defineSetter__", "__lookupGetter__", "__lookupSetter__"):
        fail("new Object.prototype." + name + "()", 1, "value is not a constructor", 1, "TypeError")
        if name.startswith("__"):
            call = "Object.prototype." + name + ".call"
            fail(call + "(null)", len(call) + 1, "cannot convert null or undefined to object", 1, "TypeError")
    prefix = "let d=Object.getOwnPropertyDescriptor(Object.prototype,'__proto__');"
    for part in ("get", "set"):
        fail(prefix + "new d." + part, 69, "value is not a constructor", 1, "TypeError")
        fail(prefix + "d." + part + ".call(undefined,3)", 79,
             "cannot convert null or undefined to object", 1, "TypeError")
    fail("({}).__defineGetter__('x',{})", 22, "accessor must be callable", 1, "TypeError")
    fail("({}).__defineSetter__('x')", 22, "accessor must be callable", 1, "TypeError")
    fail("let o=Object.defineProperty({},'x',{value:42});o.__defineSetter__('x',()=>{})", 66,
         "cannot define property", 1, "TypeError")
    fail("[].__defineGetter__('length',()=>42)", 20, "cannot define property", 1, "TypeError")
    fail("'x'.__defineSetter__(0,()=>42)", 21, "cannot define property", 1, "TypeError")
    fail("let o={toString:Object.prototype.toLocaleString};o.toLocaleString()", 66,
         "call depth limit exceeded", 6, "LimitError")
    fail("let o=Object.create(Function.prototype);o.__lookupSetter__('arguments')", 59,
         "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("[].__lookupGetter__('join')", 20, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("with([]){__proto__}", 10, "unsupported with accessor", 4, "Unsupported")
    fail("Object.prototype.toLocaleString.call([])", 37, "unsupported array prototype property", 4, "Unsupported")
