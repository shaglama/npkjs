"""Boxed primitives, internal slots and explicit numeric conversion."""


def check_boxing(check, fail):
    for source, expected in (
        ("Object(41)+1", "42"),
        ("let b=new Object(false);b.valueOf()===false&&b!==Object(false)&&Object(b)===b", "true"),
        ("Object(40n)+2n", "42n"),
        ("let n=Object(3);n.x=2;n.x=4;delete n.x;n.valueOf()", "3"),
        ("let n=Object(3);n.f=Object(false).valueOf;try{n.f()}catch{42}", "42"),
        ("typeof Object(1)==='object'&&Object(1)!==Object(1)&&!!Object(false)", "true"),
        ("let a=Object(1);a.x=41;new Object(a)===a&&Object(a).x+a===42", "true"),
        ("Object(null)!==Object(undefined)&&Object().constructor===Object", "true"),
        ("Object(0)==false&&Object(true)==1&&Object(1n)==1&&Object(1n)!==1n", "true"),
        ("let n=Object(NaN);n===n&&n.valueOf()!==n.valueOf()&&n.toString()==='NaN'", "true"),
        ("1/Object(-0).valueOf()", "-Infinity"),
        ("Object(-0).toString()", "0"),
        ("let n=Object(-0);n.valueOf=()=>41;let a=n+1;delete n.valueOf;a===42&&1/n===-Infinity", "true"),
        ("let n=Object(1);n.valueOf=()=>n;n.toString=()=> '42';+n", "42"),
        ("let a=Object(),k=Object(42n);a[k]=41;a[42]+1", "42"),
        ("function f(...a){let n=Object(1);return (a.length=n)===n&&a.length===1}f(1,2)", "true"),
        ("let a=Object(41n);a.self=a;a.f=()=>1;delete a.self;delete a.f;a+1n", "42n"),
        ("let a=Object(20n+21n);a.x=1;eval('a.x=42');a.valueOf()+1n", "42n"),
        ("let a=Object(41);a.read=Object(0).valueOf;a.read()+1", "42"),
        ("let a=Object(41);a.read=Object.prototype.valueOf;a.read()===a", "true"),
        ("let n=Object(1).constructor;n.prototype.valueOf()===0&&new n(42).valueOf()===42", "true"),
        ("let b=Object(true).constructor;!b.prototype.valueOf()&&b(Object(false))&&!new b(0).valueOf()", "true"),
        ("let b=Object(true);b.toString.length===0&&b.toString(2n)==='true'", "true"),
        ("let n=Object(1);n.toString.length===1&&n.valueOf.name==='valueOf'&&n.constructor.name==='Number'", "true"),
        ("let B=Object(0n).constructor;B.name==='BigInt'&&B.length===1&&B.prototype.constructor===B", "true"),
        ("let N=Object(1).constructor;N()===0&&N(undefined)!==N(undefined)&&N('42')===42", "true"),
        ("let N=Object(0).constructor,k=Object();k.valueOf=()=>41;new N(k)+1", "42"),
        ("let b=Object(false),x=Object();x.valueOf=()=>missing;b.constructor(x)", "true"),
        ("let n=Object(0);n.constructor.prototype.x=42;Object(3).x", "42"),
        ("let a=Object(42);delete a.constructor.prototype.valueOf;''+a", "42"),
        ("let x=Object(42);x.constructor.prototype.valueOf=()=>1;Object(41)+x", "2"),
        ("let x=Object(42);x.toString(16.9)", "2a"),
        ("Object(255).toString(Object(16))", "ff"),
        ("Object(2n).toString.length===0&&Object(2).toString.length===1", "true"),
        ("let k=Object();k.valueOf=()=>undefined;try{Object(1n).toString(k)}catch{42}", "42"),
        ("Object(42).toString(undefined)", "42"),
        ("Object(-42n).toString('2')", "-101010"),
        ("Object(0.5).toString(2)", "0.1"),
        ("let a=Object(255),k=Object(),log='';k.valueOf=()=>{log+='r';return eval('16')};"
         "a.toString(k,(log+='a',a.toString=0))+log", "ffar"),
        ("let a=Object(1),k=Object();a.f=Object(0n).toString;k.valueOf=()=>{throw 7};"
         "try{a.f(k)}catch(e){e===7?0:42}", "42"),
        ("let k=Object();k.valueOf=()=>{throw 42};try{Object(0).constructor(k)}catch(e){e}", "42"),
        ("let k=Object();k.valueOf=()=>{throw 42};try{Object(0n).toString(k)}catch(e){e}", "42"),
        ("'use strict';let n=Object(0),k=Object();k.valueOf=()=>Function('');k.toString=()=>42;"
         "function f(){return n.constructor(k)}f()", "42"),
        ("let B=Object(0n).constructor;B(-0)===0n&&B(true)===1n&&B('0x2a')===42n", "true"),
        ("Object(0n).constructor(1.7976931348623157e308)===2n**1024n-2n**971n", "true"),
        ("let N=Object(1).constructor;N(9007199254740993n)===9007199254740992"
         "&&N(-9007199254740995n)===-9007199254740996", "true"),
        ("let N=Object(0).constructor,h=2n**1024n-2n**970n;"
         "N(h)===Infinity&&N(h-1n)===1.7976931348623157e308&&N(-h)===-Infinity", "true"),
        ("let n=0;try{new (Object(0n).constructor)((n++,Object(1)))}catch{n}", "1"),
        ("let a=Object(42);a.x=1;console.log(a);a", "[Object]\n[Object]"),
    ):
        for flags in ([], ["--gc-stress"]):
            check([*flags, "--stats", "-p", source], (expected + "\n").encode(), stats={})

    for value, tag in (("true", "Boolean"), ("-0", "Number"), ("42n", "BigInt")):
        for suffix in ("", ".constructor.prototype"):
            source = f"let x=Object({value}){suffix};x.tag=Object.prototype.toString;x.tag()"
            check(["--gc-stress", "-p", source], f"[object {tag}]\n".encode())

    for prefix, args, category, message in (
        ("let k=Object();k.valueOf=()=>undefined;Object(1).toString", "(k)", "RangeError", "radix must be between 2 and 36"),
        ("Object(1).toString", "(1)", "RangeError", "radix must be between 2 and 36"),
        ("Object(1n).toString", "(37)", "RangeError", "radix must be between 2 and 36"),
        ("Object(1).toString", "(2n)", "TypeError", "cannot convert value to Number"),
        ("Object(0n).constructor", "()", "TypeError", "cannot convert value to BigInt"),
        ("Object(0n).constructor", "('1.2')", "SyntaxError", "invalid BigInt string"),
        ("Object(0n).constructor", "(Infinity)", "RangeError", "BigInt requires an integer"),
        ("Object(0n).constructor", "(0.5)", "RangeError", "BigInt requires an integer"),
        ("let f=Object(1).valueOf;f", "()", "TypeError", "incompatible primitive receiver"),
        ("Object(1n).constructor.prototype.valueOf", "()", "TypeError", "incompatible primitive receiver"),
        ("let x=Object(true);x.f=Object(1).toString;x.f", "(1)", "TypeError", "incompatible primitive receiver"),
    ):
        fail(prefix + args, len(prefix) + 1, message, 1, category)
