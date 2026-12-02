.pragma library
// SPDX-FileCopyrightText: 2026 mpvd
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Damped oscillation, used for the initial drop and for snapping back.
// damping: damping ratio (between 0 and 1), frequency: angular frequency of the oscillation in rad/s.
// Qt's easing curves do not fit here: OutBack only swings once, OutElastic starts too abruptly.

function decayRate(damping, frequency) {
    return damping * frequency / Math.sqrt(1 - damping * damping)
}

// Position after the given time: 1 = start, 0 = rest, negative = beyond the rest position (overshoot)
function value(seconds, damping, frequency) {
    var ratio = damping / Math.sqrt(1 - damping * damping)
    return Math.exp(-decayRate(damping, frequency) * seconds)
           * (Math.cos(frequency * seconds) + ratio * Math.sin(frequency * seconds))
}

// First time at which the curve has the given value (0 to 1). Bisection: until pi / frequency
// the curve falls steadily from 1 to below 0.
function timeForValue(target, damping, frequency) {
    var low = 0
    var high = Math.PI / frequency
    for (var i = 0; i < 40; i++) {
        var middle = (low + high) / 2
        if (value(middle, damping, frequency) > target) low = middle
        else high = middle
    }
    return (low + high) / 2
}

// Milliseconds until the swinging is too small to be seen (1600 ms with the default damping)
function settleDuration(damping, frequency) {
    return Math.round(5.865 / decayRate(damping, frequency) * 1000)
}
