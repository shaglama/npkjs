"""Single-property descriptor snapshots, key conversion and rejection."""


def check_own_descriptors(check, fail):
    for source in (
        "let d=Object.getOwnPropertyDescriptor({x:42},'x');d.writable&&d.enumerable&&d.configurable&&!('get' in d)?d.value:0",
        "let f=Object.getOwnPropertyDescriptor,o={x:42},d=f(o,'x'),e=f(o,'x');d.value=0;e!==d&&o.x===e.value&&Object.getPrototypeOf(d)===Object.prototype?o.x:0",
        "let o=Object.create({x:42});Reflect.getOwnPropertyDescriptor(o,'x')===undefined&&Object.getOwnPropertyDescriptor(o,'missing')===undefined?o.x:0",
        "let k=Symbol(),o={[k]:42};Reflect.getOwnPropertyDescriptor(o,k).value",
        "let n=0,o={get x(){n++;return this.y},set x(v){this.y=v}};let d=Reflect.getOwnPropertyDescriptor(o,'x');d.set.call(o,42);!n&&!('value' in d)&&!('writable' in d)?d.get.call(o):0",
        "let d=Object.getOwnPropertyDescriptor({get x(){throw 1}},'x');Object.hasOwn(d,'set')&&d.set===undefined&&d.get.name==='get x'?42:0",
        "let d=Object.getOwnPropertyDescriptor('ab',1);d.value==='b'&&d.enumerable&&!d.configurable&&!d.writable?42:0",
        "let f=Reflect.getOwnPropertyDescriptor,a=[,undefined],d=f(a,'length');d.writable&&!d.enumerable&&!d.configurable&&d.value===2&&f(a,0)===undefined&&f(a,1).value===undefined?42:0",
        "function f(x){x=42;let d=Object.getOwnPropertyDescriptor(arguments,0);x=0;return d.value}f(1)",
        "function f(){'use strict';let d=Reflect.getOwnPropertyDescriptor(arguments,'callee');return d.get===d.set&&typeof d.get==='function'&&!d.enumerable&&!d.configurable?42:0}f()",
        "function F(x,y){}let f=Object.getOwnPropertyDescriptor,a=f(F,'name'),b=f(F,'length');a.value==='F'&&b.value===2&&!a.writable&&!b.enumerable&&b.configurable?42:0",
        "function F(){}let d=Reflect.getOwnPropertyDescriptor(F,'prototype');d.writable&&!d.enumerable&&!d.configurable&&d.value===F.prototype&&d.value.constructor===F?42:0",
        "let d=Object.getOwnPropertyDescriptor(Object,'setPrototypeOf');!d.enumerable&&d.writable&&d.configurable&&d.value===Object.setPrototypeOf?42:0",
        "let d=Reflect.getOwnPropertyDescriptor(this,'Reflect');d.value===Reflect&&d.configurable&&d.writable&&!d.enumerable?42:0",
        "let o={x:42},n=0,k={[Symbol.toPrimitive] (h){n++;delete o.x;return h==='string'?'x':0}};Reflect.getOwnPropertyDescriptor(o,k)===undefined&&n===1&&!('x' in o)?42:0",
        "let k={get toString(){return ()=>eval(\"'x'\")}},o={x:42};Object.getOwnPropertyDescriptor.call(0,o,k).value",
        "let n=0,k={toString(){n++}};try{Object.getOwnPropertyDescriptor(null,k)}catch{n++}try{Reflect.getOwnPropertyDescriptor('x',k)}catch{n++}n===2&&typeof Reflect.getOwnPropertyDescriptor==='function'&&typeof Object.getOwnPropertyDescriptor==='function'?42:0",
        "let d=Object.getOwnPropertyDescriptor.bind(null,{'0':42});delete Object.getOwnPropertyDescriptor;d(-0).value",
        "let x=0,o={get x(){x++;return 1}};let d=Object.getOwnPropertyDescriptor(o,'x');Object.getOwnPropertyDescriptor(d,'get').enumerable&&!x?42:0",
        "let o={['__proto__']:42};Object.getOwnPropertyDescriptor(o,'__proto__').value",
        "let f=Reflect.getOwnPropertyDescriptor,p=Array.prototype;delete p.values;f(p,'values')===undefined&&f(p,Symbol.iterator).value===p[Symbol.iterator]?42:0",
        "let a=[1],k={toString(){a[0]=42;return '0'}};Object.getOwnPropertyDescriptor(a,k).value",
        "let o={set x(v){throw 1}},d=Object.getOwnPropertyDescriptor(o,'x');d.enumerable&&d.configurable&&Object.hasOwn(d,'get')&&d.get===undefined&&d.set.name==='set x'?42:0",
        "let o={x:undefined},d=Reflect.getOwnPropertyDescriptor(o,'x');'value' in d&&!('set' in d)&&d.value===undefined?42:0",
        "let o={x:-0},d=Object.getOwnPropertyDescriptor(o,'x');Object.is(d.value,-0)?42:0",
        "let o={x:42n},d=Reflect.getOwnPropertyDescriptor(o,'x');delete o.x;d.value===42n?42:0",
        "let d=Object.getOwnPropertyDescriptor(Object,'prototype');!d.configurable&&!d.enumerable&&!d.writable&&d.value===Object.prototype?42:0",
        "let f=Object.getOwnPropertyDescriptor,a=f(Object,'getOwnPropertyDescriptor'),b=f(Reflect,'getOwnPropertyDescriptor');a.value!==b.value&&a.value===f&&a.configurable&&a.writable&&!a.enumerable&&b.value===Reflect.getOwnPropertyDescriptor?42:0",
        "let a=Object.getOwnPropertyDescriptor,b=Reflect.getOwnPropertyDescriptor;a.length===2&&a.name==='getOwnPropertyDescriptor'&&b.name===a.name&&b.length===2&&!('prototype' in a)?42:0",
        "let f=Object.getOwnPropertyDescriptor;delete Reflect.getOwnPropertyDescriptor;f(Reflect,'getOwnPropertyDescriptor')===undefined&&f(Object,'getOwnPropertyDescriptor').value===f?42:0",
        "let f=Reflect.getOwnPropertyDescriptor;Object.getOwnPropertyDescriptor=42;f(Object,'getOwnPropertyDescriptor').value",
        "let n=0;try{new Reflect.getOwnPropertyDescriptor(++n,++n)}catch{n++}try{new Object.getOwnPropertyDescriptor(++n,++n)}catch{n===5?42:0}",
        "let f=Object.getOwnPropertyDescriptor;let d=f({undefined:42});d.value",
        "let f=Object.getOwnPropertyDescriptor;f({null:42},null).value",
        "let a='😀',f=Object.getOwnPropertyDescriptor;f(a,0).value+f(a,1).value===a?42:0",
        "let d=Object.getOwnPropertyDescriptor('abc','length');d.value===3&&!d.enumerable&&!d.writable&&!d.configurable?42:0",
        "let f=Object.getOwnPropertyDescriptor;f(1,'valueOf')===undefined&&f(1n,'toString')===undefined&&f(Symbol(),'description')===undefined?42:0",
        "let a=[];a[4294967294]=42;let d=Object.getOwnPropertyDescriptor(a,4294967294);d.enumerable&&a.length===4294967295?d.value:0",
        "let a=[],k=Symbol();a[k]=42;a[1]=2;Reflect.getOwnPropertyDescriptor(a,k).value",
        "function f(){let d=Reflect.getOwnPropertyDescriptor(arguments,'callee');return d.value===f&&!d.enumerable&&d.writable&&d.configurable?42:0}f()",
        "function f(){'use strict';let d=Object.getOwnPropertyDescriptor(arguments,'callee');try{d.get()}catch{return d.get.name===''&&d.get.length===0?42:0}}f()",
        "function f(x){let a=arguments,k={toString(){x=42;return '0'}};return Reflect.getOwnPropertyDescriptor(a,k).value}f(1)",
        "function f(){let d=Object.getOwnPropertyDescriptor(arguments,Symbol.iterator);return d.value===Array.prototype.values&&d.configurable&&!d.enumerable&&d.writable?42:0}f()",
        "let f=(function test(a,b){}).bind(0,3),g=Reflect.getOwnPropertyDescriptor;g(f,'name').value==='bound test'&&g(f,'length').value===1&&g(f,'prototype')===undefined?42:0",
        "let f=()=>0;delete f.name;delete f.length;let d=Object.getOwnPropertyDescriptor;!d(f,'name')&&!d(f,'length')&&!d(f,'prototype')?42:0",
        "let k=Symbol(),o={get [k](){return this.n},n:42};Object.getOwnPropertyDescriptor(o,k).get.call(o)",
        "let k={[Symbol.toPrimitive](hint){if(hint!=='string')throw 0;return Symbol.iterator}};Reflect.getOwnPropertyDescriptor({[Symbol.iterator]:42},k).value",
        "let o={x:2},k={toString(){return {}},valueOf(){o.x+=40;return 'x'}};Object.getOwnPropertyDescriptor(o,k).value",
        "let o={x:0},k={get toString(){o.x=42;throw o}};try{Reflect.getOwnPropertyDescriptor(o,k)}catch(e){e===o?e.x:0}",
        "let f=Object.getOwnPropertyDescriptor,k={toString(){return f({key:'x'},'key').value}};f({x:42},k).value",
        "let o={get x(){return 42}},d=Object.getOwnPropertyDescriptor(o,'x');delete o.x;d.get()",
        "let p={x:40},o=Object.create(p),f=Reflect.getOwnPropertyDescriptor;let a=f(o,'x');o.x+=2;a===undefined?f(o,'x').value:0",
        "let g=Object.getOwnPropertyDescriptor;let d=g(Reflect,Symbol.toStringTag);d.value==='Reflect'&&d.configurable&&!d.writable&&!d.enumerable?42:0",
        "let d=Object.getOwnPropertyDescriptor(Function.prototype,'call');d.value===Function.prototype.call&&d.writable&&d.configurable&&!d.enumerable?42:0",
        "let f=Object.getOwnPropertyDescriptor,k={toString(){delete Array.prototype.entries;return 'entries'}};f(Array.prototype,k)===undefined?42:0",
        "let p=Array.prototype;p.map=42;Reflect.getOwnPropertyDescriptor(p,'map').value",
        "let d=Object.getOwnPropertyDescriptor(Object.create(null),'x');d===undefined?42:0",
        "let o={x:42},k={toString(){delete Reflect.getOwnPropertyDescriptor;return 'x'}};Reflect.getOwnPropertyDescriptor.apply(0,[o,k]).value",
        "let f=Object.getOwnPropertyDescriptor;let o={x:{n:40}},d=f(o,'x');o.x.n+=2;o.x=null;d.value.n",
        "let o={x:42},f=Object.getOwnPropertyDescriptor.bind(0,o,'x');function g(){'use strict';return f()}g().value",
        "let o={x:42},d=Object.getOwnPropertyDescriptor(o,'x');delete d.writable;d.value=1;!('writable' in d)&&o.x===42?o.x:0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.getOwnPropertyDescriptor(null,0)", 32, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Reflect.getOwnPropertyDescriptor('x',0)", 33, "Reflect.getOwnPropertyDescriptor requires an object", 1, "TypeError")
    fail("new Object.getOwnPropertyDescriptor({},'x')", 1, "value is not a constructor", 1, "TypeError")
    fail("Object.getOwnPropertyDescriptor(Array.prototype,'map')", 32, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("Reflect.getOwnPropertyDescriptor(Function.prototype,'caller')", 33, "unsupported intrinsic descriptor", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.getOwnPropertyDescriptor(e,'message')}", 52, "unsupported property access", 4, "Unsupported")
