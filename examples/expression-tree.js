// The same tree formats as source text or evaluates to a number.
const operations = {
    __proto__: null,
    "+": (a, b) => a + b,
    "*": (a, b) => a * b
}

const binary = {
    get value() {
        return operations[this.op](+this.left, +this.right)
    },
    [Symbol.toPrimitive](hint) {
        if (hint === "number") return this.value
        return "(" + this.left + " " + this.op + " " + this.right + ")"
    }
}

function expression(left, op, right) {
    return { __proto__: binary, left, op, right }
}

const sum = expression(3, "+", 4)
const tree = expression(6, "*", sum)
console.log(tree + " =", +tree)
sum.right = 5
console.log(tree + " =", +tree)
