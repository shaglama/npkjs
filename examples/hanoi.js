// Each reporter numbers the moves it sees, starting at one.
function reporter() {
    let moves = 0
    return function (disk, from, to) {
        console.log(++moves + ". Disk " + disk + "   " + from + " -> " + to)
    }
}

function hanoi(disks, move) {
    function transfer(n, from, to, spare) {
        if (n === 0) return
        transfer(n - 1, from, spare, to)
        move(n, from, to)
        transfer(n - 1, spare, to, from)
    }
    transfer(disks, "A", "C", "B")
}

hanoi(3, reporter())
