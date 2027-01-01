"""Ordinary function arguments objects, snapshots and live parameter aliases."""


def check_arguments(check, fail):
    check(["--gc-stress", "-p", "function f(x){arguments[0]=7;return x} f(1)"], b"7\n")
    check(["--gc-stress", "-p", "function f(x){'use strict';arguments[0]=7;return x} f(1)"], b"1\n")
    fail("function f(x=arguments, arguments){} f()", 14,
         "cannot access binding before initialization", 1, "ReferenceError")

    for source, expected in (
        # The iterator is an own, hidden data property. Array and arguments
        # share the original function even after both public names change.
        ("let k=Symbol.iterator,v=Array.prototype.values;Array.prototype[k]=0;delete Array.prototype.values;"
         "function f(){return arguments}let a=f(42);a[k]===v?a[k]().next().value:0", "42"),
        ("let k=Symbol.iterator;Array.prototype.values.marker=42;delete Array.prototype.values;"
         "delete Array.prototype[k];function f(){return arguments}f()[k].marker", "42"),
        ("function f(x){return arguments}let a=f(42),k=Symbol.iterator,v=a[k];"
         "v.name==='values'&&v.length===0&&v instanceof Function&&v===Array.prototype[k]&&v===f()[k]", "true"),
        ("function f(){return arguments}let a=f(42),v=a[Symbol.iterator];v.n=1;delete v.name;"
         "[].values===v&&[].values.n===1&&v.name===''", "true"),
        ("let k=Symbol.iterator;function f(){return arguments}let a=f(1);delete a[k];try{[...a];0}catch{42}", "42"),
        ("let k=Symbol.iterator;function f(){'use strict';return arguments}let a=f(1);delete a[k];"
         "a[k]=function(){return [42].values()};let b={...a};b[k]===a[k]?[...a][0]:0", "42"),
        ("let k=Symbol.iterator;function f(){return arguments}let a=f(1);delete a[k];"
         "Object.prototype[k]=function(){return [42].values()};[...a][0]", "42"),
        ("function f(x=0){let a=arguments,k=Symbol.iterator;a.n=2;"
         "a[k]=function(){return [this[0]+this.n].values()};return k in {...a}?0:[...a][0]}f(40)", "42"),
        ("let k=Symbol.iterator;function f(x){let a=arguments;a[k]=0;try{[...a]}catch{a[0]=42}return x}f(1)", "42"),
        ("function f(){let a=arguments;a[Symbol.iterator]=()=>{throw 42};return [...a]}try{f()}catch(e){e}", "42"),
        ("function f(){return arguments}let a=f(40),b={__proto__:a,0:42};[...b][0]", "42"),
        ("function f(){return arguments}let a=f(40),k=Symbol.iterator;delete a[k];let count=0;"
         "let b={__proto__:a,get [k](){count++;return function(){return [this[0]+count+1].values()}}};"
         "[...b][0]", "42"),
        ("function f(x,y){let i=arguments[Symbol.iterator]();x=40;let v=i.next().value;"
         "arguments.length=1;return i.next().done?v+2:0}f(1,0)", "42"),
        # The callee is the actual function, independent of supplied arguments and bindings.
        ("function f(){return arguments.callee===f?42:0}f()", "42"),
        ("function f(x){let a=arguments;f=0;return a}let original=f;original()['callee']===original", "true"),
        ("let f=function g(n){return n?arguments.callee(n-1)+1:0};f(42)", "42"),
        ("function F(){this.fn=arguments.callee}new F().fn===F", "true"),
        ("function f(){return ()=>arguments.callee}let read=f();read()===f", "true"),
        ("function f(){return eval('arguments.callee')}f()===f", "true"),
        ("function f(){return arguments}let a=f(),o={__proto__:a};o.callee===f&&'callee' in o", "true"),
        ("function f(){return arguments}let a=f(),o={__proto__:a};o.callee=42;a.callee===f?o.callee:0", "42"),
        ("function f(x){arguments.callee=2;arguments[0]=40;return 'callee' in {...arguments}?0:x+arguments.callee}f(1)", "42"),
        ("function f(){let a=arguments;a.x=1;delete a.callee;a.callee=42;return {...a}.callee}f()", "42"),
        ("function f(){return arguments}let a=f();delete a.callee;let b=f();'callee' in a||b.callee!==f?0:42", "42"),
        ("function f(){let a=arguments;delete a.callee;Object.prototype.callee=42;return a.callee}f()", "42"),
        ("function f(){'use strict';return arguments}let a=f();'callee' in a&&!(delete a.callee)&&!('callee' in {...a})", "true"),
        ("function f(x=0){return arguments}let a=f();try{a.callee=0}catch{42}", "42"),
        ("function f(...v){try{return arguments.callee}catch{return 42}}f(1)", "42"),
        ("function f(x=arguments.callee){}try{f()}catch{42}", "42"),
        ("function f(){'use strict';return arguments}let a=f(),o={__proto__:a},n=0;"
         "try{o.callee}catch{n+=40}try{o.callee=(n++,7)}catch{n++}n", "42"),
        ("function f(){'use strict';return arguments}let a=f();try{delete a.callee;0}catch{1}", "0"),
        ("'use strict';function f(){return arguments}try{delete f().callee}catch{42}", "42"),
        # Attaching a name moves length into the ordered table and keeps
        # the existing mapping, including for an escaped arguments object.
        ("function f(x){arguments.x=2;arguments[0]=40;return x+arguments.x}f(1)", "42"),
        ("function f(x){'use strict';arguments.x=2;arguments[0]=40;return x+arguments.x}f(1)", "3"),
        ("let k=Symbol('k');function f(x,x){let a=arguments;a[k]=()=>x;a[0]=2;return a}"
         "let a=f(0,1);a[1]=40;a[Symbol('k')]=0;a.x=0;delete a.x;a[k]()+a[0]", "42"),
        ("function f(x=0){arguments.y=2;arguments[0]=1;return x+arguments.y}f(40)", "42"),
        ("function f(x){arguments.self=arguments;arguments.inc=()=>++x;return arguments}"
         "let a=f(40);a.self.inc();let b={...a};a.inc();b[0]+(b.self===a)", "42"),
        ("function f(x){let a=arguments;a['01']=1;a[4294967295]=2;a[4294967294]=38;"
         "return a['01']+a[4294967295]+a[4294967294]+a.length}f(1)", "42"),
        ("function f(x){let a=arguments;delete a[0];a.y=2;a[0]=0;return x+a.y}f(40)", "42"),
        ("function f(x){let a=arguments;a.y=2;delete a[0];a[0]=0;return x+a.y}f(40)", "42"),
        ("function f(){arguments.length={n:40};arguments.y=2;let o={...arguments};"
         "return 'length' in o?0:arguments.length.n+o.y}f()", "42"),
        ("function f(){let a=arguments;delete a.length;a.length=40;a.x=2;let b={...a};return b.length+b.x}f()", "42"),
        ("function f(){let a=arguments;delete a.length;a.x=2;if('length' in a)return 0;"
         "a.length=40;let b={...a};return b.length+b.x}f()", "42"),
        ("function f(){arguments.length+=(arguments.n=40,1);return arguments.n+arguments.length}f(1)", "42"),
        ("function f(){let a=arguments;a.x=42;delete a.length;a.length=1;return [...a][0]}f(42)", "42"),
        ("Object.prototype.length=40;function f(){let a=arguments;delete a.length;"
         "if(!('length' in a))return 0;a.length+=2;return a.length}f()", "42"),
        ("Object.prototype[0]=40;Array.prototype[0]=0;function f(x){let a=arguments;delete a[0];"
         "a[0]+=2;return x===1&&delete a[0]&&0 in a?a[0]+2:0}f(1)", "42"),
        ("let k=Symbol();Object.prototype[k]=40;Array.prototype[k]=0;function f(){let a=arguments;"
         "a[k]+=2;let o={...a};return delete a[k]&&a[k]===40?o[k]:0}f()", "42"),
        ("function f(){arguments.n=40;arguments.m=function(){return this.n};return {__proto__:arguments,n:42}}f().m()", "42"),
        ("function f(x){let a=arguments;a.n=2;let o={__proto__:a};o[0]=0;o.n=0;"
         "return delete o[0]&&delete o.n?o[0]+o.n:0}f(40)", "42"),
        ("function f(){return arguments.constructor===Object&&arguments.toString()==='[object Arguments]'}f()", "true"),
        ("function f(){arguments[Symbol.toStringTag]='Samples';return ''+arguments}f()", "[object Samples]"),
        ("function f(x){let a=arguments;a[Symbol.toPrimitive]=h=>h==='number'?x:0;return +a}f(42)", "42"),
        ("function f(x){arguments[Symbol.hasInstance]=function(v){return this[0]===v};return x instanceof arguments}f(42)", "true"),
        ("function f(){let a=arguments;a.next=function(){this.done=this.value===42;this.value=42;return this};"
         "return [...{[Symbol.iterator](){return a}}][0]}f()", "42"),
        ("function f(){with(arguments)return toString()}f()", "[object Arguments]"),
        ("let valueOf=42;delete Object.prototype.valueOf;function f(){with(arguments)return valueOf}f()", "42"),
        ("let length=40;function f(){let a=arguments;with(a){try{(function(){'use strict';"
         "length+=(delete a.length,2)})();return 0}catch(e){return 'length' in a?0:length+2}}}f(1)", "42"),
        ("function f(){arguments.toString=()=> 'return 42';return Function(arguments)()}f()", "42"),
        ("function f(){let a=arguments;a.values=40;a.inc=function(){return this.values+2};"
         "with(a){return inc()}}f()", "42"),
        ("function f(){with(arguments){length=(arguments.a=40,2);return length+a}}f(1)", "42"),
        ("function f(){let a=arguments;a.n=40;with(a){n+=2;return eval('n')}}f()", "42"),
        ("function f(){let a=arguments;a.n=0;with(a){delete n;return n}}let n=42;f()", "42"),
        ("function f(){let a=arguments;a.valueOf=()=>{throw 42};try{+a}catch(e){return e}}f()", "42"),
        # Only a supplied last occurrence of a sloppy simple parameter maps.
        ("function f(x){x=4;return arguments[0]} f(1)", "4"),
        ("function f(x){x=4;return arguments[0]} f()", "undefined"),
        ("function f(x){x=4;return arguments[0]} f(undefined)", "4"),
        ("function f(x){arguments[0]=4;return x} f()", "undefined"),
        ("function f(x){arguments[0]=4;return x} f(undefined)", "4"),
        ("function f(x,x){arguments[0]=9;return x} f(1,2)", "2"),
        ("function f(x,x){arguments[0]=9;return x} f(1)", "undefined"),
        ("function f(x,x){x=9;return arguments[0]} f(1)", "1"),
        ("function f(x,x){arguments[1]=9;return x} f(1)", "undefined"),
        ("function f(x,x){arguments[1]=9;return x} f(1,2)", "9"),
        (r"function f(x,y,\u0078){++x;++y;return arguments[0]*100+arguments[1]*10+arguments[2]}f(1,2,3)", "134"),
        ("function f(x){function x(){}return arguments[0]===x} f(5)", "true"),
        ("function f(x){function x(){}arguments[0]=7;return x} f(5)", "7"),
        ("function f(x){function x(){}return arguments[0]} f()", "undefined"),
        ("function f(x,x){function x(){}return typeof arguments[0]+typeof arguments[1]} f(1,2)", "numberfunction"),
        ("function f(x){var x=9;return arguments[0]} f(1)", "9"),
        ("function f(x){let n=0;arguments[n++]+=++x;return n*10+x} f(2)", "15"),
        ("function f(x){arguments[0] ??= 7;return x} f(null)", "7"),
        ("function f(x){x=3;return arguments[0] ||= missing} f(0)", "3"),
        ("function f(x){let before=arguments[0]++;return before*10n+x} f(2n)", "23n"),
        ("function f(x){x=arguments;return arguments[0]===x} f(2)", "true"),
        # Strict functions, defaults and rest use independent values.
        ("'use strict';function f(x){x=7;return arguments[0]} f(1)", "1"),
        ("function outer(){'use strict';return function(x){arguments[0]=7;return x}} outer()(1)", "1"),
        ("function f(x=2){arguments[0]=7;return x} f(1)", "1"),
        ("function f(x,y=2){arguments[0]=7;return x} f(1,3)", "1"),
        ("function f(x,...xs){arguments[0]=7;return x} f(1)", "1"),
        ("function f(...xs){arguments[0]=7;xs[1]=5;return xs[0]*10+arguments[1]}f(1,2)", "12"),
        ("function f(a=arguments[1],...xs){return a+xs[0]}f(undefined,7)", "14"),
        ("function f(a=(arguments[1]=9),b){return b}f(undefined,4)", "4"),
        ("function f(a=(arguments[1]=9),...xs){return xs[0]}f(undefined,4)", "4"),
        ("function f(a=arguments.length){return a}f()", "0"),
        ("function f(a=arguments.length){return a}f(undefined,1)", "2"),
        ("function f(x=3){return arguments[0]}f(undefined)", "undefined"),
        ("function f(a=arguments){var arguments;return a===arguments}f()", "true"),
        ("function f(a=arguments){var arguments=0;return a.length}f(undefined,2)", "2"),
        ("function f(a=arguments){function arguments(){}return typeof a+typeof arguments}f()", "objectfunction"),
        ("function f(a=arguments){let arguments=4;return a.length+arguments}f(undefined,2)", "6"),
        ("function f(a=1){var arguments;return arguments.length}f(3)", "1"),
        ("function f(a=(arguments=7)){var arguments;return arguments}f()", "7"),
        # The binding belongs to the innermost ordinary call unless shadowed.
        ("typeof arguments", "undefined"),
        ("let arguments=3;function f(){return arguments.length}f(4,5)", "2"),
        ("function f(arguments){return arguments}f(3)", "3"),
        ("function f(arguments=4,a=arguments){var arguments;return a+arguments}f()", "8"),
        ("function f(...arguments){return arguments.length}f(1,2,3)", "3"),
        ("function f(){function arguments(){return 7}return arguments()}f()", "7"),
        ("function f(){var arguments=4;return arguments}f()", "4"),
        ("function f(){let n=arguments.length;{let arguments=8;n+=arguments}return n}f(1)", "9"),
        ("function f(){let a=arguments;arguments=3;return a.length+arguments}f(2)", "4"),
        ("function f(){return function(){return arguments[0]}}f(3)(8)", "8"),
        ("function f(arguments){return function(){return arguments[0]}}f(3)(8)", "8"),
        ("let f=function arguments(){return arguments.length};f(3)", "1"),
        (r"function f(x){\u0061rguments[0]=8;return x}f(3)", "8"),
        ("function f(){return arguments}f()===f()", "false"),
        ("function f(n){if(n>0)f(n-1);return arguments[0]}f(10)", "10"),
        # Mutating length and inserting indices never changes the mapping.
        ("function f(){return typeof arguments}f()", "object"),
        ("function f(){return arguments.length}f(undefined,undefined,)", "2"),
        ("function f(x){arguments[7]=8;return arguments.length}f(1)", "1"),
        ("function f(x){arguments.length=0;x=7;return arguments[0]}f(1)", "7"),
        ("function f(x){arguments.length=0;arguments[0]=7;return x}f(1)", "7"),
        ("function f(){arguments.length='3';return typeof arguments.length}f()", "string"),
        ("function f(){arguments.length=3n;return ++arguments.length}f()", "4n"),
        ("function f(){arguments.length=arguments;return arguments.length===arguments}f()", "true"),
        ("function f(){let a=arguments;a[4294967294]=8;return a.length+a[4294967294]}f(2)", "9"),
        ("function f(x){arguments[2]=8;arguments['length']=-1;arguments['0']=7;return x+arguments.length}f(1)", "6"),
        ("function f(x){arguments[0n]=7;return x}f(2)", "7"),
        ("function f(){return arguments[0](arguments[1])}f(function(x){return x+1},3)", "4"),
        # Escaping both sides exercises cells with no active record.
        ("let set;function f(x){set=function(y){x=y};return arguments}let a=f(1);set('a'+'b');a[0]", "ab"),
        ("let get;function f(x){get=function(){return x};return arguments}let a=f(1);a[0]='a'+'b';get()", "ab"),
        ("function f(x){let a=arguments;return function(){a[0]+=1;return x}}let g=f(3);g()*10+g()", "45"),
        ("function f(x){let a=arguments;a[3]=function(){return x};return a}let a=f(1),b=f(2);"
         "a[0]=9;b[0]=8;a[3]()*10+b[3]()", "98"),
        ("function f(x){let a=arguments;return function(){x+=1;return a[0]}}let g=f(3);g()", "4"),
        ("function f(x){let a=arguments;return function(){a[0]=7;return x}}let g=f(2);g()", "7"),
        ("function f(x){'use strict';let a=arguments;return function(){a[0]=7;return x}}f(2)()", "2"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    for op in ("=3", "++", " += 2"):
        fail("function f(){'use strict';arguments" + op + "}", 27, "restricted target in strict mode")
    fail("function f(x){return arguments[0]()}f(2)", 34, "value is not callable", 1, "TypeError")
    fail("function f(x=1){return arguments.callee}f()", 33, "restricted arguments property", 1, "TypeError")

    # A callback closes over a parameter and survives in a new entry of
    # its arguments object. The indexed read follows the callback's write.
    cycle = ("function make(x){let a=arguments;a[2]=function(){return ++x};return a}"
             "let n=0;for(let i=0;i<1000;++i){let a=make(i);a[2]();n+=a[0]}n")
    for flags in ([], ["--gc-stress"]):
        stats = check(["--heap-bytes", "4096", "--stats", *flags, "-p", cycle], b"500500\n", stats={})
        if stats["peakBytes"] > 4096 or (not flags and not stats["retries"]):
            raise AssertionError(("arguments collection", flags, stats))

    params = ",".join(f"x{i}" for i in range(512))
    actuals = ",".join(map(str, range(512)))
    check(["--stats", "--gc-stress", "-p",
           f"function wide({params}){{arguments[511]++;return x511}} wide({actuals})"], b"512\n", stats={})
    # Repeating a single spelling leaves one cell at the last position.
    duplicates = ",".join(["x"] * 4096)
    check(["--stats", "--gc-stress", "-p",
           f"function wide({duplicates}){{x=7;return arguments[0]}} wide(1)"], b"1\n", stats={})
