// Mandelbrot escape times. Two character cells are about as wide as
// one is tall, so sample twice as many columns per unit as rows.
const limit = 32
for (let row = -12; row <= 12; row++) {
    const cy = row / 12
    let line = "|"
    for (let column = -48; column <= 24; column++) {
        const cx = column / 24
        let x = 0, y = 0, steps = 0
        while (steps < limit) {
            if (x * x + y * y > 4) break
            const next = x * x - y * y + cx
            y = 2 * x * y + cy
            x = next
            steps++
        }
        switch (steps) {
            case limit: line += "@"; break
            case 1:
            case 2: line += " "; break
            case 3: line += "."; break
            case 4: line += ":"; break
            default: line += steps < 8 ? "+" : steps < 15 ? "*" : "#"
        }
    }
    console.log(line + "|")
}
