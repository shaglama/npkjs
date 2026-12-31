// A weather station reporting zero is online. Only missing readings
// need the backup sensor.
let backupReads = 0
let alarms = 0

{
    let reading = 0
    reading ??= (backupReads++, 12)
    const frozen = reading <= 0
    frozen && ++alarms
    console.log("North " + reading + " C, " + (frozen ? "freeze warning" : "clear"))
}
{
    let reading
    reading ??= (backupReads++, 12)
    const frozen = reading <= 0
    frozen && ++alarms
    console.log("South " + reading + " C, " + (frozen ? "freeze warning" : "clear"))
}

console.log("Backup reads = " + backupReads + ", alarms = " + alarms)
