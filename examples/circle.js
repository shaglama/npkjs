"use strict";

// Count squares whose centers fall inside a quarter circle. Measure
// distances in half a square so every center has odd coordinates.
const radius = 10000;
const diameter = 2 * radius;

function column(x, y, area) {
    if (x >= diameter) return area;
    return fit(x, y, area);
}

// Each column can start at the previous column's highest square.
// Across the entire grid we move down at most radius times.
function fit(x, y, area) {
    if (x * x + y * y > diameter * diameter) return fit(x, y - 2, area);
    return column(x + 2, y, area + (y + 1) / 2);
}

const quarter = column(1, diameter - 1, 0);
console.log("Squares in a quarter circle = " + quarter);
console.log("Approximate pi = " + 4 * quarter / (radius * radius));
