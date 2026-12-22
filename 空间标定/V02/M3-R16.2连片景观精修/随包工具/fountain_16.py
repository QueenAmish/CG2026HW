"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
from math import cos,radians,sin,tau
import numpy as np
CENTER=np.array((113.63319500670822,334.66372566198703))

def nozzle_layout():
    rows = []
    for label, amount, radius, nozzle_z, jet_h in (
        ("outer", 40, 4.19, 14.026, 2.93), ("middle", 24, 2.73, 14.075, 4.39),
        ("inner", 12, 1.29, 14.137, 6.02),
    ):
        for i in range(amount):
            angle = tau * (i + .5) / amount + radians(11.1)
            rows.append((label, CENTER[0] + radius * cos(angle), CENTER[1] + radius * sin(angle),
                         angle, nozzle_z, jet_h * (1. + .13 * cos(2. * angle) + .06 * sin(5. * angle))))
    rows.append(("center", *CENTER, 0., 14.21, 10.35))
    return rows
