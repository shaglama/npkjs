// A basket reserves stock one item at a time. Release every reservation
// on failure, even if a later item throws after earlier ones succeeded.
function warehouse(stock) {
    return (...basket) => {
        const before = stock
        let committed = false
        try {
            for (let i = 0; i < basket.length; ++i) {
                const count = basket[i]
                if (count <= 0) throw "invalid quantity"
                if (count > stock) throw "short by " + (count - stock)
                stock -= count
            }
            committed = true
            return before - stock
        } finally {
            if (!committed) stock = before
            console.log("In stock: " + stock)
        }
    }
}

const buy = warehouse(10)
try {
    buy(4, 8)
} catch (reason) {
    console.log("Cancelled: " + reason)
}
console.log("Bought: " + buy(3, 6))
