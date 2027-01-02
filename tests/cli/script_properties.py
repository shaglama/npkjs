"""Ordinary Script declarations and the global receiver share storage."""


def check_script_properties(check, fail):
    cases = (
        # Declarations take effect before the first statement. Verify the
        # last function for a name wins, even when a var precedes it.
        "let d=Object.getOwnPropertyDescriptor(this,'x');var x;"
        "d.value===undefined&&d.writable&&d.enumerable&&!d.configurable?42:0",
        "let d=Object.getOwnPropertyDescriptor(this,'f');"
        "d.value===f&&d.writable&&d.enumerable&&!d.configurable?this.f():0;function f(){return 42}",
        "var f;function f(){return 0}let n=this.f();function f(){return 42}var f;n",
        "function x(){return 0}var x=42;this.x",
        "if(false){var x=0}this.x=42;x",
        "for(var x=0;x<42;x++){}this.x",
        "var a=0,b=40;this.a=2;this.b+a",
        r"var \u0078=40;this.x+=2;x",
        r"function \u{1d49c}(){return 42}this.𝒜()",
        "var __proto__=42;Object.getPrototypeOf(this)!==42?this.__proto__:0",
        "var toString=40;Object.setPrototypeOf(this,null);toString+=2;this.toString",
        "var x=40;let g=this;globalThis=0;g.x+=2;x",
        "let globalThis={x:0};var x=42;this.x-globalThis.x",
        "let x=40;globalThis.x=2;this.x+x",
        "const x=42;!Object.hasOwn(this,'x')&&typeof this.x==='undefined'?x:0",
        "var x=40;{let x=2;this.x+=x}x",
        "var length=40;with([0,0]){globalThis.length+=length}length",
        "var x=40;with([]){x+=2}this.x",
        # Permanent data properties can become read-only. A bare identifier
        # still supplies an undefined receiver to a strict function.
        "var answer=40;globalThis.answer+=2;answer===42&&!Reflect.deleteProperty(globalThis,'answer')?answer:0",
        "var x=42;!Reflect.defineProperty(this,'x',{get(){return 0}})&&!delete this.x&&!delete x?x:0",
        "var x=0;Reflect.set(this,'x',40);x+=2;this.x===42?x:0",
        "var x=40;let o={};Reflect.set(this,'x',2,o);x+o.x",
        "var x=40;Object.defineProperty(this,'x',{value:42,writable:false});x=0;this.x===x?x:0",
        "'use strict';var x=42;Object.freeze(globalThis);try{x=0}catch{x}",
        "var x=40;Object.seal(this);x++;++this.x;x",
        "var x=40;Object.preventExtensions(this);x+=2;this.x",
        "var x=40;x+=(Object.freeze(this),2);x===40?this.x+2:0",
        "function f(){'use strict';return this===undefined?40:2}f()+this.f()",
        "function f(){return 40}let g=f;this.f=()=>2;g()+f()",
        "function f(){return 40}f=()=>42;this.f()",
        # Promote on the right side, in a closure, or inside a generated
        # code unit. The saved target must follow the original binding.
        "var x=40;x+=(this.x=2);x===this.x?x:0",
        "var x=0;x||=(this.x=42);x===this.x?x:0",
        "var x=40n;this.x++;++x;this.x===42n?42:0",
        "var x=40;function add(){return x+=(this.x=2)}add()===this.x?x:0",
        "var x=40;let read=()=>x;this.x++;x++;read()",
        "var x=40;function f(x=globalThis.x){return x+2}f()",
        "var x=40;eval('x+=2');globalThis.x",
        "var x=40;this.x;eval('var x=42');x",
        "var x=40;x+=eval('this.x=1;2');this.x",
        "var x=0;this.x;eval('function x(){return 42}');typeof this.x==='function'?x():0",
        "var x=0;eval('function x(){return 42}');this.x()",
        "var x=0;this.x;function f(){(0,eval)('function x(){return 42}')}f();x()",
        "var x=40;this.x;function f(){eval('function x(){return 2}');return x()}f()+x",
        "var x=42;Object.freeze(this);try{eval('function x(){}')}catch{x}",
        "var x=40,y=2;Object.defineProperty(this,'y',{writable:false});"
        "try{eval('function x(){}function y(){}')}catch{x+y}",
        "var x=40;this.x;Function('x+=2')();this.x",
        "let x=2;this.x=40;eval('x+globalThis.x')",
        # Implicit globals share storage with own and inherited global
        # properties, including across lazy realm activation and deletion.
        "globalThis.x=40;x+=2;delete x&&typeof x==='undefined'?42:0",
        "x=40;let d=Object.getOwnPropertyDescriptor(this,'x');"
        "d.configurable&&d.writable&&d.enumerable&&delete this.x&&typeof x==='undefined'?42:0",
        "let n=0;Object.defineProperty(this,'x',{get(){return 40},set(v){n=this===globalThis?v:0}});x+=2;n",
        "Object.defineProperty(this,'x',{value:42});!delete x&&!Reflect.set(this,'x',0)?x:0",
        "Object.setPrototypeOf(this,{x:40});x+=2;Object.hasOwn(this,'x')?this.x:0",
        "eval('var x=42');globalThis.x===42&&delete x&&typeof x==='undefined'?42:0",
        "(0,eval)('function f(){return 42}');globalThis.f===f&&Reflect.deleteProperty(this,'f')?42:0",
        "Object.preventExtensions(this);try{(0,eval)('var x=1')}catch{!Object.hasOwn(this,'x')?42:0}",
        "Object.preventExtensions(this);x=42;typeof x==='undefined'?42:0",
        "Object.defineProperty(this,'x',{value:0});try{(0,eval)('function x(){}')}catch{this.x===0?42:0}",
        "let n=0;Object.defineProperty(this,'x',{get(){n++;return 40}});function f(){return x+n+1}f()",
        # Dormant creation order, deletion before publication, and eval
        # activating the realm during entry or Reflect installation.
        "if(false)a;b=40;a=2;let k=Object.keys(this);k[0]==='b'&&k[1]==='a'?this.b+this.a:0",
        "b=1;a=40;delete b;b=2;let k=Object.keys(this);k[0]==='a'&&k[1]==='b'?this.a+this.b:0",
        "var c=10;b=20;eval('var d=12');let k=Object.keys(this);k[0]==='c'&&k[1]==='b'&&k[2]==='d'?c+b+d:0",
        "eval('var b=1;function a(){return 41}');let k=Object.keys(this);k[0]==='a'&&k[1]==='b'?a()+b:0",
        "eval('var x=42;Object');let d=Object.getOwnPropertyDescriptor(this,'x');d.value===42&&d.configurable?42:0",
        "eval('var Reflect;var x=42');let d=Object.getOwnPropertyDescriptor(this,'x');"
        "d.value===42&&d.configurable&&typeof Reflect==='object'?42:0",
        "eval('x=40');this.x+=2;eval('delete x&&typeof x===\"undefined\"?42:0')",
        "x=undefined;'x' in this&&Object.hasOwn(this,'x')&&delete x&&!('x' in this)?42:0",
        "eval('var x;0');'x' in this&&Object.hasOwn(this,'x')&&this.x===undefined"
        "&&delete this.x&&typeof x==='undefined'?42:0",
        "var x=0;eval('function x(){return 42};Object');this.x()===42&&!delete this.x?42:0",
        "var x=40;eval('var Reflect;function x(){return 42}');this.x()===42&&x()===42&&!delete this.x?42:0",
        "eval('var a=1;var b=2');eval('delete a');let k=Object.keys(this);k.length===1&&k[0]==='b'?42:0",
        # Saved targets spanning publication, strict checks, accessors,
        # inheritance, BigInt updates and re-entrant getters.
        "let n=0;x=(Object.defineProperty(this,'x',{set(v){n=this===globalThis?v:0}}),42);n",
        "let n=0;x=40;x+=(Object.defineProperty(this,'x',{set(v){n=this===globalThis?v:0}}),2);n",
        "let n=0;eval(\"x=(Object.defineProperty(this,'x',{set(v){n=this===globalThis?v:0}}),42)\");n",
        "let n=0;eval(\"x=40;x+=(Object.defineProperty(this,'x',{set(v){n=this===globalThis?v:0}}),2)\");n",
        "'use strict';try{x=(this.x=42,0)}catch{this.x}",
        "'use strict';this.y=0;try{x=(this.x=42,0)}catch{this.x}",
        "'use strict';this.x=1;try{x=(delete this.x,0)}catch{typeof x==='undefined'?42:0}",
        "'use strict';eval('try{x=(this.x=42,0)}catch{this.x}')",
        "'use strict';this.y=0;eval('try{x=(this.x=42,0)}catch{this.x}')",
        "'use strict';this.x=1;eval('try{x=(delete this.x,0)}catch{typeof x===\"undefined\"?42:0}')",
        "let n=0;Object.defineProperty(this,'x',{get(){n++;return 40},set(v){n+=v},configurable:true});"
        "x+=eval('delete this.x;2');x===42?n+41:0",
        "let n=0;Object.defineProperty(this,'x',{get(){n++;return 40},set(v){n+=v},configurable:true});"
        "eval(\"x+=eval('delete this.x;2')\");x===42?n+41:0",
        "let n=0;Object.defineProperty(this,'x',{get(){return 40n},set(v){n=v}});"
        "let r=x++;r===40n&&n===41n?42:0",
        "let n=0;Object.defineProperty(this,'x',{get(){return 40n},set(v){n=v}});"
        "let r=++x;r===41n&&n===41n?42:0",
        "Object.setPrototypeOf(this,{get x(){return this===globalThis?40:0},"
        "set x(v){this.y=this===globalThis?v:0}});x+=2;!Object.hasOwn(this,'x')?this.y:0",
        "Object.setPrototypeOf(this,{x:40});this.x=1;delete x&&!Object.hasOwn(this,'x')&&x===40?x+2:0",
        "Object.setPrototypeOf(this,{x:42});delete x&&x===42?42:0",
        "let g=0;Object.defineProperty(this,'f',{get(){g=this===globalThis?40:0;"
        "return function(){'use strict';return this===undefined?2:0}}});f()+g",
        "Object.setPrototypeOf(this,null);x=42;Object.hasOwn(this,'x')?this.x:0",
        "Object.setPrototypeOf(this,Object.freeze({x:42}));x=0;!Object.hasOwn(this,'x')?x:0",
        "'use strict';Object.setPrototypeOf(this,Object.freeze({x:42}));try{x=0}catch{x}",
        "'use strict';Object.setPrototypeOf(this,{x:40});Object.preventExtensions(this);"
        "try{x=0}catch{!Object.hasOwn(this,'x')?x+2:0}",
        "Object.freeze(this);x=0;typeof x==='undefined'?42:0",
        "Object.seal(this);x=0;typeof x==='undefined'?42:0",
        "this.x=40;Object.seal(this);x+=2;!delete x&&this.x===42?42:0",
        "'use strict';this.x=42;Object.freeze(this);try{x=0}catch{x}",
        "let n=0;Object.defineProperty(this,'x',{get(){if(n++===0)return x+2;return 40}});x",
        # Eval declarations, rollback, Reflect, closures and Function.
        "let f=eval('var x=40;()=>x');this.x+=2;let a=f();delete this.x;"
        "let b=typeof x==='undefined';this.x=42;a===42&&b&&f()===42?42:0",
        "let read=()=>x;eval('var x=40');this.x+=2;read()===42&&delete x&&typeof x==='undefined'?42:0",
        "let hits=0;Object.defineProperty(this,'x',{get(){hits++;return 40},configurable:true});"
        "eval('var x');hits===0?x+2:0",
        "let hits=0;Object.defineProperty(this,'x',{get(){hits++;return 0},configurable:true});"
        "eval('function x(){return 42}');hits===0&&delete this.x?42:0",
        "Object.defineProperty(this,'x',{value:0,writable:true,enumerable:true,configurable:false});"
        "eval('function x(){return 42}');!delete this.x?x():0",
        "Object.defineProperty(this,'x',{value:42,writable:true,enumerable:false,configurable:false});"
        "try{eval('var leak=1;function x(){}')}catch{!Object.hasOwn(this,'leak')?this.x:0}",
        "Object.defineProperty(this,'x',{get(){return 42},configurable:false});"
        "try{eval('var leak=1;function x(){}')}catch{!Object.hasOwn(this,'leak')?this.x:0}",
        "let y=1;Object.defineProperty(this,'x',{value:42,configurable:false});"
        "try{eval('function x(){}var y')}catch{!Object.hasOwn(this,'y')?this.x:0}",
        "let x=40;function f(){eval('var x=2');return x}f()+x+(!Object.hasOwn(this,'x')?0:100)",
        "eval(\"'use strict';var x=40;function f(){return 2}\");"
        "!Object.hasOwn(this,'x')&&!Object.hasOwn(this,'f')?42:0",
        "eval('var Reflect=42');this.Reflect===42&&Reflect===42"
        "&&Object.getOwnPropertyDescriptor(this,'Reflect').configurable?42:0",
        "Object.defineProperty(this,'Reflect',{value:42,writable:false,configurable:false});"
        "try{eval('var leak=1;function Reflect(){}')}catch{!Object.hasOwn(this,'leak')?Reflect:0}",
        "delete this.Reflect;eval('var Reflect=42');Reflect===42"
        "&&Object.getOwnPropertyDescriptor(this,'Reflect').configurable?42:0",
        "delete this.Reflect;Object.preventExtensions(this);"
        "try{eval('var Reflect=1')}catch{!Object.hasOwn(this,'Reflect')?42:0}",
        "function g(){return eval('var x=42;x')}g()===42&&!Object.hasOwn(this,'x')?42:0",
        "function g(){return (0,eval)('var x=42;x')}g()===42&&Object.hasOwn(this,'x')&&delete x?42:0",
        "eval('function f(){return 42}');let saved=f;delete this.f&&typeof f==='undefined'&&saved()===42?42:0",
        "let fn=Function('return x');this.x=42;fn()===42&&delete this.x"
        "&&Function('return typeof x')()==='undefined'?42:0",
        "Function('x=42')();this.x===42&&delete this.x&&Function('return typeof x')()==='undefined'?42:0",
        "let s=Symbol();this[s]=2;eval('var x=40');let k=Reflect.ownKeys(this);"
        "k[k.length-1]===s?this.x+this[s]:0",
        # Independent ECMA-262 checks where Node.js v22.22.1 differs.
        "'use strict';Object.setPrototypeOf(this,{x:40});x=42;Object.hasOwn(this,'x')?this.x:0",
        "Object.defineProperty(this,'x',{get(){return 40},configurable:true});"
        "Object.preventExtensions(this);eval('function x(){return 42}');x()",
    )
    for flags in ([], ["--gc-stress"]):
        for source in cases:
            check([*flags, "--stats", "-p", source], b"42\n", stats={})
        # GlobalDeclarationInstantiation orders winning functions before
        # vars. Node's vm.Script uses first occurrence order here.
        check([*flags, "-p", "var a;function z(){}var b;function m(){}function z(){}"
               "let k=Object.keys(this);k[0]+k[1]+k[2]+k[3]"], b"mzab\n")
        check([*flags, "-p", "var x;Object.freeze(this);eval('function x(){}')"], code=1,
              error=b"<eval:1>:1:10: TypeError: restricted global function\n")
        check([*flags, "-p", "Object.preventExtensions(this);(0,eval)('var x=1')"], code=1,
              error=b"<eval:1>:1:5: TypeError: restricted global function\n")
        check([*flags, "-p", "let y=1;Object.defineProperty(this,'x',{value:0});eval('function x(){}var y')"],
              code=1, error=b"<eval:1>:1:19: SyntaxError: eval declaration conflicts with lexical binding\n")
    # Thousands of declarations or dormant implicit writes should cost
    # one table allocation, not one growing table copy per name.
    names = ",".join(f"a{i}" for i in range(4000))
    stats = check(["--stats", "--work-limit", "32000", "-p", f"var {names};this.a0=42;a0"],
                  b"42\n", stats={})
    assert stats["requests"] < 4100
    check(["--work-limit", "33000", "-p", f"var {names};Reflect;this.a0=42;a0"], b"42\n")
    assigns = ";".join(f"a{i}={i}" for i in range(4000))
    stats = check(["--stats", "--work-limit", "65000", "-p", f"{assigns};this.a0=42;a0"],
                  b"42\n", stats={})
    assert stats["requests"] < 4100
    fail("'use strict';var x=42;Object.freeze(this);x=0", 44,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';var x=1;Object.defineProperty(this,'x',{writable:false});x+=2", 72,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';this.x=42;Object.freeze(this);x=0", 45,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';x=(this.x=42,0)", 15, "name is not defined", 1, "ReferenceError")
    fail("'use strict';this.x=1;x=(delete this.x,0)", 24, "name is not defined", 1, "ReferenceError")
    fail("'use strict';Object.setPrototypeOf(this,{x:40});Object.preventExtensions(this);x=0", 81,
         "assignment to read-only property", 1, "TypeError")
    fail("Object.setPrototypeOf(this,Array.prototype);push", 45,
         "unsupported array prototype property", 4, "Unsupported")
    fail("Object.setPrototypeOf(this,Function.prototype);caller", 48,
         "unsupported property access", 4, "Unsupported")
