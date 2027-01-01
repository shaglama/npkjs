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
    # Thousands of declarations should cost one table allocation, not
    # one growing table copy for each name. Allow extra root growth.
    names = ",".join(f"a{i}" for i in range(4000))
    stats = check(["--stats", "--work-limit", "32000", "-p", f"var {names};this.a0=42;a0"],
                  b"42\n", stats={})
    assert stats["requests"] < 4100
    check(["--work-limit", "33000", "-p", f"var {names};Reflect;this.a0=42;a0"], b"42\n")
    fail("'use strict';var x=42;Object.freeze(this);x=0", 44,
         "assignment to read-only property", 1, "TypeError")
    fail("'use strict';var x=1;Object.defineProperty(this,'x',{writable:false});x+=2", 72,
         "assignment to read-only property", 1, "TypeError")
