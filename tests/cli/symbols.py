"""Symbol identity, wrappers and primitive conversion hooks."""


WELL_KNOWN = ("asyncIterator", "hasInstance", "isConcatSpreadable", "iterator", "match", "matchAll",
              "replace", "search", "species", "split", "toPrimitive", "toStringTag", "unscopables")


def check_symbols(check, fail):
    for name in WELL_KNOWN:
        source = (f"let k=Symbol.{name};Symbol.{name}=0;"
                  f"typeof k==='symbol'&&k.description==='Symbol.{name}'&&k===Symbol['{name}']"
                  f"&&Symbol.keyFor(k)===undefined&&k!==Symbol.for(k.description)&&!delete Symbol.{name}")
        check(["--gc-stress", "--stats", "-p", source], b"true\n", stats={})
        source = f"'use strict';try{{Symbol.{name}=1}}catch{{42}}"
        check(["--gc-stress", "-p", source], b"42\n")
    for source, expected in (
        ("typeof Symbol.toStringTag", "symbol"),
        ("Symbol.iterator===Symbol.match", "false"),
        ("let a=Object();a[Symbol.toStringTag]='Widget';a.toString()", "[object Widget]"),
        ("let p=(1n).constructor.prototype;delete p[Symbol.toStringTag];p.tag=Object.prototype.toString;(1n).tag()",
         "[object Object]"),
        ("let t=Symbol.toStringTag,b=Object(Symbol());b.tag=Object.prototype.toString;"
         "delete Symbol.prototype[t];b.tag()", "[object Object]"),
        ("let t=Symbol.toStringTag,b=Object(0n);b[t]='ignored';b[t]", "BigInt"),
        ("let t=Symbol.toStringTag;Symbol.prototype[t]='ignored';Symbol()[t]", "Symbol"),
        ("let t=Symbol.toStringTag;delete Symbol.prototype[t];Symbol.prototype[t]='Key';Symbol()[t]", "Key"),
        ("let t=Symbol.toStringTag;Object.prototype[t]='Base';let o=Object();o[t]='Own';"
         "o.toString()+delete o[t]+o.toString()", "[object Own]true[object Base]"),
        ("let a=Object();a[Symbol.for('Symbol.toStringTag')]='Widget';a.toString()", "[object Object]"),
        ("let a=Object();a[Symbol.toStringTag]='';a.toString()", "[object ]"),
        (r"let a=Object();a[Symbol.toStringTag]='\0🌍\ud800';a.toString()==='[object \0🌍\ud800]'", "true"),
        ("let a=Object(),v=Object();v.toString=()=>{throw 1};a[Symbol.toStringTag]=v;a.toString()", "[object Object]"),
        ("let t=Symbol.toStringTag;Object.prototype[t]='Z';let f=Object.prototype.toString;f()", "[object Undefined]"),
        ("let t=Symbol.toStringTag,p=Object.prototype;p[t]='Z';Object.tag=p.toString;Object.tag()", "[object Z]"),
        ("function f(...a){return a[0]()}f(Object.prototype.toString)", "[object Array]"),
        ("function f(){return arguments[0]()}f(Object.prototype.toString)", "[object Arguments]"),
        ("Object.prototype[Symbol.toStringTag]='List';function f(...a){return a[0]()}f(Object.prototype.toString)",
         "[object List]"),
        ("Object.prototype[Symbol.toStringTag]='List';function f(){return arguments[0]()}f(Object.prototype.toString)",
         "[object List]"),
        ("Object.tag=Object.prototype.toString;Object[Symbol.toStringTag]=42;Object.tag()", "[object Function]"),
        ("let t=Symbol.toStringTag,p=Object.prototype;p[t]='Key';let a=Object();a['[object Key]']=42;a[Object()]", "42"),
        ("let t=Symbol.toStringTag,a=Object();a[t]='Thing';Function('return '+(a+''==='[object Thing]'?42:0))()", "42"),
        ("let t=Symbol.toStringTag,a=Object();a[t]='Old';a+(a[t]='New',1)", "[object New]1"),
        ("let a=Object();a[Symbol.toStringTag]='A';a.toString(a[Symbol.toStringTag]='B')", "[object B]"),
        ("let n=0,o=Object(),t=Symbol.toPrimitive;o[t]=()=>++n;o+(o[t]=()=>42,0)", "42"),
        ("let o=Object(),t=Symbol.toPrimitive;o[t]=()=>1;try{o+(o[t]=()=>{throw 42},0)}catch(e){e}", "42"),
        ("typeof Symbol", "function"),
        ("typeof Symbol()", "symbol"),
        ("Symbol.length", "0"),
        ("let s=Symbol('x');delete Symbol;eval('typeof Symbol')", "undefined"),
        ("let o=Object();o[Symbol.toPrimitive]=eval;let number=42;+o", "42"),
        ("Symbol.name+Symbol.for.length+Symbol.keyFor.length", "Symbol11"),
        ("let S=Symbol;Symbol=0;S('x').constructor===S", "true"),
        ("var Symbol;Symbol()!==Symbol()", "true"),
        ("let Symbol=()=>42;Symbol()", "42"),
        (r"Sym\u0062ol('x').description", "x"),
        ("let S=Symbol;delete Symbol&&typeof Symbol==='undefined'&&S().constructor===S", "true"),
        ("Symbol()", "Symbol()"),
        ("Symbol(undefined).description===undefined", "true"),
        ("Symbol('').description===''", "true"),
        ("Symbol(null).description", "null"),
        ("Symbol(-0).description", "0"),
        (r"Symbol('\0\ud800').description==='\0\ud800'", "true"),
        ("Symbol('🌍').toString()", "Symbol(🌍)"),
        ("let a=Symbol('x'),b=Symbol('x');a!==b&&a.description===b.description", "true"),
        ("let o=Object();o.toString=()=>undefined;Symbol(o).description==='undefined'", "true"),
        ("let n=0,k=Object();k.toString=()=>++n;try{new Symbol(k)}catch{}n", "0"),
        ("let s=Symbol.for('ab');s===Symbol.for('a'+'b')&&s!==Symbol('ab')", "true"),
        ("Symbol.keyFor(Symbol.for())==='undefined'", "true"),
        ("Symbol.keyFor(Symbol.for(42n))", "42"),
        ("Symbol.keyFor(Symbol('x'))", "undefined"),
        ("Symbol.keyFor(Symbol.toPrimitive)", "undefined"),
        ("Symbol.for('Symbol.toPrimitive')!==Symbol.toPrimitive", "true"),
        ("let f=Symbol.for;f('key')===eval('Symbol.for(\"key\")')", "true"),
        ("let a=Symbol.for('x');Function('return Symbol.for(\"x\")')()===a", "true"),
        ("let i=0;while(i<100)Symbol.for('k'+i++);Symbol.keyFor(Symbol.for('k42'))", "k42"),
        ("let s=Symbol('k'),b=Object(s);b.x=42;delete b.x;b.description", "k"),
        ("let s=Symbol('k');s==Object(s)&&s!==Object(s)&&s!==Symbol('k')", "true"),
        ("let s=Symbol('k');s.constructor===Symbol&&s.valueOf()===s", "true"),
        ("let s=Symbol();s[Symbol.toPrimitive]('ignored')===s", "true"),
        ("let s=Symbol();s[Symbol.toPrimitive].name", "[Symbol.toPrimitive]"),
        ("let s=Symbol();s[Symbol.toPrimitive].length", "1"),
        ("let s=Symbol('x'),t=Symbol.toPrimitive;s[t]!==s.valueOf&&s[t]()===s", "true"),
        ("let s=Symbol('x');''.constructor(s)", "Symbol(x)"),
        ("let s=Symbol();Object(s)===Object(s)", "false"),
        ("let s=Symbol('x'),o=Object();o[s]=40;o['Symbol(x)']=2;o[s]+o['Symbol(x)']", "42"),
        ("let s=Symbol('x'),o=Object();o[s]=1;Object(s) in o&&delete o[Object(s)]&&!(s in o)", "true"),
        ("let s=Symbol(),o=Object();o[s]=41;let r=o[Object(s)]++;r===41&&o[s]", "42"),
        ("let o=Object();o.toString=Object.prototype.toString;Symbol.prototype.tag=o.toString;Symbol().tag()",
         "[object Symbol]"),
        ("let s=Symbol();Symbol.prototype.id=function(){'use strict';return this};s.id()===s", "true"),
        ("let s=Symbol();Symbol.prototype.id=function(){return this};s.id()!==s&&s.id().valueOf()===s", "true"),
        ("let s=Symbol('k');delete Symbol.prototype[Symbol.toPrimitive];''.constructor(Object(s))", "Symbol(k)"),
        ("let s=Symbol('k');Object(s).valueOf()===s", "true"),
        ("let s=Symbol('k'),o=Object();o[s]=42;o[Object(s)]", "42"),
        ("let o=Object();o[Symbol.toPrimitive]=hint=>hint;''+o", "default"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>h==='number'?42:0;+o", "42"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>h==='default'?42:0;o==42", "true"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>h;Symbol(o).description", "string"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>h;Symbol.keyFor(Symbol.for(o))", "string"),
        ("let o=Object();o[Symbol.toPrimitive]=function(h){'use strict';return this===o&&arguments.length};+o", "1"),
        ("let o=Object();o[Symbol.toPrimitive]=null;o.valueOf=()=>42;+o", "42"),
        ("let o=Object();o[Symbol.toPrimitive]=()=>{throw 42};try{o*2}catch(e){e}", "42"),
        ("let o=Object(),n=0;o[Symbol.toPrimitive]=()=>o;o.valueOf=()=>++n;try{+o}catch{n}", "0"),
        ("let o=Object(),s=Symbol(),a=Object();o[Symbol.toPrimitive]=h=>s;a[o]=42;a[s]", "42"),
        ("let s=Symbol('a'),a=Object(),b=Object(s);b.toString=()=>1;b.valueOf=()=>2;a[s]=42;a[b]", "42"),
        ("let a=Object(),b=Object(),t=Symbol.toPrimitive;a[t]=()=>{b[t]=()=>2;return 40};a+b", "42"),
        ("let a=Object(),t=Symbol.toPrimitive;a[t]=()=>{delete a[t];return 40};a.valueOf=()=>2;a+a", "42"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>eval('h');''+o", "default"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>h==='string'?'return 42':'';Function(o)()", "42"),
        ("let o=Object(),n=0;o[Symbol.toPrimitive]=h=>++n;function f(...a){try{a.length=o}catch{}return n}f()", "2"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>16;(255).toString(o)", "ff"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>41n;let a=o++;a===41n&&o", "42n"),
        ("let o=Object();o[Symbol.toPrimitive]=h=>42;function f(){'use strict';return Symbol(o)}f().description", "42"),
        ("let t=Symbol.toPrimitive;Symbol[t]=()=>42;+Symbol", "42"),
        ("let o=Object(),n=0;o[Symbol.toPrimitive]=()=>++n;o===1||o==null||n", "0"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})
    # Evaluation of the RHS precedes conversion of either operand.
    # Numeric operators throw on a Symbol before the RHS hook can run.
    for op in ("-", "*", "/", "%", "**", "&", "|", "^", "<<", ">>", ">>>", "+", "<", "<=", ">", ">=", "==", "!="):
        # Loose equality converts an object only against a primitive.
        left = "Symbol()" if op in ("==", "!=") else "Object(Symbol())"
        source = ("let n=0,o=Object();o[Symbol.toPrimitive]=()=>++n;"
                  f"try{{{left}{op}(n=40,o)}}catch{{}}n")
        expected = 41 if op in ("+", "<", "<=", ">", ">=", "==", "!=") else 40
        check(["--gc-stress", "--stats", "-p", source], f"{expected}\n".encode(), stats={})
    fail("new Symbol('x')", 1, "value is not a constructor", 1, "TypeError")
    check(["--gc-stress", "--stats", "-p", "console.log(Symbol(),Symbol('x'),Symbol.for('y'));0"],
          b"Symbol() Symbol(x) Symbol(y)\n0\n", stats={})
    fail("Symbol.keyFor(1)", 14, "Symbol.keyFor requires a symbol", 1, "TypeError")
    fail("Symbol(Symbol())", 7, "cannot convert value to String", 1, "TypeError")
    fail("throw Symbol('x')", 1, "Symbol(x)", 1, "Uncaught")
    fail("Symbol.prototype.description", 17, "incompatible primitive receiver", 1, "TypeError")
    fail("Symbol.prototype.valueOf()", 25, "incompatible primitive receiver", 1, "TypeError")
    fail("let s=Symbol();+s", 16, "cannot convert Symbol to Number", 1, "TypeError")
    fail("let s=Symbol();s+''", 17, "cannot convert Symbol to string", 1, "TypeError")
    fail("let o=Object();o[Symbol.toPrimitive]=1;+o", 40, "Symbol.toPrimitive is not callable", 1, "TypeError")
    fail("let o=Object();o[Symbol.toPrimitive]=()=>o;+o", 44, "Symbol.toPrimitive returned an object", 1, "TypeError")
