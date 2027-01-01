"""Member references, presence and deletion on ordinary and indexed objects."""


def check_members(check, fail):
    for source, expected in (
        ("function f(a,b=1,...r){}f.length===1?42:0", "42"),
        ("function f(a){}delete f.length;f.length===0?42:0", "42"),
        ("function f(a,a,a,){}f.length", "3"),
        ("let f=(a,b,c=missing,d)=>a;f.length", "2"),
        ("let f=(...a)=>a;f.length", "0"),
        ("function f(a,b,c){}function f(a){}f.length", "1"),
        ("function f(a,b){function a(){}return f.length}f()", "2"),
        ("let f=({['x'](a,...r){}}).x;f.length", "1"),
        ("let f=Function('x','y=2','return x+y');f.length+f(39)", "42"),
        ("let f=eval('(x=>function g(y,z){return x+g.length})(40)');f()", "42"),
        ("let f=a=>a;let o={__proto__:f};o.length=20;o.length+f.length", "2"),
        ("let f=(x,y)=>x;f[2]=1;f.b=2;f.length=42;let a={...f};'length' in a?0:f.length", "2"),
        ("let f=(x,y)=>x;delete Function.prototype.length;delete f.length;!('length' in f)", "true"),
        ("let f=x=>x;delete f.length;delete Function.prototype.length;f.length=40;f.x=2;let o={...f};o.length+o.x", "42"),
        ("let f=(x,y)=>x;delete Function.prototype.length;f.length+=(delete f.length,40);f.length", "42"),
        ("let f=(x,y)=>x;let k={toString(){delete f.length;return 'length'}};f[k]", "0"),
        ("'use strict';let f=x=>x;try{f.length++}catch(e){e}", "TypeError: assignment to read-only property"),
        ("'use strict';let f=x=>x;delete f.length;try{f.length=1}catch(e){f.length}", "0"),
        ("function f(){}f.x=42;f.x", "42"),
        ("function f(){}f.x=42;({...f}).x", "42"),
        ("let k=Symbol(),f=()=>0;f[k]=42;let a={...f};delete f[k];k in f?0:a[k]", "42"),
        ("let f=(n=>function self(){return self===f?++n:0})(40),g=f;f.x=g;g.x();delete g.x;f()", "42"),
        ("let f={m(){return this.x}}.m;f.x=42;f.self=f;f.self()", "42"),
        ("let f=Function('return 40');f.x=2;f()+f.x", "42"),
        ("let f=()=>40,k={toString(){return eval(\"'x'\")}};f[k]=1;f[k]++;f()+f.x", "42"),
        ("let f=()=>1;f[1n]=40;f[1]+=f();++f['1']", "42"),
        ("function f(){}f.x=40;let a={__proto__:f};a.x+=2;a.x===42&&f.x===40", "true"),
        ("function f(){}Function.prototype.x=40;f.x+=2;let x=f.x;delete f.x;f.x===40?x:0", "42"),
        ("let f=()=>42;Function.prototype.run=function(){return this()};f.run()", "42"),
        ("let f=eval('()=>0');let F=Function;Function=0;f.constructor===F&&f.valueOf()===f", "true"),
        ("function f(){}f[Symbol.toStringTag]='Task';f.tag=Object.prototype.toString;f.tag()", "[object Task]"),
        ("function f(){}f[Symbol.toPrimitive]=h=>h==='number'?42:0;+f", "42"),
        ("function f(){}f.valueOf=function(){return this===f?42:0};f+0", "42"),
        ("function f(){}f.toString=()=>eval(\"'k'\");({[f]:42}).k", "42"),
        ("function f(){}f[Symbol.iterator]=()=>[42].values();[...f][0]", "42"),
        ("let f=()=>0;f[Symbol.iterator]=()=>f;f.next=()=>({done:f.n++>0,value:42});f.n=0;[...f][0]", "42"),
        ("function f(){}f.x=42;try{f.x=missing}catch{f.x}", "42"),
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
        ("let a=Object();a.x=undefined;'x' in a&&delete ((a.x))&& !('x' in a)", "true"),
        ("let a=Object();Object.prototype.x=42;a.x=1;"
         "delete a['x']&&delete a.x&&'x' in a&&a.x===42&&delete Object.prototype.x&&!('x' in a)", "true"),
        ("let a=Object();a[0]=1;a[4294967295]=2;0n in a&&-0 in a&&4294967295n in a&&"
         "delete a[-0]&&delete a[4294967295n]&&!(0 in a)", "true"),
        ("let a=Object();a.length=0;'length' in a&&delete a.length&& !('length' in a)", "true"),
        ("let a=Object(),n=0;a.x=1;let k='x';(n++,k) in (n*=2,a)&&delete (n++,a.x)&&n===3&&a.x===1", "true"),
        ("let a=Object();a.x=1;delete (a.x=42)&&a.x===42&&delete this&&delete void 0", "true"),
        ("let a=Object(),b=a;a.x=1;delete a[(a=Object(),a.x=2,'x')]&&!('x' in b)&&a.x===2", "true"),
        ("let a=Object();a.x=1;a.x+=delete a.x?41:0;a.x", "42"),
        ("let a=Object();a.m=function(v){return this.x+v};a.x=40;"
         "a.m(delete a.m&&!('m' in a)?2:0)", "42"),
        ("delete Object.prototype", "false"),
        ("let a=Object();a.x=1;delete (true?a.x:0)&&'x' in a", "true"),
        ("let a=Object();a.x=42;function f(){return 1}delete f()&&a.x===42", "true"),
        ("let a=Object();a[1]=1;delete a[1]||missing", "true"),
        ("let a=Object();delete a[false?missing:42]?'absent':'error'", "absent"),
        ("'use strict';function f(...a){try{delete a.length}catch(e){return a.length}}f(1,2)", "2"),
        ("let n=0;function f(...a){try{return delete a[0]}finally{n=0 in a?1:42}}f(1)&&n", "42"),
        ("let a=Object();a[0]=1;let n=0;try{delete a[(n++,missing)]}catch{}n===1&&0 in a", "true"),
        ("let a=Object();a.x=1;let n=0;('x' in (n++,a))&&(delete a.x)&&n===1", "true"),
        ("false&&(this in 0)", "false"),
        ("delete Function.name&&Function.name===''", "true"),
        ("'use strict';try{delete Object.prototype}catch(e){e}", "TypeError: cannot delete non-configurable property"),
        ("let a=Object();a.x=1;eval('delete a.x')&&!('x' in a)", "true"),
        ("let a=Object();a.x=1;Function('return delete a.x')()&&!('x' in a)", "true"),
        ("let a=Object();a.x=1;('x' in a?delete a.x:false)&&!('x' in a)", "true"),
        ("function f(...a){return 0 in a&&delete a[0]&&!(0 in a)&&a.length===1&&'length' in a"
         "&&!(delete a.length)}f(undefined)", "true"),
        ("function f(...a){a[4294967294]=undefined;return 4294967294n in a&&delete a[4294967294]"
         "&&!(4294967294 in a)&&a.length===4294967295}f()", "true"),
        ("function f(x){let a=arguments;delete a[0];x=99;let absent=!(0 in a);a[0]=42;"
         "return absent&&0 in a&&x===99&&a[0]===42}f(7)", "true"),
        ("function f(x){'use strict';let a=arguments;delete a.length;delete a[0];"
         "return !('length' in a)&&a.length===undefined&&!(0 in a)&&x===1}f(1)", "true"),
        ("function f(length){let a=arguments;with(a){delete a.length;return length}}f(42)", "42"),
        ("function f(...a){return delete a[0]&&a[1]===42&&delete a[0]}f(0,42)", "true"),
        ("function f(a){return delete arguments[0]&&arguments.length===1&&a===42}f(42)", "true"),
        ("this.constructor()", "[Object]"),
        ("this.constructor.prototype.missing", "undefined"),
        ("function f(){return this.x}f()", "undefined"),
        ("this.length", "undefined"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "-p", source], (expected + "\n").encode())

    fail("function f(){}f.x=0;f.x()", 24, "value is not callable", 1, "TypeError")
    fail("'use strict';let f=()=>0;f[Symbol.hasInstance]=1", 27, "assignment to read-only property", 1, "TypeError")
    fail("'use strict';Function.length=console.log(1)", 22,
         "assignment to read-only property", 1, "TypeError", b"1\n")
    check(["--gc-stress", "--stats", "--heap-bytes", "1024", "-p", "false&&this.x"], b"false\n",
          stats={"requests": 1, "liveAfterGC": 0})
    check(["--gc-stress", "--stats", "--heap-bytes", "1024", "-p", "this.x"], code=6,
          error=b"<eval>:1:5: LimitError: heap byte limit exceeded\n", stats={"liveAfterGC": 0})
    fail("console.log(1) in null", 16, "right operand of in is not an object", 1, "TypeError", b"1\n")
    fail("console.log(1) in console.log(2)", 16, "right operand of in is not an object", 1, "TypeError", b"1\n2\n")
    fail("this in 1", 6, "right operand of in is not an object", 1, "TypeError")
    fail("delete null[console.log(2)]", 12, "cannot delete property of null or undefined", 1, "TypeError", b"2\n")
    fail("'use strict';delete Object.prototype", 27, "cannot delete non-configurable property", 1, "TypeError")
    check(["-p", "this in Object()"], b"false\n")
    check(["-p", "delete this[this]"], b"true\n")
    fail("'use strict';let s=Object('x');s[0]=1", 33, "assignment to read-only property", 1, "TypeError")
    check(["-p", "this[this]=console.log(1)"], b"1\nundefined\n")
    check(["-p", "this[this]+=console.log(1)"], b"1\nNaN\n")
    fail("null.x=console.log(1)", 5, "cannot set property of null or undefined", 1, "TypeError", b"1\n")
    fail("this.x(console.log(1))", 7, "value is not callable", 1, "TypeError", b"1\n")
