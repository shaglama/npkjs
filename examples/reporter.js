// Number the split times without changing how the race reports each lap.
"use strict"

function race(...laps) {
    let total = 0
    for (let i = 0; i < laps.length; i++) {
        total += laps[i]
        console.log(laps[i], total)
    }
    return total
}

const write = console.log
let lap = 0
let elapsed
try {
    console.log = function (split, total) {
        write("Lap", ++lap, "took", split, "s, elapsed", total, "s")
    }
    elapsed = race(58, 61, 55)
} finally {
    console.log = write
}
console.log("Finish time", elapsed, "s")
