// The second request was cancelled. Ticket 42 is already in use.
function counter(last) {
    return () => ++last;
}

const issue = counter(39);
let closed = 0;
let duplicate;

requests: for (let i = 0; i < 5; ++i) {
    try {
        if (i === 1) continue requests;
        const ticket = issue();
        if (ticket === 42) throw ticket;
    } catch (ticket) {
        duplicate = ticket;
        break requests;
    } finally {
        ++closed;
    }
}

console.log("Duplicate ticket = " + duplicate);
console.log("Requests closed = " + closed);
duplicate;
