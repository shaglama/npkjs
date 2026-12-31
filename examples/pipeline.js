// Each pipeline keeps its own steps. The same pipeline can run many times.
const pipe = (...steps) => value => {
    for (let i = 0; i < steps.length; ++i) {
        value = steps[i](value)
    }
    return value
}

const scale = factor => value => value * factor
const offset = amount => value => value + amount
const label = unit => value => value + " " + unit

const fahrenheit = pipe(scale(9 / 5), offset(32), label("°F"))
const kelvin = pipe(offset(273.15), label("K"))

for (let c = 0; c <= 100; c += 25) {
    console.log(c + " °C = " + fahrenheit(c) + " = " + kelvin(c))
}
