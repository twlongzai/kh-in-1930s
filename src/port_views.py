"""Reference compositions for reviewing the three berths and the freight spur.

Positions, targets and horizontal spans in scene metres. The inspection
cameras are temporary. The production camera animation remains unchanged.
"""
from math import dist

PORT = {
    f"ship{i}": ((x + 21., -72. - 1.27*length, 11.5), (x, -72., 5.18), 1.17*length)
    for i, (x, length) in enumerate(((-137.5, 57.8), (12.5, 75.), (162.5, 82.9)))
}
PORT.update({
    "rail": ((-10., -65.1, 2.6), (-21., -60.29, 1.9), 18.6),
    "van": ((-24.096, -65.912, 1.851), (-25.131, -60.413, 1.928), 6.347),
})


def view(name):
    position, target, width = PORT[name]
    return position, target, 36.*dist(position, target)/width
