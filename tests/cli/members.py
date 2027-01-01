"""Ordinary data properties and saved member references."""


def check_members(check, fail):
    for source, expected in (
        ("let o=this.constructor();o.x=40;let a=o,k='x';"
         "a[k]+=(a=this,k='y',o.x=99,2);o.x===42&&this.y===undefined", "true"),
        ("let a=this.constructor(),b=a,k=1n;a[k]=(k=2,a=this,42);b['1']", "42"),
        ("this[2n]=20n;let x=this[2]++;x+ ++this['2']", "42n"),
        ("this[-0]=40;this['0']+=2;this[0n]", "42"),
        ("this[true]=20;this[null]=21;this[undefined]=1;this.true+this.null+this.undefined", "42"),
        (r"this.\u0069f=40;this['if']+=2;this.if", "42"),
        ("this['\\ud800']=1;this['\\udc00']=41;this['\\ud800']+this['\\udc00']", "42"),
        ("this.length=42n;this.length--;this['length']+1n", "42n"),
        ("this.a=0;this.a&&=missing;this.a??=missing;this.b||=42;this.b", "42"),
        ("let C=this.constructor;C.prototype.x=20;let a=C(),b=C();a.x+=2;a.x+b.x", "42"),
        ("let C=this.constructor;C.prototype.f=function(x){return this.n+x};"
         "let a=C(),b=a;a.n=40;(a.f)((a=C(),b.f=1,2))", "42"),
        ("let o=this.constructor();o.f=function(){'use strict';return this};"
         "o['f']()===o&&(0,o.f)()===undefined", "true"),
        ("let o=this.constructor();o.a=41;function f(){'use strict';return o.g()}"
         "o.g=function(){return this.a+1};f()", "42"),
        ("let F=Function,E=eval;F.prototype.constructor===F&&E.constructor===F&&"
         "E.name==='eval'&&F.name==='Function'&&F.length===1&&F.prototype()===undefined", "true"),
        ("let y=Function.length++;y===1&&Function.length===1&&(Function.name='q')==='q'", "true"),
        ("function f(){'use strict';try{eval.name='x'}catch(e){return eval.name}}f()", "eval"),
        ("let o=this.constructor();o.value=40;o.value+=eval('o.value=100;2');o.value", "42"),
        ("eval('this.x=40');Function('return this.x+2')()", "42"),
        ("this.method=eval;function f(){let x=1;return this.method('typeof x')}f()", "undefined"),
        ("let o=Object();o.x=41;Object(o).x++;(new Object(o)).x", "42"),
        ("let o=Object();o.m=function(n=this.x){return n};o.x=42;(o.m)()", "42"),
        ("let o=Object();o.x=1;try{o.x+=missing}catch{}o.x", "1"),
        ("try{eval(\"'use strict';Object.length++\")}catch(e){e}", "TypeError: assignment to read-only property"),
        ("let a=Object();a.f=function(){return this};let v=a.f;v()===this&&a.f()===a", "true"),
        ("var Object;Object(null).constructor===Object&&Object===this.constructor", "true"),
        ("let Object=42;Object", "42"),
        ("function Object(){return 42}Object()", "42"),
        ("let O=Object;Object=1;eval('Object++');O().constructor===O&&Object===2", "true"),
        ("eval('var Object');eval('Object.name')", "Object"),
        ("let x=42;Object['constructor']('return x')()", "42"),
        ("let x=42;this.constructor.constructor('return x')()", "42"),
        ("let C=this.constructor;C.constructor('return 42')()", "42"),
        ("(new Object).constructor.prototype.constructor===Object", "true"),
        ("let o=Object();o[1n]=7;let k=1n;o[k]*=(k=4n,eval('6'));o[1]", "42"),
        ("let a=Object(),b=a,k='x';a.x=40;function change(){a=Object();k='y';b.x=0;return 2}"
         "a[k]+=change();b.x", "42"),
        ("this.constructor()", "[Object]"),
        ("this.constructor.prototype.missing", "undefined"),
        ("function f(){return this.x}f()", "undefined"),
        ("this.length", "undefined"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", source], (expected + "\n").encode())

    fail("'use strict';Function.length=console.log(1)", 22,
         "assignment to read-only property", 1, "TypeError", b"1\n")
    check(["--gc-stress", "--stats", "--heap-bytes", "1024", "-p", "false&&this.x"], b"false\n",
          stats={"requests": 1, "liveAfterGC": 0})
    check(["--gc-stress", "--stats", "--heap-bytes", "1024", "-p", "this.x"], code=6,
          error=b"<eval>:1:5: LimitError: heap byte limit exceeded\n", stats={"liveAfterGC": 0})
    fail("Object(3)", 7, "unsupported primitive boxing", 4, "Unsupported")
    fail("this[this]=console.log(1)", 5, "unsupported object conversion", 4, "Unsupported", b"1\n")
    fail("this[this]+=console.log(1)", 5, "unsupported object conversion", 4, "Unsupported")
    fail("null.x=console.log(1)", 5, "cannot set property of null or undefined", 1, "TypeError", b"1\n")
    fail("this.x(console.log(1))", 7, "value is not callable", 1, "TypeError", b"1\n")
