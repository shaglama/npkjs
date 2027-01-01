"""Bulk own descriptors, including non-enumerable and Symbol keys."""


def check_bulk_descriptors(check, fail):
    for source in (
        "let a=Object.getOwnPropertyDescriptors({x:40,y:2});a.x.value+a.y.value",
        "let o=Object.create({x:1});o.y=42;let d=Object.getOwnPropertyDescriptors(o);!('x' in d)&&Object.getPrototypeOf(d)===Object.prototype?d.y.value:0",
        "let o=Object.create(null);o.__proto__=42;let d=Object.getOwnPropertyDescriptors(o);Object.getPrototypeOf(d)===Object.prototype&&Object.hasOwn(d,'__proto__')?d.__proto__.value:0",
        "let k=Symbol(),o={[k]:42,x:2},d=Object.getOwnPropertyDescriptors(o);d[k].enumerable&&d[k].configurable?d[k].value:0",
        "let n=0,o={get x(){n++;throw 1},get y(){return 42}};let d=Object.getOwnPropertyDescriptors(o);!n&&d.x.set===undefined&&!('value' in d.x)?d.y.get():0",
        "let o={get x(){return this.n},set x(v){this.n=v}},d=Object.getOwnPropertyDescriptors(o);delete o.x;d.x.set.call(o,42);d.x.get.call(o)",
        "let f=Object.getOwnPropertyDescriptors,o={x:42},a=f(o),b=f(o);a.x.value=0;b!==a&&b.x!==a.x&&o.x===b.x.value?o.x:0",
        "let f=Object.getOwnPropertyDescriptors,d=f([,undefined,42]);!('0' in d)&&d[1].value===undefined&&!d.length.enumerable&&d.length.value===3?d[2].value:0",
        "let a=[];a[4294967294]=42;a.x=0;let d=Object.getOwnPropertyDescriptors(a);d.length.value===4294967295&&d.x.value===0?d[4294967294].value:0",
        "let f=Object.getOwnPropertyDescriptors,d=f('abc');!d[0].writable&&!d[0].configurable&&d[1].value==='b'&&d.length.value===3?42:0",
        "function F(a,b){}let d=Object.getOwnPropertyDescriptors(F);d.length.value===2&&d.name.value==='F'&&d.prototype.value.constructor===F&&!d.prototype.configurable?42:0",
        "let g=(function test(x){}).bind(0,1),d=Object.getOwnPropertyDescriptors(g);d.name.value==='bound test'&&d.length.value===0&&!('prototype' in d)?42:0",
        "function f(x){x=42;let d=Object.getOwnPropertyDescriptors(arguments);x=0;return d.callee.value===f&&d[Symbol.iterator].value===Array.prototype.values?d[0].value:0}f(1)",
        "function f(){'use strict';let d=Object.getOwnPropertyDescriptors(arguments);return d.callee.get===d.callee.set&&!d.callee.configurable?42:0}f()",
        "let o={x:42},d=Object.getOwnPropertyDescriptors(o),q=Object.getOwnPropertyDescriptor(d,'x');q.writable&&q.enumerable&&q.configurable?q.value.value:0",
        "let o={get x(){throw 1},y:42};Object.getOwnPropertyDescriptor=()=>{throw 2};Object.getOwnPropertyDescriptors(o).y.value",
        "let f=Object.getOwnPropertyDescriptors.bind(0);delete Object.getOwnPropertyDescriptors;f.call(null,{x:42}).x.value",
        "let f=Object.getOwnPropertyDescriptors,d=f(Object);f.length===1&&d.getOwnPropertyDescriptors.value===f&&d.hasOwn.value===Object.hasOwn&&d.create.value===Object.create?42:0",
        "let f=Object.getOwnPropertyDescriptors;delete Object.hasOwn;let d=f(Object);!('hasOwn' in d)&&d.is.value===Object.is?42:0",
        "let d=Object.getOwnPropertyDescriptors(Reflect);d[Symbol.toStringTag].value==='Reflect'&&d.getOwnPropertyDescriptor.value===Reflect.getOwnPropertyDescriptor?42:0",
        "let k='x',o={x:42},f=Object.getOwnPropertyDescriptors;eval('f(o)')[k].value",
        "let f=Object.getOwnPropertyDescriptors,n=0;try{f(null)}catch{n++}try{f()}catch{n++}try{new f({})}catch{n++}typeof f==='function'&&n===3?42:0",
        "let f=Object.getOwnPropertyDescriptors,d=Object.getOwnPropertyDescriptor(Object,f.name);"
        "f.name==='getOwnPropertyDescriptors'&&f.length===1&&!('prototype' in f)"
        "&&d.value===f&&d.writable&&d.configurable&&!d.enumerable?42:0",
        "let f=Object.getOwnPropertyDescriptors;Object.getOwnPropertyDescriptors=42;"
        "f.apply(null,[Object]).getOwnPropertyDescriptors.value",
        "let f=Object.getOwnPropertyDescriptors;delete Object.getOwnPropertyDescriptors;"
        "let d=f(Object);!Object.hasOwn(d,'getOwnPropertyDescriptors')&&d.is.value===Object.is?42:0",
        "let f=Object.getOwnPropertyDescriptors;delete Object.name;Object.name=42;!('name' in f(Object))?42:0",
        "let p=Object.prototype,d=Object.getOwnPropertyDescriptors(p);"
        "d.constructor.value===Object&&d.hasOwnProperty.value===p.hasOwnProperty&&d.valueOf.value===p.valueOf?42:0",
        "delete Object.prototype.isPrototypeOf;Object.prototype.hasOwnProperty=42;"
        "let d=Object.getOwnPropertyDescriptors(Object.prototype);!Object.hasOwn(d,'isPrototypeOf')?d.hasOwnProperty.value:0",
        "let d=Object.getOwnPropertyDescriptors(this);!d.Reflect.enumerable&&d.Reflect.value===Reflect?42:0",
        "let f=Object.getOwnPropertyDescriptors;delete Reflect;this.Reflect=42;f(this).Reflect.value",
        "let f=Object.getOwnPropertyDescriptors,o={get a(){throw 1},set b(v){throw 2},c:42},d=f(o);"
        "d.b.get===undefined&&d.a.set===undefined&&d.a.get===f(o).a.get?d.c.value:0",
        "let n=0,p={get x(){n++;throw 1},get y(){n++;throw 2}},o=Object.setPrototypeOf({x:42},p);"
        "let d=Object.getOwnPropertyDescriptors(o);!n&&Object.hasOwn(d,'x')&&!('y' in d)?d.x.value:0",
        "let a=Symbol('k'),b=Symbol('k'),o={[a]:2,k:1,[b]:40},d=Object.getOwnPropertyDescriptors(o);"
        "delete o[a];d[a].value+d[b].value",
        "let d=Object.getOwnPropertyDescriptors({['__proto__']:42,constructor:0,toString:2});"
        "Object.getPrototypeOf(d)===Object.prototype&&d.constructor.value===0?d.__proto__.value:0",
        "let f=Object.getOwnPropertyDescriptors,d=f('A\\u{1f680}');"
        "d.length.value===3&&d[1].value==='\\ud83d'&&d[2].value==='\\ude80'?42:0",
        "let f=Object.getOwnPropertyDescriptors,s=Object('a');s[2]=40;s.y=2;let d=f(s);"
        "d[0].value==='a'&&!('1' in d)&&!d.length.writable?d[2].value+d.y.value:0",
        "let f=Object.getOwnPropertyDescriptors;!('length' in f(1))&&!('name' in f(true))"
        "&&!('description' in f(Symbol()))&&!('x' in f(1n))&&f('').length.value===0?42:0",
        "function F(){}delete F.name;let d=Object.getOwnPropertyDescriptors(F);"
        "!('name' in d)&&d.length.value===0&&d.prototype.value===F.prototype?42:0",
        "function F(a){}delete F.length;let d=Object.getOwnPropertyDescriptors(F);"
        "!('length' in d)&&d.name.value==='F'&&d.prototype.value.constructor===F?42:0",
        "function F(){}F[2]=42;F.x=1;let d=Object.getOwnPropertyDescriptors(F);"
        "F.prototype=0;d.prototype.value.constructor===F&&d.x.value===1?d[2].value:0",
        "let f=Object.getOwnPropertyDescriptors,d=f(f);d.name.value===f.name&&!d.length.enumerable"
        "&&!d.name.writable&&d.name.configurable&&d.length.value===1?42:0",
        "let a=[1,2,3];delete a[1];a[Symbol.iterator]=42;let d=Object.getOwnPropertyDescriptors(a);"
        "a.length=0;d.length.value===3&&!d.length.configurable&&d.length.writable&&!('1' in d)?d[Symbol.iterator].value:0",
        "function f(x){delete arguments[0];x=0;arguments[1]=42;delete arguments.length;"
        "let d=Object.getOwnPropertyDescriptors(arguments);return !('length' in d)&&!('0' in d)?d[1].value:0}f(2)",
        "function g(){let a=arguments;delete a.callee;delete a[Symbol.iterator];"
        "let d=Object.getOwnPropertyDescriptors(a);return !('callee' in d)&&!(Symbol.iterator in d)?d[0].value:0}g(42)",
        "let n=0,o={get [Symbol.toPrimitive](){n++;throw 1},get [Symbol.toStringTag](){n++;throw 2},x:42};"
        "let d=Object.getOwnPropertyDescriptors(o);!n&&d[Symbol.toPrimitive].get?d.x.value:0",
        "let v={n:40},o={x:v,y:v},d=Object.getOwnPropertyDescriptors(o);"
        "v.n++;o.y=0;d.x.value===d.y.value&&d.x!==d.y?d.y.value.n+1:0",
        "let f=Object.getOwnPropertyDescriptors,o={x:1},d=f(o,o.x=42);d.x.value",
        "let x=0;try{Object.getOwnPropertyDescriptors(undefined)}catch(e){x=42}x",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    # Changing only the hole count must leave the cost of inspection
    # unchanged, even at the largest possible array length.
    stats = {}
    for wide in (0, 1):
        source = (f"let a=Array(1+4294967294*{wide});a[0]=42;"
                  "let d=Object.getOwnPropertyDescriptors(a);d.length.value===a.length?d[0].value:0")
        stats = check(["--gc-stress", "--stats", "-p", source], b"42\n", stats=stats)

    fail("Object.getOwnPropertyDescriptors(null)", 33, "cannot convert null or undefined to object", 1, "TypeError")
    fail("new Object.getOwnPropertyDescriptors({})", 1, "value is not a constructor", 1, "TypeError")
    fail("Object.getOwnPropertyDescriptors()", 33, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Object.getOwnPropertyDescriptors(Array.prototype)", 33, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("Object.getOwnPropertyDescriptors(Function.prototype)", 33, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.getOwnPropertyDescriptors(e)}", 53, "unsupported property access", 4, "Unsupported")
