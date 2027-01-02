"""Optional, unscored execution of the object and function handoff cases."""

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from corpus import HERE, MANIFEST, MODES, REVISION, digest, read_sources
from execute_adapter import Adapter
from runner import harness, run_variant


# Select the same cases as the individual checkpoints in verification.md.
# Keep the paths independent of engine results and helper availability.
GROUPS = {
    "arguments": ("language/arguments-object/",),
    "apply": ("built-ins/Function/prototype/apply/",),
    "bind": ("built-ins/Function/prototype/bind/",),
    "call": ("built-ins/Function/prototype/call/",),
    "create": ("built-ins/Object/create/",),
    "bulk": ("built-ins/Object/getOwnPropertyDescriptors/",),
    "define-properties": ("built-ins/Object/defineProperties/",),
    "object-define": ("built-ins/Object/defineProperty/",),
    "object-freeze": ("built-ins/Object/freeze/",),
    "object-isExtensible": ("built-ins/Object/isExtensible/",),
    "object-isFrozen": ("built-ins/Object/isFrozen/",),
    "object-isSealed": ("built-ins/Object/isSealed/",),
    "object-preventExtensions": ("built-ins/Object/preventExtensions/",),
    "object-seal": ("built-ins/Object/seal/",),
    "object-fromEntries": ("built-ins/Object/fromEntries/",),
    "object-groupBy": ("built-ins/Object/groupBy/",),
    "reflect-apply": ("built-ins/Reflect/apply/",),
    "reflect-construct": ("built-ins/Reflect/construct/",),
    "reflect-isExtensible": ("built-ins/Reflect/isExtensible/",),
    "reflect-preventExtensions": ("built-ins/Reflect/preventExtensions/",),
    "object-assign": ("built-ins/Object/assign/",),
    "object-getOwnPropertyNames": ("built-ins/Object/getOwnPropertyNames/",),
    "object-getOwnPropertySymbols": ("built-ins/Object/getOwnPropertySymbols/",),
    "object-keys": ("built-ins/Object/keys/",),
    "object-values": ("built-ins/Object/values/",),
    "object-entries": ("built-ins/Object/entries/",),
    "reflect-ownKeys": ("built-ins/Reflect/ownKeys/",),
    "reflect-deleteProperty": ("built-ins/Reflect/deleteProperty/",),
    "reflect-get": ("built-ins/Reflect/get/",),
    "reflect-has": ("built-ins/Reflect/has/",),
    "reflect-set": ("built-ins/Reflect/set/",),
    "reflect-define": ("built-ins/Reflect/defineProperty/",),
    "object-descriptor": ("built-ins/Object/getOwnPropertyDescriptor/",),
    "reflect-descriptor": ("built-ins/Reflect/getOwnPropertyDescriptor/",),
    "object-change": ("built-ins/Object/setPrototypeOf/",),
    "reflect-change": ("built-ins/Reflect/setPrototypeOf/",),
    "object-parent": ("built-ins/Object/getPrototypeOf/",),
    "reflect-parent": ("built-ins/Reflect/getPrototypeOf/",),
    "identity": ("built-ins/Object/is/",),
    "own": ("built-ins/Object/hasOwn/",),
    "property": ("built-ins/Object/prototype/hasOwnProperty/",),
    "enumerable": ("built-ins/Object/prototype/propertyIsEnumerable/",),
    "prototype": ("built-ins/Object/prototype/isPrototypeOf/",),
    "locale": ("built-ins/Object/prototype/toLocaleString/",),
    "proto": ("built-ins/Object/prototype/__proto__/",),
    "define-getter": ("built-ins/Object/prototype/__defineGetter__/",),
    "define-setter": ("built-ins/Object/prototype/__defineSetter__/",),
    "lookup-getter": ("built-ins/Object/prototype/__lookupGetter__/",),
    "lookup-setter": ("built-ins/Object/prototype/__lookupSetter__/",),
    "instanceof": (
        "language/expressions/instanceof/", "built-ins/Function/prototype/Symbol.hasInstance/",
        "built-ins/Symbol/hasInstance/",
    ),
    "objects": (
        "built-ins/StringIteratorPrototype/", "built-ins/String/prototype/Symbol.iterator/",
        "built-ins/ArrayIteratorPrototype/", "built-ins/Array/prototype/values/",
        "built-ins/Array/prototype/entries/", "built-ins/Array/prototype/keys/",
        "built-ins/Array/prototype/Symbol.iterator/", "built-ins/Array/isArray/",
    ),
    "dstr-binding": ("language/destructuring/binding/",),
    "dstr-let": ("language/statements/let/dstr/",),
    "dstr-const": ("language/statements/const/dstr/",),
    "dstr-var": ("language/statements/variable/dstr/",),
    "dstr-try": ("language/statements/try/dstr/",),
    "dstr-for-in": ("language/statements/for-in/dstr/",),
    "dstr-for-of": ("language/statements/for-of/dstr/",),
    "dstr-for": ("language/statements/for/dstr/",),
    "dstr-fn-stmt": ("language/statements/function/dstr/",),
    "dstr-fn-expr": ("language/expressions/function/dstr/",),
    "dstr-arrow": ("language/expressions/arrow-function/dstr/",),
    "dstr-assign": ("language/expressions/assignment/dstr/",),
    "dstr-object": ("language/expressions/object/dstr/",),
}
FUNCTIONS = {
    "expressions/arrow-function": ("length-dflt", "name", "prototype-rules", "lexical-new.target",
                                   "lexical-new.target-closure-returned"),
    "expressions/assignment": ("fn-name-lhs-cover", "fn-name-lhs-member"),
    "expressions/function": ("length-dflt", "name"),
    "expressions/object": ("__proto__-fn-name",),
    "expressions/object/method-definition": ("name-length", "name-length-dflt", "fn-name-fn",
                                             "name-name-prop-string", "name-name-prop-symbol",
                                             "name-prototype", "name-prototype-prop"),
    "statements/function": ("length-dflt", "name", "name-unicode"),
    "eval-code/direct": ("new.target", "new.target-arrow", "new.target-fn"),
    "eval-code/indirect": ("new.target",),
}
EXTRA = {f"language/{folder}/{name}.js" for folder, names in FUNCTIONS.items() for name in names}
EXTRA.update(f"language/{folder}/fn-name-{kind}.js"
             for folder in ("expressions/assignment", "statements/variable", "statements/let", "statements/const")
             for kind in ("arrow", "cover", "fn"))
EXTRA.update(f"built-ins/Function/prototype/S15.3.5.2_A1_T{i}.js" for i in (1, 2))


def group(path):
    path = path.removeprefix("test/")
    for name, folders in GROUPS.items():
        if path.startswith(folders):
            return name
    folder, _, file = path.rpartition("/")
    if folder == "built-ins/Reflect":
        return "reflect"
    if path in EXTRA or folder == "built-ins/Array":
        return "objects"
    if folder == "language/expressions/new":
        return "new-spread" if file.startswith("spread-") else "objects"
    if folder == "language/expressions/call" and file.startswith("spread-"):
        return "call-spread"
    if folder == "language/statements/for-of":
        return "for-of"
    if folder == "language/statements/for-in":
        return "for-in"
    if folder == "language/expressions/new.target" and not file.startswith(("escaped-", "value-via-super-")):
        return "objects"
    return None


def selection():
    data = MANIFEST.read_bytes()
    pin = json.loads((HERE / "baseline.json").read_text())
    if pin["revision"] != REVISION or digest(data) != pin["manifest_sha256"]:
        raise ValueError("inventory pin mismatch")
    cases = {}
    for line in data.splitlines():
        entry = json.loads(line)
        path = entry["path"]
        if entry["kind"] == "test" and group(path):
            cases[path] = entry
    if Counter(map(group, cases)) != {
            "objects": 223, "instanceof": 56, "arguments": 263, "call": 49, "apply": 48, "bind": 100,
            "identity": 21, "own": 62, "property": 63, "enumerable": 16, "prototype": 10,
            "locale": 12, "proto": 15, "define-getter": 11, "define-setter": 11,
            "lookup-getter": 16, "lookup-setter": 16,
            "object-fromEntries": 25, "object-groupBy": 18,
            "reflect-apply": 9, "reflect-construct": 10,
            "object-freeze": 53, "object-isExtensible": 38, "object-isFrozen": 59, "object-isSealed": 33,
            "object-preventExtensions": 40, "object-seal": 94, "reflect-isExtensible": 8, "reflect-preventExtensions": 10,
            "object-assign": 38, "object-getOwnPropertyNames": 45, "object-getOwnPropertySymbols": 12,
            "object-keys": 59, "object-values": 20, "object-entries": 21, "reflect-ownKeys": 13,
            "reflect-deleteProperty": 11, "reflect-get": 11, "reflect-has": 10, "reflect-set": 18,
            "define-properties": 632, "object-define": 1131, "reflect-define": 12,
            "bulk": 18, "object-descriptor": 310, "reflect-descriptor": 13,
            "object-change": 12, "reflect-change": 14,
            "create": 320, "object-parent": 39, "reflect-parent": 10, "reflect": 3,
            "call-spread": 41, "new-spread": 41, "for-of": 183, "for-in": 86,
            "dstr-binding": 19, "dstr-let": 93, "dstr-const": 93, "dstr-var": 97,
            "dstr-try": 93, "dstr-for-in": 33, "dstr-for-of": 569, "dstr-for": 285,
            "dstr-fn-stmt": 186, "dstr-fn-expr": 186, "dstr-arrow": 231,
            "dstr-assign": 368, "dstr-object": 561}:
        raise ValueError("unexpected object probe selection")
    return cases


def main():
    cases = selection()
    names = {name for case in cases.values() for name in harness(case["flags"], case["includes"])}
    sources = read_sources(set(cases) | {"harness/" + name for name in names})
    helpers = {name: sources["harness/" + name] for name in names}
    first = {}
    for mode in MODES:
        out = Path("build") / mode
        adapter = Adapter(out / "executeprobe", helpers)
        counts = Counter()
        with (out / "object-probe.jsonl").open("w", encoding="utf-8") as report:
            for path, case in sorted(cases.items()):
                for variant in case["variants"]:
                    result = run_variant(adapter, case, variant, sources[path])
                    seen = result.observation
                    if seen.state in {"crash", "timeout", "infrastructure"}:
                        raise RuntimeError((mode, path, variant, result))
                    if result != first.setdefault((path, variant), result):
                        raise AssertionError((mode, path, variant, first[path, variant], result))
                    counts[group(path), result.result, seen.phase, seen.constructor] += 1
                    record = {"path": path, "variant": variant, "group": group(path),
                              "harness": harness(case["flags"], case["includes"]), **asdict(result)}
                    print(json.dumps(record, sort_keys=True), file=report)
        for key, n in sorted(counts.items()):
            print(mode, n, *filter(None, key))


if __name__ == "__main__":
    main()
