// Only a station with a calibration method consumes a sample.
const stations = Object()
stations.pier = Object()
stations.pier.offset = -2
stations.pier.calibrate = function (raw) {
    return raw + this.offset
}
stations.hill = Object()

function report(...samples) {
    let used = 0
    function show(name) {
        const value = stations[name]?.calibrate?.(samples[used++])
        console.log(name + " = " + (value ?? "offline"))
    }
    show("pier")
    show("hill")
    show("lake")
    show("pier")
    console.log("Samples used = " + used)
}

report(2, 9)
