// A Number rounds at this boundary. A BigInt can still count by one.
console.log(9_007_199_254_740_992 + 1)
console.log(9_007_199_254_740_992n + 1n)
console.log(9_007_199_254_740_993n > 9_007_199_254_740_993)

// String addition uses decimal digits without the BigInt suffix.
console.log("One above 2⁶⁴ = " + (2n ** 64n + 1n))
console.log("Top byte = " + (0xCAFE_BABE >>> 24))
console.log("42" == 42n)
console.log("42" === 42n)
