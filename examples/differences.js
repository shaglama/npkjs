// A cubic's third differences are constant. Compile the fixed
// formula once, then build each shorter row in the same array.
function differences(formula, ...points) {
    const sample = new Function("n", '"use strict"; return (' + formula + ')')
    for (let i = 0; i < points.length; i++) {
        points[i] = sample(points[i])
    }

    for (let width = points.length; width > 0; width--) {
        let constant = true
        let row = "" + points[0]
        for (let i = 1; i < width; i++) {
            row += "  " + points[i]
            points[i - 1] = points[i] - points[i - 1]
            if (points[i - 1] !== 0) constant = false
        }
        console.log(row)
        if (constant) break
    }
}

differences("n ** 3", 0, 1, 2, 3, 4, 5)
