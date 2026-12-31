// Compile each recurrence once. Only the two formulas below enter
// the generated source. Each returned function keeps its own pair.
function sequence(name) {
    const formula = name === "Pell" ? "a + 2*b" : "a + b"
    const source =
        "let a = 0, b = 1; () => {" +
        "  const term = a, next = " + formula + ";" +
        "  a = b; b = next; return term" +
        "}"
    return eval(source)
}

const fibonacci = sequence("Fibonacci")
const pell = sequence("Pell")

console.log("n,Fibonacci,Pell")
for (let n = 0; n < 10; n++) {
    console.log(n + "," + fibonacci() + "," + pell())
}
