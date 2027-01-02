"""Destructuring binding/assignment patterns, rest exclusions and IteratorClose."""

from diagnostics import record


def check_destructuring(check, fail):
    # All 14 handoff probes for 05.08 (declarations, assignments, parameters, loops).
    handoff = (
        "let [a, , b = 40] = [2, 99, undefined]; a + b",
        "let [a = 10, b = 32] = [null, undefined]; a === null ? b + 10 : 0",
        "let [head, ...tail] = [10, 12, 20]; head + tail[0] + tail[1]",
        "let { a, b: c = 40 } = { a: 2 }; a + c",
        "let { a: { x = 40 }, b: [y] } = { a: {}, b: [2] }; x + y",
        "let k = 'v', { [k]: n } = { v: 42 }; n",
        "let s = Symbol('s'), { a, [s]: skip, ...rest } = { a: 1, [s]: 99, b: 40, c: 2 };"
        " !(s in rest) && !('a' in rest) ? rest.b + rest.c : 0",
        "let n = 0, o = { get a() { n++; return 40 }, get b() { n++; return 2 } };"
        " let { a, ...rest } = o; n === 2 ? a + rest.b : 0",
        "let a = 1, b = 2; ({ a, b } = { a: 40, b: 2 }); a + b",
        "let a = 40, b = 2; [a, b] = [b, a]; a === 2 && b === 40 ? a + b : 0",
        "let c = 0, i = { [Symbol.iterator]() { return this }, next() { return { value: 1, done: false } },"
        " return() { c = 1; return {} } }; let [x] = i; c === 1 && x === 1 ? 42 : 0",
        "let c = 0, i = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { c = 1; return {} } }; try { let [x = (() => { throw 42 })()] = i }"
        " catch (e) { e === 42 && c === 1 ? 42 : 0 }",
        "function f([a, b = 20], { x = 22 } = {}) { return a + b + x } f([0])",
        "let s = 0; for (const [k, v] of [['a', 40], ['b', 2]]) s += v; s",
    )
    cases = (
        *handoff,
        # Nested defaults: undefined triggers default, null does not.
        "let { a = 10, b = 32 } = { a: null, b: undefined }; a === null ? b + 10 : 0",
        "let { a: { b = 40 } = { b: 99 }, c: [d = 2] = [99] } = { a: {}, c: [] }; b + d",
        "let { a: { b = 42 } = {} } = {}; b",
        "let [[a = 40] = [99], [b = 2] = []] = [[], undefined]; a + b",
        "let a = 99, b = 99; ({ a = 10, b = 32 } = { a: null, b: undefined }); a === null ? b + 10 : 0",
        # Elisions do not read .value and trailing commas do not step extra.
        "let reads = 0, step = 0, i = { [Symbol.iterator]() { return this },"
        " next() { step++; return { done: step > 2, get value() { reads++; return step * 21 } } } };"
        " let [, x] = i; reads === 1 && x === 42 ? 42 : 0",
        "let s = 0, i = { [Symbol.iterator]() { return this }, next() { s++; return { value: 42, done: false } } };"
        " let [a,] = i; s === 1 ? a : 0",
        "let s = 0, i = { [Symbol.iterator]() { return this }, next() { s++; return { value: s, done: false } } };"
        " let [a,,] = i; s === 2 && a === 1 ? 42 : 0",
        "let s = 0, i = { [Symbol.iterator]() { return this }, next() { s++; return { value: 42, done: false } } };"
        " let a; [a,] = i; s === 1 ? a : 0",
        "let s = 0, i = { [Symbol.iterator]() { return this }, next() { s++; return { value: s, done: false } } };"
        " let a; [a,,] = i; s === 2 && a === 1 ? 42 : 0",
        # Evaluation order: array assignment (iter -> target -> next -> done -> value -> default -> set -> return).
        "let log = '', iter = { [Symbol.iterator]() { log += 'I'; return this },"
        " next() { log += 'N'; return { get done() { log += 'D'; return false },"
        " get value() { log += 'V'; return undefined } } },"
        " return() { log += 'R'; return {} } };"
        " let o = { set p(v) { log += 'S' + v } }, t = () => (log += 'T', 'p'), d = () => (log += 'F', 42);"
        " let r = ([o[t()] = d()] = iter); r === iter && log === 'ITNDVFS42R' ? 42 : 0",
        # Evaluation order: object assignment (key -> target -> get -> default -> set).
        "let log = '', k = () => (log += 'K', 'a'), t = () => (log += 'T', 'p'), d = () => (log += 'F', 42);"
        " let o = { set p(v) { log += 'S' + v } }, src = { get a() { log += 'G'; return undefined } };"
        " let r = ({ [k()]: o[t()] = d() } = src); r === src && log === 'KTGF' + 'S42' ? 42 : 0",
        # Key conversion (ToPrimitive with hint 'string'), numeric/BigInt/string keys, rest exclusions.
        "let h = '', k = { [Symbol.toPrimitive](hint) { h = hint; return 'a' } };"
        " let { [k]: x, ...r } = { a: 40, b: 2 }; h === 'string' && !('a' in r) ? x + r.b : 0",
        "let { 0: a, 1n: b, '2': c, ...r } = [10, 12, 20, 99];"
        " Object.keys(r).length === 1 && r[3] === 99 ? a + b + c : 0",
        "let { 0: a, ...r } = 'abc'; a === 'a' && !('0' in r) && r[1] === 'b' && r[2] === 'c' ? 42 : 0",
        "let s1 = Symbol('a'), s2 = Symbol('b'), g = 0;"
        " let src = { get x() { g++; return 10 }, get [s1]() { g += 100; return 12 }, [s2]: 15, y: 5 };"
        " let { x: a, x: b, [s1]: c, ...r } = src;"
        " g === 102 && !('x' in r) && !(s1 in r) ? a + b + c + r[s2] + r.y - 10 : 0",
        "let o = { get a() { delete this.b; this.d = 40; return 2 }, b: 99, c: 0 };"
        " let { a, ...r } = o; !('b' in r) && r.c === 0 ? a + r.d : 0",
        # Primitive object destructuring preserves unboxed strict getter receiver.
        "'use strict'; let seen, np = Object.getPrototypeOf(0);"
        " Object.defineProperty(np, 'p', { configurable: true, get() { seen = typeof this; return this + 2 } });"
        " let { p, ...r } = 40; delete np.p; seen === 'number' && Object.keys(r).length === 0 ? p : 0",
        # Array rest patterns, exhausted rest, surrogate pairs, arguments objects.
        "let [...[a, b = 40]] = [2]; a + b",
        "let [a, b, ...r] = [42]; Array.isArray(r) && r.length === 0 && b === undefined ? a : 0",
        "let [a, b, ...r] = '🌍x!y'; a === '🌍' && b === 'x' && r.length === 2 && r[0] === '!' && r[1] === 'y' ? 42 : 0",
        "function f(a, b) { let [x, ...y] = arguments; let { 0: z, ...r } = arguments;"
        " return x === z && !('0' in r) ? y[0] + r[1] : 0 } f(1, 21)",
        # Empty patterns still perform RequireObjectCoercible / GetIterator + IteratorClose.
        "let c = 0, i = { [Symbol.iterator]() { return this }, next() { return { value: 1, done: false } },"
        " return() { c = 1; return {} } }; let [] = i; let {} = 1; c === 1 ? 42 : 0",
        # Nested IteratorClose order, return error suppression, normal return TypeError, step throws do not close.
        "let log = ''; function mk(name, vals) { let k = 0; return { [Symbol.iterator]() { return this },"
        " next() { return k < vals.length ? { value: vals[k++], done: false } : { done: true } },"
        " return() { log += name; return {} } } }"
        " let inner = mk('I', [undefined, 2]), outer = mk('O', [inner, 99]), got = 0;"
        " try { let [[x = (() => { throw 42 })()]] = outer } catch (e) { got = e }"
        " log === 'IO' ? got : 0",
        "let i = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { throw 99 } }; try { let [x = (() => { throw 42 })()] = i } catch (e) { e }",
        "let i = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " get return() { throw 99 } }; try { let [x = (() => { throw 42 })()] = i } catch (e) { e }",
        "let mk = () => ({ [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } }, return: 123 });"
        " let a = 0, b = 0; try { let [x = (() => { throw 40 })()] = mk() } catch (e) { a = e }"
        " try { let [x] = mk() } catch { b = 2 } a + b",
        "let mk = () => ({ [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } }, return() { return 5 } });"
        " let a = 0, b = 0; try { let [x = (() => { throw 40 })()] = mk() } catch (e) { a = e }"
        " try { let [x] = mk() } catch { b = 2 } a + b",
        "let closed = 0; for (let m of [0, 1, 2]) { let i = { [Symbol.iterator]() { return this },"
        " next() { if (m === 0) throw 1; return { get done() { if (m === 1) throw 2; return false },"
        " get value() { if (m === 2) throw 3; return 1 } } }, return() { closed++; return {} } };"
        " try { let [x] = i } catch {} } closed === 0 ? 42 : 0",
        "let log = '', inner = { [Symbol.iterator]() { return this }, next() { return { value: 1, done: false } },"
        " return() { log += 'I'; throw 42 } },"
        " outer = { [Symbol.iterator]() { return this }, next() { return { value: inner, done: false } },"
        " return() { log += 'O'; return {} } }, got = 0;"
        " try { let [[x]] = outer } catch (e) { got = e } log === 'IO' ? got : 0",
        # Nesting with Object.fromEntries, for...of, object rest throwing inside array destructuring, bound methods.
        "let log = '', inner = { [Symbol.iterator]() { return this }, next() { return { value: 9, done: false } },"
        " return() { log += 'I'; return {} } }, outer = { [Symbol.iterator]() { return this },"
        " next() { return { value: undefined, done: false } }, return() { log += 'O'; return {} } };"
        " try { let [x = Object.fromEntries(inner)] = outer } catch {} log === 'IO' ? 42 : 0",
        "let log = '', inner = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { log += 'I'; return {} } }, outer = { [Symbol.iterator]() { return this },"
        " next() { return { value: inner, done: false } }, return() { log += 'O'; return {} } }, got = 0;"
        " try { for (let item of outer) { let [x = (() => { throw 42 })()] = item } } catch (e) { got = e }"
        " log === 'IO' ? got : 0",
        "let c = 0, src = { a: 1, get b() { throw 42 } }, i = { [Symbol.iterator]() { return this },"
        " next() { return { value: src, done: false } }, return() { c = 1; return {} } }, got = 0;"
        " try { let [{ a, ...r }] = i } catch (e) { got = e } c === 1 ? got : 0",
        "let c = 0; function nx(v) { return { value: v, done: false } } function rt(k) { c += k; return {} }"
        " let i = { [Symbol.iterator]() { return this }, next: nx.bind(null, 42), return: rt.bind(null, 1) };"
        " let [x] = i; c === 1 ? x : 0",
        # Function name inference in destructuring defaults.
        "let { a = () => 1, b: c = function() {} } = {}; let [d = () => 2] = []; let e, f;"
        " ({ e = () => 3 } = {}); ([(f) = () => 4] = []);"
        " a.name === 'a' && c.name === 'c' && d.name === 'd' && e.name === 'e' && f.name === '' ? 42 : 0",
        # Cover grammar: duplicate __proto__, nested assignment defaults, chained assignment, RHS value, array.length target.
        "let a, b, y, r; ({ __proto__: a, __proto__: b, x: { y = 10 } = {}, ...r } = { __proto__: null, x: undefined, z: 32 });"
        " a === undefined && b === undefined && !('x' in r) && !Object.hasOwn(r, '__proto__') ? y + r.z : 0",
        "let p = { m: 40 }, a, b, r; ({ __proto__: a, __proto__: b, ...r } = { __proto__: p, z: 2 });"
        " a === p && b === p && !Object.hasOwn(r, '__proto__') ? a.m + r.z : 0",
        "let u, v; let { [([u] = ['k'], u)]: { a = ({ b: v } = { b: 40 }, v) } = {}, ...r } = { k: {}, m: 2 };"
        " u === 'k' && v === 40 && !('k' in r) ? a + r.m : 0",
        "let a, b; let r1 = ({ a } = 40); let r2 = ([b] = '2'); r1 + (+r2) === 42 && b === '2' ? 42 : 0",
        "let a = [42, 1, 2]; [a.length] = [{ valueOf() { return 1 } }]; a.length === 1 && !(1 in a) ? a[0] : 0",
        # var hoisting, duplicate names in var pattern, globalThis publication, TDZ, const assignment, for-init closures, eval, with.
        "var { a: x, b: x } = { a: 1, b: 42 }; x === 42 && globalThis.x === 42 ? 42 : 0",
        "let ok = 0; try { let [a = b, b = 1] = [] } catch { ok += 20 } try { let [c = c] = [] } catch { ok += 22 } ok",
        "const a = 40; let ok = 0; try { [a] = [99] } catch { ok = 2 } a + ok",
        "let fns = []; for (let [a, b] = [1, 10]; a <= 3; a++, b += 10) fns[fns.length] = () => a + b;"
        " fns[0]() + fns[1]() + fns[2]() - 24",
        "let { a = 40, b = eval('a + 2') } = {}; b",
        "let x = 0; function f(a = ([x = 40] = [])) { return x + 2 } f()",
        "let a = [0, 0]; a.x = 1; with (a) { [x] = [42] } a.x",
        "let { constructor: C } = {}; let { constructor: F } = C; F('return 42')()",
        "let ran = 0; try { let { [ran++]: x } = null } catch {} try { let {} = undefined } catch {}"
        " try { let { ...r } = null } catch {} try { ({ a: ({ set x(v) { ran++ } }).x } = undefined) } catch {}"
        " ran === 0 ? 42 : 0",
        # Slice 2: Function, arrow, method, setter, and Function() pattern parameters.
        "(([a, b = 20], { x = 22 } = {}) => a + b + x)([0])",
        "let f = ([a, b]) => a + b; f.length === 1 ? f([20, 22]) : 0",
        "let f = ([a = 1], b) => a + b; f.length === 2 ? f([], 41) : 0",
        "let f = (x, ...[a, b = 10]) => x + a + b; f.length === 1 ? f(12, 20) : 0",
        "let f = (...[a = 20, b = 22]) => a + b; f.length === 0 ? f() : 0",
        "let f = ({}, [], x) => x; f.length === 3 ? f({}, [], 42) : 0",
        "let f = ({ [(() => 'k')()]: v }) => v; f.length === 1 ? f({ k: 42 }) : 0",
        "let o = { m([a, b = 10], { c = 12 } = {}) { return a + b + c } }; o.m.length === 1 ? o.m([20]) : 0",
        "let got = 0, o = { set p([a, b = 22]) { got = a + b } }; o.p = [20]; got",
        "let f = Function('[a, b = 20]', '{ x = 22 } = {}', 'return a + b + x'); f.length === 1 ? f([0]) : 0",
        "let f = Function('...[{ a = 20, b = 22 }]', 'return a + b'); f.length === 0 ? f({}) : 0",
        "function f([a], b = a + 2) { return a + b } f([20])",
        "function f([a = 10, b = a + 22]) { return a + b } f([])",
        "function f([a = 1]) { var a; return a } f([42])",
        "function f([a]) { var a; return a } f([42])",
        "function f([a]) { function a() { return 42 } return a() } f([1])",
        "function f(a, [b]) { function a() { return 40 } return a() + b } f(1, [2])",
        "function f([a]) { var b = a; function a() { return 42 } return b() } f([1])",
        "function f([a]) { return g(); function g() { return a } } f([42])",
        "function f([a = 1], g = () => a) { function a() { return 41 } return g() + a() } f([])",
        "function f([a = 1], g = () => a) { var a = 40; return g() + a } f([2])",
        "function f([arguments]) { return arguments } f([42])",
        "function f([a = arguments[1]], b) { return a + b } f([undefined], 21)",
        "function f([a]) { var arguments; return arguments[0][0] + a } f([21])",
        "function f([a = 1]) { var arguments; return arguments.length + a } f([41])",
        "function f([a]) { eval('var a = 42'); return a } f([1])",
        "function f([a = 1]) { eval('var a = 42'); return a } f([10])",
        "function f([a = 1], b = eval('a + 41')) { return b } f([])",
        "function f([a = 1], g = () => a) { eval('var a = 40'); return g() + a } f([2])",
        "function f([a = 1], b = eval('var a = 2')) { return a } try { f([10]); 0 } catch { 42 }",
        "function f([a = new.target === f]) { this.v = a ? 42 : 0 } (new f([])).v",
        "let f = function g([a = g.length]) { return a * 42 }; f([])",
        "'use strict'; const loop = ([n, acc]) => n === 0 ? acc : loop([n - 1, acc + 1]); loop([400, 0]) - 358",
        "let c = 0, i = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { c = 1; return {} } }; function f([a = (() => { throw 41 })()]) {}"
        " let got = 0; try { f(i) } catch (e) { got = e } got + c",
        "let f = ([a, b]) => a + b; Reflect.apply(f, null, [[20, 22]])",
        "function C([a, b = 22]) { this.v = a + b } Reflect.construct(C, [[20]]).v",
        "let s = Symbol('k'); function f({ [s]: a, ...r }) { return (s in r) ? 0 : a + r.b } f({ [s]: 20, b: 22 })",
        "const f = ([{ a: [b, { c = 12 }] = [10, {}] } = {}, ...r]) => b + c + r[0]; f([undefined, 20])",
        # Slice 2: catch (BindingPattern) with scope separation, defaults, rest, finally, and IteratorClose.
        "try { throw { a: 20, b: 22 } } catch ({ a, b }) { a + b }",
        "try { throw [10, undefined] } catch ([a, b = 32]) { a + b }",
        "try { throw { a: 1, b: 20, c: 22 } } catch ({ a, ...r }) { 'a' in r ? 0 : r.b + r.c }",
        "let y = 40; try { throw { a: undefined } } catch ({ a = y }) { let y = 2; a + y }",
        "var x = 1; try { throw { a: 42 } } catch ({ a }) { var x = a } x",
        "let n = 0; try { try { throw null } catch ({}) { n += 1 } finally { n += 40 } } catch { n += 2 } n",
        "try { throw { a: 1 } } catch ({ a }) { try { eval('var a = 2'); 0 } catch { 42 } }",
        "let fn; try { throw { a: 40 } } catch ({ a, b = () => a }) { function g() { return b() + 2 } fn = g } fn()",
        "let c = 0, i = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { c = 1; return {} } }; try { try { throw i } catch ([a = (() => { throw 41 })()]) {} }"
        " catch (e) { e + c }",
        "let r = 0; outer: for (let i = 0; i < 3; i++) { try { throw [42] } catch ([x]) { r = x; break outer } } r",
        "eval('try { throw { a: 42 } } catch ({ a }) {}') === undefined ? 42 : 0",
        # Slice 2: for...of and for...in pattern heads, per-iteration closures, TDZ, empty patterns, nested IteratorClose.
        "let t = 0; for (let { v = 10 } of [{ v: 12 }, {}, { v: 20 }]) t += v; t",
        "let t = 0; for (var [a, b] of [[10, 12], [5, 15]]) t += a + b; t === 42 && a === 5 && b === 15 ? 42 : 0",
        "let a = 0, b = 0, t = 0; for ([a, b] of [[10, 12], [5, 15]]) t += a + b; t === 42 && a === 5 && b === 15 ? 42 : 0",
        "let o = {}, t = 0; for ({ x: o.v } of [{ x: 20 }, { x: 22 }]) t += o.v; t",
        "let fs = []; for (let [a, b] of [[10, 11], [10, 11]]) fs[fs.length] = () => a + b; fs[0]() + fs[1]()",
        "let t = 0; for (let {} of [{}, {}]) t += 21; t",
        "let t = 0; for (const [] of [[], []]) t += 21; t",
        "let a = 1; try { for (let [a] of (a, [[1]])) {} 0 } catch { 42 }",
        "let out = ''; for (let [a, b] in { ab: 1, cd: 2 }) out += a + b; out === 'abcd' ? 42 : 0",
        "let out = ''; for (const { 0: a, 1: b = 'z' } in { x: 1, yq: 2 }) out += a + b; out === 'xzyq' ? 42 : 0",
        "let a, b, out = ''; for ([a, b] in { pq: 1 }) out += a + b; out === 'pq' && a === 'p' && b === 'q' ? 42 : 0",
        "var a, b; for (var [a, b] in { rs: 1 }) {} a === 'r' && b === 's' ? 42 : 0",
        "let t = 0; for (let {} in { a: 1, b: 2 }) t += 21; t",
        "let log = '', inner = { [Symbol.iterator]() { return this }, next() { return { value: undefined, done: false } },"
        " return() { log += 'I'; return {} } }, outer = { [Symbol.iterator]() { return this },"
        " next() { return { value: inner, done: false } }, return() { log += 'O'; return {} } }, got = 0;"
        " try { for (let [a = (() => { throw 42 })()] of outer) {} } catch (e) { got = e } log === 'IO' ? got : 0",
        "let c = 0, outer = { [Symbol.iterator]() { return this }, next() { return { value: null, done: false } },"
        " return() { c = 1; return {} } }; try { for (let {} of outer) {} } catch {} c === 1 ? 42 : 0",
        "let t = 0; for (let [a, b] of [[10, 1], [99, 2], [20, 11]]) { if (a === 99) continue; t += a + b } t",
        "let a = [1, 2]; with (a) { for (var [length] of [[42]]) {} } a.length",
        "let a = [1, 2]; with (a) { for ([length] of [[42]]) {} } a.length",
    )
    for source in cases:
        for flags in ([], ["--gc-stress"]):
            check(["--stats", *flags, "-p", source], b"42\n", stats={})

    # Syntax acceptance (--check) for full binding/assignment/arrow/catch/loop pattern grammar.
    for source in (
        "let {} = o;",
        "let [] = a;",
        "let { a = 1, b: { c = 2 } = {}, 'd': e, 0: f, 1n: g, [h]: i = 3, ...r } = o;",
        "let [, , a = 1, , ...[b, { c }]] = xs;",
        "var { a, a } = o;",
        "({ a = 1, b: o.x = 2, c: (x) = 3, __proto__: p, __proto__: q, ...o.r } = src);",
        "([a, , o[0] = 1, ...[b, o.c]] = xs);",
        "({ a: ({ b } = o) });",
        "({ [{ a = 1 } = {}]: b } = {});",
        "let f = ({ a = 1 }, [b, ...[c]]) => a + b + c;",
        "let f = ({ a: { b = 1 } = {} } = {}) => b;",
        "function f({ a = 1 }, [b, , c = 2], ...[d]) { return a; }",
        "({ m({ a }, [b]) { return a + b; }, set s({ x }) {} });",
        "try {} catch ({ a, b: [c = 1] }) {}",
        "for (let [k, v] of xs) {}",
        "for (const { a, ...r } of xs) {}",
        "for (var [a] in o) {}",
        "for ([a, b] of xs) {}",
        "for ({ a = 1 } of xs) {}",
        "for ([o.x] in o) {}",
    ):
        check(["--check", "-"], data=source.encode())

    # Invalid destructuring syntax & cover-grammar rejections.
    for source, col, reason in (
        ("let {a};", 5, "missing initializer in destructuring declaration"),
        ("let [a];", 5, "missing initializer in destructuring declaration"),
        ("var {a};", 5, "missing initializer in destructuring declaration"),
        ("const [a];", 7, "missing initializer in destructuring declaration"),
        ("let {a, a} = o;", 9, "duplicate binding"),
        ("let [a, a] = xs;", 9, "duplicate binding"),
        ("const {a, b: [a]} = o;", 15, "duplicate binding"),
        ("let {a} = o; var a;", 18, "duplicate binding"),
        ("let {let} = o;", 6, "invalid binding identifier"),
        ("let {...a,} = o;", 10, "rest property must be last"),
        ("let {...a = 1} = o;", 11, "rest property cannot have a default"),
        ("let {...{a}} = o;", 9, "expected binding identifier"),
        ("let [...a,] = xs;", 10, "rest element must be last"),
        ("let [...a = 1] = xs;", 11, "rest element cannot have a default"),
        ("({a = 1});", 5, "invalid shorthand initializer"),
        ("({a: {b = 1}});", 9, "invalid shorthand initializer"),
        ("({a = {b = 1}} = o);", 10, "invalid shorthand initializer"),
        ("({[{a = 1}]: b} = {});", 7, "invalid shorthand initializer"),
        ("({__proto__: 1, __proto__: 2});", 17, "duplicate __proto__ property"),
        ("({...a,} = o);", 3, "rest property must be last"),
        ("({...a = 1} = o);", 8, "rest property cannot have a default"),
        ("({...{a}} = o);", 6, "invalid assignment target"),
        ("([...a,] = xs);", 3, "rest element must be last"),
        ("([...a = 1] = xs);", 8, "rest element cannot have a default"),
        ("([1] = xs);", 3, "invalid assignment target"),
        ("({a: 1} = o);", 6, "invalid assignment target"),
        ("({m(){}} = o);", 3, "invalid assignment pattern"),
        ("([a]) = xs;", 7, "invalid assignment target"),
        ("({a}) = o;", 7, "invalid assignment target"),
        ("({a} += o);", 6, "invalid assignment target"),
        ("([a] &&= xs);", 6, "invalid assignment target"),
        ("'use strict'; let {eval} = o;", 20, "invalid binding in strict mode"),
        ("'use strict'; ({arguments} = o);", 17, "restricted target in strict mode"),
        ("function f([a]) { 'use strict'; }", 19, "strict directive with non-simple parameters"),
        ("([a]) => { 'use strict'; };", 12, "strict directive with non-simple parameters"),
        ("function f([a, a]) {}", 16, "duplicate binding"),
        ("([o.x]) => 0;", 4, "invalid binding pattern"),
        ("([(a)]) => 0;", 3, "invalid binding pattern"),
        ("try {} catch ({a}) { let a; }", 26, "duplicate binding"),
        ("try {} catch ({a}) { var a; }", 26, "duplicate binding"),
        ("for (let [a] of xs) { var a; }", 27, "duplicate binding"),
        ("for (let [a] = [1] of xs) {}", 20, "expected one uninitialized loop binding"),
    ):
        fail(source, col, reason)

    # Runtime TypeErrors, ReferenceErrors, SyntaxErrors & JSON diagnostic stack traces.
    for source, col, reason, kind in (
        ("let {} = null", 5, "cannot destructure null or undefined", "TypeError"),
        ("let {a} = undefined", 5, "cannot destructure null or undefined", "TypeError"),
        ("let [] = null", 5, "value is not iterable", "TypeError"),
        ("let [a] = 42", 5, "value is not iterable", "TypeError"),
        ("let [a] = {[Symbol.iterator](){return 1}}", 5, "iterator is not an object", "TypeError"),
        ("let [a] = {[Symbol.iterator](){return {next:0}}}", 6, "iterator next is not callable", "TypeError"),
        ("let [a] = {[Symbol.iterator](){return {next(){return 0}}}}", 6, "iterator result is not an object", "TypeError"),
        ("let [a] = {[Symbol.iterator](){return {next(){return {done:false}},return:1}}}", 5, "iterator return is not callable", "TypeError"),
        ("let [a] = {[Symbol.iterator](){return {next(){return {done:false}},return(){return 1}}}}", 5, "iterator result is not an object", "TypeError"),
        ("function f([a]) { return a } f(undefined)", 12, "value is not iterable", "TypeError"),
        ("function f({a}) { return a } f(null)", 12, "cannot destructure null or undefined", "TypeError"),
        ("function f([a = b, b]) { return a } f([undefined, 1])", 17, "cannot access binding before initialization", "ReferenceError"),
        ("try { throw undefined } catch ([a]) {}", 32, "value is not iterable", "TypeError"),
        ("try { throw null } catch ({a}) {}", 27, "cannot destructure null or undefined", "TypeError"),
        ("for (let [a] of [undefined]) {}", 10, "value is not iterable", "TypeError"),
        ("for (let {a} of [null]) {}", 10, "cannot destructure null or undefined", "TypeError"),
        ("for (const [a] of [[1]]) { a = 2 }", 30, "assignment to constant binding", "TypeError"),
        ("let a = 1; for (let [a] of (a, [[1]])) {}", 29, "cannot access binding before initialization", "ReferenceError"),
    ):
        fail(source, col, reason, 1, kind)

    for source in (
        "function f([a = 1], b = eval('var a = 2')) { return a } f([])",
        "try { throw [1] } catch ([a]) { eval('var a = 2') }",
    ):
        check(["-p", source], code=1,
              error=b"<eval:1>:1:5: SyntaxError: eval declaration conflicts with lexical binding\n")

    # Structured stack trace preserved across IteratorClose even when return() throws.
    src = ("function bad(){throw 42}"
           "let i={[Symbol.iterator](){return this},next(){return {value:undefined,done:false}},"
           "return(){throw 99}};function run(){let [x=bad()]=i}run()")
    check(["--diagnostic-json", "--gc-stress", "-p", src], code=1,
          error=record("Uncaught", "42", [
              ("bad", src.index("throw 42"), src.index("throw 42") + 5, 1, src.index("throw 42") + 1),
              ("run", src.rindex("bad()") + 3, src.rindex("bad()") + 4, 1, src.rindex("bad()") + 4),
              ("<script>", src.rindex("run()") + 3, src.rindex("run()") + 4, 1, src.rindex("run()") + 4),
          ]))

    # Structured stack trace across parameter default throw and catch pattern throw.
    psrc = "function boom(){throw 7}function target([x=boom()]){}target([undefined])"
    check(["--diagnostic-json", "--gc-stress", "-p", psrc], code=1,
          error=record("Uncaught", "7", [
              ("boom", psrc.index("throw 7"), psrc.index("throw 7") + 5, 1, psrc.index("throw 7") + 1),
              ("target", psrc.rindex("boom()") + 4, psrc.rindex("boom()") + 5, 1, psrc.rindex("boom()") + 5),
              ("<script>", psrc.rindex("target(") + 6, psrc.rindex("target(") + 7, 1, psrc.rindex("target(") + 7),
          ]))

    # Endless iterator in array rest stops cleanly at work limit.
    endless = "let i={[Symbol.iterator](){return this},next(){return {value:1,done:false}}};let [...r]=i"
    for flags in ([], ["--gc-stress"]):
        check(["--work-limit", "4096", "--stats", *flags, "-p", endless], code=6, stats={},
              error=f"<eval>:1:{endless.index('...') + 1}: LimitError: work limit exceeded\n".encode())

    # Pattern nesting limit enforced cleanly.
    check(["--check", "-"], data=("let " + "[" * 128 + "x" + "]" * 128 + "=0;").encode())
    fail("let " + "[" * 129 + "x" + "]" * 129 + "=0;", 133, "expression nesting exceeds 128", 6, "LimitError")
