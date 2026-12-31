// Keep the running balance in cents, even beyond Number's exact range.
const opening = 9_007_199_254_740_993n
let balance = opening
let entries = 0

{
    const amount = 125n
    balance += amount
    console.log(++entries + ". Deposit " + amount + " cents")
}
{
    const amount = 50n
    balance -= amount
    console.log(++entries + ". Withdrawal " + amount + " cents")
}

console.log("Net change = " + (balance - opening) + " cents")
console.log("Closing balance = " + balance + " cents")
