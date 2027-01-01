"""Identity, own property and prototype queries through the public intrinsics."""


def check_object_queries(check, fail):
    for source in (
        "Object.is(NaN,0/0)&&!Object.is(0,-0)&&Object.is(-0,-0)?42:0",
        "let s=Symbol('x'),a={};Object.is(s,s)&&!Object.is(s,Symbol('x'))&&Object.is(a,a)&&!Object.is(a,{})&&Object.is(42n,42n)?42:0",
        "let f=Object.is;f.name==='is'&&f.length===2&&f()&&!f(42)&&!('is' in {...Object})?42:0",
        "let o={__proto__:{get y(){throw 1}},get x(){throw 2}};Object.hasOwn(o,'x')&&!Object.hasOwn(o,'y')?42:0",
        "let k=Symbol(),o={__proto__:null,[k]:42};Object.hasOwn(o,k)&&Object.prototype.hasOwnProperty.call(o,k)?o[k]:0",
        "let a=[,42];!Object.hasOwn(a,0)&&a.hasOwnProperty(1)&&Object.hasOwn(a,'length')&&!a.propertyIsEnumerable('length')?a[1]:0",
        "function f(x){delete arguments[0];return !Object.hasOwn(arguments,0)&&arguments.hasOwnProperty('callee')&&!arguments.propertyIsEnumerable('callee')?x:0}f(42)",
        "let g=(function f(a){}).bind(null);Object.hasOwn(g,'length')&&g.hasOwnProperty('name')&&!g.hasOwnProperty('prototype')&&!g.propertyIsEnumerable('name')?42:0",
        "Object.hasOwn('🌍',1)&&'🌍'.propertyIsEnumerable(0)&&!'🌍'.propertyIsEnumerable('length')?42:0",
        "let n=0,k={toString(){n++;return 'x'}};try{Object.hasOwn(null,k)}catch{typeof Object.hasOwn==='function'?42-n:0}",
        "let n=0,k={toString(){n++;return 'x'}};try{Object.prototype.hasOwnProperty.call(null,k)}catch{n+41}",
        "let n=0,k={toString(){n++;return 'x'}};try{Object.prototype.propertyIsEnumerable.call(null,k)}catch{n+41}",
        "let o={x:0},k={[Symbol.toPrimitive] (hint){if(hint==='string')delete o.x;return eval(\"'x'\")}};!Object.hasOwn(o,k)?42:0",
        "function F(){}let a=new F,F0=F.prototype;F.prototype={};F0.isPrototypeOf(a)&&!F.prototype.isPrototypeOf(a)&&!a.isPrototypeOf(a)?42:0",
        "let p=Object.prototype.isPrototypeOf;p.call(null,0)===false&&Function.prototype.isPrototypeOf(eval.bind(null))&&Array.prototype.isPrototypeOf([])?42:0",
        # SameValue never converts either operand. Extra arguments still run.
        "let x={[Symbol.toPrimitive](){throw 1}},n=0;"
        "Object.is(x,x,n++)&&!Object.is(x,0)&&Object.is('a'+'b','ab')&&n===1?42:0",
        "let f=Object.is.bind(null,-0);f.apply(0,[-0])&&!f.call(null,0)&&!Object.is(42,42n)?42:0",
        "let p=Object.prototype;Object.hasOwn.name==='hasOwn'&&Object.hasOwn.length===2&&"
        "p.hasOwnProperty.length===1&&p.propertyIsEnumerable.length===1&&p.isPrototypeOf.length===1?42:0",
        "let o={undefined:42};Object.hasOwn(o)&&o.hasOwnProperty()&&o.propertyIsEnumerable()?o.undefined:0",
        "let o={get x(){throw 1},set y(v){throw 2}};o.propertyIsEnumerable('x')&&o.hasOwnProperty('y')?42:0",
        "function f(){'use strict';return arguments.hasOwnProperty('callee')&&!arguments.propertyIsEnumerable('callee')?42:0}f()",
        "function f(){}let p=f.prototype;delete f.name;delete Function.prototype.name;f.name=1;"
        "f.propertyIsEnumerable('name')&&f.hasOwnProperty('prototype')&&!f.propertyIsEnumerable('prototype')&&"
        "p.hasOwnProperty('constructor')&&!p.propertyIsEnumerable('constructor')?42:0",
        "let a=[];a[4294967294]=42;a[4294967295]=1;delete a[4294967294];"
        "!a.hasOwnProperty(4294967294)&&a.propertyIsEnumerable(4294967295)?42:0",
        "let o={x:42},k={get toString(){delete o.x;return ()=>({})},valueOf(){o.x=42;return 'x'}};"
        "Object.hasOwn.apply(null,[o,k])?o.x:0",
        "let s=Symbol('s'),o={[s]:42},k={[Symbol.toPrimitive](){return eval('s')}};"
        "Object.prototype.propertyIsEnumerable.bind(o)(k)?o[s]:0",
        "let o={true:42},k={toString:Object.is};o.hasOwnProperty(k)?o.true:0",
        "let o={false:42},k={toString:Object.prototype.hasOwnProperty};Object.hasOwn(o,k)?o.false:0",
        "let o={x:42},k={toString(){return o.hasOwnProperty({toString(){return 'x'}})?'x':'y'}};"
        "o.propertyIsEnumerable(k)?o.x:0",
        "let o={},k={get toString(){throw 40}};try{Object.hasOwn(o,k)}catch(e){o.x=2;o.hasOwnProperty('x')?e+o.x:0}",
        "let k={[Symbol.toPrimitive](){throw 42}};try{Object.prototype.propertyIsEnumerable.call(null,k)}catch(e){e}",
        "let f=Object.prototype.isPrototypeOf;try{f.call(null,{})}catch{!f(42)?42:0}",
        "let p={get [Symbol.hasInstance](){throw 1}},o={__proto__:p};"
        "p.isPrototypeOf(o)&&!p.isPrototypeOf({__proto__:null})&&!p.isPrototypeOf(p)?42:0",
        "let p=Object.prototype;function f(){return p.isPrototypeOf(arguments)&&!Array.prototype.isPrototypeOf(arguments)}"
        "p.isPrototypeOf(Array.prototype)&&p.isPrototypeOf(Function.prototype)&&f()?42:0",
        # Own checks, inheritance, deletion and replacement all see the
        # same method, even when the first operation is not a read.
        "let p=Object.prototype,h=Object.hasOwn;h(p,'hasOwnProperty')&&!h({},'hasOwnProperty')&&"
        "h(Object,'is')&&!h(p,'is')&&h(Function.prototype,'bind')&&h(Array.prototype,'map')?42:0",
        "let p=Object.prototype;delete p.hasOwnProperty;delete Object.is;"
        "!('hasOwnProperty' in [])&&!Object.hasOwn(Object,'is')&&Object.is===undefined?42:0",
        "Object.is=()=>42;Object.prototype.propertyIsEnumerable=()=>0;"
        "!Object.prototype.hasOwnProperty.call({...Object},'is')?Object.is()+[].propertyIsEnumerable():0",
        "let p=Object.prototype;delete p.propertyIsEnumerable;p.propertyIsEnumerable=42;"
        "({...p}).propertyIsEnumerable===42&&[].propertyIsEnumerable===42?42:0",
        "let o={__proto__:Object};o.hasOwn(o,'is')===false&&o.is(1,1)&&'is' in o?42:0",
        "let a=[42];with(a){hasOwnProperty(0)&&propertyIsEnumerable('0')?a[0]:0}",
        "function f(){with(arguments){return hasOwnProperty('length')&&propertyIsEnumerable(0)?42:0}}f(1)",
        "let isPrototypeOf=42;delete Object.prototype.isPrototypeOf;with([]){isPrototypeOf}",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("new Object.is(1,1)", 1, "value is not a constructor", 1, "TypeError")
    fail("Object.hasOwn(null,'x')", 14, "cannot convert null or undefined to object", 1, "TypeError")
