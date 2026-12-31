# Check Nitpick and opt output before the next compiler consumes it. LLVM
# prints instructions on one line and escapes embedded quotes as \22.
function reject(reason) {
    printf "%s:%d: forbidden LLVM %s\n", FILENAME, FNR, reason > "/dev/stderr"
    exit 1
}

# A function attribute can relax the same guarantees as an instruction flag.
/^[[:space:]]*(attributes|define|declare)[[:space:]]/ {
    if (/"(unsafe-fp-math|no-signed-zeros-fp-math|no-nans-fp-math|no-infs-fp-math|approx-func-fp-math|less-precise-fpmad)"="true"/)
        reject("floating-point attribute")
    if (/"denormal-fp-math"=/ && !/"denormal-fp-math"="ieee(,ieee)?"/)
        reject("denormal mode")
}

# Avoid matching words in string constants, quoted names and comments.
{
    gsub(/"[^"]*"/, "")
    sub(/;.*/, "")
    for (i = 1; i <= NF; ++i)
        if ($i ~ /^(fast|reassoc|nnan|ninf|nsz|arcp|contract|afn)$/)
            reject("fast-math flag " $i)
}
