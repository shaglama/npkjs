"""Object iterator consumers, property keys and abrupt completion."""

from diagnostics import record


def check_object_iterables(check, fail):
    for source in (
        "let f=Object.fromEntries;delete Object.fromEntries;let o=f([['x',42]]);"
        "Object.getPrototypeOf(o)===Object.prototype?o.x:0",
        "let k=Symbol(),o=Object.fromEntries([['x',0],[k,40],['x',2]]);o[k]+o.x",
        "let o=Object.fromEntries([['__proto__',42]]);Object.hasOwn(o,'__proto__')&&Object.getPrototypeOf("
        "o)===Object.prototype?o.__proto__:0",
        "let n=0;Object.defineProperty(Object.prototype,'x',{set(v){n++}});let o=Object.fromEntries([['x',42]]);"
        "o.x-n",
        "let o=Object.fromEntries([{0:'k',1:42,get [Symbol.iterator](){throw 0}}]);"
        "let d=Object.getOwnPropertyDescriptor(o,'k');d.enumerable&&d.writable&&d.configurable?d.value:0",
        "let p={0:'n',1:42},o=Object.fromEntries([Object.create(p),[]]);Object.hasOwn(o,"
        "'undefined')&&o.undefined===undefined?o.n:0",
        "let n=0,k={[Symbol.toPrimitive]:function(h){n=n*10+(h==='string'?3:0);return 'x'}};"
        "let o=Object.fromEntries([{get 0(){n=1;return k},get 1(){n=n*10+2;return 42}}]);n===123?o.x:0",
        "let n=0,i={get next(){n++;return function(){return this.x++?{done:true}:{value:['a',41]}}},x:0,"
        "get return(){n=0}};Object.fromEntries({[Symbol.iterator](){return i}}).a+n",
        "let n=0,it={[Symbol.iterator](){return this},next(){return {value:null}},return(){n=42;return {}}};"
        "try{Object.fromEntries(it)}catch{n}",
        "let n=0,it={[Symbol.iterator](){return this},next(){return {value:{get 0(){throw 40},get 1(){n=1}}}},"
        "return(){n+=2;throw 0}};try{Object.fromEntries(it)}catch(e){e===40?n+e:0}",
        "let n=0,it={[Symbol.iterator](){return this},next(){return {value:{get 1(){throw 40}}}},get return(){n=2;"
        "throw 0}};try{Object.fromEntries(it)}catch(e){e===40?n+e:0}",
        "let k={toString(){throw 40}},n=0,i={next(){return {value:[k,0]}},return(){if(this===i)n+=2;"
        "return 1}};try{Object.fromEntries({[Symbol.iterator](){return i}})}catch(e){e===40?n+e:0}",
        "let i={[Symbol.iterator](){return this},next(){throw 42},get return(){n=0}},n=42;"
        "try{Object.fromEntries(i)}catch(e){e===42?n:0}",
        "let i={[Symbol.iterator](){return this},next(){return {get done(){throw 42}}},return(){n=0}},n=42;"
        "try{Object.fromEntries(i)}catch(e){e===42?n:0}",
        "let i={[Symbol.iterator](){return this},next(){return {get value(){throw 42}}},return(){n=0}},n=42;"
        "try{Object.fromEntries(i)}catch(e){e===42?n:0}",
        "let g=Object.groupBy;delete Object.groupBy;let o=g([40,2],()=> '__proto__');"
        "Object.getPrototypeOf(o)===null?o.__proto__[0]+o.__proto__[1]:0",
        "let k=Symbol(),o=Object.groupBy([20,2,20],(v,i)=>i===1?'k':k);Array.isArray(o[k])?o[k][0]+o.k[0]"
        "+o[k][1]:0",
        "let a={},o=Object.groupBy([a,2],function(v,i){'use strict';return this===undefined&&arguments"
        ".length===2?i:'x'});o[0][0]===a?40+o[1][0]:0",
        "let o=Object.groupBy('🌍ab',(v,i)=>i);o[0][0]==='🌍'&&o[2][0]==='b'&&o[3]===undefined?42:0",
        "let a=[,40],o=Object.groupBy(a,(v,i)=>{if(!i)a[2]=2;return v===undefined?'hole':'x'});"
        "o.hole.length===1?o.x[0]+o.x[1]:0",
        "let a=[40,2],o=Object.groupBy(a,(v,i)=>i?'0':-0);Object.keys(o).length===1?o[0][0]+o[0][1]:0",
        "let o=Object.groupBy([],()=>{throw 0});Object.getPrototypeOf(o)===null&&Reflect.ownKeys(o)"
        ".length===0?42:0",
        "let k=Symbol(),o=Object.groupBy([k,'b',7,1,'a'],x=>x),a=Reflect.ownKeys(o);"
        "a[0]==='1'&&a[1]==='7'&&a[2]==='b'&&a[3]==='a'&&a[4]===k?42:0",
        "let n=0,g=Object.groupBy;if(g)try{g({get [Symbol.iterator](){n=1}},null)}catch{if(!n)n=42}n",
        "let n=0,o=Object.groupBy([40,2],(v,i)=>{n=n*10+i+1;return {toString(){n=n*10+3;return 'x'}}});"
        "n===1323?o.x[0]+o.x[1]:0",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n+=2;return {}}};"
        "try{Object.groupBy(i,x=>{throw x})}catch(e){e===40?n+e:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},get return(){n++;"
        "return function(){if(this===i)n++;throw 1}}};try{Object.groupBy(i,x=>({toString(){throw x}}))}"
        "catch(e){e===40?n+e:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {done:true,get value(){throw 0}}},"
        "get return(){n=1}};let o=Object.groupBy(i,()=>0);n===0&&Object.keys(o).length===0?42:0",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:0}},return(){n=n*10+2;"
        "return {}}},j={[Symbol.iterator](){return this},next(){return {value:0}},return(){n=4;return {}}};"
        "try{Object.groupBy(i,()=>Object.fromEntries(j))}catch{n}",
        "let o=Object.fromEntries([['x',40],['2',2]]),a=Object.entries(o),p=Object.fromEntries(a);"
        "a[0][0]==='2'?p.x+p[2]:0",
        "let i={[Symbol.iterator](){return this},next(){throw 42},get return(){n=0}},n=42;"
        "try{Object.groupBy(i,x=>x)}catch(e){e===42?n:0}",
        "let i={[Symbol.iterator](){return this},next(){return {get done(){throw 42}}},return(){n=0}},n=42;"
        "try{Object.groupBy(i,x=>x)}catch(e){e===42?n:0}",
        "let i={[Symbol.iterator](){return this},next(){return {get value(){throw 42}}},return(){n=0}},n=42;"
        "try{Object.groupBy(i,x=>x)}catch(e){e===42?n:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:0}},return(){n=42;return {}}};"
        "try{Object.groupBy(i,()=>({toString(){return {}},valueOf(){return {}}}))}catch{n}",
        # Lazy method descriptors, aliases, accessors and forwarding.
        "let a=Object.fromEntries,g=Object.groupBy;a.length===1&&a.name==='fromEntries'&&g.name==='groupBy'"
        "&&g.length===2?42:0",
        "let o=Object,d=o.getOwnPropertyDescriptor(o,'fromEntries'),g=o.getOwnPropertyDescriptor(o,'groupBy');"
        "d.writable&&g.writable&&d.configurable&&g.configurable&&!d.enumerable&&!g.enumerable?42:0",
        "let k=Object.getOwnPropertyNames(Object);k.length===26&&k[22]==='entries'&&k[23]==='fromEntries'"
        "&&k[24]==='values'&&k[25]==='groupBy'?42:0",
        "let f=Object.fromEntries;delete Object.fromEntries;Object.fromEntries=f;"
        "let k=Object.getOwnPropertyNames(Object);k[25]==='fromEntries'&&Object.keys(Object)[0]==='fromEntries'"
        "?42:0",
        "let o=Object.freeze(Object);o.groupBy(o.values(o.fromEntries([['x',42]])),()=>0)[0][0]",
        "let o=Object.seal(Object),g=o.groupBy;o.groupBy=null;!Reflect.deleteProperty(o,'fromEntries')?g([42],"
        "()=>0)[0][0]:0",
        "let f=Object.fromEntries.bind(null,[['x',42]]);Object.defineProperty({},'x',{get:f}).x.x",
        "let x=0,f=Object.groupBy.bind(null,[42]);let o=Object.defineProperty({},'x',{set:f});let cb=v=>x=v;"
        "(o.x=cb)===cb?x:0",
        "let f=Object.fromEntries,a={x:42},o=Reflect.apply(f,null,[Object.entries(a)]);o.x",
        "let n=0,g=Object.groupBy.call(null,[40],(a,b)=>a+b,n+=2);g[40][0]+n",
        # Entry reads and conversions preserve order and key identity.
        "let o=Object.fromEntries([{0:1n,1:40},{0:-0,1:2}]);o[0]+o[1]",
        "let k=Symbol(),o=Object.fromEntries([[{[Symbol.toPrimitive](){return k}},42]]);o[k]",
        "let o=Object.fromEntries([['b',1],['a',0],['b',42]]);Object.keys(o)[0]==='b'?o.b:0",
        "let o=Object.fromEntries([[0,42]]);Object.getOwnPropertyDescriptor(o,'0').value",
        "let a=[[1,40],[2,2]];Object.fromEntries(a.values())[2]+Object.fromEntries(a.entries())[0][1]",
        # Only abrupt completion after a successful step may close.
        "let k=0,i=Object.create({[Symbol.iterator](){return this},get next(){k++;"
        "return function(){if(k++===1)return {value:['x',39]};return {done:1}}}});Object.fromEntries(i).x+k",
        "let n=0,i={[Symbol.iterator](){return this},next(){if(n++)return {done:true};this.next=()=>{throw 0};"
        "return {value:['a',42]}}};Object.fromEntries(i).a",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:[{toString(){i.return=function(){n=2};"
        "throw 40}},0]}},return(){n=0}};try{Object.fromEntries(i)}catch(e){e+n}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:[{toString(){n++;return 'x'}},"
        "0],done:n>0}},get return(){throw 0}};Object.fromEntries(i);n===1?42:0",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:{get 0(){return 7},get 1(){throw 40}}}},"
        "return(){n+=2;return undefined}};try{Object.fromEntries(i)}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:{get 0(){throw 40}}}},"
        "return(){n+=arguments.length===0&&this===i?2:0;return {}}};try{Object.fromEntries(i)}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:[]}},return(){n++}};"
        "i.next=()=>{throw 42};try{Object.groupBy(i,x=>x)}catch(e){e-n}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:1}},get return(){n=42;return 0}};"
        "try{Object.fromEntries(i)}catch{n}",
        "let i={[Symbol.iterator](){return this},next(){return {value:0}},get return(){return function(){"
        "throw 3}}};try{Object.groupBy(i,()=>{throw undefined})}catch(e){e===undefined?42:0}",
        # Callback forms, property keys and dense group arrays.
        "let o=Object.groupBy([40,2],(1).constructor);o[40][0]+o[2][0]",
        "let o=Object.groupBy([40,2],Object.is);o.false[0]+o.false[1]",
        "let o=Object.groupBy([40,2],function(v,i){return this.x+i}.bind({x:2}));o[2][0]+o[3][0]",
        "let o=Object.groupBy([40,2],x=>({[Symbol.toPrimitive](s){return eval(\"s==='string'?'a':'b'\")}}));"
        "o.a[0]+o.a[1]",
        "let k=Symbol(),o=Object.groupBy([1,2,3,4,42],()=>({toString(){return k}}));o[k][4]",
        "let a=Object.groupBy([40,2],()=> 'constructor');Object.getPrototypeOf(a.constructor)===Array"
        ".prototype?a.constructor[0]+a.constructor[1]:0",
        "let o=Object.groupBy([40,2],()=>null),d=Object.getOwnPropertyDescriptor(o,'null');"
        "d.configurable&&d.enumerable&&d.writable?o.null[0]+o.null[1]:0",
        "let o=Object.groupBy([40,2],()=>undefined);Object.hasOwn(o,'undefined')&&o.undefined.length===2"
        "?o.undefined[0]+o.undefined[1]:0",
        "let o=Object.groupBy([40,2],()=>1n);o[1][0]+o[1][1]",
        "let o=Object.groupBy('4🌍2',(v,i)=>i%2);o[1][0]==='🌍'?+(o[0][0]+o[0][1]):0",
        "let a=[40,2];Object.defineProperty(Array.prototype,'0',{set(){throw 0},configurable:true});"
        "let o=Object.groupBy(a,()=>0);delete Array.prototype[0];o[0][0]+o[0][1]",
        # Preserve the initial throw across cleanup and nested calls.
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n++;throw 1}};"
        "try{Object.groupBy(i,x=>{try{throw x}finally{n++}})}catch(e){e+n}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n=eval('2');"
        "return {}}};let a={x:40};try{Object.groupBy(i,()=>{throw a})}catch(e){a===e?e.x+n:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:1}},return(){n=42;throw 7}};"
        "try{Object.groupBy(i,()=>missing)}catch(e){e!==7?n:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:0}},return(){n=42;throw 1}};"
        "try{Object.groupBy(i,()=>eval(')'))}catch(e){e!==1?n:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n++;"
        "try{throw 0}catch{n++}}};try{Object.groupBy(i,x=>{throw x})}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){try{n++}finally{n++;"
        "throw 0}}};try{Object.groupBy(i,x=>{throw x})}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n=2;return 0}};"
        "try{try{Object.groupBy(i,x=>{throw x})}finally{n*=2}}catch(e){n===4?e+2:0}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n=2}};"
        "try{Object.groupBy(i,x=>{try{throw 1}catch{throw x}})}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n+=2}};"
        "try{Object.groupBy(i,x=>{throw x})}catch(e){try{Object.groupBy(i,x=>{throw x})}catch(k){n===4?k+2:0}}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n=Object.groupBy([2],"
        "()=>0)[0][0]}};try{Object.groupBy(i,x=>{throw x})}catch(e){n+e}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n+=2}},"
        "j={[Symbol.iterator](){return this},next(){throw 40},return(){n=0}};try{Object.groupBy(i,"
        "()=>Object.groupBy(j,()=>0))}catch(e){e+n}",
        "let n=0,i={[Symbol.iterator](){return this},next(){return {value:40}},return(){n+=2}},"
        "j={[Symbol.iterator](){return this},next(){return {value:0}},return(){n=4;throw 1}};"
        "try{Object.groupBy(i,x=>Object.groupBy(j,()=>{throw x}))}catch(e){n===6?e+2:0}",
        # Re-entry with live builders, pending throws and sibling iterators.
        "let a=Object.groupBy([1,2,3,4],v=>{let b=Object.groupBy([v],()=>0);return b[0][0]%2});a[0][1]*10+a[0][0]",
        "let a=Object.groupBy([1,2,3,4],v=>{try{Object.fromEntries([v])}catch{return v%2}});a[0][1]*10+a[0][0]",
        "let a=Object.groupBy([1,2,3,4],v=>{let b=[...[v]];return b[0]%2});a[0][1]*10+a[0][0]",
        "let k=0,i={[Symbol.iterator](){return this},next(){return k++?{done:true}:{value:42}},return(){k=9}};"
        "let o=Object.groupBy(i,x=>{try{throw x}catch{ return 1 }});k===2?o[1][0]:0",
        "let x=40;try{Object.groupBy([1,2,3,4],i=>{if(i===4)throw 2;return i%2})}catch(e){x+e}",
        "let a=[...Object.groupBy([40,2],()=>1)[1]];a[0]+a[1]",
        "let i={[Symbol.iterator](){return this},next(){return {value:0}},return(){throw 1}};let k;"
        "try{Object.groupBy(i,()=>{throw Symbol()})}catch(e){k=e}typeof k==='symbol'?42:0",
        # The final callback can use the last guest frame.
        "let i=255;function f(){if(i--===0)throw 42;Object.groupBy([1],f)}try{Object.groupBy([1],f)}catch(e){e}",
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], b"42\n", stats={})

    fail("Object.fromEntries([1])", 19, "iterator entry is not an object", 1, "TypeError")
    fail("Object.groupBy([],0)", 15, "value is not callable", 1, "TypeError")
    for name, col, callback in (("fromEntries", 19, ""), ("groupBy", 15, ",()=>0")):
        fail(f"new Object.{name}()", 1, "value is not a constructor", 1, "TypeError")
        for value, reason in (
            ("", "value is not iterable"),
            ("null", "value is not iterable"),
            ("0", "value is not iterable"),
            ("{[Symbol.iterator](){return 7}}", "iterator is not an object"),
            ("{[Symbol.iterator](){return {}}}", "iterator next is not callable"),
            ("{[Symbol.iterator](){return this},next(){return 1}}", "iterator result is not an object"),
        ):
            args = value + callback if value else ""
            fail(f"Object.{name}({args})", col, reason, 1, "TypeError")

    # IteratorClose retains the original stack and source locations.
    source = ("let i={[Symbol.iterator](){return this},next(){return {value:1}},return(){throw 0}};"
              "function f(){missing}Object.groupBy(i,f)")
    check(["--gc-stress", "--diagnostic-json", "--stats", "-p", source], code=1, stats={},
          error=record("ReferenceError", "name is not defined",
                       [("f", 97, 104, 1, 98), ("<script>", 119, 120, 1, 120)]))
    source = "function f(){eval('throw 42')}Object.groupBy([1],f)"
    check(["--gc-stress", "--diagnostic-json", "--stats", "-p", source], code=1, stats={},
          error=record("Uncaught", "42", [("<generated>", 0, 5, 1, 1), ("f", 17, 18, 1, 18),
                                          ("<script>", 44, 45, 1, 45)],
                       label="<eval:1>", sources=["<eval:1>", "<eval>", "<eval>"]))

    # Host limits abort execution without calling guest cleanup.
    cycle = ("let i={[Symbol.iterator](){return this},next(){return {value:1}},return(){console.log(1)}};"
             "Object.groupBy(i,()=>1)")
    check(["--gc-stress", "--stats", "--work-limit", "5001", "-p", cycle], code=6,
          error=b"<eval>:1:106: LimitError: work limit exceeded\n", stats={})
    fail("let i=256;function f(){if(i--===0)throw 42;Object.groupBy([1],f)}"
         "try{Object.groupBy([1],f)}catch(e){e}", 58, "call depth limit exceeded", 6, "LimitError")
