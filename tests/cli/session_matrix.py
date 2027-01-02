"""Optional comparison against distinct vm.Script entries in a Node.js context."""

import json
import subprocess
from itertools import product
from pathlib import Path


INITIAL = ("0", "var x;0", "var x=3;0", "function x(){return 4} 0",
           "let x=5;0", "const x=6;0", "x=7", "throw 8; let x=1")


def programs():
    second = ("x=9", "var x;0", "var x=11;0", "function x(){return 12} 0",
              "let x=13;0", "const x=14;0", "write(15)", "read()",
              "{let x=16;read()}", "var x;throw 17")
    for a, b, spelling, readers, writer in product(
        INITIAL, second, ("x", r"\u0078"), ("", "'use strict';"), ("", "'use strict';")
    ):
        # These closures are compiled before the binding they use. Both
        # successful writes and failing declarations can affect later calls.
        setup = readers + "function read(){return typeof x==='function'?x():x} function write(v){return x=v} 0"
        yield [setup.replace("x", spelling), a, "read()", writer + b, "read()", "write(42)", "read()"]


def dynamic_programs():
    # An earlier function reads a global declared by a later script.
    # Direct calls also have access to the invocation's own scope.
    scopes = ("", "let x=10;", "var x=11;", "const x=12;")
    for first, scope, name, kind in product(INITIAL, scopes, ("x", r"\u0078"), range(4)):
        expr = f"typeof {name}==='function'?{name}():{name}"
        call = (
            f"eval({json.dumps(expr)})",
            f"(0,eval)({json.dumps(expr)})",
            f"Function({json.dumps('return ' + expr)})()",
            f"eval({json.dumps('()=>(' + expr + ')')})()",
        )[kind]
        setup = "function read(){" + scope + "return " + call + "}0"
        yield [setup, first, "read()", "x=13", "read()", "let x=14;0", "read()"]

    # Test global declaration and write persistence across scope changes.
    changes = ("var x", "var x=9", "function x(){return 10}", "x=11", "let x=12",
               "const x=13", "var x=14;throw 15", "var x; x=16", "x=missing", "x=17;throw 18")
    for first, change, call, prefix in product(INITIAL, changes, ("eval", "(0,eval)"), ("", "'use strict';")):
        entry = call + "(" + json.dumps(prefix + change + ";0") + ")"
        setup = "function read(){return typeof x==='function'?x():x}0"
        yield [setup, first, entry, "read()", "var x;0", "let x=19;0", "read()"]


def deletion_programs():
    # The deleting closure predates the declaration. Its next lookup
    # must see both the new value and the new binding's attributes.
    firsts = (*INITIAL, "eval('var x=8');0", "(0,eval)('function x(){return 9}');0")
    changes = ("x=11", "var x;0", "function x(){return 12}0", "let x=13;0",
               "eval('var x=14');0", "'use strict';x=15")
    for first, change, name, site in product(firsts, changes, ("x", r"\u0078"), range(4)):
        expr = f"delete (({name}))?1:0"
        setup = ("function read(){return typeof x==='function'?x():x}"
                 f"function remove(){{return {expr}}}0")
        call = ("remove()", "eval(" + json.dumps(expr) + ")", "(0,eval)(" + json.dumps(expr) + ")",
                "Function(" + json.dumps("return " + expr) + ")()")[site]
        yield [setup, first, call, "read()", change, "remove()", "read()"]

    # Deleting an intrinsic from generated code can be its very first
    # use in this session. A later var must not reinstall the intrinsic.
    for name, site, change in product(("Object", "Function", "globalThis", "eval"), range(3),
                                      ("var N;0", "E('var N');0", "N=42", "let N=42;0")):
        expr = f"delete {name}?1:0"
        call = (expr, f"E('{expr}')", f"F('return {expr}')()")[site]
        yield ["let E=eval,F=Function;0", call, name, change.replace("N", name), name, expr, name]

    # Reuse the same activation for both calls to eval. The captured
    # reader survives entry, deletion, redeclaration and collection.
    for first, remove, restore in product(("0", "x=1", "var x=2;0", "let x=3;0"),
                                           ("delete x", "eval('delete x')", "(()=>delete x)()"),
                                           ("var x", "var x=7", "function x(){return 8}", "x=9")):
        setup = ("let read,del,prior,after;function f(){read=()=>typeof x==='function'?x():x;"
                 f"eval('var x=4');del=()=>{remove}?1:0;prior=read();del();"
                 f"after=typeof x==='undefined'?-1:read();eval('{restore};0')}}f();0")
        yield [first, setup, "prior", "after", "read()", "del()", "read()"]


def global_property_programs():
    # Each sequence starts with a reader compiled before x exists. Keep
    # seven observations so post-throw and post-deletion state are checked.
    initial = ("0", "var x=40;0", "function x(){return 40}0", "this.x=40;0",
               "Object.defineProperty(this,'x',{value:40});0",
               "Object.defineProperty(this,'x',{value:40,configurable:true});0",
               "Object.defineProperty(this,'x',{get(){return 40},set(v){hits=v},configurable:true});0",
               "Object.setPrototypeOf(this,{x:40});0")
    changes = ("var x;0", "var x=42;0", "function x(){return 42}0", "let x=42;0",
               "this.x=42", "x=42", "delete this.x?1:0", "delete x?1:0")
    reads = ("read()", "eval('read()')", "Function('return read()')()", "this.x===x?1:0")
    last = ("x=17", "this.x=17", "delete x?1:0", "var x;0",
            "Object.freeze(this);0", "Object.seal(this);0", "eval('var x=17');0", "(0,eval)('x=17')")
    for first, change, observe, write in product(initial, changes, reads, last):
        yield ["let hits=0,read=()=>typeof x==='function'?x():x;0", first, change, observe, write,
               "read()", "hits*10+(Object.hasOwn(this,'x')?1:0)"]

    # The evaluator may introduce a new property or replace an existing
    # one. Function-local direct eval must keep its own variable record.
    for first, body, call, later in product(
            initial, ("var x", "var x=41", "function x(){return 42}", "x=typeof x==='function'?x()+2:x+2",
                      "this.x=41", "delete x", "let x=41", "'use strict';var x=41"),
            ("eval(src)", "(0,eval)(src)", "(function(){eval(src)})()", "(function(){(0,eval)(src)})()"),
            ("delete this.x?1:0", "var x;0", "let x=12;0", "Object.preventExtensions(this);0")):
        start = "let hits=0,src=" + json.dumps(body) + ",read=()=>typeof x==='function'?x():x;0"
        yield [start, first, call + ";0", "read()", later, "read()", "hits*10+(Object.hasOwn(this,'x')?1:0)"]


def builtin_global_programs():
    # Keep helper references in lexical bindings so mutating or deleting
    # Object, eval, Function or Reflect never breaks later observations.
    setup_helpers = ("let E=eval,F=Function,D=Object.defineProperty,G=Object.getOwnPropertyDescriptor,"
                     "H=Object.hasOwn,P=Object.preventExtensions,S=Object.seal,Z=Object.freeze,"
                     "R={set:Reflect.set,del:Reflect.deleteProperty,def:Reflect.defineProperty},"
                     "g=this;")
    writable = ("Object", "Function", "Array", "Symbol", "globalThis", "Reflect", "eval", "console")
    for name, init, change, dynamic, after in product(
            writable,
            ("0", "this[k]=40;0", "delete this[k]?1:0", "D(this,k,{value:40,writable:false,configurable:false});0"),
            ("var N;0", "function N(){return 42}0", "let N=42;0", "N=42"),
            (False, True),
            ("delete this[k]?1:0", "N=17")):
        act = change.replace("N", name)
        if dynamic:
            act = "E(" + json.dumps(act) + ")"
        post = after.replace("N", name)
        # Calling built-in Object/Function/Array/etc. with () would allocate or
        # throw (Symbol), so inspect typeof and numeric values safely instead.
        safe_obs = (f"let d=G(this,k),v=typeof {name}==='number'?{name}"
                    f":typeof {name}==='undefined'?-1:typeof {name}==='function'?(H(this,k)&&d&&d.enumerable?{name}():2):3;"
                    f"(d?(d.writable?1:0)+(d.enumerable?2:0)+(d.configurable?4:0):8)*100+v")
        yield [setup_helpers + f"let k={json.dumps(name)};0", init, act, safe_obs, post, safe_obs,
               "this===g?(H(this,k)?1:0):-1"]

    # Fixed read-only globals: undefined, Infinity, NaN.
    for name, init, change, dynamic in product(
            ("undefined", "Infinity", "NaN"),
            ("0", "this[k]=42;0", "D(this,k,{value:this[k]});0", "Z(this);0"),
            ("var N=42;0", "function N(){return 42}0", "let N=42;0", "'use strict';this[k]=42"),
            (False, True)):
        act = change.replace("N", name)
        if dynamic:
            act = "E(" + json.dumps(act) + ")"
        yield [setup_helpers + f"let k={json.dumps(name)};0", init, act,
               "let d=G(this,k);(d.writable?1:0)+(d.enumerable?2:0)+(d.configurable?4:0)",
               "R.set(this,k,1)||R.del(this,k)||R.def(this,k,{value:1})?1:0",
               "let o=Object.create(this);o[k]=1;H(o,k)?1:0",
               "this===g&&H(this,k)?42:0"]

    # Lazy deletion, recreation, integrity locks and preserved intrinsic identity.
    for name, init, follow, guard in product(
            writable,
            ("0", "this[k]=40;0", "delete this[k]?1:0", "E('delete '+k)?1:0"),
            ("E('var '+k+'=42');0", "E('function '+k+'(){return 42}');0", "delete N?1:0", "N=42"),
            ("0", "P(this);0")):
        act = follow.replace("N", name)
        safe_obs = (f"let d=G(this,k),v=typeof {name}==='number'?{name}"
                    f":typeof {name}==='undefined'?-1:typeof {name}==='function'?(H(this,k)&&d&&d.enumerable?{name}():2):3;"
                    f"(d?(d.writable?1:0)+(d.enumerable?2:0)+(d.configurable?4:0):8)*100+v")
        yield [setup_helpers + f"let k={json.dumps(name)};0", init, guard, act, safe_obs,
               "F('return this')()===g&&E('this')===g?1:0",
               "H(this,k)?(G(this,k).configurable?2:1):0"]


def member_programs():
    # Keep an alias to the original receiver while a call rebinds both
    # operands and overwrites the property. Read all effects in later
    # scripts, after collection and a fresh compilation.
    keys = ("-0", "7n", "true", "null", "'length'", "'雪'")
    states = ("", "a[k]=0;", "a[k]=3;", "Object.prototype[k]=5;")
    operations = ("a[k]=rhs()", "a[k]+=rhs()", "a[k]*=rhs()", "a[k]&&=rhs()",
                  "a[k]||=rhs()", "a[k]??=rhs()", "a[k]++", "--a[k]")
    for key, initial, op, strict, dynamic in product(keys, states, operations, ("", "'use strict';"), (False, True)):
        setup = (f"let a=Object(),old=a,k={key},saved=k,calls=0;"
                 "function rhs(){calls++;a=Object();k='other';old[saved]=99;return 2}"
                 + initial + "0")
        run = strict + op
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield [setup, run, "calls", "old[saved]", "a[k]", "a[saved]", "Object.prototype[saved]"]

    # Grouping keeps a reference, while comma, conditional and logical
    # expressions pass just the function. Evaluate the argument after
    # selecting a method and before entering its body.
    callees = ("o.m", "o[key]", "(o.m)", "((o[key]))", "(0,o.m)", "(1?o.m:0)", "(o.m||0)", "(o.m??0)")
    effects = ("0", "o=Object()", "key='other'", "holder.m=other")
    for callee, effect, strict, holder in product(callees, effects, ("", "'use strict';"), ("o", "Object.prototype")):
        setup = (f"let o=Object(),old=o,holder={holder},key='m',calls=0;"
                 "function other(){return 99}"
                 "holder.m=function(){" + strict + "calls++;"
                 "return this===old?1:this===undefined?2:this===globalThis?3:4};0")
        yield [setup, f"{callee}({effect})", "calls", "old.m()", "o[key]()", "o===old?1:0", "calls"]


def console_programs():
    # Native sessions have no stdout. Capture the real method but invoke
    # only guest replacements. Earlier closures see later binding changes.
    changes = ("0", "var console;0", "console=other;0", "let console=other;0",
               "delete console?1:0", "eval('var console;0')", "eval('console=other;0')",
               "eval('delete console?1:0')")
    edits = ("old.log=replacement;0", "delete old.log?1:0", "old.log=0",
             "eval('old.log=replacement;0')")
    for change, edit, form, strict in product(changes, edits, ("console.log", "(console?.log)", "(0,console.log)",
                                                              "console['log']"), ("", "'use strict';")):
        setup = (strict + "let old=console,original=old.log,other=Object(),calls=0;"
                 "function replacement(x){'use strict';calls++;return x+(this===old?1:this===other?2:3)}"
                 f"other.log=replacement;function read(){{return {form}?.(40)}}0")
        yield [setup, change, edit, "read()", "calls", "old.log===original?1:0",
               "typeof console==='undefined'?-1:console===old?1:2"]


def optional_programs():
    # Record key, getter, argument and call in order. Rebind the name
    # in the argument, then ask which receiver actually reached the body.
    getters = ("undefined", "null", "0", "this.m", None)
    expressions = (
        "a?.x(arg())", "a.x?.(arg())", "a?.x?.(arg())",
        "a?.[key()](arg())", "a[key()]?.(arg())", "a?.[key()]?.(arg())",
        "(a?.x)(arg())", "(a?.[key()])?.(arg())", "(0,a?.x)?.(arg())",
        "(a?.[key()]??obj.m)(arg())", "delete a?.[key()]?1:0", "delete a?.x?.(arg())?1:0",
    )
    for value, base, expr, strict, dynamic in product(
            getters, ("obj", "null", "undefined"), expressions, ("", "'use strict';"), (False, True)):
        action = "throw 7" if value is None else "return " + value
        getter = "(function(){log=log*10+2;" + action + "})"
        setup = (f"let obj=Object(),a={base},log=0,receiver=0;"
                 "function key(){log=log*10+1;return 'x'}"
                 "function arg(){log=log*10+3;a=null;return 42}"
                 "obj.m=function(v){'use strict';log=log*10+4;"
                 "receiver=this===obj?1:this===undefined?2:3;return v};0")
        run = strict + expr
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield ["--accessor", getter, "undefined", setup, run, "log", "receiver",
               "a===obj?1:0", "'x' in obj?1:0", "typeof obj.m==='function'?1:0"]


def presence_programs():
    # Distinguish an own undefined value from a hole. Deleting a
    # shadow can expose an inherited value or remove the key entirely.
    keys = ("-0", "7n", "true", "null", "'length'", "'雪'", "4294967295", "'01'")
    states = ("", "a[k]=undefined;", "a[k]=3;")
    for key, own, proto, strict, dynamic in product(
            keys, states, ("", "Object.prototype[k]=5;"), ("", "'use strict';"), (False, True)):
        setup = f"let a=Object(),k={key};{proto}{own}0"
        run = strict + "delete ((a[k]))?1:0"
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield [setup, "k in a?1:0", run, "k in a?1:0", "a[k]", "delete Object.prototype[k]?1:0", "k in a?1:0"]

    # Keep the arguments object and its parameter alive in different
    # scripts. Recreating a deleted index must never restore the alias.
    capture = "read=()=>x;write=v=>x=v;return arguments}"
    functions = ("function f(x){" + capture, "function f(x){'use strict';" + capture,
                 "function f(x=1){" + capture, "function f(...xs){return xs}")
    for fn, key, initial, strict in product(functions, ("0", "1n", "'length'", "4294967294"),
                                            ("undefined", "4"), ("", "'use strict';")):
        setup = f"let read=()=>0,write=v=>0;{fn}let a=f({initial},2),k={key};0"
        yield [setup, "k in a?1:0", strict + "delete a[k]?1:0", "write(8);k in a?1:0",
               "a[k]", "a[k]=9;read()", "a.length"]


def length_programs():
    # The object, the assignment and the conversion methods come from
    # different scripts. Check effects even after an uncaught exception.
    methods = ("return 1", "return n", "return n===1?4294967297:1", "return 1n",
               "if(n===2)throw 7;return 1", "this.valueOf=()=>2;return 1",
               "a.length=0;return 2", "return eval('1')")
    for method, site, edit, dynamic in product(
            methods, ("a.length=k", "a['length']=k", "a[q]=k", "a.length&&=k"),
            ("a[2]=5", "a.length=0"), (False, True)):
        setup = ("function pack(...a){return a}let a=pack(40,2),n=0,k=Object(),q=Object();"
                 "q.toString=()=> 'length';0")
        run = f"({site})===k?1:0"
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield [setup, f"k.valueOf=function(){{++n;{method}}};0", edit, run, "n", "a.length", "a[0]"]


def wrapper_programs():
    # Retain an old instance and method across prototype edits. Use an
    # explicit Number call to keep all successful observations numeric.
    for value, owner, edit, run in product(
            ("40+2", "false", "-(21n*2n)", "-0"), ("x", "p"),
            ("a.valueOf=()=>17", "delete a.valueOf", "a.valueOf=Object(1n).valueOf", "a.valueOf=()=>{throw 8}"),
            ("N(x)", "eval('N(x)')", "Function('return N(x)')()")):
        setup = (f"let x=Object({value}),p=x.constructor.prototype,N=Object(0).constructor;"
                 "x.saved=x.valueOf;0")
        yield [setup, f"let a={owner};{edit};0", run, f"N(new Object({value}))",
               "N(x.saved())", "p.valueOf=x.saved;delete x.valueOf;0", "N(x)"]


def string_programs():
    # A saved wrapper and its prototype survive between script entries.
    # Check shadowing of inherited indices and strict assignment failures.
    for value, key, op, mode, dynamic in product(
            ("''", "'42'", "'1'+'2'", "'🌍'"), ("'0'", "1", "2", "'length'", "'01'"),
            ("s[k]=7", "delete s[k]", "s[k]??=8"), ("", "'use strict';"), (False, True)):
        setup = f"let s=Object({value}),k={key},p=s.constructor.prototype;0"
        edit = mode + op + ";0"
        if dynamic:
            edit = "eval(" + json.dumps(edit) + ")"
        yield [setup, "p[k]=3;0", "k in s?1:0", edit, "s.length", "+s[k]", "+p[k]"]


def primitive_programs():
    # A sloppy getter boxes its own this. Keep the original primitive
    # for any following method or setter and observe both after GC.
    for value, read, write, op, strict, dynamic in product(
            ("false", "40+2", "40n+2n", "'4'+'2'"), ("", "'use strict';"), ("", "'use strict';"),
            ("a.x", "a.x=7", "a.x+=2", "++a.x", "a.x--", "a.x??=3", "delete a.x?1:0", "a?.x?.()"),
            ("", "'use strict';"), (False, True)):
        result = "function(){'use strict';return this===a?42:0}" if op == "a?.x?.()" else "4"
        getter = "(function(){" + read + "g=this;return " + result + "})"
        setter = "(function(v){" + write + "s=this;n=v})"
        setup = f"let a={value},g,s,n=0;0"
        run = strict + op
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield ["--accessor", getter, setter, setup, run, "n", "g===a?1:0", "s===a?1:0",
               "g?.valueOf()===a?1:0", "s?.valueOf()===a?1:0"]


def symbol_programs():
    # Retain identity and descriptions through registry growth and
    # replacement or deletion of the global name in another script.
    for key, kind, edit in product(
            ("''", "'a'+'b'", "'🌍'", "42n"), ("S", "S.for", "eval('S')", "eval('S.for')"),
            ("var Symbol", "delete Symbol", "Symbol=7", "let Symbol=8")):
        setup = f"let S=Symbol,k={key},s={kind}(k),b=Object(s),o=Object();o[s]=42;0"
        yield [setup, edit + ";0", "let i=0;while(i<20)S.for('n'+i++);0", "o[b]",
               "s===S.for(k)?1:0", "b.constructor===S?1:0", "typeof Symbol==='function'?1:0"]

    # Read the well-known key through a native descriptor. A getter
    # can remove itself before returning an unowned function.
    for result, op, remove, dynamic in product(
            ("return null", "return 7", "throw 8", "return ()=>this", "return ()=>s", "return ()=>42",
             "return function(h){seen=this;hint=h;return 7}", "return eval('()=>42')"),
            ("+a", "a+1", "a==7?1:0", "o[a]", "a in o?1:0", "a*2", "a===7?1:0"),
            ("", "delete Object.prototype[Symbol.toPrimitive];"), (False, True)):
        getter = "(function(){count++;" + remove + result + "})"
        setup = ("let s=Symbol.for('x'),o=Object(),a=Object(),count=0,seen,hint;"
                 "o[s]=2;o[7]=3;a.valueOf=()=>4;a.toString=()=>7;0")
        run = "eval(" + json.dumps(op) + ")" if dynamic else op
        yield ["--conversion", getter, setup, run, "count", "seen===a?1:0",
               "hint==='number'?1:hint==='string'?2:hint==='default'?3:0", "o[s]", "count"]


def tag_programs():
    for name, edit in product(
            ("asyncIterator", "hasInstance", "isConcatSpreadable", "iterator", "match", "matchAll",
             "replace", "search", "species", "split", "toPrimitive", "toStringTag", "unscopables"),
            ("delete Symbol", "let Symbol=1", "Symbol=0", "var Symbol")):
        yield [f"let S=Symbol,key=S.{name},o=Object();o[key]=42;0", edit + ";0",
               f"o[eval('S.{name}')]", f"key===S.for('Symbol.{name}')?0:1",
               f"delete S.{name}?0:1", "S.keyFor(key)===undefined?1:0", f"o[Object(S.{name})]"]

    for result, action, remove, strict, dynamic in product(
            ("return 'Widget'", "return ''", "return undefined", "return this", "return Symbol()",
             "throw 8", "return eval(\"'Wid'+'get'\")", "return this===a?b.toString():'Widget'"),
            ("a.toString()", "''+a", "f()", "(42).tag()", "Object(42).tag()", "b[a]", "array(tag)", "args(tag)"),
            ("", "delete Object.prototype[t];"), ("", "'use strict';"), (False, True)):
        getter = "(function(){" + strict + "count++;seen=this;" + remove + result + "})"
        setup = ("let t=Symbol.toStringTag,a=Object(),b=Object(),count=0,seen;"
                 "function f(){'use strict';return a.toString()}"
                 "function array(...v){return v[0]()}function args(){return arguments[0]()}"
                 "let tag=Object.prototype.toString;(0).constructor.prototype.tag=tag;"
                 "b['[object Widget]']='[object Widget]';0")
        if dynamic:
            action = "eval(" + json.dumps(action) + ")"
        run = ("let v=" + action + ";v==='[object Widget]'?1:v==='[object ]'?2:v==='[object Number]'?3:"
               "v==='[object Object]'?4:v==='[object [object Widget]]'?5:v==='[object [object Object]]'?6:"
               "v===undefined?7:v==='[object Array]'?8:v==='[object Arguments]'?9:0")
        # Use the saved receiver after a collection. Indexed objects
        # support length but do not yet have a valueOf member.
        inspect = "seen.length" if "array(tag)" in action or "args(tag)" in action else "seen.valueOf()===42?1:0"
        yield ["--tag", getter, setup, run, "count", "seen===a?1:seen===b?2:typeof seen==='object'?3:0",
               inspect, "t in a?1:0", "count"]


def literal_programs():
    # A literal definition bypasses inherited accessors. After deleting
    # the own property the same endpoints must see the original receiver.
    for getter, setter, prop, proto, duplicate, strict, dynamic in product(
            ("undefined", "(function(){this.hits++;return this.n+1})"),
            ("undefined", "(function(v){this.hits++;this.n=v;throw v})"),
            ("x", "x:42", "'x':42", "[k]:42"),
            ("", "__proto__:p,", "__proto__:null,", "__proto__:1,"),
            ("", "x:1,"), ("", "'use strict';"), (False, True)):
        setup = ("let p={z:7},x=42,k={toString:()=>'x'},a;0")
        create = strict + "a={" + proto + duplicate + prop + ",n:40,hits:0};a.x"
        if dynamic:
            create = "eval(" + json.dumps(create) + ")"
        yield ["--accessor", getter, setter, setup, create, "a.z", "delete a.x?1:0",
               "a.x", strict + "a.x=2", "a.n*10+a.hits"]


def method_programs():
    # Keep an object across scripts after creating it inside a method or
    # direct eval. Observe both the receiver and the holder after a write.
    for key, order, holder, strict, dynamic, action in product(
            ("'x'", "42", "Symbol()", "Symbol.iterator"), (False, True),
            ("p", "{__proto__:p,n:40,hits:0}"), ("", "'use strict';"), (False, True),
            ("a[k]", "a[k]=42", "a[k]+=2", "a[k]++", "delete a[k]?1:0", "a.read()")):
        fields = ["get [k](){this.hits++;return this.n}", "set [k](v){this.hits++;this.n=v}"]
        if order:
            fields.reverse()
        obj = "{n:10,hits:0,read(){return this[k]}," + ",".join(fields) + "}"
        make = "eval(" + json.dumps("(" + obj + ")") + ")" if dynamic else obj
        setup = strict + f"let k={key},p=({{make(){{return {make}}}}}).make(),a={holder};0"
        yield [setup, strict + action, "p.n", "a.n", "p.hits", "a.hits", "a.read()"]


def spread_programs():
    # Observe an escaped copy after the source changes. An integer key
    # precedes the getter, while later string and Symbol keys can vanish.
    for key, effect, before, after, strict, dynamic in product(
            ("'x'", "'__proto__'", "9", "Symbol()"),
            ("", "delete this[k];", "this[k]=7;", "this.extra=1;", "delete this.first;", "throw 3;"),
            ("", "[k]:5,"), ("", ",[k]:8"), ("", "'use strict';"), (False, True)):
        setup = (f"let k={key},hits=0,a={{__proto__:null,get first(){{hits++;{effect}return 40}},[k]:2}},"
                 "b={__proto__:null,first:0};0")
        copy = strict + "b={__proto__:null," + before + "...a" + after + "};b.first"
        if dynamic:
            copy = "eval(" + json.dumps(copy) + ")"
        yield [setup, copy, "hits", "a[k]", "a[k]=9", "b[k]", "'extra' in b?1:b.first"]


def array_programs():
    # A throw while building a replacement must preserve the old array.
    # Read back references to the previous script after a later mutation.
    for literal, edit, key, dynamic in product(
            ("[]", "[,]", "[,,undefined]", "[src,,2]", "[,src,]", "[,src,eval('1')]",
             "[src,missing]", "[src,eval('throw 1')]"),
            ("a.length=1", "a.length=4", "a.length=0.5", "delete a[1];0",
             "a[0]=2", "a[2]=undefined", "a[4294967294]=7", "src.n=8"),
            ("0", "1", "2", "4294967294"), (False, True)):
        setup = f"let src={{n:40}},a=[src],k={key};0"
        init = "eval(" + json.dumps(literal) + ")" if dynamic else literal
        yield [setup, f"a={init};a.length", edit, "a.length", "k in a?1:0",
               "a[k]===src?src.n:a[k]", "k in {...a}?1:0"]


def array_property_programs():
    # The second script mutates the original array or aborts the edit.
    # Retain the key, a closure and a copy in separate scripts.
    for literal, key, edit, dynamic in product(
            ("[]", "[,40]", "[40,,]", "((...xs)=>xs)(40)"),
            ("'x'", "'01'", "'-0'", "4294967295", "1.5", "-1n", "Symbol('x')", "Symbol.iterator"),
            ("a[k]+=2", "delete a[k];0", "a[k]=undefined", "a.length=0", "a[9]=1",
             "a[k]=missing", "delete a[k];a[k]=42", "a.length=-1"), (False, True)):
        setup = f"let a={literal},k={key},read=()=>a[k];a[k]=40"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [setup, action, "a.length", "let b={...a};k in b?1:0", "b[k]", "a[k]=2", "read()"]


def array_prototype_programs():
    # Publish Array.prototype after saving the receiver. An existing
    # private table must never hide a later inherited property.
    for setup, key, edit, dynamic in product(
            ("[]", "[,2]", "[2,,]", "((...xs)=>xs)(2)"),
            ("0", "1", "4294967294", "'x'", "'01'", "4294967295", "Symbol('s')", "Symbol.toStringTag"),
            ("a[k]+=2", "delete a[k];0", "a[k]=undefined", "a.length=0", "p[k]=42",
             "delete p[k];0", "a[k]=(delete p[k],42)", "a[k]=missing"), (False, True)):
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [f"let a={setup};a.label=1", f"let p=Array.prototype,k={key};p[k]=40", action,
               "a.length", "a[k]", "p[k]", "let b={...a};k in b?1:0"]


def array_iterator_programs():
    # Only the cursor retains a after script three. Sample the pair's
    # value for entries and keep reading after the first done result.
    for mode, method, edit, dynamic in product(
            ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            (".values", "[Symbol.iterator]", ".keys", ".entries"),
            ("a.length=1", "delete a[1]", "a[1]=42", "a[4]=42", "Array.prototype[1]=2",
             "a.length=0;a[2]=42", "a[0]=2", "delete Array.prototype.values"), (False, True)):
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        item = "s.value[1]" if method == ".entries" else "s.value"
        setup = f"let i=a{method}(),read=()=>{{let s=i.next();return s.done?-1:{item}}};read()"
        yield ["--array", mode, setup, action + ";0", "a=0;read()", "read()", "read()", "read()", "hits+read()"]


def array_spread_programs():
    # Retain the result across collection and a change to the source.
    # A failed initializer must leave the previous destination intact.
    for mode, source, edit, dynamic in product(
            ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("a", "a.values()", "a.keys()", "{__proto__:a}"),
            ("a[0]=2", "delete a[1]", "a.length=0", "a[4]=42", "Array.prototype[1]=2",
             "Array.prototype[Symbol.iterator]=[].keys", "delete Array.prototype[Symbol.iterator]",
             "Array.prototype[Symbol.iterator]=function(){throw 7}"), (False, True)):
        copy = f"b=[,...{source},,];b.length"
        run = "eval(" + json.dumps(copy) + ")" if dynamic else copy
        yield ["--array", mode, "let b=[0,1,2];0", edit + ";0", run, "a=0;b[1]", "b[2]",
               "2 in b?1:0", "hits+b.length"]


def string_iterator_programs():
    # Keep a live cursor across an edit, then compare a fresh spread.
    # Return lengths so isolated surrogates never reach the output codec.
    for text, init, edit, dynamic in product(
            ("", "42", "🌍", "A🌍B", "\0\ud800x", "\udc00\ud800", "\ud800\ud800\udc00", "a\u0301"),
            ("s[k]()", "Object(s)[k]()", "({m,toString(){return s}}).m()", "eval('s[k]()')"),
            ("s='Z'", "p[k]=[].values", "delete p[k]", "p[k]=null", "i.next=[].values().next",
             "p[k]=function(){throw 7}", "i.note=2", "p.toString=()=>''"), (False, True)):
        setup = (f"let k=Symbol.iterator,s={json.dumps(text)},p=s.constructor.prototype,m=p[k],i={init};"
                 "function read(){let r=i.next();return r.done?-1:r.value.length}0")
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [setup, "read()", action + ";0", "[...s].length", "s=0;read()", "read()", "read()"]


def function_property_programs():
    # Only f retains the second closure until the spread. Keep the
    # original private counter live through deletion and replacement.
    for expr, key, change, dynamic in product(
            ("function self(){return ++n}", "()=>++n", "({m(){return ++n}}).m", "eval('()=>++n')"),
            ("'x'", "0", "1n", "'4294967294'", "'constructor'", "Symbol()", "Symbol.iterator", "'extra'"),
            ("delete f[k]", "f[k]=()=>2", "f[k]=missing", "f[k]=f", "p[k]=()=>0",
             "f[k]=eval('()=>9')", "f[k]=0", "f[k]=()=>{throw 7}"), (False, True)):
        setup = f"let p=Function.prototype,k={key},f=(n=>({expr}))(40);f[k]=(x=>()=>x)(2);0"
        action = "eval(" + json.dumps(change) + ")" if dynamic else change
        yield [setup, "f[k]()", "let saved={...f};f()", action + ";0",
               "f[k]===Function?-1:f[k]()", "saved[k]()", "f()"]


def function_length_programs():
    # Save an older closure and a child across changes to both the
    # function and its shared parent. New closures still start fresh.
    for expr, setup, edit, dynamic in product(
            ("function f(a,a){}", "(x,y,...r)=>x", "(x=1,y)=>x", "({m(x,y,z=1){}}).m",
             "eval('(x,y,z)=>x')", "Function('x,y=1','return x')", "(...r)=>r", "x=>x"),
            ("0", "delete p.length", "delete f.length", "delete p.length;delete f.length"),
            ("f.length=40", "delete f.length", "f.length++", "child.length=40",
             "delete p.length;p.length=7", "delete f.length;f.length=2",
             "f.length=(delete f.length,42)", "'use strict';f.length=1"), (False, True)):
        start = f"let p=Function.prototype,make=()=>({expr}),f=make(),child={{__proto__:f}};f.length"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [start, setup + ";0", action + ";0", "f.length", "child.length",
               "let b={...f};'length' in b?b.length:-1", "make().length"]


def function_name_programs():
    # Drop the source object and key before the first read. Observe the
    # original name, inherited fallback and any enumerable replacement.
    for (expr, name), setup, edit, dynamic in product(
            (("function named(){}", "named"), ("()=>0", "f"), ("(0,()=>0)", ""),
             ("({[k](){}})[k]", "[run]"), ("({[k]:()=>0})[k]", "[run]"),
             ("eval('let older=()=>0;older')", "older"), ("Function('')", "anonymous"),
             ("eval('let sufficientlyLongName=()=>0;sufficientlyLongName')", "sufficientlyLongName")),
            ("0", "f.x=f", "delete p.name", "delete f.name;delete p.name"),
            ("f.name=42", "delete f.name", "child.name=42", "delete p.name;p.name=42",
             "delete f.name;f.name=42", "f.name=(delete f.name,42)", "f[0]=f", "'use strict';f.name=42"),
            (False, True)):
        start = f"let p=Function.prototype,k=Symbol('run'),f={expr},child={{__proto__:f}};k=null;0"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        observe = f"f.name==='{name}'?1:f.name===''?2:f.name===42?3:0"
        yield [start, observe, setup + ";0", action + ";0", observe, observe.replace("f.name", "child.name"),
               "let copy={...f};'name' in copy?copy.name:-1"]


def constructor_prototype_programs():
    # Keep the first observed value across scripts and compare each
    # side of the constructor link after a direct or evaluated edit.
    for expr, setup, edit, dynamic in product(
            ("function F(){}", "function(){}", "(()=>function(){})()", "eval('(function(){})')",
             "Function('')", "()=>0", "({m(){}}).m", "eval('()=>0')"),
            ("0", "f.x=f", "delete f.name", "Function.prototype.prototype=42"),
            ("f.prototype=42", "delete f.prototype", "child.prototype=42", "'use strict';delete f.prototype",
             "f.prototype=undefined", "f[0]=f", "if(saved && saved!==42)delete saved.constructor",
             "if(saved && saved!==42)saved.constructor=42"),
            (False, True)):
        start = f"let f={expr},child={{__proto__:f}};0"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        observe = "f.prototype===saved?1:f.prototype===42?2:f.prototype===undefined?3:4"
        yield [start, setup + ";0", "let saved=f.prototype;saved===undefined?0:saved===42?1:2",
               action + ";0", observe, observe.replace("f.prototype", "child.prototype"),
               "saved && saved.constructor===f?1:saved && saved.constructor===42?2:0"]


def guest_construction_programs():
    # Keep two instances across a prototype change. The original parent
    # can still serve inherited reads after the constructor is dropped.
    for result, initial, edit, dynamic in product(
            ("", "return this", "return 0", "return null", "return {x:8}", "return [x]", "return h()", "return ()=>x"),
            ("F.prototype.n=1", "F.prototype={n:2}", "F.prototype=null", "F.prototype=h"),
            ("F.prototype.n=7", "F.prototype={n:4}", "F.prototype=null", "F.prototype=42",
             "F.prototype=[2]", "F.prototype=h", "Object.prototype.n=9", "delete F.prototype"),
            (False, True)):
        start = ("function h(){return 0}h.n=3;let F=function(x=40){this.x=x;" + result + "};0")
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        value = "typeof {o}==='function'?{o}():{o}[0]!==undefined?{o}[0]:{o}.x"
        yield [start, initial + ";0", "let a=new F;a.n", action + ";0",
               "let b=new F(2);F=null;b.n", "a.n",
               "(" + value.format(o="a") + ")+(" + value.format(o="b") + ")"]


def new_target_programs():
    # Reactivate each saved closure only after dropping the public name
    # and making a second call. The two targets belong to separate calls.
    for read, first, second, setup in product(
            ("()=>new.target", "()=>eval('new.target')", "eval('()=>new.target')",
             "eval(\"()=>eval('new.target')\")", "()=>x", "()=>()=>new.target", "()=>function(){return new.target}",
             "()=>({m(){return new.target}}).m()"),
            ("F()", "new F", "o.f()", "new o.f()"),
            ("saved()", "new saved", "o.f()", "new o.f()"),
            ("", "F.prototype=null", "F.prototype={n:42}", "F.x=1")):
        start = "function F(x=new.target){return " + read + "}let saved=F,o={f:F};0"
        def observe(name):
            expr = name + ("()()" if read in ("()=>()=>new.target", "()=>function(){return new.target}") else "()")
            return expr + "===saved?1:" + expr + "===undefined?2:0"
        yield [start, setup + ";0", "let a=" + first + ";F=null;0", "let b=" + second + ";o.f=null;0",
               observe("a"), observe("b"), "eval(" + json.dumps(observe("a")) + ")"]


def instance_programs():
    # Retain an old instance across a changed public prototype, a hook
    # edit and a second construction. An abrupt check must not end the session.
    for item, parent, change, dynamic in product(
            ("new F", "p", "F", "[]", "{}", "null", "42", "{__proto__:p}"),
            ("p", "{}", "null", "42", "Object.prototype", "Function.prototype", "Array.prototype", "F"),
            ("delete h[k]", "h[k]=()=>0", "h[k]=x=>x instanceof F", "h[k]=42"),
            (False, True)):
        setup = "function F(){}let p=F.prototype,k=Symbol.hasInstance,h={[k](x){return x===a}},o={__proto__:h};0"
        action = "eval(" + json.dumps(change) + ")" if dynamic else change
        yield [setup, "let a=" + item + ";a instanceof o?1:0", "a instanceof F?1:0",
               "F.prototype=" + parent + ";" + action + ";0", "a instanceof o?1:0",
               "new F instanceof F?1:0", "eval('a instanceof F?1:0')"]


def argument_member_programs():
    # The activation has returned before the first named write. A closure
    # and a child can both observe the surviving parameter cell across GC.
    for body, key, edit, dynamic in product(
            ("f(x){", "f(x){'use strict';", "f(x=0){", "f(x,x){"),
            ("'n'", "'length'", "'01'", "4294967295", "Symbol('n')", "0", "1", "4294967294"),
            ("a[0]=2", "a[1]=2", "delete a[k];0", "delete a.length;a.length=2", "a[k]+=2",
             "a[k]=missing", "o[k]=2", "delete a[0];a[0]=2"), (False, True)):
        setup = "let read;function " + body + "read=()=>x;return arguments}let a=f(4,5),k=" + key + ";0"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [setup, "function F(){}F.prototype=a;let o=new F;a[k]=40", action, "read()", "o[k]",
               "let c={...a};c[k]", "a[k]=1;read()"]


def callee_programs():
    # Keep the original function observable after both its activation
    # and its original name binding have gone. Force GC before each script.
    for signature, setup, receiver, edit, dynamic in product(
            ("(){", "(x,x){", "(x=1){", "(x){'use strict';"),
            ("", "a.n=0;", "delete a.length;a.length=0;", "delete a.callee;"),
            ("a", "child"),
            ("t.callee=2", "delete t.callee", "t.callee=t.callee===original?2:3", "t.callee=missing",
             "delete a.callee;t.callee=40", "t.callee=(a.n=1,2)", "t.callee===original", "a[0]=2"),
            (False, True)):
        init = ("function f" + signature + "return arguments}let original=f,a=f(4,5);f=null;"
                + setup + "let child={__proto__:a},t=" + receiver + ";0")
        change = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [init, "a.callee===original?1:0", "'use strict';" + change + ";0",
               "a.callee===original?1:typeof a.callee==='number'?a.callee:0",
               "child.callee===original?1:typeof child.callee==='number'?child.callee:0",
               "let copy={...a};('callee' in copy?1:0)+('length' in copy?2:0)+('n' in copy?4:0)",
               "('callee' in a?10:0)+('callee' in child?1:0)"]


def argument_iterator_programs():
    # The first two scripts can drop both public handles before the
    # next call. In that case only the realm retains the original method.
    for signature, setup, receiver, edit, dynamic in product(
            ("(){", "(x,x){", "(x=1){", "(x){'use strict';"),
            ("let a=f(4,5),k=Symbol.iterator", "let k=Symbol.iterator,a=f(4,5);a.n=1",
             "let k=Symbol.iterator,a=f(4,5);delete a.callee;delete a.length;a.length=2",
             "let k=Symbol.iterator,a"),
            ("a", "child"),
            ("delete t[k]", "t[k]=0", "t[k]=replacement", "delete t[k];t[k]=replacement",
             "t[k]=missing", "t[k]=()=>{throw 7}", "t[k]=f()[k]", "delete a[k];Object.prototype[k]=replacement"),
            (False, True)):
        init = ("function f" + signature + "return arguments}function replacement(){let x=this[0]+1;"
                "return {next(){let v=x;x=0;return {value:v,done:!v}}}}"
                + setup + ";0")
        change = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [init, "Array.prototype.values.marker=42;delete Array.prototype.values;Array.prototype[k]=0;0",
               "a??=f(4,5);let child={__proto__:a,0:8},t=" + receiver + ";a[k]===f()[k]?a[k].marker:0",
               change + ";0", "[...a][0]", "[...child][0]",
               "let copy={__proto__:null,...t};(k in copy?10:0)+(t[k]===f()[k]?1:0)"]


def function_call_programs():
    # Preserve a second reference to the original method across scripts.
    # Its behavior must survive changes to both prototype and own properties.
    for target, receiver, edit, argument, dynamic in product(
            ("function(x){return take(this,x)}", "function(x){'use strict';return take(this,x)}",
             "function(x=this){return take(this,x===this?7:x)}", "x=>take(this,x)"),
            ("null", "undefined", "42", "o"),
            ("delete p.call", "p.call=()=>17", "f.call=()=>19", "delete p.call;Object.prototype.call=f.saved"),
            ("2", "undefined", "++n", "missing"),
            (False, True)):
        init = ("let n=0,o={n:40},f=" + target + ";function take(t,x){n++;"
                "return (t===globalThis?1:t===null?2:t===undefined?3:t===o?4:typeof t==='number'?5:6)*10+x}0")
        call = f"f.call({receiver},{argument})"
        saved = f"f.saved({receiver},{argument})"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
            saved = "eval(" + json.dumps(saved) + ")"
        yield [init, "let p=Function.prototype;f.saved=f.call;f.saved===p.call?1:0", edit + ";0",
               call, "n", saved, "n*100+('call' in f?10:0)+(f.call===f.saved?1:0)"]


def function_bind_programs():
    # The target, bound this and prefix must survive collections between
    # scripts, including changes to the target's public properties.
    for body, prefix, edit, call, dynamic in product(
            ("function(x,y){return take(this,x,y)}", "function(x,y){'use strict';return take(this,x,y)}",
             "function(x,y=3){return take(this,x,y)}", "(x,y)=>take(this,x,y)"),
            ("f.bind(null,v)", "f.bind(42,v)", "f.bind(o,v)", "f.bind(o).bind(null,v)"),
            ("delete p.bind", "p.bind=()=>17", "delete f.length;delete f.name", "delete g.name;delete g.length"),
            ("g(2)", "g.call(null,3)", "g.apply({n:0},[4])", "g.bind(null)()"), (False, True)):
        init = ("let n=0,o={n:1},v={n:2},p=Function.prototype,f=" + body + ";function take(t,x,y){n++;"
                "return (t===globalThis?1:t===null?2:t&&t.n===1?3:typeof t==='number'?4:5)*100+x.n*10+(y||0)}0")
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield [init, "let g=" + prefix + ";g.length", edit + ";0", call,
               "v.n=4;f=o=v=null;n", call, "100*n+10*g.length+(g.name==='bound f'?1:0)"]


def own_descriptor_programs():
    # Discard the source and both public methods. Keep the snapshot's
    # payload or accessor alive through the result object alone.
    for source, call, edit, dynamic in product(
            ("{x:42}", "{x:undefined}", "{x:{n:42}}", "{get x(){return this.n}}", "{get x(){throw 7}}",
             "{set x(v){this.n=v}}", "{get x(){return 40},set x(v){this.n=v+2}}", "Object.create({x:42})",
             "Object.create(null)", "[]", "function F(){}", "(()=>1).bind(null)", "Object(1)", "Object('a')",
             "(function(){return arguments})(1)", "Object.setPrototypeOf([],{x:42})"),
            ("get(o,'x')", "read(o,'x')", "get.call(null,o,'x')", "read.bind(null,o)('x')"),
            ("delete o.x", "o.x=2", "o.n=8", "Object.setPrototypeOf(o,null)"), (False, True)):
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let o=" + source + ",get=Object.getOwnPropertyDescriptor,read=Reflect.getOwnPropertyDescriptor;"
               "let d=" + call + ";d?1:0",
               edit + ";delete Object.getOwnPropertyDescriptor;delete Reflect.getOwnPropertyDescriptor;0",
               "o=null;get=null;read=null;let r={n:42};d&&d.enumerable?1:0",
               "d&&d.set?d.set.call(r,40):0", "r.n",
               "d&&d.get?d.get.call(r):d&&d.value!==undefined?(d.value.n??d.value):0",
               "d?(d.writable?1:0)+(d.configurable?2:0)+('value' in d?4:0):0"]

    # Configure non-default descriptors via the native fixture and
    # compare their snapshots before and after edits to the receiver.
    for args, mode, key, edit, dynamic in product(
            (False, True), ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("0", "1", "2", "'length'"), ("a[1]=9", "delete a[1]", "a.length=1", "a[0]=3"), (False, True)):
        prefix = (["--arguments", mode, "let hits=0;function f(x,y){return arguments}let a=f(40,1);"]
                  if args else ["--array", mode])
        call = "Object.getOwnPropertyDescriptor(a,k)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield [*prefix, "let k=" + key + ",d=" + call + ";hits",
               "function flags(q){return q?(q.writable?1:0)+(q.configurable?2:0)+(q.enumerable?4:0)"
               "+(q.get?8:0)+(q.set?16:0):-1}flags(d)", edit + ";hits",
               "let e=Reflect.getOwnPropertyDescriptor(a,k);flags(e)", "d?.value", "e?.value", "hits"]


def bulk_descriptor_programs(mapped_checks):
    # Keep only the result across collections. The source may lose both
    # keys, change its parent or replace the original value after the call.
    for source, call, edit, dynamic in product(
            ("{x:42}", "{x:undefined}", "{x:{n:42}}", "{get x(){return this.n}}", "{get x(){throw 7}}",
             "{set x(v){this.n=v}}", "{get x(){return 40},set x(v){this.n=v+2}}", "Object.create({x:42})",
             "Object.create(null)", "[,1]", "function F(){}", "(()=>1).bind(null)", "Object(1)", "Object('a')",
             "(function(){return arguments})(1)", "Object.setPrototypeOf([],{x:42})"),
            ("all(o)", "all.call(null,o)", "all.apply(o,[o])", "all.bind(0,o)()"),
            ("delete o.x", "o.x=2", "o[k]={n:0}", "Object.setPrototypeOf(o,null)"), (False, True)):
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let o=" + source + ",all=Object.getOwnPropertyDescriptors,k=Symbol();"
               "o[k]={n:42};let d=" + call + ";d.x?1:0",
               edit + ";delete Object.getOwnPropertyDescriptors;0",
               "delete o[k];o=all=null;let r={n:42};d[k].value.n",
               "d.x&&d.x.set?d.x.set.call(r,40):0", "r.n",
               "d.x&&d.x.get?d.x.get.call(r):d.x&&d.x.value!==undefined?(d.x.value.n??d.x.value):0",
               "d[k].value.n=1;d.x?(d.x.writable?1:0)+(d.x.configurable?2:0)+('value' in d.x?4:0):0"]

    # Two complete snapshots around a mutation. Even hidden indexed
    # accessors must appear without any getter effects.
    for args, mode, key, edit, dynamic in product(
            (False, True), ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("0", "1", "2", "'length'"), ("a[1]=9", "delete a[1]", "a.length=1", "a[0]=3"), (False, True)):
        prefix = (["--arguments", mode, "let hits=0;function f(x,y){return arguments}let a=f(40,1);"]
                  if args else ["--array", mode])
        call = "eval('all(a)')" if dynamic else "all(a)"
        case = [*prefix, "let k=" + key + ",all=Object.getOwnPropertyDescriptors,d=" + call + ";hits",
                "function flags(q){return q?(q.writable?1:0)+(q.configurable?2:0)+(q.enumerable?4:0)"
                "+(q.get?8:0)+(q.set?16:0):-1}flags(d[k])", edit + ";hits",
                "let e=all(a);flags(e[k])", "d[k]?.value", "e[k]?.value", "hits"]
        # ECMA-262 10.4.4 uses OrdinaryOwnPropertyKeys (10.1.11.1).
        # Node v22.22.1 omits non-enumerable mapped arguments indices
        # from bulk reads even when the single descriptor is present.
        if args and key == "1" and mode == "hidden":
            # Writable and configurable. Only deletion removes this key.
            fields = {1: "3", 4: "1"}
            if edit != "delete a[1]":
                fields.update({3: "3", 5: "9" if edit == "a[1]=9" else "1"})
            mapped_checks[tuple(case)] = fields
        if args and key == "1" and mode == "empty":
            # Recreated with no flags. Assignment and deletion both fail.
            mapped_checks[tuple(case)] = {1: "0", 3: "0"}
        yield case


def definition_programs():
    # Retain definitions after dropping the key object, input descriptor
    # and public methods. Each entry runs after a full collection.
    calls = ("put(o,key,p)", "attempt(o,key,p)", "put.call(null,o,key,p)", "attempt.bind(null,o,key)(p)")
    for desc, call, edit, dynamic in product(
            ("{}", "{value:42}", "{value:undefined,writable:true}", "{value:{n:42},configurable:true}",
             "{get(){return 42}}", "{set(v){this.n=v}}", "{get(){return this.n},set(v){this.n=v+1}}",
             "{get:undefined}", "{get value(){return {n:42}},get writable(){return eval('true')}}",
             "Object.create({get value(){return 40}})", "{get value(){throw 7}}", "{get get(){return ()=>42}}",
             "{get enumerable(){this.value=42;return true}}", "{get value(){put(o,k,{value:41});return 42}}",
             "{value:1,set:undefined}", "{get:0,get set(){throw 7}}"),
            calls, ("o[k]=2", "delete o[k]", "attempt(o,k,{writable:false})", "put(o,k,{value:0})"), (False, True)):
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let o={n:40},k=Symbol(),key={[Symbol.toPrimitive](){return k}},p=" + desc
               + ",put=Object.defineProperty,attempt=Reflect.defineProperty;0",
               "let r=" + call + ";r===o?1:r?2:3",
               "p=key=null;delete Object.defineProperty;delete Reflect.defineProperty;Object.hasOwn(o,k)?1:0",
               "function read(){let v=o[k];return v?.n??v}read()", edit + ";0",
               "put=attempt=null;read()", "o.n"]

    # The host fixture establishes descriptors before the first script.
    # Observe each result even after an earlier attempt failed or threw.
    for args, mode, key, desc, method, dynamic in product(
            (False, True), ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("1", "'length'"), ("{value:0}", "{writable:false}", "{get(){return 42}}", "{configurable:true}"),
            ("Object", "Reflect"), (False, True)):
        prefix = (["--arguments", mode, "let hits=0;function f(x,y){return arguments}let a=f(40,1);"]
                  if args else ["--array", mode])
        call = method + ".defineProperty(a,k,p)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield [*prefix, "let k=" + key + ",p=" + desc + ";hits",
               "let r=" + call + ";r===a?1:r?2:3", "p=null;hits", "a[1]", "a.length",
               "let d=Object.getOwnPropertyDescriptor(a,k);d?(d.configurable?1:0)+(d.writable?2:0)"
               "+(d.enumerable?4:0)+(d.get?8:0):-1", "hits"]


def bulk_definition_programs():
    # Keep only the result after collection. Exercise both phases
    # through saved methods, direct calls and dynamic compilation.
    for call, desc, edit, dynamic in product(
            ("put(o,p)", "make(o,p)", "put.bind(null,o)(p)", "make.call(null,null,p)"),
            ("{}", "{value:42}", "{value:{n:42},configurable:true}", "{value:undefined,writable:true}",
             "{get(){return this.n}}", "{set(v){this.n=v}}", "{get:undefined}", "{value:1,get:undefined}",
             "{get value(){return {n:40}},get writable(){return eval('true')}}", "{get get(){return ()=>42}}",
             "{get value(){throw 7}}", "{get:0,get set(){throw 7}}", "Object.create({value:42})",
             "{get value(){delete p[last];return 42}}", "{get enumerable(){this.value=42;return true}}",
             "{get value(){put(o,{[k]:{value:41}});return 42}}"),
            ("r[k]=2", "delete r[k]", "r.n=3", "put(r,{[k]:{value:0}})"), (False, True)):
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let k=Symbol(),last=Symbol(),o={n:40},r=o,make=Object.create,put=Object.defineProperties,"
               + "p={get x(){return {value:{n:40}}},[k]:" + desc + ",get [last](){return {value:2}}};0",
               "r=" + call + ";r===o?1:2", "p=o=make=null;delete Object.defineProperties;delete Object.create;"
               "function read(){let v=r[k];return v?.n??v}read()", "r.x?.n+r[last]", edit + ";0",
               "put=null;read()", "r.n"]

    # An abrupt descriptor read cancels earlier proposals. A rejected
    # definition preserves earlier writes and may leave a shorter array.
    for args, mode, desc, later, dynamic in product(
            (False, True), ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("{value:0}", "{writable:false}", "{get(){return 42}}", "{configurable:true}"),
            ("{value:1}", "{value:{valueOf(){hits++;return 0}},writable:false}",
             "{get value(){throw 7}}", "{value:0,set:undefined}"), (False, True)):
        prefix = (["--arguments", mode, "let hits=0;function f(x,y){return arguments}let a=f(40,1);"]
                  if args else ["--array", mode])
        call = "Object.defineProperties(a,p)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield [*prefix, "let p={1:" + desc + ",length:" + later + ",x:{value:42}};hits",
               call + "===a?1:0", "p=null;a[1]", "+a.length", "a.x", "a[0]", "hits"]


def iterable_programs():
    # Keep only the returned object and the detached method between
    # calls. The iterator closes over a different script's bindings.
    methods = (
        ("fromEntries", ("[]", "[['x',4]]", "[[k,6],['x',2]]", "[['x',1],['x',3]]", "[0]",
                         "[{get 0(){n++;return k},1:3}]", "[{get 1(){throw 9}}]", "[[key,7]]"),
         "r.x", "r[k]", "f([['x',42]]).x"),
        ("groupBy", ("[]", "[4]", "[1,2,3]", "[,1]", "[4,5,6]", "[5,7]", "[8]", "[9]"),
         "r.x?.length", "r[k]?.[0]", "f([42],()=>k)[k][0]"),
    )
    closes = ("", ",return(){n+=2;return {}}", ",get return(){n+=4;throw 3}", ",return(){n+=8;throw 0}")
    for method, inputs, first, second, retry in methods:
        args = "i" if method == "fromEntries" else "i,g"
        for data, close, call, dynamic, abrupt in product(
                inputs, closes, ("f(@)", "f.call(1,@)", "f.bind(null)(@)", "Reflect.apply(f,null,[@])"),
                (False, True), (False, True)):
            call = call.replace("@", args)
            if dynamic:
                call = "eval(" + json.dumps(call) + ")"
            effect = "throw 7" if abrupt else "return k"
            yield ["let k=Symbol(),n=0,r={},f=Object." + method + ",key={toString(){n++;" + effect + "}};0",
                   "let a=" + data + ",p=0,g=(v,j)=>j%2?'x':key,i={[Symbol.iterator](){return this},"
                   "next(){n++;return p<a.length?{value:a[p++]}:{done:true}}" + close + "};delete Object."
                   + method + ";n", "r=" + call + ";n", "a=i=g=key=null;n", first, second, retry]


def call_spread_programs():
    # Retain closures, methods, constructors and iterators across scripts
    # and forced collection, covering calls, optional calls and construction.
    sources = (
        "[18,22]", "[,40]", "'12'",
        "{[Symbol.iterator](){let k=0;return {next(){n++;return k<2?{value:[18,22][k++],done:false}:{done:true}}}}}",
        "{[Symbol.iterator](){return {next(){n++;throw 7}}}}",
        "{[Symbol.iterator]:1}",
        "null",
        "[]",
    )
    forms = (
        ("f(2,...s)", "r"),
        ("o.add(...s)", "r"),
        ("o?.add?.(...s)", "r"),
        ("(o?.add)(...s)", "r"),
        ("new F(...s)", "r?.v"),
        ("new B(...s)", "r?.v"),
        ("Reflect.apply(o.add,o,[...s])", "r"),
        ("f.call(...[null,2,...s])", "r"),
    )
    for src, (call, read), strict, dynamic in product(sources, forms, ("", "'use strict';"), (False, True)):
        if dynamic:
            run = "r=eval(" + json.dumps(strict + call) + ");n"
        else:
            run = strict + "r=" + call + ";n"
        yield [
            "let n=0,r=0,f=(a,b,c)=>(a??0)+(+(b??0))+(+(c??0)),o={base:2,add(a,b){return this.base+(+(a??0))+(+(b??0))}};"
            "function F(a,b){this.v=2+(+(a??0))+(+(b??0))}let B=F.bind(null);0",
            "let s=" + src + ";n",
            run,
            "s=null;n",
            read,
            "f(2,...[18,22])",
            "new F(...[18,22]).v",
        ]


def for_of_programs():
    # Retain iterators, per-iteration closures and globals across scripts
    # and forced collection, covering all completion kinds and IteratorClose.
    sources = (
        "[18,24]",
        "[,42]",
        "'12'",
        "{[Symbol.iterator](){let k=0;return {next(){n++;return k<2?{value:[18,24][k++],done:false}:{done:true}},return(){r++;return {}}}}}",
        "{[Symbol.iterator](){let k=0;return {next(){n++;return k++<2?{value:42,done:false}:{done:true}},return(){r++;return 1}}}}",
        "{[Symbol.iterator](){let k=0;return {next(){n++;return k++<2?{value:42,done:false}:{done:true}},return(){r++;throw 99}}}}",
        "{[Symbol.iterator](){return {next(){n++;throw 7},return(){r++;return {}}}}}",
        "null",
    )
    loops = (
        ("for(let x of s){fns[fns.length]=()=>x;out+=+(x??0)}", "fns.length?(fns[0]()===undefined?undefined:+fns[0]()):-1"),
        ("for(const x of s){out=+(x??0);break}", "out"),
        ("for(var v of s){out+=+(v??0);if(n>1)break}", "v===undefined?undefined:+v"),
        ("for(o.x of s){out=+(o.x??0);break}", "o.x===undefined?undefined:+o.x"),
        ("function go(){for(let x of s){return +(x??0)}}out=go()", "out"),
        ("try{for(let x of s){throw 42}}catch(e){out=typeof e==='number'?e:-2}", "out"),
        ("outer:for(let x of [1,2]){for(let y of s){out+=x+(+(y??0));if(x===1)continue outer;break outer}}", "out"),
        ("for(let x of s){try{out=+(x??0);break}finally{r+=10}}", "out"),
    )
    for src, (loop, read), strict, dynamic in product(sources, loops, ("", "'use strict';"), (False, True)):
        run = ("eval(" + json.dumps(strict + loop) + ");n*100+r"
               if dynamic else strict + loop + ";n*100+r")
        yield [
            "let n=0,r=0,out=0,fns=[],o={x:0};var v=-1;0",
            "let s=" + src + ";n",
            run,
            "s=null;n*100+r",
            read,
            "let k=0;for(let z of [20,22])k+=z;k",
            "r",
        ]


def destructuring_programs():
    # Retain rest objects, rest arrays, Symbol keys, iterators and var globals
    # across scripts and forced collection, including throwing defaults/returns.
    obj_sources = (
        "{a:10,b:32,[s]:99}",
        "{a:null,b:undefined,[s]:7,c:40}",
        "{get a(){g++;return 10},get b(){g++;return 32},get [s](){g+=100;return 1}}",
        "Object.create({a:10,b:32})",
        "[10,32,5]",
        "'12'",
        "null",
        "undefined",
    )
    obj_ops = (
        ("let {a=1,b=2,[s]:skip,...r}=src;out=(a===null?0:+(a??0))+(+(b??0))+(+(r.c??0))+('a' in r?1000:0)+(s in r?2000:0);saved=r",
         "saved?+(saved.b??saved[1]??saved.c??0):-1"),
        ("({a=1,b=2,...saved}=src);out=(a===null?0:+(a??0))+(+(b??0))",
         "saved?('a' in saved?100:Object.keys(saved).length):-1"),
        ("var {a:ga=5,b:gb=7}=src;out=(ga===null?0:+(ga??0))+(+(gb??0))",
         "globalThis.ga===undefined?-1:(globalThis.ga===null?0:1)"),
        ("let {[k]:v,...r}=src;out=(+(v??0))+(+(r.b??0));saved=r",
         "saved?Object.keys(saved).length:-1"),
    )
    for src, (op, read), strict, dynamic in product(obj_sources, obj_ops, ("", "'use strict';"), (False, True)):
        run = "eval(" + json.dumps(strict + op) + ");out" if dynamic else strict + op + ";out"
        yield [
            "let g=0,out=0,a=0,b=0,saved=null,s=Symbol('s'),k={toString(){g+=10;return 'a'}};0",
            "let src=" + src + ";0",
            run,
            "src=null;out",
            read,
            "let [x,,y=40]=[2,9,undefined];x+y",
            "g",
        ]

    arr_sources = (
        "[10,20,12]",
        "[null,undefined,42]",
        "[10]",
        "'1🌍2'",
        "{[Symbol.iterator](){return this},next(){return n++<3?{value:n===1?undefined:n*10,done:false}:{done:true}},return(){c++;return {}}}",
        "{[Symbol.iterator](){return this},next(){return n++<3?{value:undefined,done:false}:{done:true}},return(){c++;throw 77}}",
        "{[Symbol.iterator](){return this},next(){return n++<3?{value:10,done:false}:{done:true}},return:123}",
        "null",
    )
    arr_ops = (
        ("let [x=1,,...r]=src;out=(x===null?0:+(x??0))+r.length;saved=r",
         "saved?saved.length:-1"),
        ("let [x=5,y=7]=src;out=(x===null?0:(typeof x==='string'?x.length:+(x??0)))+(typeof y==='string'?y.length:+(y??0))",
         "out"),
        ("try{let [x=(()=>{throw 42})()]=src;out=typeof x==='string'?x.length:(x===null?0:+(x??0))}catch(e){out=typeof e==='number'?e:-2}",
         "out"),
        ("([a=3,...saved]=src);out=(a===null?0:(typeof a==='string'?a.length:+(a??0)))+(saved?saved.length:0)",
         "saved?saved.length:-1"),
    )
    for src, (op, read), strict, dynamic in product(arr_sources, arr_ops, ("", "'use strict';"), (False, True)):
        run = "eval(" + json.dumps(strict + op) + ");out*10+c" if dynamic else strict + op + ";out*10+c"
        yield [
            "let n=0,c=0,out=0,a=0,saved=null;0",
            "let src=" + src + ";0",
            run,
            "src=null;out*10+c",
            read,
            "let {p:q=40,r:t=2}={};q+t",
            "n*10+c",
        ]

    # Slice 2: pattern parameters (functions, arrows, methods, rest), catch
    # patterns and for-of/for-in pattern heads across scripts and forced GC.
    s2_sources = (
        "[{v:10,w:11},{w:11}]",
        "[[10,11],[10,undefined]]",
        "[[10,11],null]",
        "{[Symbol.iterator](){return this},next(){return n++<2?{value:[10,n===1?11:undefined],done:false}:{done:true}},return(){c++;return {}}}",
        "{a:10,b:32}",
        "null",
        "'ab'",
        "undefined",
    )
    s2_ops = (
        ("let f=([a=5,b=11],...[{w=20}={}])=>(typeof a==='number'?a:1)+(typeof b==='number'?b:2)+(typeof w==='number'?w:3);saved=f;out=f(src[0]??[],src[1]??{})",
         "saved?saved([20,2],{w:20}):-1"),
        ("function h([a=10,b=11]){function a(){return 31}return a()+(typeof b==='number'?b:2)}saved=h;out=h(src?.[0]??src)",
         "saved?saved([1,11]):-1"),
        ("try{throw src}catch({a=5,b=7}){let y=30;out=(typeof a==='number'?a:1)+(typeof b==='number'?b:2)+y}",
         "out"),
        ("for(let [a=10,b=11] of src){saved=()=>(typeof a==='number'?a:1)+(typeof b==='number'?b:2);out+=saved()}",
         "saved?saved():-1"),
        ("for(let {v=10,w=11} of src){saved=()=>(typeof v==='number'?v:1)+(typeof w==='number'?w:2);out+=saved()}",
         "saved?saved():-1"),
        ("for(let [a,b='z'] in src){out+=a.length+b.length}",
         "out"),
        ("let o={m([a=10,b=11],{w=21}={}){return (typeof a==='number'?a:1)+(typeof b==='number'?b:2)+(typeof w==='number'?w:3)}};saved=o.m;out=o.m(src?.[0]??[10],src?.[1]??{})",
         "saved?saved([20,1],{w:21}):-1"),
        ("try{for(let [a=(()=>{throw 42})()] of src){}}catch(e){out=typeof e==='number'?e:-2}",
         "out*10+c"),
    )
    for src, (op, read), strict, dynamic in product(s2_sources, s2_ops, ("", "'use strict';"), (False, True)):
        run = "eval(" + json.dumps(strict + op) + ");out*10+c" if dynamic else strict + op + ";out*10+c"
        yield [
            "let n=0,c=0,out=0,saved=null;0",
            "let src=" + src + ";0",
            run,
            "src=null;out*10+c",
            read,
            "(([x,y=22])=>x+y)([20])",
            "n*10+c",
        ]


def for_in_programs():
    # Retain objects, prototypes, closures and globals across scripts and
    # forced collection while exercising shadowing, deletion and abrupt exits.
    sources = (
        "{a:18,b:24}",
        "Object.create({a:18,b:24})",
        "(()=>{let o=Object.create({a:18,b:24});Object.defineProperty(o,'b',{value:99,enumerable:false});return o})()",
        "[18,,24]",
        "'12'",
        "Object('12')",
        "null",
        "undefined",
    )
    loops = (
        ("for(let k in s){fns[fns.length]=()=>k;out+=(typeof s==='object'?+s[k]:+k+1)}",
         "fns.length?(fns[0]()==='0'?10:(fns[0]()==='a'?20:30)):-1"),
        ("for(const k in s){out+=(typeof s==='object'?+s[k]:+k+1);break}", "out"),
        ("for(var v in s){out+=(typeof s==='object'?+s[k=v]:+v+1);if(out>10)break}",
         "v===undefined?undefined:(v==='0'?1:(v==='a'?2:3))"),
        ("for(o.x in s){out+=(typeof s==='object'?+s[o.x]:+o.x+1);break}",
         "o.x===0?0:(o.x==='0'?1:(o.x==='a'?2:3))"),
        ("function go(){for(let k in s){return typeof s==='object'?+s[k]:+k+1}}out=go()??-5", "out"),
        ("try{for(let k in s){throw 42}}catch(e){out=typeof e==='number'?e:-2}", "out"),
        ("outer:for(let a in {p:1,q:2}){for(let b in s){out+=(a==='p'?1:2)+(typeof s==='object'?+s[b]:+b+1);"
         "if(a==='p')continue outer;break outer}}", "out"),
        ("for(let k in s){try{out+=(typeof s==='object'?+s[k]:+k+1);break}finally{r+=10}}", "out"),
    )
    for src, (loop, read), strict, dynamic in product(sources, loops, ("", "'use strict';"), (False, True)):
        run = ("eval(" + json.dumps(strict + loop) + ");out*10+r"
               if dynamic else strict + loop + ";out*10+r")
        yield [
            "let r=0,out=0,fns=[],o={x:0},k='';var v;0",
            "let s=" + src + ";0",
            run,
            "s=null;out*10+r",
            read,
            "let p={a:40,b:100},c=Object.create(p),t=0;for(let j in c){t+=c[j];if(j==='a')delete p.b}t+2",
            "r",
        ]


def reflect_call_programs():
    # The first script defines the callee. Later entries detach the
    # intrinsic, run the list getters and recover after a thrown call.
    lists = ("[3,4]", "[,2]", "{length:1,get 0(){n++;return 4}}", "{length:2,1:4,__proto__:{0:6}}",
             "{length:{valueOf(){n++;return 1}},0:2}", "{get length(){n++;throw 4}}",
             "{length:1,get 0(){n++;throw 7}}", "null")
    for target, receiver, args, call, dynamic in product(
            ("f", "f.bind({x:4},6)", "(x,y)=>x+y", "0"), ("{x:5}", "{get x(){n++;return 6}}", "null", "4"),
            lists, ("a(t,o,l)", "a.call(null,t,o,l)", "a.bind(null,t)(o,l)", "a(a,null,[t,o,l])"), (False, True)):
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let a=Reflect.apply,n=0,v=0;function f(x,y){'use strict';n++;return (this?.x??1)+(x??0)+(y??0)}0",
               "let t=" + target + ",o=" + receiver + ",l=" + args + ";delete Reflect.apply;n",
               "v=" + call, "t=o=l=null;n", "v", "a(f,{x:1},[2,3])", "n"]

    # An arrow captures new.target even after the saved constructor,
    # argument list and inherited getter are gone. Distinguish all
    # wrappers by assigning each a separate number.
    for target, new_target, args, call, dynamic in product(
            ("F", "b", "d", "()=>0"), ("", ",F", ",G", ",b", ",d", ",p", ",undefined", ",()=>0"),
            lists, ("c(t,l@)", "a(c,0,[t,l@])"), (False, True)):
        call = call.replace("@", new_target)
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let c=Reflect.construct,a=Reflect.apply,n=0,r={};function F(x,y){n++;this.x=x;this.y=y;"
               "this.tag=()=>new.target.id}function G(){}let b=F.bind(0,10),d=b.bind(0,11),p=G.bind(null);"
               "F.id=1;G.id=2;b.id=3;d.id=4;p.id=5;Object.setPrototypeOf(p,{get prototype(){n++;return {v:8}}});0",
               "let t=" + target + ",l=" + args + ";delete Reflect.construct;delete Reflect.apply;n",
               "r=" + call + ";n", "b=d=p=t=l=c=a=null;r.x", "r.y", "r.tag?.()", "n+(r.v??0)"]


def integrity_programs():
    # Retain a non-extensible receiver and a saved method across seven
    # entries. Include hidden data, a setter, a Symbol and a prototype.
    locks = ("Object.preventExtensions", "Reflect.preventExtensions", "Object.seal", "Object.freeze")
    for key, desc, lock, edit, dynamic in product(
            ("'x'", "2", "Symbol()", "'__proto__'"),
            ("{value:1,writable:true,configurable:true}", "{value:2}", "{get(){hits++;return 3}}",
             "{set(v){hits+=v},configurable:true}"), locks,
            ("o[k]=7", "delete o[k]", "o.y=8", "Reflect.defineProperty(o,k,{value:9})",
             "Object.seal(o)", "Object.freeze(o)", "Object.setPrototypeOf(o,null)", "o[k]++"), (False, True)):
        if dynamic:
            edit = "eval(" + json.dumps(edit) + ")"
        yield ["let hits=0,k=" + key + ",o=Object.defineProperty({},k," + desc + "),f=" + lock + ";0",
               "delete " + lock + ";f(o);hits", "Object.isExtensible(o)?1:0", edit + ";hits",
               "let v=o[k];Object.hasOwn(o,k)?v:-1", "o.y",
               "hits*4+(Object.isSealed(o)?1:0)+(Object.isFrozen(o)?2:0)"]

    # Observe a hole, a protected entry, length, and a mapped parameter.
    # The final read uses the actual length descriptor so this comparison
    # does not depend on Node's isFrozen result for sealed empty arrays.
    for expr, lock, edit, dynamic in product(
            ("[,4]", "[5,6]", "[,,3]", "Object.defineProperty([7],1,{value:6})",
             "args(5,6)", "args(3)", "strict(5,6)", "strict(3)"), locks,
            ("o[0]=9", "o[1]=8", "delete o[0]", "o.length=0", "o.length=5",
             "Object.defineProperty(o,0,{value:2})", "change(7)", "Object.freeze(o)"), (False, True)):
        if dynamic:
            edit = "eval(" + json.dumps(edit) + ")"
        yield ["let value=0,change=x=>value=x,read=()=>value;"
               "function args(x){change=v=>x=v;read=()=>x;return arguments}"
               "function strict(x){'use strict';change=v=>x=v;read=()=>x;return arguments}"
               "let o=" + expr + ",lock=" + lock + ";0",
               "lock(o);Reflect.isExtensible(o)?1:0", edit + ";read()", "o[0]", "o[1]", "o.length",
               "Object.getOwnPropertyDescriptor(o,'length').writable?1:0"]


def object_prototype_programs():
    # Save the delegate before deleting it, then distinguish property
    # reads from invocation and keep an object result across collections.
    for target, read, body, dynamic in product(
            ("{}", "{n:4}", "Object.create({n:5})", "function f(){}"),
            ("hits++", "delete this.toString", "this.n=7", "throw 1",
             "eval('hits+=3')", "return 0", "return undefined", "return method.bind({n:8})"),
            ("return this.n", "return {n:9}", "return eval('this.n')", "throw 2",
             "return ++hits", "return arguments.length", "this.n=10;return this", "return undefined"),
            (False, True)):
        call = "r=f.call(o,1)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let f=Object.prototype.toLocaleString,hits=0,r,o=" + target + ";"
               "function method(){hits+=10;" + body + "}0",
               "delete Object.prototype.toLocaleString;Object.defineProperty(o,'toString',{configurable:true,"
               "get(){" + read + ";return method}});0",
               call + ";hits", "o.n", "o=null;hits", "r?.n??(typeof r==='number'?r:0)", "typeof f==='function'?1:0"]

    # Saved accessor endpoints outlive the prototype descriptor.
    for target, parent, edit, dynamic in product(
            ("{}", "[]", "function f(){}", "Object.create(null)", "[1]", "Object('a')",
             "(function(){return arguments})()", "(()=>0).bind(null)"),
            ("p", "null", "2", "o", "Object.create(o)", "Object.prototype", "{n:8}", "undefined"),
            ("o.x=7", "p.n=3", "s.call(o,p)", "g.call(o)===p"), (False, True)):
        call = "s.call(o,q)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let d=Object.getOwnPropertyDescriptor(Object.prototype,'__proto__'),g=d.get,s=d.set;"
               "let p={n:1},o=" + target + ",q=" + parent + ";0",
               "delete Object.prototype.__proto__;d=null;0", call, "g.call(o)===q?1:0", edit + ";o.n",
               "p=q=null;o.x", "g.call(o)===Object.getPrototypeOf(o)?o.n:0"]

    # A retained getter or setter must still be callable after its
    # definition, its source property and the helper methods are gone.
    for target, key, kind, change, dynamic in product(
            ("{}", "[]", "(function(x){return arguments})(5)", "function f(){}"),
            ("'x'", "0", "Symbol()", "'length'"), ("Getter", "Setter"),
            ("hits++", "delete o[k]", "o.n=8", "throw 7", "eval('hits+=4')",
             "Object.defineProperty(o,k,{value:3})", "o[k]=7", "o.__proto__=null"), (False, True)):
        call = "def.call(o,key,fn)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let p=Object.prototype,def=p.__define" + kind + "__,find=p.__lookup" + kind + "__,"
               "o=" + target + ",k=" + key + ",hits=0,fn=function(v){return this.n=(v??40)+2};0",
               "let key={toString(){" + change + ";return k}};delete p.__define" + kind + "__;"
               "delete p.__lookup" + kind + "__;0", call, "let saved=find.call(o,k);saved===fn?1:0",
               "key=def=fn=null;delete o[k];hits", "saved?.call(o,40)", "o.n"]


def enumeration_programs():
    # Retain arrays of keys or values after discarding the source and
    # public methods. An early getter can change the next descriptor.
    keys = ("'x'", "1", "Symbol()", "'z'")
    for key, method, change, dynamic in product(
            keys, ("Object.keys", "Object.values", "Object.entries", "Object.getOwnPropertyNames",
                   "Object.getOwnPropertySymbols", "Reflect.ownKeys", "Object.values.bind(null)",
                   "Object.entries.bind(null)"),
            ("hits++", "delete this[k]", "this[k]={n:3}", "this.y=4", "throw 8",
             "Object.defineProperty(this,k,{enumerable:false})", "eval('this[k]={n:9}')",
             "delete this[k];this[k]={n:2}"), (False, True)):
        call = "f(o)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let k=" + key + ",hits=0,a=[],f=" + method + ",o={get first(){" + change
               + ";return {n:40}},[k]:{n:42}};0", "a=" + call + ";a.length",
               "o=f=null;delete Object.keys;delete Object.entries;delete Object.values;hits",
               "function read(v){return v?.n??v?.[1]?.n??(v===k?1:0)}read(a[0])",
               "read(a[1])", "a[0]=0;a.length", "read(a[1])"]

    # Compare partial writes, including setters that throw or compile
    # code before a later source is enumerated.
    for key, receiver, change, dynamic in product(
            keys, ("{}", "[1,2]", "Object.create(null)", "Object.defineProperty({},k,{value:7})",
                   "{set [k](v){this.n=v.n}}", "{set [k](v){this.n=v.n;throw 8}}",
                   "Object.create({set [k](v){this.n=eval('v.n')}})", "{get [k](){return 4}}"),
            ("hits++", "throw 8", "delete this.y", "this.z=1", "later.y=9", "eval('hits+=2')",
             "Object.defineProperty(this,'y',{enumerable:false})", "later.z=42"), (False, True)):
        call = "copy(r,o,null,later)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let k=" + key + ",r=" + receiver + ",copy=Object.assign,hits=0,later={},"
               + "o={get [k](){" + change + ";return {n:40}},y:2};0",
               "delete Object.assign;" + call + "===r?1:0", "o=later=copy=null;hits", "r.n",
               "let v=r[k];v?.n??v", "r.y", "r.z?.n??r.z"]


def reflect_access_programs():
    # Save the methods and separate the property holder, lookup start
    # and receiver. Observe writes and deletion in later compilations.
    for key, descriptor, receiver, inherited, dynamic in product(
            ("'x'", "0", "Symbol()", "'length'"),
            ("{value:3}", "{value:3,writable:true,configurable:true}", "{get(){return this.n}}",
             "{get(){++hits;throw 7},configurable:true}", "{set(v){this.n=v;hits++}}",
             "{get(){return this.n},set(v){this.n=eval('v+1')},configurable:true}",
             "{set(v){this.n=v;throw 8}}", "{get:undefined,set:undefined}"),
            ("o", "{n:4}", "[5,6]", "(function(x){return arguments})(7)", "undefined", "1",
             "Object.defineProperty({n:8},k,{value:9})", "{set [k](v){hits+=10},n:11}"),
            (False, True), (False, True)):
        call = "w(o,k,2,r)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
        yield ["let k=" + key + ",hits=0,p=Object.defineProperty({n:3},k," + descriptor
               + "),o=" + ("Object.create(p)" if inherited else "p") + ",r=" + receiver
               + ",g=Reflect.get,w=Reflect.set,h=Reflect.has,d=Reflect.deleteProperty;0",
               "delete Reflect.get;delete Reflect.set;delete Reflect.has;delete Reflect.deleteProperty;"
               "g(o,k,r)", call + "?1:0", "g(r,k)", "r?.n", "d(o,k)?1:0", "hits*10+(h(o,k)?1:0)"]


def prototype_change_programs():
    # Keep the parent alive only through the child. Exercise edits,
    # detachment and restoration even after deleting both public methods.
    for base, parent, change, dynamic in product(
            ("{}", "[,2]", "(function(){return arguments})()", "Object.create(null)", "function F(){}",
             "(()=>0).bind(null)", "[].entries()", "Object(1)"),
            ("{x:42}", "{get x(){return this.n+2}}", "Object.create(null)", "{get x(){throw 1}}",
             "{get x(){return this[0]}}", "[42]", "{get x(){return this===o?42:0}}", "{0:42}"),
            ("set(o,p)", "change(o,p)", "set.apply(0,[o,p])", "change.bind(null,o)(p)"), (False, True)):
        if dynamic:
            change = "eval(" + json.dumps(change) + ")"
        yield ["let o=" + base + ",p=" + parent + ",set=Reflect.setPrototypeOf,change=Object.setPrototypeOf,"
               "get=Object.getPrototypeOf,prev=get(o);o.n=40;0",
               change + ";get(o)===p?1:0", "delete Reflect.setPrototypeOf;delete Object.setPrototypeOf;p=null;0",
               "o.x", "0 in o?o[0]:-1", "let q=get(o);set(q,o)?0:42", "change(o,prev);get(o)===prev?42:0"]


def prototype_read_programs():
    # The saved parent must survive replacement of the public method,
    # the constructor or the entire namespace between script entries.
    for base, edit, method, dynamic in product(
            ("[]", "({})", "Object.create(null)", "(function(){return arguments})(1)",
             "function f(){}", "(function(){}).bind(null)", "[].entries()", "'ab'[Symbol.iterator]()"),
            ("delete Reflect", "Reflect=1", "delete Reflect.getPrototypeOf", "Object.getPrototypeOf=()=>null",
             "delete Array", "Object=1", "delete Object.create", "let Reflect=0"),
            ("Object.getPrototypeOf", "Reflect.getPrototypeOf", "this.Reflect.getPrototypeOf",
             "Object.getPrototypeOf.bind(null)"), (False, True)):
        read = "f(o)===p?42:0"
        if dynamic:
            read = "eval(" + json.dumps(read) + ")"
        yield ["let o=" + base + ";0", "let f=" + method + ",p=f(o),make=Object.create;0",
               edit + ";0", read, "let child=make(p);f(child)===p?42:0", "o=child;child=null;0", read]

    # Revisit the same name through ordinary lookup, direct eval and
    # another script after editing the property or the binding.
    for start, change, read in product(
            ("let r=Reflect", "let r=this.Reflect", "let r=globalThis['Re'+'flect']", "let r=eval('Reflect')"),
            ("delete globalThis.Reflect", "delete Reflect", "Reflect=42", "this.Reflect=42",
             "let Reflect=42", "var Reflect=42", "eval('var Reflect=42')", "function Reflect(){return 42}"),
            ("Reflect", "globalThis.Reflect", "eval('Reflect')", "(0,eval)('Reflect')")):
        yield [start + ";0", "let p=r.getPrototypeOf;0", change + ";0",
               "(v=>v===r?1:typeof v==='function'?v():v)(" + read + ")",
               "Object.hasOwn(this,'Reflect')?1:0", "this.Reflect=r;0", "p(r)===Object.prototype&&Reflect===r?1:0"]


def object_query_programs():
    # Keep both a detached method and a bound call alive across edits
    # to the owner. A second key conversion can observe a different base.
    for (owner, name, receiver, args), target, conversion, edit, dynamic in product(
            (("Object", "is", "null", "o,o"), ("Object", "hasOwn", "null", "o,k"),
             ("Object.prototype", "hasOwnProperty", "o", "k"),
             ("Object.prototype", "propertyIsEnumerable", "o", "k"),
             ("Object.prototype", "isPrototypeOf", "p", "o")),
            ("{__proto__:p,x:1}", "{__proto__:null}", "[1]", "function f(){}"),
            ("return 'x'", "return eval(\"'length'\")", "delete o.x;return 'x'", "if(n===1)throw 1;return 0"),
            ("delete a[m]", "a[m]=()=>false", "delete a[m];a[m]=f", "delete f.length;delete f.name"),
            (False, True)):
        init = ("let p=Object.prototype,o=" + target + ",a=" + owner + ",m='" + name
                + "',n=0,k={toString(){n++;" + conversion + "}};0")
        first = "g(" + args + ")?1:0"
        second = "f.call(" + receiver + "," + args + ")?1:0"
        if dynamic:
            first = "eval(" + json.dumps(first) + ")"
            second = "eval(" + json.dumps(second) + ")"
        yield [init, "let f=a[m],g=f.bind(" + receiver + ");g.length", edit + ";0", first,
               "o.x=1;n", second, "100*n+(m in a?10:0)+(a[m]===f?1:0)"]

    # Install the native method itself as both endpoints. An inherited
    # setter discards the boolean even when the key conversion calls out.
    for fn, body, dynamic in product(
            ("Object.is", "Object.hasOwn", "Object.prototype.isPrototypeOf",
             "Object.prototype.hasOwnProperty", "Object.prototype.propertyIsEnumerable"),
            ("return 'undefined'", "return eval('1')", "throw 42", "return Object.is(0,0)"),
            (False, True)):
        init = ("let n=0,o={undefined:42},k={toString(){n++;" + body + "}};0")
        get = "o.x?1:0"
        put = "(o.x=k)===k?42:0"
        if dynamic:
            get, put = ("eval(" + json.dumps(source) + ")" for source in (get, put))
        yield ["--accessor", fn, fn, init, get, put, "n", "delete " + fn + ";delete o.undefined;0", get, put]

    # Descriptor queries keep the hit count unchanged even on sparse
    # accessors. Repeat after deletion, including a non-configurable key.
    for kind, mode, key, edit in product(
            ("--arguments", "--array"), ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("1", "'length'"), ("delete a[k]", "delete a[k];a[k]=42")):
        setup = [kind, mode]
        if kind == "--arguments":
            setup.append("let hits=0;function f(x,y){return arguments}let a=f(40,1);")
        own = "(Object.hasOwn(a,k)?10:0)+(a.hasOwnProperty(k)?1:0)"
        visible = "a.propertyIsEnumerable(k)?1:0"
        yield [*setup, "let k=" + key + ";0", own, visible, edit + ";0", own, visible, "hits"]


def forwarding_accessors():
    # Use the intrinsic itself as an accessor. Setter forwarding consumes
    # the assigned value as thisArg. A tag read nests inside a native call.
    for body, strict, dynamic in product(
            ("return this===undefined?1:2", "return this===globalThis?3:4", "return 'tag'", "throw 7"),
            ("", "'use strict';"), (False, True)):
        init = "let n=0;function f(){" + strict + "n++;" + body + "}f.t=Object.prototype.toString;0"
        getter = "(v=>typeof v==='number'?v:0)(f.x)"
        setter = "f.x=42"
        tag = "f.t()==='[object tag]'?1:0"
        if dynamic:
            getter, setter, tag = ("eval(" + json.dumps(s) + ")" for s in (getter, setter, tag))
        for name in ("Function.prototype.call", "Function.prototype.apply"):
            edit = "delete " + name + ";0"
            yield ["--accessor", name, name, init, getter, setter, "n", edit, getter, "n"]
            yield ["--tag", name, init, tag, "n", edit, tag, "n", "Object.prototype.toString()"]

        bound = "(function(){" + strict + "n++;" + body + "}).bind(null)"
        yield ["--accessor", bound, bound, init, getter, setter, "n", "delete Function.prototype.bind;0", getter, "n"]
        yield ["--tag", bound, init, tag, "n", "delete Function.prototype.bind;0", tag, "n",
               "Object.prototype.toString()==='[object tag]'?1:0"]


def function_apply_programs():
    # A saved method must still work after a failed read and after
    # replacing the public method or an element in the same realm.
    for target, receiver, edit, result, dynamic in product(
            ("function(x,y){return this.n+x+y}", "function(x=4,...r){return x+r.length}",
             "function(x,y){'use strict';return this===null?x:y}", "(x,y)=>x+y"),
            ("null", "o"),
            ("delete p.apply", "p.apply=()=>17", "f.apply=()=>19", "delete p.apply;Object.prototype.apply=f.saved"),
            ("return 2", "throw 7", "return missing", "delete this[1];return 3",
             "return eval('2')", "this.length=1;return 3", "return undefined", "return ++n"),
            (False, True)):
        init = ("let n=0,o={n:40},f=" + target + ",p=Function.prototype;"
                "let a={__proto__:{1:6},length:2,get 0(){n++;" + result + "},1:8};0")
        call = f"f.apply({receiver},a)"
        saved = f"f.saved({receiver},a)"
        if dynamic:
            call = "eval(" + json.dumps(call) + ")"
            saved = "eval(" + json.dumps(saved) + ")"
        yield [init, "f.saved=f.apply;f.saved===p.apply?1:0", edit + ";0", call,
               "delete a[0];a[0]=4;n", saved, "n*100+('apply' in f?10:0)+(f.apply===f.saved?1:0)"]


def argument_descriptor_programs():
    # The parameter changes before the definition, then again after it.
    # Observe the cell, entries and spread independently across collections.
    for signature, mode, edit, strict, dynamic in product(
            ("(x,y){", "(y,y){", "(x,y=0){", "(x,y){'use strict';"),
            ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty",
             "value", "snapshot", "final", "length-pair"),
            ("a[1]=4", "a[1]+=2", "write(9)", "delete a[1];a[1]=3", "a[0]=7",
             "a.n=1;a.length=-1", "a[4]=42", "delete a.length;a.length=4"),
            ("", "'use strict';"), (False, True)):
        init = ("let read,write,hits=0;function f" + signature
                + "read=()=>y;write=v=>y=v;return arguments}let a=f(40,1);write(5);")
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield ["--arguments", mode, init, strict + action + ";0", "read()", "a[0]", "a[1]", "a.length",
               "let b={...a};(1 in b?(b[1]??-100):100)+('length' in b?1000:0)+(4 in b?2000:0)", "hits"]


def array_child_programs():
    # Publish a shared property after saving a child. Check the parent,
    # the child's own copy and the result after removing any override.
    for parent, key, edit, dynamic in product(
            ("[]", "[,40]", "new Array(2)", "((...xs)=>xs)(40)"),
            ("0", "1", "4294967294", "'length'", "'x'", "'01'", "4294967295", "Symbol('s')"),
            ("o[k]+=2", "delete o[k];0", "o[k]=undefined", "o.length=-1", "p[k]=42",
             "delete p[k];0", "o[k]=(delete p[k],42)", "o[k]=missing"), (False, True)):
        setup = f"let p={parent},k={key},o={{__proto__:{{__proto__:p}}}};p[k]=40"
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        yield [setup, "Array.prototype[k]=2", action, "o[k]", "p[k]",
               "let b={...o};k in b?1:0", "delete o[k];o[k]"]


def array_child_descriptor_programs():
    # The getter and setter use this[0]. Make the child's starting value
    # different from its parent's and observe both after the operation.
    for mode, edit, strict, dynamic in product(
            ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("o.length=0", "o.length=-1", "o.length++", "delete o.length;0",
             "o[1]=4", "o[1]++", "o[1]+=2", "o[1]??=2", "delete o[1];0", "o[1]=undefined",
             "o[1]=3;delete o[1];0", "o[1]", "1 in o?1:0", "o[4]=2", "o[0]=1", "o[4294967294]=2"),
            ("", "'use strict';"), (False, True)):
        action = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        source = strict + "let o={__proto__:a,0:5};" + action
        yield ["--array", mode, source, "o.length", "o[0]", "a[0]",
               "let b={...o};(1 in b?1:0)+('length' in b?2:0)", "o[1]", "hits"]


def array_descriptor_programs():
    # Separate scripts observe partial shrink, the result of a rejected
    # write and the getter calls made by copying and then reading index 1.
    for mode, edit, strict, dynamic in product(
            ("locked", "frozen", "hidden", "fixed", "closed", "read", "pair", "empty"),
            ("a.length=0", "a.length=2", "a[1]=4", "a[1]++", "delete a[1];0", "a[4]=2",
             "a.x=2", "a.length=-1", "a.length=4294967295", "a[4294967294]=1", "a[1]+=1",
             "a.length={valueOf(){hits++;return 0}};0", "a[0]=1", "delete a[3];a[3]=1",
             "a.length=0.5", "a[1]??=7"), (False, True), (False, True)):
        source = "eval(" + json.dumps(edit) + ")" if dynamic else edit
        if strict:
            source = "'use strict';" + source
        yield ["--array", mode, source, "a.length", "a[0]", "1 in a?1:0",
               "let b={...a};1 in b?1:0", "a[1]", "hits"]


def accessor_programs():
    # Install the very same functions in each engine. Only the host
    # definition step differs until JS descriptor conversion is ready.
    getters = ("undefined", "(function(){this.log=this.log*10+1;return this.n})",
               "(function(){this.log=this.log*10+1;throw 7})")
    setters = ("undefined", "(function(v){this.log=this.log*10+3;this.n=v;return false})",
               "(function(v){this.log=this.log*10+3;throw v})")
    operations = ("a.x", "a.x=rhs()", "a.x+=rhs()", "a.x&&=rhs()", "a.x||=rhs()", "a.x??=rhs()",
                  "++a.x", "a.x--", "a[k]*=rhs()", "a[k]=rhs()",
                  "k in a?1:0", "delete (a.x)?1:0", "delete (0,a.x)?1:0", "delete Object.prototype.x?1:0")
    for getter, setter, op, initial, strict, dynamic in product(
            getters, setters, operations, (0, 5), ("", "'use strict';"), (False, True)):
        setup = (f"let a=Object(),old=a,k='x';a.n={initial};a.log=0;"
                 "function rhs(){old.log=old.log*10+2;a=Object();k='n';return 2}0")
        run = strict + op
        if dynamic:
            run = "eval(" + json.dumps(run) + ")"
        yield ["--accessor", getter, setter, setup, run, "old.n", "old.log", "a.n", "a===old?1:0", "k==='x'?1:0"]


REFERENCE = """
const fs = require('node:fs'), vm = require('node:vm');
if (!vm.constants?.DONT_CONTEXTIFY) throw Error('Node.js with vm.constants.DONT_CONTEXTIFY required');
const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
const results = cases.map(inputs => {
    // A contextified global proxy can change property attributes.
    const realm = vm.createContext(vm.constants.DONT_CONTEXTIFY);
    if (inputs[0] === '--array' || inputs[0] === '--arguments') {
        const [flag, mode] = inputs.splice(0, 2);
        const init = flag === '--array' ? "let a=[40,1,2,3],hits=0;" : inputs.shift();
        const get = "get(){hits++;return this[0]+2}";
        const setup = {
            locked: 'Object.defineProperty(a,1,{configurable:false})',
            frozen: 'Object.defineProperty(a,1,{configurable:false,writable:false})',
            hidden: 'Object.defineProperty(a,1,{enumerable:false})',
            fixed: 'Object.defineProperty(a,"length",{writable:false})',
            closed: 'Object.preventExtensions(a)',
            read: `Object.defineProperty(a,1,{${get}})`,
            pair: `Object.defineProperty(a,1,{${get},set(v){this[0]=v;hits++}})`,
            empty: 'delete a[1];Object.defineProperty(a,1,{})',
            value: 'Object.defineProperty(a,1,{value:6})',
            snapshot: 'Object.defineProperty(a,1,{writable:false})',
            final: 'Object.defineProperty(a,1,{value:6,writable:false})',
            'length-pair': `Object.defineProperty(a,"length",{${get},set(v){this[0]=v;hits++}})`,
        };
        new vm.Script(init + setup[mode]).runInContext(realm);
    }
    if (inputs[0] === '--accessor') {
        const [, get, set] = inputs.splice(0, 3);
        new vm.Script(`Object.defineProperty(Object.prototype, "x", {configurable:true, get:${get}, set:${set}})`)
            .runInContext(realm);
    }
    if (inputs[0] === '--conversion' || inputs[0] === '--tag') {
        const [flag, get] = inputs.splice(0, 2);
        const key = flag === '--tag' ? 'toStringTag' : 'toPrimitive';
        new vm.Script(`Object.defineProperty(Object.prototype,Symbol.${key},{configurable:true,get:${get}})`)
            .runInContext(realm);
    }
    return inputs.map(source => {
        try {
            // Rendering a host stack can invoke a guest prototype hook.
            const value = new vm.Script(source).runInContext(realm, {displayErrors:false});
            if (value === undefined || typeof value === 'number') return String(value);
        } catch (e) {
            if (typeof e === 'number') return 'Uncaught';
            if (['SyntaxError', 'TypeError', 'RangeError', 'ReferenceError'].includes(e.name)) return e.name;
            throw e;
        }
        throw Error('unexpected observation');
    });
});
process.stdout.write(JSON.stringify(results));
"""


def main():
    mapped_checks = {}
    cases = [*programs(), *dynamic_programs(), *deletion_programs(), *global_property_programs(),
             *builtin_global_programs(), *member_programs(),
             *console_programs(), *optional_programs(), *presence_programs(), *accessor_programs(),
             *length_programs(), *wrapper_programs(), *string_programs(), *primitive_programs(), *symbol_programs(),
             *tag_programs(), *literal_programs(), *method_programs(), *spread_programs(), *array_programs(),
             *array_property_programs(), *array_descriptor_programs(), *array_prototype_programs(),
             *array_child_programs(), *array_child_descriptor_programs(), *array_iterator_programs(),
             *array_spread_programs(), *string_iterator_programs(), *function_property_programs(),
             *function_length_programs(), *function_name_programs(), *constructor_prototype_programs(),
             *guest_construction_programs(), *new_target_programs(), *instance_programs(), *argument_member_programs(),
             *argument_descriptor_programs(), *callee_programs(), *argument_iterator_programs(), *function_call_programs(),
             *function_apply_programs(), *function_bind_programs(), *forwarding_accessors(), *object_query_programs(),
             *prototype_read_programs(), *prototype_change_programs(), *own_descriptor_programs(),
             *bulk_descriptor_programs(mapped_checks), *definition_programs(), *bulk_definition_programs(),
             *reflect_access_programs(), *enumeration_programs(), *object_prototype_programs(), *integrity_programs(),
             *reflect_call_programs(), *iterable_programs(), *call_spread_programs(), *for_of_programs(), *for_in_programs(),
             *destructuring_programs()]
    if len(cases) != 40332 or len({tuple(case) for case in cases}) != len(cases):
        raise AssertionError("expected 40,332 distinct sessions")
    # Bound the number of VM contexts in a single reference process as
    # the matrix grows. Each sequence still runs in one shared realm.
    expected = []
    batch_size = 1024
    for start in range(0, len(cases), batch_size):
        batch = cases[start:start + batch_size]
        oracle = subprocess.run(["node", "-e", REFERENCE], input=json.dumps(batch), text=True,
                                stdout=subprocess.PIPE, check=True, timeout=30)
        expected.extend(json.loads(oracle.stdout))
    # ECMA-262 section 20.1.3.6 steps 3 and 15 perform Get on the boxed
    # object. Node v22.22.1 passes the primitive to a strict getter.
    # Check this observation independently while comparing all others.
    receivers = differences = 0
    fields = omissions = 0
    blocked = syntax_errors = 0
    for sources, want in zip(cases, expected, strict=True):
        # GlobalDeclarationInstantiation throws TypeError when
        # CanDeclareGlobalFunction returns false. Node v22.22.1 instead
        # reports SyntaxError. Compare all subsequent effects as usual.
        if (sources[1:3] == ["Object.defineProperty(this,'x',{value:40});0", "function x(){return 42}0"]
                or (sources[1] == "D(this,k,{value:40,writable:false,configurable:false});0"
                    and sources[2].startswith("function ") and sources[2].endswith("(){return 42}0"))
                or (sources[2] in ("function undefined(){return 42}0",
                                   "function Infinity(){return 42}0",
                                   "function NaN(){return 42}0"))):
            if want[2] not in ("SyntaxError", "TypeError"):
                raise AssertionError((sources, want))
            blocked += 1
            syntax_errors += want[2] == "SyntaxError"
            want[2] = "TypeError"
        if (sources[0] == "--tag" and "'use strict'" in sources[1]
                and "(42).tag()" in sources[3] and "Object(42)" not in sources[3]):
            if want[3] not in ("0", "3") or want[4] != "1":
                raise AssertionError((sources, want))
            receivers += 1
            differences += want[3] == "0"
            want[3] = "3"
        for index, value in mapped_checks.get(tuple(sources), {}).items():
            absent = "-1" if index in (1, 3) else "undefined"
            if want[index] not in (absent, value):
                raise AssertionError((sources, want, index, value))
            fields += 1
            omissions += want[index] == absent
            want[index] = value
    if len(mapped_checks) != 16 or fields != 44:
        raise AssertionError(f"expected 44 field checks in 16 sessions, got {fields} in {len(mapped_checks)}")
    if blocked != 60:
        raise AssertionError(f"expected 60 blocked functions, checked {blocked}")
    if receivers != 32:
        raise AssertionError(f"expected 32 strict tag receivers, checked {receivers}")
    print("Reference", subprocess.check_output(["node", "--version"], text=True).strip(),
          "with", differences, "strict tag receivers,", omissions, "hidden arguments observations and",
          syntax_errors, "blocked function errors differing from ECMA-262", flush=True)
    for mode in ("O0", "O2"):
        subprocess.run(["scripts/build.sh", "-" + mode, "tests/unit/sessionprobe.npk"], check=True)
        binary = Path("build") / mode / "sessionprobe"
        for sources, want in zip(cases, expected, strict=True):
            proc = subprocess.run([binary, *sources], capture_output=True, text=True, timeout=5)
            if proc.returncode or proc.stderr or proc.stdout.splitlines() != want:
                raise AssertionError((mode, sources, want, proc.stdout, proc.stderr, proc.returncode))
        print(f"{mode}: {len(cases)} sessions, {sum(map(len, expected))} script observations matched")


if __name__ == "__main__":
    main()
