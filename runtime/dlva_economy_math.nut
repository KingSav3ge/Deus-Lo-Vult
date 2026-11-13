// Pure runtime arithmetic core. No events, engine getters, price/treasury writes,
// loader registration or save APIs. Exported value needs an explicit host adapter.
local MAX_INT = 2147483647
local MIN_INT = -2147483647 - 1
local function integer(value, lo, hi) {
    if (typeof value != "integer" || value < lo || value > hi) throw "integer range"
}
local function cadence(tpy) {
    if (typeof tpy != "integer" || (tpy != 1 && tpy != 2 && tpy != 4)) throw "cadence"
}
local function accrue(amount, carry, tpy) {
    cadence(tpy)
    integer(amount, 0, MAX_INT)
    integer(carry, 0, tpy - 1)
    // Split before adding so a 32-bit VM never computes MAX_INT + carry.
    local remainder = amount % tpy + carry
    return { amount = amount / tpy + remainder / tpy, carry = remainder % tpy }
}
local function band(treasury) {
    integer(treasury, MIN_INT, MAX_INT)
    foreach (row in [[60000,30],[50000,25],[40000,20],[30000,15],[20000,10],[10000,5]]) {
        if (treasury >= row[0]) return row[1]
    }
    return 0
}
local function cost(baseline, pct) {
    if (baseline == null) return null
    integer(baseline, MIN_INT, MAX_INT)
    if (typeof pct != "integer" || pct < 0 || pct > 30 || pct % 5 != 0) throw "band"
    if (baseline <= 0 || pct == 0) return baseline
    local factor = 100 + pct
    local quotient = baseline / 100
    if (quotient > MAX_INT / factor) throw "cost overflow"
    local result = quotient * factor
    local rest = ((baseline % 100) * factor + 50) / 100
    if (rest > MAX_INT - result) throw "cost overflow"
    return result + rest
}
local function phase(quarter) {
    integer(quarter, 1, 4)
    local warm = quarter == 2 || quarter == 3
    // DLV script values, not native engine season enum values.
    return { season_counter = warm ? 1 : 0, kivals_summer = warm ? 1 : 0,
             kivals_winter = warm ? 0 : 1 }
}
return { accrue = accrue, band = band, cost = cost, phase = phase }
