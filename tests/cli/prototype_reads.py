"""Observable prototypes, creation and the realm's Reflect object."""


def check_prototype_reads(check, fail):
    for source in (
        "Object.getPrototypeOf(Object.prototype)===null&&Object.getPrototypeOf({})===Object.prototype?42:0",
        "Object.getPrototypeOf(1)===(1).constructor.prototype&&Object.getPrototypeOf('s')===''.constructor.prototype?42:0",
        "let n=0;try{Object.getPrototypeOf(null)}catch{n++}try{Reflect.getPrototypeOf(1)}catch{n++}n===2&&typeof Object.getPrototypeOf==='function'&&typeof Reflect==='object'?42:0",
        "function f(){return Object.getPrototypeOf(arguments)}f()===Object.prototype&&Reflect.getPrototypeOf([])===Array.prototype?42:0",
        "let a=[],i=a.values(),p=Object.getPrototypeOf(i);p===Object.getPrototypeOf(a.entries())&&p.next===i.next?42:0",
        "let a=Object.create(null),b=Object.create(a,undefined);a.x=42;Object.getPrototypeOf(a)===null&&!Object.hasOwn(b,'x')?b.x:0",
        "let r=Reflect;delete globalThis.Reflect;typeof Reflect==='undefined'&&r.getPrototypeOf(r)===Object.prototype&&r.toString()==='[object Reflect]'?42:0",
        # No Array binding in this script. A membership walk can skip
        # an unseen prototype, but a read must expose the real array.
        "let p=Object.getPrototypeOf([]);p.constructor.isArray(p)&&p===Reflect.getPrototypeOf([42])&&"
        "Object.getPrototypeOf(p)===Object.prototype?42:0",
        "let p=Reflect.getPrototypeOf([]),q=eval('Array.prototype');p===q&&p===Object.getPrototypeOf(new q.constructor)?42:0",
        "let p=Object.getPrototypeOf;let a=[].keys(),s='🌍'[Symbol.iterator]();"
        "p(a)!==p(s)&&p(p(a))===p(p(s))&&p(p(p(a)))===Object.prototype?42:0",
        "let p=Object.getPrototypeOf;function F(){}let g=F.bind(null);"
        "p(g)===p(F)&&p(F)===Function.prototype&&p(p(g))===Object.prototype&&p(F.prototype)===Object.prototype?42:0",
        "let p=Reflect.getPrototypeOf;function F(){}let x=new F,y=F.prototype;F.prototype=[];"
        "p(x)===y&&p(new F)===F.prototype&&p(F.prototype)===Array.prototype?42:0",
        "let p=Object.getPrototypeOf;function f(){'use strict';arguments.x=1;return p(arguments)===p({})}"
        "f()&&p(()=>0)===p(f)&&p(({m(){}}).m)===p(f)&&p(eval)===p(Object)?42:0",
        "let p=Object.getPrototypeOf,s=Symbol();p(s)===p(Object(s))&&p(true)===p(false)&&p(0n)===p(Object(1n))"
        "&&p('x')!==p(1)&&p(s)!==p(1n)?42:0",
        "let x={get __proto__(){throw 1},get constructor(){throw 2},get [Symbol.toPrimitive](){throw 3}};"
        "Object.getPrototypeOf(x)===Object.prototype&&Reflect.getPrototypeOf(x)===Object.prototype?42:0",
        "let a=Object.getPrototypeOf,b=Reflect.getPrototypeOf; a!==b&&a.name===b.name&&a.name==='getPrototypeOf'"
        "&&a.length===1&&b.length===1&&Object.create.length===2&&Object.create.name==='create'?42:0",
        "let p=Object.getPrototypeOf,q=Reflect.getPrototypeOf;delete Object.getPrototypeOf;delete Reflect.getPrototypeOf;"
        "!('getPrototypeOf' in Object)&&!('getPrototypeOf' in Reflect)&&p.call(null,[])===q.apply({},[[]])?42:0",
        "let p={x:42},o=Object.create.bind(undefined,p)();Reflect.getPrototypeOf.bind(7,o)()===p?o.x:0",
        "let n=0;try{Reflect.getPrototypeOf(null,++n)}catch{n===1?42:0}",
        "let n=0;try{new Object.getPrototypeOf(++n)}catch{n++}try{new Reflect.getPrototypeOf(++n)}catch{n++}"
        "try{new Object.create(++n)}catch{n===5?42:0}",
        "let n=0,p={a:1,get x(){n++;return this.y+2}};let o=Object.create(p);o.y=40;"
        "!n&&o.x===42&&n===1&&p.isPrototypeOf(o)&&!o.hasOwnProperty('a')?42:0",
        "let p=[40],a=Object.create(p);a[0]+=2;!Array.isArray(a)&&a instanceof Array&&p[0]===40?a[0]:0",
        "let f=()=>42,o=Object.create(f);typeof o==='object'&&Object.getPrototypeOf(o)===f&&o instanceof Function?42:0",
        "let o=Object.create(null);o.__proto__=42;Reflect.getPrototypeOf(o)===null&&!('constructor' in o)?o.__proto__:0",
        "let n=0;try{Object.create(1,{get x(){n++}})}catch{n===0?42:0}",
        "let a=Object.create(null,undefined,1),b=Object.create(null);a!==b&&Object.getPrototypeOf(b)===null?42:0",
        # The identifier and global property share changes. Lexical
        # declarations can still shadow the property.
        "let r=this['Re'+'flect'];r===Reflect&&Object.getPrototypeOf(r)===Object.prototype&&r.toString()==='[object Reflect]'?42:0",
        "Object.hasOwn(this,'Reflect')&&!this.propertyIsEnumerable('Reflect')&&"
        "!Reflect.propertyIsEnumerable('getPrototypeOf')&&!Reflect.propertyIsEnumerable(Symbol.toStringTag)?42:0",
        "let o={__proto__:this};o.Reflect===Reflect&&!Object.hasOwn(o,'Reflect')&&'Reflect' in o?42:0",
        "let k=Symbol.toStringTag;Reflect[k]='other';let a=Reflect[k];delete Reflect[k];"
        "a==='Reflect'&&Reflect.toString()==='[object Object]'?42:0",
        "let r=Reflect;delete Reflect;let ok=!('Reflect' in this);this.Reflect=42;"
        "ok&&this.propertyIsEnumerable('Reflect')&&r.getPrototypeOf(r)===Object.prototype?Reflect:0",
        "let r=Reflect;Reflect=40;this.Reflect+=2;r.getPrototypeOf(r)===Object.prototype?Reflect:0",
        "delete this.Reflect;typeof Reflect==='undefined'&&!Object.hasOwn(this,'Reflect')?42:0",
        "let Reflect=42;this.Reflect.getPrototypeOf({})===Object.prototype?Reflect:0",
        "function Reflect(){return 42}this.Reflect===Reflect&&!delete this.Reflect?Reflect():0",
        "var Reflect;let r=Reflect;this.Reflect=42;r.getPrototypeOf(r)===Object.prototype?Reflect:0",
        "let r=Reflect;eval('function Reflect(){return 42}');this.Reflect!==r?this.Reflect():0",
        "let r=Reflect;delete Reflect;eval('var Reflect');Object.hasOwn(this,'Reflect')&&Reflect===undefined?42:0",
        "function f(){eval('var Reflect=42');return Reflect}let n=f();typeof this.Reflect==='object'?n:0",
        "function f(Reflect){return eval('Reflect')}f(42)",
        "'use strict';let a=globalThis;try{Reflect=(delete a.Reflect,1)}catch{typeof Reflect==='undefined'?42:0}",
        "let saved=Reflect;globalThis=42;Reflect===this.Reflect&&saved===Reflect?globalThis:0",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.getPrototypeOf(null)", 22, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Reflect.getPrototypeOf(1)", 23, "Reflect.getPrototypeOf requires an object", 1, "TypeError")
    fail("Object.create(null,null)", 14, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Object.create(1)", 14, "prototype must be an object or null", 1, "TypeError")
