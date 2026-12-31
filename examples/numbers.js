// The shortest decimal that reads back as the computed Number.
console.log(0.1 + 0.2);
console.log(1 / 3);

// At 2^53, the next integer falls halfway between two Numbers.
console.log(9_007_199_254_740_992 + 1);
console.log(9_007_199_254_740_992 + 2);

// Remainder keeps the sign of the dividend, even for an exact multiple.
console.log(-4 % 2);
console.log(1 / (-4 % 2));

// Underflow and overflow at the edges of binary64.
console.log(5e-324);
console.log(5e-324 / 2);
console.log(1e308 * 2);
console.log(0 / 0);
