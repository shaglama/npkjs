"""Deletion of identifier references across lexical and object environments."""


def check_delete_names(check, fail):
    for source, expected in (
        ("delete missing", "true"),
        ("var x=42;delete ((x))", "false"),
        ("let x=42;delete (x)", "false"),
        ("const x=42;delete x", "false"),
        ("let r=delete x;let x;r", "false"),
        ("function f(){}delete f", "false"),
        ("function f(x){return delete x||delete arguments}f(1)", "false"),
        ("function f(x=delete x){return x}f()", "false"),
        ("(function self(){return delete self})()", "false"),
        ("try{throw 41}catch(e){delete e?0:e+1}", "42"),
        ("delete undefined||delete NaN||delete Infinity", "false"),
        (r"x=41;delete ((\u0078))&&delete x&&typeof x==='undefined'", "true"),
        ("x=1;x=(delete x,42);x", "42"),
        ("x=40;x+=(delete x,2);x", "42"),
        ("delete Object;try{Object=missing}catch{}typeof Object", "undefined"),
        ("delete Object;function f(){'use strict';Object=((0,eval)('Object=2'),9)}try{f()}catch{Object}", "2"),
        ("function f(){eval('var x=1');let drop=()=>delete x;"
         "function g(){'use strict';x=(drop(),9)}try{g()}catch{return typeof x}}f()", "undefined"),
        ("x=1;let del=()=>delete x;del()&&typeof x==='undefined'&&del()", "true"),
        ("let x=42;function f(){eval('var x=1');let get=()=>x;return delete x?get():0}f()", "42"),
        ("let x=42;function f(){eval('var x=3');return ()=>delete x?x:0}f()()", "42"),
        ("function f(){eval('var x=1');delete x;eval('var x');return x}f()", "undefined"),
        ("function f(){eval('var x=1');delete x;eval('var x=42');return x}f()", "42"),
        ("function f(){eval('function x(){return 41}');let g=x;return delete x?g()+1:0}f()", "42"),
        ("function f(x){eval('var x');return delete x}f(1)", "false"),
        ("function f(x=42){eval('var x=3');return delete x?x:0}f()", "42"),
        ("function f(){var x=1;return eval('delete x')}f()", "false"),
        ("function f(){return eval('let x;delete x')}f()", "false"),
        ("function f(){return eval('var x=1;delete x')}f()", "true"),
        ("eval('var x=2');delete x&&typeof x==='undefined'", "true"),
        ("eval('var x=2');eval('delete x');eval('typeof x')", "undefined"),
        ("(0,eval)('var x=42');Function('return delete x')()&&typeof x==='undefined'", "true"),
        ("var x=1;Function('return delete x')()", "false"),
        ("let keep=Object;delete Object&&keep()!==keep()&&typeof Object==='undefined'", "true"),
        ("var Object;delete Object&&typeof Object==='undefined'", "true"),
        ("var Function;delete Function&&typeof Function==='undefined'", "true"),
        ("var eval;let E=eval;delete eval&&E('typeof eval')==='undefined'", "true"),
        ("let g=this;delete globalThis&&this===g&&typeof globalThis==='undefined'", "true"),
        ("eval('delete Object');eval('typeof Object')", "undefined"),
        ("eval('delete Object');eval('var Object;Object')", "undefined"),
        ("eval('delete Function');eval('Function=42');eval('Function')", "42"),
        ("let length=42;function f(){with(arguments){return delete length?length:0}}f(1)", "42"),
        ("function f(...a){with(a){return delete length}}f()", "false"),
        ("function f(x){with(arguments){return eval('delete length')&&!('length' in arguments)}}f(1)", "true"),
        ("function f(){with(arguments){return ()=>delete length}}f(1)()", "true"),
        ("let x=42;function f(){eval('var x=1');return eval('delete x')?x:0}f()", "42"),
        ("let x=42;function f(){eval('var x=1');return delete x?eval('x'):0}f()", "42"),
        ("let x=40;function f(){eval('var x=1');return eval('delete x;var x=42;x')}f()+x", "84"),
        ("let length=42;function f(){eval('var length=40');with(arguments){"
         "return delete length&&length===40&&delete length?length:0}}f(1)", "42"),
        # The saved target retains its original declarative record.
        ("let x=40;function f(){eval('var x=1');x=(delete x,2);return x}f()+x", "42"),
        ("let x=40;function f(){eval('var x=1');x=(delete x,eval('var x=4'),2);return x}f()+x", "42"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", source], (expected + "\n").encode())

    for source in ("x=1;delete x;x", "delete Object;Object", "delete globalThis;globalThis",
                   "delete eval;eval('0')", "delete Function;Function('')"):
        fail(source, source.rindex(";") + 2, "name is not defined", 1, "ReferenceError")
    fail("'use strict';delete x", 14, "cannot delete a name in strict mode")
    fail("function f(){'use strict';delete (x)}", 27, "cannot delete a name in strict mode")
    fail("delete missing;let x=x", 22, "cannot access binding before initialization", 1, "ReferenceError")
