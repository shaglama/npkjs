// A failed order leaves the stock available to the next customer.
function inventory(stock) {
    return quantity => {
        if (quantity <= 0) throw "quantity must be positive"
        if (quantity > stock) throw "only " + stock + " left"
        stock -= quantity
        return stock
    }
}

function fill(reserve, ...orders) {
    for (let i = 0; i < orders.length; ++i) {
        const label = "Order " + (i + 1) + " (" + orders[i] + ")"
        try {
            const left = reserve(orders[i])
            console.log(label + " filled, " + left + " left")
        } catch (reason) {
            console.log(label + " rejected, " + reason)
        }
    }
}

fill(inventory(12), 5, 9, 0, 3, 4)
