// A hole means there is no direct route. A zero is a free transfer.
const stops = ["Market", "Orchard", "Pier", "Museum", "Island"]
const fares = [
    [, 8, 3, 12],
    [,,, 2],
    [, 0,, 8],
    [],
    []
]

// Dijkstra's algorithm for nonnegative fares. Keep the cheapest
// route found so far and settle one reachable stop per iteration.
function cheapest(start) {
    const routes = []
    const settled = []
    routes[start] = { fare: 0, path: stops[start] }

    while (true) {
        let from = -1
        for (let i = 0; i < stops.length; i++) {
            if (settled[i] || !(i in routes)) continue
            if (from < 0 || routes[i].fare < routes[from].fare) from = i
        }
        if (from < 0) return routes
        settled[from] = true

        const row = fares[from]
        for (let to = 0; to < row.length; to++) {
            if (!(to in row)) continue
            const fare = routes[from].fare + row[to]
            if (!(to in routes) || fare < routes[to].fare) {
                routes[to] = { fare, path: routes[from].path + " -> " + stops[to] }
            }
        }
    }
}

const routes = cheapest(0)
for (let i = 1; i < stops.length; i++) {
    const route = routes[i]
    if (route) console.log(route.path + " = " + route.fare)
    else console.log(stops[i] + " is unreachable")
}
