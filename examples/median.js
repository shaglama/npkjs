// Insertion sort works on the private array created for each call.
function median(...samples) {
    if (samples.length === 0) return

    for (let i = 1; i < samples.length; ++i) {
        const next = samples[i]
        let j = i
        while (j > 0 && samples[j - 1] > next) {
            samples[j] = samples[j - 1]
            --j
        }
        samples[j] = next
    }

    const middle = samples.length >>> 1
    if (samples.length % 2) return samples[middle]
    return (samples[middle - 1] + samples[middle]) / 2
}

console.log("Morning median = " + median(12, 8, 11, 39, 7) + " ms")
console.log("Evening median = " + median(19, 11, 12, 9, 14, 15) + " ms")
