"""Built-in realm global properties in the shell, descriptors, order and identity."""


def check_global_builtins(check, fail):
    # Start with handoff lines 22 and 23 plus the nine 05.06 end-of-step controls.
    controls = (
        "var Object;Object===this.Object&&Object.getOwnPropertyDescriptor(this,'Object').configurable?42:0",
        "let o=Object;delete this.Object;typeof Object==='undefined'&&o.keys({}).length===0?42:0",
        "let a={x:42};Object.freeze(a);a.x=0;Object.isFrozen(a)&&a.x",
        "'use strict';let a=Object.freeze({x:42});try{a.x=0}catch{a.x}",
        "let a=Object.freeze({x:42});!Reflect.set(a,'x',42)&&!Reflect.defineProperty(a,'x',{value:0})"
        "&&!Reflect.deleteProperty(a,'x')?a.x:0",
        "let k=Symbol(),o={get x(){delete this[k];return 40},[k]:1},p=Object.assign({},o,{[k]:2});p.x+p[k]",
        "let n=0;try{Object.defineProperty({},'x',{get get(){n=42;return 1},get set(){n=0}})}catch{n}",
        "let k=Symbol(),o={b:2,7:0,1:0,[k]:40},keys=Reflect.ownKeys(o);"
        "keys[0]==='1'&&keys[1]==='7'&&keys[2]==='b'&&keys[3]===k?o.b+o[k]:0",
        "let f=Object.groupBy([40,2],()=> '__proto__');Object.getPrototypeOf(f)===null?f.__proto__[0]+f.__proto__[1]:0",
        "function F(){this.t=new.target}let g=F.bind(null);function H(){}"
        "let o=Reflect.construct(g,[],H);o.t===H&&o instanceof H?42:0",
        "var answer=40;globalThis.answer+=2;answer===42&&!Reflect.deleteProperty(globalThis,'answer')?answer:0",
    )
    cases = (
        *controls,
        # Exact initial own key order and descriptors across all 11 built-in globals.
        "let k=Reflect.ownKeys(this);k.length===11&&k[0]==='Object'&&k[1]==='Function'&&k[2]==='Array'"
        "&&k[3]==='Infinity'&&k[4]==='NaN'&&k[5]==='undefined'&&k[6]==='Symbol'&&k[7]==='globalThis'"
        "&&k[8]==='Reflect'&&k[9]==='eval'&&k[10]==='console'?42:0",
        "let k=Object.getOwnPropertyNames(this);k.length===11&&k[0]==='Object'&&k[5]==='undefined'"
        "&&k[10]==='console'?42:0",
        "let d=Object.getOwnPropertyDescriptors(this),ok=true;"
        "let w=['Object','Function','Array','Symbol','globalThis','Reflect','eval','console'];"
        "for(let i=0;i<w.length;i++){let p=d[w[i]];if(!p||!p.writable||p.enumerable||!p.configurable)ok=false}"
        "let r=['Infinity','NaN','undefined'];"
        "for(let i=0;i<r.length;i++){let p=d[r[i]];if(!p||p.writable||p.enumerable||p.configurable)ok=false}"
        "ok&&d.Object.value===Object&&d.Function.value===Function&&d.Array.value===Array"
        "&&d.Symbol.value===Symbol&&d.globalThis.value===this&&d.Reflect.value===Reflect"
        "&&d.eval.value===eval&&d.console.value===console&&d.Infinity.value===Infinity"
        "&&d.NaN.value!==d.NaN.value&&d.undefined.value===undefined?42:0",
        "Object.keys(this).length===0?42:0",
        # Making built-ins enumerable preserves initial key order in Object.keys and object spread.
        "var x=1;Object.defineProperty(this,'console',{enumerable:true});"
        "Object.defineProperty(this,'Object',{enumerable:true});"
        "let a=Object.keys(this),b=Object.keys({...this});"
        "a.length===3&&a[0]==='Object'&&a[1]==='console'&&a[2]==='x'"
        "&&b.length===3&&b[0]==='Object'&&b[1]==='console'&&b[2]==='x'?42:0",
        "function console(){}function eval(){}let a=Object.keys(this),b=Object.keys({...this});"
        "a.length===2&&a[0]==='eval'&&a[1]==='console'&&b[0]==='eval'&&b[1]==='console'?42:0",
        # Deleting and recreating a built-in moves it to the end and makes it enumerable.
        "let keys=Reflect.ownKeys;var x=1;delete Object;Object=42;"
        "let k=keys(this);k.length===12&&k[0]==='Function'&&k[10]==='x'&&k[11]==='Object'"
        "&&Reflect.getOwnPropertyDescriptor(this,'Object').enumerable?this.Object:0",
        "delete globalThis;var x=1;globalThis=42;let a=Object.keys(this),b=Object.keys({...this});"
        "a[0]==='x'&&a[1]==='globalThis'&&b[0]==='x'&&b[1]==='globalThis'?this.globalThis:0",
        # Replacement and deletion before first read of lazy built-ins.
        "this.Array=42;Array===42&&!Object.getOwnPropertyDescriptor(this,'Array').enumerable?Array:0",
        "this.Symbol=42;Symbol===42&&!Object.getOwnPropertyDescriptor(this,'Symbol').enumerable?Symbol:0",
        "this.console=42;console===42&&!Object.getOwnPropertyDescriptor(this,'console').enumerable?console:0",
        "this.Function=42;Function===42&&!Object.getOwnPropertyDescriptor(this,'Function').enumerable?Function:0",
        "this.eval=42;eval===42&&!Object.getOwnPropertyDescriptor(this,'eval').enumerable?eval:0",
        "this.globalThis=42;globalThis===42&&!Object.getOwnPropertyDescriptor(this,'globalThis').enumerable?globalThis:0",
        "delete this.Array&&typeof Array==='undefined'&&!Object.hasOwn(this,'Array')?42:0",
        "delete this.Symbol&&typeof Symbol==='undefined'&&!Object.hasOwn(this,'Symbol')?42:0",
        "delete this.console&&typeof console==='undefined'&&!Object.hasOwn(this,'console')?42:0",
        "delete this.Function&&typeof Function==='undefined'&&!Object.hasOwn(this,'Function')?42:0",
        "delete this.eval&&typeof eval==='undefined'&&!Object.hasOwn(this,'eval')?42:0",
        "delete this.globalThis&&typeof globalThis==='undefined'&&!Object.hasOwn(this,'globalThis')?42:0",
        "delete Array&&typeof this.Array==='undefined'&&!('Array' in this)?42:0",
        "delete Symbol&&typeof this.Symbol==='undefined'&&!('Symbol' in this)?42:0",
        "delete console&&typeof this.console==='undefined'&&!('console' in this)?42:0",
        # Script var preserves writable built-in descriptors; script function updates in place.
        "var Array,Symbol,Function,eval,globalThis,Reflect,console;"
        "let ok=true,n=['Array','Symbol','Function','eval','globalThis','Reflect','console'];"
        "for(let i=0;i<n.length;i++){let d=Object.getOwnPropertyDescriptor(this,n[i]);"
        "if(!d.configurable||d.enumerable||!d.writable)ok=false}ok?42:0",
        "function Array(){return 40}function Symbol(){return 2}"
        "let a=Object.getOwnPropertyDescriptor(this,'Array'),s=Object.getOwnPropertyDescriptor(this,'Symbol');"
        "a.enumerable&&!a.configurable&&s.enumerable&&!s.configurable&&!delete Array?this.Array()+this.Symbol():0",
        "function Object(){return 40}function Function(){return 2}"
        "let d=Reflect.getOwnPropertyDescriptor(this,'Object');"
        "d.enumerable&&!d.configurable&&!delete Object?this.Object()+this.Function():0",
        "function globalThis(){return 40}function console(){return 2}"
        "let d=Object.getOwnPropertyDescriptor(this,'globalThis');"
        "d.enumerable&&!d.configurable&&!delete globalThis?this.globalThis()+this.console():0",
        "function eval(){return 42}let d=Object.getOwnPropertyDescriptor(this,'eval');"
        "d.enumerable&&!d.configurable&&!delete eval?this.eval():0",
        # Dormant-to-published transitions across bare ops, eval and saved targets.
        "globalThis=42;Object.hasOwn(this,'globalThis')&&this.globalThis===42"
        "&&!Object.getOwnPropertyDescriptor(this,'globalThis').enumerable?globalThis:0",
        "delete globalThis;eval(\"!Object.hasOwn(this,'globalThis')&&typeof globalThis==='undefined'\")?42:0",
        "delete globalThis;eval('var Object=1;var globalThis');"
        "let d=Reflect.getOwnPropertyDescriptor(this,'globalThis');"
        "this.Object===1&&d.value===undefined&&d.enumerable&&d.configurable?42:0",
        "let e=eval;delete eval;e('var eval');"
        "let d=Object.getOwnPropertyDescriptor(this,'eval');d.value===undefined&&d.enumerable&&d.configurable?42:0",
        "let e=eval;delete eval;e('eval=42');"
        "let d=Object.getOwnPropertyDescriptor(this,'eval');d.value===42&&d.enumerable&&d.configurable?42:0",
        "let e=eval;delete eval;Object.preventExtensions(this);"
        "try{e('var eval=42')}catch{!Object.hasOwn(this,'eval')?42:0}",
        "function globalThis(){return 1}eval('function globalThis(){return 42}');"
        "!delete globalThis&&this.globalThis===globalThis?globalThis():0",
        "globalThis=40;eval('function globalThis(){return 42}');"
        "let d=Object.getOwnPropertyDescriptor(this,'globalThis');"
        "d.enumerable&&d.configurable&&globalThis()===42&&delete globalThis?42:0",
        "eval('globalThis=40');let d=Object.getOwnPropertyDescriptor(this,'globalThis');"
        "d.value===40&&!d.enumerable&&d.configurable?this.globalThis+2:0",
        "eval('var console=42');this.console===42&&console===42"
        "&&!Object.getOwnPropertyDescriptor(this,'console').enumerable?42:0",
        "eval('function Array(){return 42}');this.Array()===42"
        "&&Object.getOwnPropertyDescriptor(this,'Array').enumerable&&delete this.Array?42:0",
        "let n=0;globalThis=(Object.defineProperty(this,'globalThis',{set(v){n=this===globalThis?0:v}}),42);n",
        "let n=0;Function=(Object.defineProperty(this,'Function',{set(v){n=v}}),42);n",
        # Intrinsic identity preservation after deleting or replacing global bindings.
        "let E=eval;eval=0;eval=E;function f(){let x=42;return eval('x')}f()",
        "let E=eval;delete eval;eval=E;function f(){let x=42;return eval('x')}f()",
        "let E=eval;Object.defineProperty(this,'eval',{get(){return E}});"
        "function f(){let x=42;return eval('x')}f()",
        "let E=eval;delete eval;Object.setPrototypeOf(this,{eval:E});"
        "function f(){let x=42;return eval('x')}f()",
        "function f(e){let x=42;let eval=e;return eval('x')}f(this.eval)",
        "let x=42;function f(){let x=1;return this.eval('x')}f()",
        "let g=this,F=Function,E=eval;delete globalThis;"
        "(function(){return this})()===g&&F('return this')()===g&&E('this')===g&&this===g?42:0",
        "let g=this;globalThis=0;(function(){return this})()===g&&Function('return this')()===g&&(0,eval)('this')===g?42:0",
        "let p=Object.prototype,ap=Array.prototype,fp=Function.prototype,get=Object.getPrototypeOf;"
        "delete Object;delete Array;delete Function;delete Symbol;"
        "get({})===p&&get([])===ap&&get(function(){})===fp?42:0",
        "let a=[];Object.setPrototypeOf(a,this);with(a){Object===this.Object&&Array===this.Array?42:0}",
        # Fixed read-only globals: undefined, Infinity, NaN.
        "let u=Object.getOwnPropertyDescriptor(this,'undefined'),i=Object.getOwnPropertyDescriptor(this,'Infinity'),"
        "n=Object.getOwnPropertyDescriptor(this,'NaN');"
        "!u.writable&&!u.enumerable&&!u.configurable&&u.value===undefined"
        "&&!i.writable&&!i.enumerable&&!i.configurable&&i.value===Infinity"
        "&&!n.writable&&!n.enumerable&&!n.configurable&&n.value!==n.value?42:0",
        "Object.defineProperty(this,'undefined',{value:undefined,writable:false,enumerable:false,configurable:false})===this"
        "&&Object.defineProperty(this,'NaN',{value:0/0,writable:false,enumerable:false,configurable:false})===this"
        "&&Object.defineProperty(this,'Infinity',{value:1/0,writable:false,enumerable:false,configurable:false})===this?42:0",
        "!Reflect.defineProperty(this,'undefined',{value:1})&&!Reflect.defineProperty(this,'NaN',{writable:true})"
        "&&!Reflect.defineProperty(this,'Infinity',{enumerable:true})"
        "&&!Reflect.defineProperty(this,'Infinity',{configurable:true})?42:0",
        "!Reflect.set(this,'undefined',1)&&!Reflect.set(this,'NaN',1)&&!Reflect.set(this,'Infinity',1)"
        "&&!Reflect.deleteProperty(this,'undefined')&&!Reflect.deleteProperty(this,'NaN')"
        "&&!Reflect.deleteProperty(this,'Infinity')?42:0",
        "let o=Object.create(this);o.undefined=1;o.NaN=2;o.Infinity=3;"
        "!Object.hasOwn(o,'undefined')&&!Object.hasOwn(o,'NaN')&&!Object.hasOwn(o,'Infinity')"
        "&&o.undefined===undefined&&o.NaN!==o.NaN&&o.Infinity===Infinity?42:0",
        "'use strict';let o=Object.create(this),n=0;"
        "try{o.undefined=1}catch{n+=14}try{o.NaN=2}catch{n+=14}try{o.Infinity=3}catch{n+=14}n",
        "eval('var undefined=1;var NaN=2;var Infinity=3');"
        "undefined===void 0&&NaN!==NaN&&Infinity===1/0?42:0",
        "try{eval('var leak=1;function undefined(){}')}catch{!Object.hasOwn(this,'leak')?42:0}",
        # Integrity operations on globalThis preserve and check all 11 built-ins.
        "Object.preventExtensions(this);"
        "Object.hasOwn(this,'Object')&&Object.hasOwn(this,'Function')&&Object.hasOwn(this,'Array')"
        "&&Object.hasOwn(this,'Infinity')&&Object.hasOwn(this,'NaN')&&Object.hasOwn(this,'undefined')"
        "&&Object.hasOwn(this,'Symbol')&&Object.hasOwn(this,'globalThis')&&Object.hasOwn(this,'Reflect')"
        "&&Object.hasOwn(this,'eval')&&Object.hasOwn(this,'console')&&!Object.isSealed(this)&&!Object.isFrozen(this)?42:0",
        "Object.freeze(this);Object.isFrozen(this)&&Object.isSealed(this)&&!Object.isExtensible(this)"
        "&&!Reflect.set(this,'Object',1)&&!Reflect.set(this,'console',1)&&!Reflect.deleteProperty(this,'Array')?42:0",
        "Object.seal(this);Object.isSealed(this)&&!Object.isFrozen(this)"
        "&&Reflect.set(this,'console',42)&&console===42&&!Reflect.deleteProperty(this,'console')?42:0",
        "let p=Object.preventExtensions,s=Object.isSealed,f=Object.isFrozen,d=Reflect.deleteProperty;"
        "d(this,'Object');d(this,'Function');d(this,'Array');d(this,'Symbol');"
        "d(this,'globalThis');d(this,'Reflect');d(this,'eval');d(this,'console');"
        "p(this);s(this)&&f(this)?42:0",
        "let p=Object.preventExtensions,s=Object.isSealed,d=Object.defineProperty;"
        "d(this,'Object',{configurable:false});d(this,'Function',{configurable:false});"
        "d(this,'Array',{configurable:false});d(this,'Symbol',{configurable:false});"
        "d(this,'globalThis',{configurable:false});d(this,'Reflect',{configurable:false});"
        "d(this,'eval',{configurable:false});p(this);!s(this)?42:0",
        "Object.defineProperty(this,'Array',{value:42,writable:false,configurable:false});"
        "try{eval('var leak=1;function Array(){}')}catch{!Object.hasOwn(this,'leak')?Array:0}",
    )
    for flags in ([], ["--gc-stress"]):
        for source in cases:
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    # Built-in globals stay O(1) to publish alongside thousands of declarations.
    names = ",".join(f"v{i}" for i in range(4000))
    check(["--work-limit", "34000", "-p", f"var {names};console;Array;Object;this.v0=42;v0"], b"42\n")

    # Failure diagnostics across frozen, read-only, deleted and restricted built-ins.
    fail("'use strict';Object.freeze(this);Object=0", 40,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';Object.freeze(this);this.Array=0", 38,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';this.undefined=1", 18,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';this.NaN=1", 18,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';this.Infinity=1", 18,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';delete this.undefined", 25,
         "cannot delete non-configurable property", 1, "TypeError")
    fail("'use strict';delete this.NaN", 25,
         "cannot delete non-configurable property", 1, "TypeError")
    fail("'use strict';delete this.Infinity", 25,
         "cannot delete non-configurable property", 1, "TypeError")
    fail("'use strict';delete this.Object;Object=(this.Object=42,0)", 39,
         "name is not defined", 1, "ReferenceError")
    fail("function undefined(){}", 10, "restricted global function", 1, "TypeError")
    fail("function NaN(){}", 10, "restricted global function", 1, "TypeError")
    fail("function Infinity(){}", 10, "restricted global function", 1, "TypeError")
    fail("Object.defineProperty(this,'undefined',{value:1})", 22,
         "cannot define property", 1, "TypeError")
    for flags in ([], ["--gc-stress"]):
        check([*flags, "-p", "eval('function undefined(){}')"], code=1,
              error=b"<eval:1>:1:10: TypeError: restricted global function\n")
        check([*flags, "-p", "Object.freeze(this);eval('function Object(){}')"], code=1,
              error=b"<eval:1>:1:10: TypeError: restricted global function\n")
        check([*flags, "-p", "delete this.Array;Object.preventExtensions(this);eval('var Array=1')"], code=1,
              error=b"<eval:1>:1:5: TypeError: restricted global function\n")
