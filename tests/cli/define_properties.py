"""Bulk definitions and creation with a descriptor collection."""


def check_define_properties(check, fail):
    for source in (
        "let o={},r=Object.defineProperties(o,{x:{value:40},y:{get(){return 2}}});r===o&&"
        "!o.propertyIsEnumerable('x')?o.x+o.y:0",
        "let p={n:40},o=Object.create(p,{x:{get(){return this.n+2}}});Object.getPrototypeOf(o)===p?"
        "o.x:0",
        "let o=Object.create(null,{['__proto__']:{value:42}});Object.getPrototypeOf(o)===null?"
        "o.__proto__:0",
        "let k=Symbol(),o=Object.defineProperties({},{[k]:{value:42,writable:true}});"
        "Object.getOwnPropertyDescriptor(o,k).writable?o[k]:0",
        "let p={x:{value:0}},d=Object.create(p);d.y={value:42};let o=Object.create(null,d);!('x' in o)?"
        "o.y:0",
        "let d={y:{value:42}};Object.defineProperty(d,'x',{get(){throw 1}});let o="
        "Object.defineProperties({},d);!('x' in o)?o.y:0",
        "let d={get x(){delete this.y;this.z={value:0};return {value:42}},y:{value:0}};let o="
        "Object.defineProperties({},d);!('y' in o)&&!('z' in o)?o.x:0",
        "let d={get x(){Object.defineProperty(this,'y',{enumerable:true});return {value:40}}};"
        "Object.defineProperty(d,'y',{value:{value:2},configurable:true});let o=Object.create({},d);"
        "o.x+o.y",
        "let s='',k=Symbol(),d={[k]:{get value(){s+='s'}},z:{get value(){s+='z'}},2:{get value(){s+="
        "'2'}},1:{get value(){s+='1'}}};Object.defineProperties({},d);s==='12zs'?42:0",
        "let o={x:1},d={x:{value:41},get y(){return {value:o.x}}};Object.defineProperties(o,d);o.x+o.y",
        "let o={},d={x:{value:1},get y(){throw 42}};try{Object.defineProperties(o,d)}catch(e){'x' in o?"
        "0:e}",
        "let o={},d={x:{value:1},y:{get get(){throw 42}}};try{Object.defineProperties(o,d)}catch(e){"
        "'x' in o?0:e}",
        "let o={},n=0;try{Object.defineProperties(o,{x:{get value(){n=42}},y:{value:1,"
        "get:undefined}})}catch{'x' in o?0:n}",
        "let o={},n=0;Object.defineProperty(o,'y',{value:0});try{Object.defineProperties(o,{x:{"
        "value:40},y:{value:1},z:{get value(){n=2}}})}catch{'z' in o?0:o.x+n}",
        "let o={},d={get value(){return {n:42}}};let a=Object.defineProperties(o,{x:d,y:{get value(){"
        "return eval('2')}}});a.x.valueOf().n",
        "let d=[{value:40},,{value:2}];let a=Object.defineProperties([],d);a.length===3&&!(1 in a)?"
        "a[0]+a[2]:0",
        "let a=[40,1,2];Object.defineProperty(a,1,{configurable:false});try{Object.defineProperties(a,{"
        "length:{value:0,writable:false},x:{value:1}})}catch{!('x' in a)&&!(2 in a)?a[0]+a.length:0}",
        "let o={},d={x:{value:1},get y(){this.x.value=0;return {value:41}}};Object.defineProperties(o,"
        "d);o.x+o.y",
        "let d={x:{value:40},y:{get(){return this.x+2}}};let f=Object.defineProperties.bind(null,{});"
        "delete Object.defineProperties;f(d).y",
        "let d={get x(){return {get(){return this.y}}},y:{value:42}};let o=Object.create(null,d);"
        "Object.create(null,Object.getOwnPropertyDescriptors(o)).x",
        "let p={get value(){return this.n}},d=Object.create(p);d.n=42;Object.create(null,{x:d}).x",
        "let d={get x(){throw 42}};try{Object.create({},d)}catch(e){e}",
        "let o={x:42};Object.defineProperties(o,1)===o&&Object.defineProperties(o,false)===o?o.x:0",
        "let f=Object.defineProperties,n=0;try{f({},null)}catch{n++}try{f(null,{})}catch{n++}try{"
        "new f({},{})}catch{n++}f?.length===2&&n===3?42:0",
        # Saved, bound and implicit calls. Validate the target before reads.
        "let d=Object.getOwnPropertyDescriptor(Object,'defineProperties'),f=d.value;d.configurable&&"
        "d.writable&&!d.enumerable&&f.name==='defineProperties'&&f.length===2&&!('prototype' in f)?42:0",
        "let f=Object.defineProperties;Object.defineProperties=1;let n=Object.defineProperties;"
        "delete Object.defineProperties;!('defineProperties' in Object)?f.call({}, {},{a:{"
        "value:41}}).a+n:0",
        "let make=Object.create.bind(0,null);delete Object.create;make({x:{value:42}}).x",
        "let f=Object.defineProperties,o={};f.apply(null,[o,{x:{value:42}}])===o?o.x:0",
        "let d={get x(){return {value:42}}},o={};Object.defineProperty(o,'run',{"
        "get:Object.defineProperties.bind(null,o,d)});o.run.x",
        "let o={},q={},f=Object.defineProperties.bind(null,o);Object.defineProperty(q,'put',{set:f});"
        "q.put={x:{value:42}};o.x",
        "let d={get x(){throw 1}};try{Object.defineProperties(1,d)}catch(e){e===1?0:42}",
        "let d={get x(){throw 1}};try{Object.create(1,d)}catch(e){e===1?0:42}",
        "let n=0;try{Object.defineProperties({})}catch{n++}try{Object.create(null,null)}catch{n++}try{"
        "Object.defineProperties({},'x')}catch{n++}n*14",
        # Snapshot keys once and convert each descriptor before the next read.
        "let o={x:42};Object.defineProperties(o,Symbol())===o&&Object.defineProperties(o,'')===o&&"
        "Object.defineProperties(o,42n)===o?o.x:0",
        "let n=0,d={get a(){n+=1;return {get value(){n+=1;return 40}}},get b(){return {value:n}}};"
        "let o=Object.defineProperties({},d);o.a+o.b",
        "let k=Symbol(),v={n:40},d={get a(){return {value:v}},get [k](){v.n+=2;return {get(){"
        "return this.a}}}};Object.create(null,d)[k].n",
        "let d={get x(){delete this.y;this.y={value:40};return {}},y:{value:0},get z(){this.y.value=0;"
        "return {value:2}}};let o=Object.create({},d);o.y+o.z",
        "let d={get x(){Object.defineProperty(this,'y',{enumerable:false});return {value:42}},get y(){"
        "throw 0}};Object.create(null,d).x",
        "let p={get y(){throw 1}},d=Object.create(p,{x:{enumerable:true,get(){delete this.y;return {"
        "value:42}}},y:{configurable:true,enumerable:true,value:{}}});Object.defineProperties({},d).x",
        "let d={x:{value:40},get y(){return {value:this.x.value===40?2:0}}};Object.defineProperties(d,"
        "d);d.x+d.y",
        "let d={get x(){return Object.create({get value(){return this.n}},{n:{value:42}})}};"
        "Object.create(null,d).x",
        "let k=Symbol(),d={get [k](){return {value:{x:40}}},[Symbol.iterator]:{get value(){"
        "return eval('2')}}};let o=Object.create(null,d);o[k].x+o[Symbol.iterator]",
        "let d={get x(){return {get(){return this.n},set(x){this.n=x}}},get y(){"
        "return Object.defineProperties({},{value:{value:42}})}};let o=Object.create(null,d);o.x=o.y;"
        "o.x",
        # Conversion failures publish no queued definitions.
        "let n=0,o={};try{Object.defineProperties(o,{x:{value:1},y:{get get(){return 0},get set(){"
        "n++}},z:{get value(){n++}}})}catch{!n&&!('x' in o)?42:0}",
        "let o={},n=0;try{Object.defineProperties(o,{x:{value:1},y:{set:undefined,writable:undefined},"
        "z:{get value(){n++}}})}catch{!n&&!('x' in o)?42:0}",
        "let d={x:{value:42},set y(v){}},o={};try{Object.defineProperties(o,d)}catch{'x' in o?0:42}",
        # Array length conversion runs only as each definition takes effect.
        "let a=[40],v={valueOf(){return a.x===1?2:0}},d={x:{value:1},length:{value:v},y:{value:42}};"
        "Object.defineProperties(a,d);a.length===2&&a.y===42?a[0]+2:0",
        "let a=[40,1],n=0,d={length:{value:{valueOf(){n++;return 1}}},get x(){return {value:n}}};"
        "Object.defineProperties(a,d);a.length===1&&a.x===0?a[0]+n:0",
        "let a=[],n=0,v={valueOf(){n++;return 1}};try{Object.defineProperties(a,{length:{value:v},"
        "x:null})}catch{!n&&!a.length?42:0}",
        "let a=[1,2],n=0,v={valueOf(){if(++n===2)throw 2;return 0}};try{Object.defineProperties(a,{x:{"
        "value:40},length:{value:v},y:{value:0}})}catch(e){a.length===2&&!('y' in a)?a.x+e:0}",
        "let a=[],n=0,v={valueOf(){++n;Object.defineProperties(a,{x:{value:40}});return eval('0')}};"
        "Object.defineProperties(a,{length:{value:v},y:{value:{z:2}}});n===2?a.x+a.y.z:0",
        "let a=[1],v={valueOf(){return 1}};Object.defineProperties(a,{length:{value:v},get x(){"
        "v.valueOf=()=>0;return {value:42}}});a.length===0?a.x:0",
        "let a=[];a[4294967294]={value:42};let o=Object.create(null,a);o[4294967294]",
        "let a=[{value:0},{value:2}];Object.defineProperty(a,0,{get(){delete this[1];this[2]={value:0};"
        "return {value:42}}});let o=Object.create(null,a);!(1 in o)&&!(2 in o)?o[0]:0",
        "let a=[];Object.defineProperties(a,{4:{value:42},length:{writable:false}});a.length===5&&"
        "!Reflect.defineProperty(a,5,{})?a[4]:0",
        "let s=Object('a');try{Object.defineProperties(s,{0:{value:'a'},x:{value:40},length:{value:0},"
        "y:{value:1}})}catch{!('y' in s)?s.x+2:0}",
        # Mapped arguments, functions and preservation of omitted fields.
        "function f(x){Object.defineProperties(arguments,{0:{value:42},length:{value:0}});"
        "return x+arguments.length}f(1)",
        "function f(x){Object.defineProperties(arguments,{0:{writable:false},get x(){x=42;return {}}});"
        "x=0;return arguments[0]}f(1)",
        "function f(x,y){return Object.create(null,arguments)[0]+y.value}f({value:40},{value:2})",
        "function F(){}Object.defineProperties(F,{name:{value:'x'},length:{value:42},prototype:{value:{"
        "n:42}}});F.name==='x'&&F.length===42?new F().n:0",
        "let o={get x(){return 42}};Object.defineProperties(o,{x:{set:undefined},y:{value:undefined}});"
        "Object.hasOwn(o,'y')?o.x:0",
        # Effects of getters survive abrupt completion.
        "let o={},n=0,d={get x(){n++;return {get value(){n++;throw 40}}}};try{Object.create({},"
        "d)}catch(e){e+n}",
        "let o={};try{Object.defineProperties(o,{x:{value:40},get y(){o.z=42;throw 0}})}catch{"
        "!('x' in o)?o.z:0}",
        "let o={},d={x:{value:0},get y(){Object.defineProperty(o,'x',{value:42});return {value:1}}};"
        "try{Object.defineProperties(o,d)}catch{!('y' in o)?o.x:0}",
        "let k=Symbol(),o=Object.create(null,{[k]:{value:42}});Object.create(null,"
        "Object.getOwnPropertyDescriptors(o))[k]",
        "let p={set x(v){throw 0}};Object.create(p,{x:{value:42}}).x",
        # Grow the queue across 128 getter calls, then compile again.
        "let p={},seen=0;for(let i=0;i<128;++i){p[i]={get value(){++seen;return {val:i}}}}"
        "p.last={get value(){return eval('42')}};let r=Object.create(null,p);p=null;let sum=0;"
        "for(let i=0;i<128;++i)sum+=r[i].val;seen===128&&sum===8128?r.last:0",
        "let p={},o={},seen=0;for(let i=0;i<128;++i){p[i]={get value(){++seen;return {val:i}}}}"
        "p.last={get value(){throw 42}};try{Object.defineProperties(o,p)}catch(e){"
        "seen===128&&!(0 in o)&&!(127 in o)?e:0}",
        # Lazy Reflect belongs to the realm, outside the key snapshot.
        "let o={};Object.defineProperties(o,this);Reflect.getPrototypeOf(o)===Object.prototype?42:0",
        "this.x={value:42};let o=Object.create(null,this);!('Reflect' in o)&&Reflect.getPrototypeOf(o)===null?o.x:0",
        "let o={};Object.defineProperty(this,'x',{get(){return {value:this===globalThis?42:0}},"
        "enumerable:true});Object.defineProperties(o,globalThis).x",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.defineProperties()", 24, "defineProperties requires an object", 1, "TypeError")
    fail("Object.defineProperties(1,{})", 24, "defineProperties requires an object", 1, "TypeError")
    fail("Object.defineProperties({})", 24, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Object.defineProperties({},null)", 24, "cannot convert null or undefined to object", 1, "TypeError")
    fail("Object.defineProperties({},\"x\")", 24, "property descriptor must be an object", 1, "TypeError")
    fail("Object.defineProperties({},{x:{get:1}})", 24, "accessor must be callable or undefined", 1, "TypeError")
    fail("Object.create(null,{x:{set:1}})", 14, "accessor must be callable or undefined", 1, "TypeError")
    fail("Object.create(null,{x:{value:1,get:undefined}})", 14, "mixed data and accessor descriptor", 1, "TypeError")
    fail("Object.defineProperties([],{length:{value:-1}})", 24, "invalid array length", 1, "RangeError")
    fail("Object.defineProperties([],{length:{value:2n}})", 24, "cannot convert array length to Number", 1, "TypeError")
    fail("Object.defineProperties([],{length:{enumerable:true}})", 24, "cannot define property", 1, "TypeError")
    fail("new Object.defineProperties()", 1, "value is not a constructor", 1, "TypeError")
    fail("try{null.x}catch(e){Object.create({},e)}", 34, "unsupported property access", 4, "Unsupported")
    fail("try{null.x}catch(e){Object.defineProperties(e,{x:{}})}", 44, "unsupported property access", 4, "Unsupported")
    fail("Object.defineProperties(Function.prototype,{caller:{}})", 24, "unsupported intrinsic descriptor", 4, "Unsupported")
