"""for...of iteration, lexical TDZ and general IteratorClose."""

from diagnostics import record


def check_for_of(check, fail):
    # Ten remaining for-of handoff probes from roadmap/STATUS.md#next-for-0507.
    handoff = (
        "let s=0;for(let x of [10,12,20])s+=x;s",
        "let s=0;for(const x of [1,2,3])s+=x*7;s",
        "let fns=[];for(let x of [10,32])fns[fns.length]=()=>x;fns[0]()+fns[1]()",
        "let s=0;for(let x of 'A🌍B')s+=x.length;s*10+2",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:42,done:false}},"
        "return(){log+='r';return {}}};let v=0;for(let x of i){v=x;break}log==='nr'?v:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:42,done:false}},"
        "return(){log+='r';return {}}};function f(){for(let x of i)return x}f()===42&&log==='nr'?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:42,done:false}},"
        "return(){log+='r';return {}}};try{for(let x of i)throw x}catch(e){e===42&&log==='nr'?42:0}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';throw 99}};try{for(let x of i)throw 42}catch(e){e===42&&log==='nr'?42:0}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return 1}};try{for(let x of i)break}catch(e){log==='nr'?42:0}",
        "let o={set x(v){throw 42}},c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},"
        "return(){c=1;return {}}};try{for(o.x of i){}}catch(e){e===42&&c===1?42:0}",
    )
    cases = (
        *handoff,
        # Lexical TDZ during RHS evaluation and fresh per-iteration bindings.
        "let x=1,ok=0;try{for(let x of [x]){}}catch{ok=42}ok",
        "let x=1,f,ok=0;for(let x of [()=>x]){f=x}try{f()}catch{ok=42}ok",
        "let x=1,ok=0;try{for(let x of (eval('x'),[1])){}}catch{ok=42}ok",
        "let x=1,ok=0;try{for(let x of (eval('var x=2'),[1])){}}catch{ok=42}ok",
        "let x=1,ok=0;try{for(const x of (x=2,[1])){}}catch{ok=42}ok",
        "let x=1,ok=0;try{for(let x of [typeof x]){}}catch{ok=42}ok",
        "let x=1,ok=0;try{for(let x of {[Symbol.iterator](){return {next(){return {value:x,done:false}}}}})break}"
        "catch{ok=42}ok",
        "let fns=[];for(const x of [19,23])fns[fns.length]=()=>x;fns[0]()+fns[1]()",
        "let s=0;for(let eval of [10,32])s+=eval;let ok=0;try{for(let eval of [eval('1')]){}}catch{ok=1}ok?s:0",
        # var, implicit global, bare identifier, parenthesized and computed LHS targets.
        "let s=0;for(var v of [10,32])s+=v;s===42&&v===32?42:0",
        "for(g of [10,42]){}g",
        "Object.keys(globalThis);for(g of [10,42]){}globalThis.g===42&&g===42?42:0",
        "let o={};for((o.x) of [10,42]){}o.x",
        "let a=[0,0],k=0;for(a[k++] of [20,22]){}a[0]+a[1]",
        "let a=[10,20];a.x=1;with(a){for(var x of [42]){}}a.x===42&&x===undefined?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c=1;return {}}};"
        "const k=5;try{for(k of i){}}catch{c===1?42:0}",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c=1;return {}}};"
        "try{for(const x of i){x=99}}catch{c===1?42:0}",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:-1,done:false}},return(){c++;return {}}};"
        "let a=[1,2],ok=0;try{for(a.length of i){}}catch{ok=1}c===1&&ok===1&&a.length===2?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:{valueOf(){throw 77}},done:false}},"
        "return(){c++;return {}}};let a=[1,2],err=0;try{for(a.length of i){}}catch(e){err=e}c===1&&err===77?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return {}}};let o={},k={toString(){log+='k';throw 55}},err=0;"
        "try{for((log+='o',o)[k] of i){}}catch(e){err=e}"
        "let empty={[Symbol.iterator](){return this},next(){log+='e';return {done:true}}};"
        "for((log+='X',o)[(log+='Y','z')] of empty){}err===55&&log==='nokre'?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c++;return {}}};"
        "let o=null,ok=0;try{for(o.x of i){}}catch{ok=1}c===1&&ok===1?42:0",
        "'use strict';let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},"
        "return(){c++;return {}}};let ok=0;try{for(noSuchVar of i){}}catch{ok=1}c===1&&ok===1?42:0",
        "let log='',proto={set x(v){log+='s'+v;for(let y of [1,2])log+=y;if(v===2)throw 42}};"
        "let o=Object.create(proto),i={[Symbol.iterator](){return this},"
        "next(){return {value:log.length?2:1,done:false}},return(){log+='r';return {}}};"
        "let err=0;try{for(o.x of i){}}catch(e){err=e}err===42&&log==='s112s212r'?42:0",
        # IteratorClose with try/catch/finally, labels, switch and nested loops.
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return {}}};for(let x of i){try{break}finally{log+='f'}}log==='nfr'?42:0",
        "let k=0,log='',i={[Symbol.iterator](){return this},next(){log+='n';"
        "return k++<2?{value:k,done:false}:{done:true}},return(){log+='r';return {}}};"
        "for(let x of i){try{break}finally{if(x===1){log+='c';continue}log+='b'}}log==='ncnbr'?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return {}}};try{for(let x of i){try{break}finally{throw 7}}}catch(e){e===7&&log==='nr'?42:0}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return 1}};try{for(let x of i){try{throw 7}finally{break}}}catch{log==='nr'?42:0}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "return(){log+='r';return {}}};function f(){try{for(let x of i)return 42}finally{log+='f'}}"
        "f()===42&&log==='nrf'?42:0",
        "function f1(){try{return 40}finally{for(let x of [1,2])x}}"
        "function f2(){try{return 99}finally{for(let x of [2,3])return x}}"
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c=1;return {}}};"
        "function f3(){try{return 99}finally{for(let x of i)return 10}}f1()+f2()===42&&f3()===10&&c===1?42:0",
        "let log='',mk=(t)=>({[Symbol.iterator](){return this},next(){log+=t+'n';return {value:1,done:false}},"
        "return(){log+=t+'r';return {}}});let k=0;outer:for(let a of mk('a')){for(let b of mk('b')){"
        "if(++k===1)continue outer;break outer}}log==='anbnbranbnbrar'?42:0",
        "let log='',mk=(t,e)=>({[Symbol.iterator](){return this},next(){log+=t+'n';return {value:1,done:false}},"
        "return(){log+=t+'r';if(e)throw e;return {}}});"
        "try{for(let a of mk('a',99)){for(let b of mk('b',77)){throw 42}}}catch(e){e===42&&log==='anbnbrar'?42:0}",
        "let log='',mk=(t,e)=>({[Symbol.iterator](){return this},next(){log+=t+'n';return {value:1,done:false}},"
        "return(){log+=t+'r';if(e)throw e;return {}}});"
        "try{for(let a of mk('a',99)){for(let b of mk('b',77)){break}}}catch(e){e===77&&log==='anbnbrar'?42:0}",
        "let c=0,mk=()=>({[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c++;return {}}});"
        "L:for(let a of mk())for(let b of mk())for(let d of mk())for(let e of mk())"
        "for(let f of mk())for(let g of mk())for(let h of mk())for(let j of mk())break L;c===8?42:0",
        "let c=0,n=0,i={[Symbol.iterator](){return this},next(){return n++<2?{value:21,done:false}:{done:true}},"
        "return(){c=1;return {}}};let s=0;for(let x of i){switch(x){case 21:s+=x;break}}s===42&&c===0?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:42,done:false}},return(){c=1;return {}}};"
        "let s=0;outer:for(let x of i){switch(x){case 42:s=x;break outer}}s===42&&c===1?42:0",
        # Iterator protocol: getters, null/undefined/non-callable/throwing return, native callables, reentrancy.
        "let log='',i={[Symbol.iterator](){return this},get next(){log+='g';let n=0;"
        "return ()=>{log+='n';return n++<2?{value:21,done:false}:{done:true}}}};"
        "let s=0;for(let x of i)s+=x;log==='gnnn'&&s===42?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "get return(){log+='g';return 123}};let a=0,b=0;try{for(let x of i)throw 42}catch(e){a=e}"
        "try{for(let x of i)break}catch{b=1}a===42&&b===1&&log==='ngng'?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},"
        "get return(){log+='g';throw 99}};let a=0,b=0;try{for(let x of i)throw 42}catch(e){a=e}"
        "try{for(let x of i)break}catch(e){b=e}a===42&&b===99&&log==='ngng'?42:0",
        "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},get return(){throw 42}};"
        "function f(){for(let x of i)return 1}try{f()}catch(e){e}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},return:null};"
        "for(let x of i)break;log==='n'?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {value:1,done:false}},return:undefined};"
        "for(let x of i)break;log==='n'?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {get done(){log+='d';throw 77},"
        "get value(){log+='v';return 1}}},return(){log+='r';return {}}};"
        "try{for(let x of i){}}catch(e){e===77&&log==='nd'?42:0}",
        "let log='',i={[Symbol.iterator](){return this},next(){log+='n';return {done:false,"
        "get value(){log+='v';throw 77}}},return(){log+='r';return {}}};"
        "try{for(let x of i){}}catch(e){e===77&&log==='nv'?42:0}",
        "let c=0,errs=0;for(let bad of [null,undefined,1,{},{[Symbol.iterator]:1},{[Symbol.iterator](){return 1}},"
        "{[Symbol.iterator](){return {next:1,return(){c++;return {}}}}},"
        "{[Symbol.iterator](){return {next(){return 1},return(){c++;return {}}}}},"
        "{[Symbol.iterator](){return {next(){throw 1},return(){c++;return {}}}}}]){"
        "try{for(let x of bad){}}catch{errs++}}c===0&&errs===9?42:0",
        "let n=0,c=0,i={[Symbol.iterator](){return this},next(){this.next=()=>({value:999,done:false});"
        "return n++<2?{value:20,done:false}:{done:true}}};let s=0;for(let x of i){s+=x;"
        "if(n===2){i.return=()=>{c=2;return {}};break}}s+c",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c=1;return {}}};"
        "for(let x of i){delete i.return;break}c===0?42:0",
        "let errs=0;for(let rv of [undefined,null,true,false,0,1,'',Symbol(),1n]){"
        "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){return rv}};"
        "try{for(let x of i)break}catch{errs++}}errs===9?42:0",
        "let ok=0;for(let rv of [undefined,null,true,false,0,1,'',Symbol(),1n]){"
        "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){return rv}};"
        "try{for(let x of i)throw 42}catch(e){if(e===42)ok++}}ok===9?42:0",
        "let c=0,i1={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c+=20;return ()=>{}}};"
        "let i2={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c+=22;return []}};"
        "for(let x of i1)break;for(let x of i2)break;c",
        "let log='',bad={[Symbol.iterator](){return this},next(){log+='bn';return {value:1,done:false}},"
        "return(){log+='br';return {}}};let i={[Symbol.iterator](){return this},next(){log+='in';"
        "return {value:1,done:false}},return:Object.fromEntries.bind(null,bad)};let a=0,b=0;"
        "try{for(let x of i)throw 42}catch(e){a=e}try{for(let x of i)break}catch{b=1}"
        "a===42&&b===1&&log==='inbnbrinbnbr'?42:0",
        "let log='',mk=(t,e)=>({[Symbol.iterator](){return this},next(){log+=t+'n';return {value:1,done:false}},"
        "return(){log+=t+'r';if(t==='a'){for(let y of mk('b',77))throw 88}if(e)throw e;return {}}});"
        "let r1=0,r2=0;try{for(let x of mk('a',0))throw 42}catch(e){r1=e}"
        "try{for(let x of mk('a',0))break}catch(e){r2=e}r1===42&&r2===88&&log==='anarbnbranarbnbr'?42:0",
        "let g=Object.getOwnPropertyDescriptor((function(){'use strict';return arguments})(),'callee').get;"
        "let i1={[Symbol.iterator](){return this},next(){return {value:1,done:false}}};"
        "Object.defineProperty(i1,'return',{get:g});let a=0,b=0;try{for(let x of i1)throw 42}catch(e){a=e}"
        "try{for(let x of i1)break}catch{b=1}let i2={[Symbol.iterator](){return this},next(){return {value:1,done:false}},"
        "return:Object.defineProperty};let c=0;try{for(let x of i2)throw 42}catch(e){c=e}"
        "let i3={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return:Object};"
        "for(let x of i3)break;a===42&&b===1&&c===42?42:0",
        "let called=0;function i(){called=42;return {}}i[Symbol.iterator]=function(){return this};"
        "i.next=function(){return {value:1,done:false}};i.return=Function.prototype.call;for(let x of i)break;called",
        "let n=0,c=0,i={[Symbol.iterator](){return this},next(){return n++<4?{value:n,done:false}:{done:true}},"
        "return(){c++;return {}}};let log='';for(let a of i){log+='a'+a;for(let b of i){log+='b'+b;break}}"
        "log==='a1b2a3b4'&&c===2?42:0",
        # Built-in iterables, custom primitive prototype iterator, constructors, eval, tail-call suppression, completions.
        "function f(a,b){let s=0;for(let x of arguments)s+=x;return s}"
        "let s1=f(10,12),s2=0;for(let x of [1,,3])s2+=(x===undefined?10:x);"
        "let s3=0;for(let k of [0,0,0].keys())s3+=k;"
        "let s4=0;for(let p of [2,1].entries())s4+=p[0]+p[1];s1===22&&s2===14&&s3===3&&s4===4?42:0",
        "let parts=[];for(let ch of 'a\\uD83D\\uDC00\\uD800\\uDC00b')parts[parts.length]=ch.length;"
        "parts.length===4&&parts[0]===1&&parts[1]===2&&parts[2]===2&&parts[3]===1?42:0",
        "let seen='',s=0;Object.defineProperty((1).constructor.prototype,Symbol.iterator,{configurable:true,"
        "value:function(){'use strict';seen=typeof this;let n=0;"
        "return {next(){return n++<2?{value:21,done:false}:{done:true}}}}});"
        "for(let x of 7)s+=x;delete (1).constructor.prototype[Symbol.iterator];seen==='number'&&s===42?42:0",
        "let c=0,mk=()=>({[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c++;return {}}});"
        "function A(){this.v=20;for(let x of mk())return 99}function B(){this.v=0;for(let x of mk())return {v:22}}"
        "(new A()).v+(new B()).v===42&&c===2?42:0",
        "'use strict';let c=0,mk=()=>({[Symbol.iterator](){return this},next(){return {value:1,done:false}},"
        "return(){c++;return {}}});function g(){return 21}function f1(){for(let x of mk())return g()}"
        "function f2(){for(let x of mk()){try{throw 1}catch{return g()}}}f1()+f2()===42&&c===2?42:0",
        "let log='',i={[Symbol.iterator](){return this},next(){log+=eval(\"'n'\");"
        "return {value:Function('return 42')(),done:false}},return(){log+=eval(\"'r'\");return Function('return {}')()}};"
        "let v=0;for(let x of i){v=eval('x');break}v===42&&log==='nr'?42:0",
        "let s=0;for(let x of [10,32]){eval('var y=x');s+=y}s===42&&y===32?42:0",
        "let c=0,i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){c=1;return {}}};"
        "try{for(let x of i){eval('var x=2')}}catch{c===1?42:0}",
        "eval('1;for(let x of [2,3]){4;continue}')===4&&eval('1;for(let x of [2,3]){if(x===2){4;break}}')===4"
        "&&eval('1;for(let x of []){}')===undefined?42:0",
        "function r(n){let s=0;for(let x of [1])s+=n>0?r(n-1):42;return s}r(64)",
    )
    for source in cases:
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], b"42\n", stats={})

    # Diagnostic categories and exact source spans for for-of and IteratorClose failures.
    for prefix, suffix, message, kind in (
        ("", "for(let x of null){}", "value is not iterable", "TypeError"),
        ("", "for(let x of undefined){}", "value is not iterable", "TypeError"),
        ("", "for(let x of 123){}", "value is not iterable", "TypeError"),
        ("", "for(let x of {}){}", "value is not iterable", "TypeError"),
        ("", "for(let x of {[Symbol.iterator]:1}){}", "value is not iterable", "TypeError"),
        ("", "for(let x of {[Symbol.iterator](){return 1}}){}", "iterator is not an object", "TypeError"),
        ("", "for(let x of {[Symbol.iterator](){return {next:1}}}){}", "iterator next is not callable", "TypeError"),
        ("", "for(let x of {[Symbol.iterator](){return {next(){return 1}}}}){}", "iterator result is not an object", "TypeError"),
        ("let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return:1};",
         "for(let x of i)break", "iterator return is not callable", "TypeError"),
        ("let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){return 1}};",
         "for(let x of i)break", "iterator result is not an object", "TypeError"),
        ("let x=1;for(let x of [", "x]){}", "cannot access binding before initialization", "ReferenceError"),
    ):
        fail(prefix + suffix, len(prefix) + 1, message, 1, kind)

    # Structured stack trace keeps the original throw when return() throws,
    # and reports the return() throw when return() overrides break.
    check(["--diagnostic-json", "--gc-stress", "-p",
           "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){throw 99}};"
           "function f(){for(let x of i){throw 42}}f()"],
          code=1, error=record("Uncaught", "42", [
              ("f", 125, 130, 1, 126), ("<script>", 136, 137, 1, 137)]))
    check(["--diagnostic-json", "--gc-stress", "-p",
           "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){throw 99}};"
           "function f(){for(let x of i){break}}f()"],
          code=1, error=record("Uncaught", "99", [
              ("return", 85, 90, 1, 86), ("f", 109, 112, 1, 110), ("<script>", 133, 134, 1, 134)]))
    check(["--diagnostic-json", "--gc-stress", "-p",
           "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}},return(){throw 99}};"
           "function f(){for(let x of i){noSuchName}}f()"],
          code=1, error=record("ReferenceError", "name is not defined", [
              ("f", 125, 135, 1, 126), ("<script>", 138, 139, 1, 139)]))

    # Resource limits fail cleanly during iteration and cleanup with zero leaked cells.
    check(["--stats", "--work-limit", "2500", "-p",
           "let i={[Symbol.iterator](){return {next(){return {value:1,done:false}}}}};for(let x of i){}"],
          code=6, error=b"<eval>:1:75: LimitError: work limit exceeded\n", stats={})
    check(["--stats", "--heap-bytes", "32768", "-p",
           "let a=[];for(let x of {[Symbol.iterator](){return {next(){return {value:{v:1},done:false}}}}}){a[a.length]=x}"],
          code=6, error=b"<eval>:1:107: LimitError: heap byte limit exceeded\n", stats={})
    check(["--stats", "-p",
           "function f(){for(let x of [1])f()}f()"],
          code=6, error=b"<eval>:1:32: LimitError: call depth limit exceeded\n", stats={})
