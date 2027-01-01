"""Observable prototype changes and rejection without mutation."""


def check_prototype_changes(check, fail):
    for source in (
        "let p={get x(){return this.n+2}},o={n:40};Object.setPrototypeOf(o,p)===o&&p.isPrototypeOf(o)?o.x:0",
        "let a=[,2],p={0:40};Reflect.setPrototypeOf(a,p)&&Array.isArray(a)&&!(a instanceof Array)?a[0]+a[1]:0",
        "function F(){}let p={x:42},g=F.bind(null);Object.setPrototypeOf(F,p);Object.getPrototypeOf(g)===Function.prototype&&new g instanceof F?F.x:0",
        "let p={},o={__proto__:p};!Reflect.setPrototypeOf(p,o)&&p.isPrototypeOf(o)&&!o.isPrototypeOf(p)?42:0",
        "let p=Object.prototype;Reflect.setPrototypeOf(p,null)&&!Reflect.setPrototypeOf(p,{})&&Object.getPrototypeOf(p)===null?42:0",
        "let n=0;try{Object.setPrototypeOf(1,0)}catch{n++}try{Reflect.setPrototypeOf(1,null)}catch{n++}Object.setPrototypeOf(42,null)===42&&n===2?42:0",
        "let p={};try{Object.setPrototypeOf(p,p)}catch{typeof Object.setPrototypeOf==='function'&&Object.getPrototypeOf(p)===Object.prototype?42:0}",
        "let p={},o=Object.create(p);Reflect.setPrototypeOf(o,null)&&Object.getPrototypeOf(o)===null&&!('toString' in o)?42:0",
        "let p={n:40},a=[2];a.x=0;Object.setPrototypeOf(a,p);a.n+a[0]+a.x",
        "let p={get 0(){return this.n}},a=[,2];a.n=40;Object.setPrototypeOf(a,p);a[0]+a[1]",
        "function f(x){let a=arguments,p={y:2};Object.setPrototypeOf(a,p);a[0]=40;return x+a.y}f(0)",
        "function F(){}let p={y:42};Object.setPrototypeOf(F.prototype,p);new F().y",
        "let f=()=>42;Object.setPrototypeOf(f,null);Object.getPrototypeOf(f)===null&&!('bind' in f)&&!(f instanceof Function)?f():0",
        "let p={n:42},f=()=>0;Object.setPrototypeOf(f,p);let g=Function.prototype.bind.call(f,0);Object.getPrototypeOf(g)===p?g.n:0",
        "let f=()=>42;Object.setPrototypeOf(f,null);let g=Function.prototype.bind.call(f,0);Object.getPrototypeOf(g)===null?g():0",
        "let a=[];!Reflect.setPrototypeOf(Array.prototype,a)&&Array.prototype.isPrototypeOf(a)?42:0",
        "let f=function(){};!Reflect.setPrototypeOf(Function.prototype,f)&&Function.prototype.isPrototypeOf(f)?42:0",
        "let a=[],p=Object.create(a);!Reflect.setPrototypeOf(a,p)&&Object.getPrototypeOf(a)===Array.prototype?42:0",
        "let o={},p={get x(){return this.n},set x(v){this.n=v+2}};Reflect.setPrototypeOf(o,p);o.x=40;o.x",
        "let p={valueOf(){return 40}},o=Object.create(null);Object.setPrototypeOf(o,p);2+o",
        "let p={n:42},a=[];Object.setPrototypeOf(a,p);with(a){n}",
        "let a=Object.setPrototypeOf,b=Reflect.setPrototypeOf;a!==b&&a.name===b.name&&b.name==='setPrototypeOf'&&a.length===2&&b.length===2?42:0",
        "Object.hasOwn(Object,'setPrototypeOf')&&!Object.propertyIsEnumerable('setPrototypeOf')&&Object.hasOwn(Reflect,'setPrototypeOf')&&!Reflect.propertyIsEnumerable('setPrototypeOf')?42:0",
        "let a=Object.setPrototypeOf,b=Reflect.setPrototypeOf,p={},o=[];delete Object.setPrototypeOf;delete Reflect.setPrototypeOf;!('setPrototypeOf' in Object)&&!('setPrototypeOf' in Reflect)&&a.call(0,o,p)===o&&b.apply(0,[o,null])?42:0",
        "let a=Reflect.setPrototypeOf.bind(null),o={},p={x:42};delete Reflect;delete Object.setPrototypeOf;a(o,p)?o.x:0",
        "let n=0;try{new Object.setPrototypeOf(++n,++n)}catch{n++}try{new Reflect.setPrototypeOf(++n,++n)}catch{n===5?42:0}",
        "let s=Symbol();Object.setPrototypeOf(s,null)===s&&Object.setPrototypeOf(false,{})===false&&Object.setPrototypeOf(0n,null)===0n?42:0",
        "let p={n:42},o={get __proto__(){throw 1},set __proto__(x){throw 2}};Reflect.setPrototypeOf(o,p)?o.n:0",
        "let o={},p=Object.create(o),q=Object.create(p);try{Object.setPrototypeOf(o,q)}catch{!Reflect.setPrototypeOf(o,q)&&Object.getPrototypeOf(o)===Object.prototype?42:0}",
        "let a=[];Object.setPrototypeOf(a,Object.prototype);!('values' in a)&&a instanceof Object&&Array.isArray(a)?42:0",
        "let a=[1],p={0:40};a.x=2;Object.setPrototypeOf(a,p);delete a[0];let b=a[0];a[0]+=2;a.length=0;a.length=3;b===p[0]&&0 in a&&!Object.hasOwn(a,0)?a[0]+a.x:0",
        "let a=[],p={get 0(){return this.n},set 0(v){this.n=v+2}};Object.setPrototypeOf(a,p);a[0]=40;a.length===0?a[0]:0",
        "let a=[,2],p=Array.prototype;Object.setPrototypeOf(p,{0:40});let b=[...a];b[0]+b[1]",
        "let p=Array.prototype;Object.setPrototypeOf(p,null);!('hasOwnProperty' in [])&&[] instanceof Array&&!([] instanceof Object)?42:0",
        "let p=Array.prototype;delete p.values;delete p.keys;delete p.entries;Object.setPrototypeOf(p,{values:42});!Object.hasOwn(p,'values')&&!p.hasOwnProperty('keys')&&!('entries' in [])?[].values:0",
        "let x=Object('xyz');Object.setPrototypeOf(x,null);x[1]==='y'&&!('toString' in x)?42:0",
        "let x=Object.create(null),p={get [Symbol.toPrimitive](){Object.setPrototypeOf(this,null);return ()=>42}};Reflect.setPrototypeOf(x,p);+x",
        "let p={get x(){Object.setPrototypeOf(this,{set x(v){this.n=v}});return 40}},a=[];Object.setPrototypeOf(a,p);a.x+=2;a.n",
        "let o={},a=[],k=Symbol();a[k]=42;Object.setPrototypeOf(o,a);k in o&&!Object.hasOwn(o,k)?o[k]:0",
        "function f(x){let a=arguments;delete a.length;Object.setPrototypeOf(a,{length:40});a[0]=2;return a.length+x}f(0)",
        "function f(x){let a=arguments;Object.setPrototypeOf(a,{n:40});a.label=1;delete a.label;return a.callee===f&&[...a][0]===2?a.n+x:0}f(2)",
        "function f(){'use strict';Object.setPrototypeOf(arguments,null);try{arguments.callee}catch{return 'toString' in arguments?0:42}}f()",
        "let a=[];Object.setPrototypeOf(a,{keys:42});with(a){keys}",
        "let a=[],map=42;Object.setPrototypeOf(a,null);with(a){map}",
        "let keys=42;function f(){Object.setPrototypeOf(arguments,[]);arguments.keys=0;with(arguments){return keys}}f()",
        "function f(){}let p={n:42};Object.setPrototypeOf(Function.prototype,p);f.n",
        "let f=()=>42;Object.setPrototypeOf(f,null);f.x=2;delete f.name;f instanceof Function?0:f()",
        "let o={},p=[];Object.setPrototypeOf(p,o);!Reflect.setPrototypeOf(o,p)&&Object.getPrototypeOf(o)===Object.prototype?42:0",
        "let p={},a=[];Object.setPrototypeOf(p,a);!Reflect.setPrototypeOf(Array.prototype,p)?42:0",
        "let a=[];Object.setPrototypeOf(a,{n:42});let i=Array.prototype.entries.call(a);Object.setPrototypeOf(i,a);i.n",
        "let r=Reflect;delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){return this===globalThis?42:0}});Reflect",
        "let n=40;delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){return n},set Reflect(v){n=v}});Reflect+=2;n",
        "let n=40n;delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){return n},set Reflect(v){n=v}});let v=Reflect++;v===40n&&n===41n?42:0",
        "'use strict';delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){throw 1},set Reflect(v){this.n=v}});Reflect=42;this.n",
        "delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){return ()=>42}});eval('Reflect()')",
        "let o={},p={get x(){Object.setPrototypeOf(this,null);throw 42}};Object.setPrototypeOf(o,p);try{o.x}catch(e){Object.getPrototypeOf(o)===null?e:0}",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.setPrototypeOf(null,null)", 22, "invalid prototype target", 1, "TypeError")
    fail("Reflect.setPrototypeOf(1,{})", 23, "invalid prototype target", 1, "TypeError")
    fail("Object.setPrototypeOf({},1)", 22, "prototype must be an object or null", 1, "TypeError")
    fail("Reflect.setPrototypeOf({})", 23, "prototype must be an object or null", 1, "TypeError")
    fail("let o={};Object.setPrototypeOf(o,o)", 31, "cannot set prototype", 1, "TypeError")
    fail("Object.setPrototypeOf(Object.prototype,{})", 22, "cannot set prototype", 1, "TypeError")
    fail("new Reflect.setPrototypeOf({},null)", 1, "value is not a constructor", 1, "TypeError")
    fail("try{null.x}catch(e){Object.setPrototypeOf(e,null)}", 42, "unsupported prototype", 4, "Unsupported")
    fail("try{null.x}catch(e){Reflect.setPrototypeOf({},e)}", 43, "unsupported prototype", 4, "Unsupported")
