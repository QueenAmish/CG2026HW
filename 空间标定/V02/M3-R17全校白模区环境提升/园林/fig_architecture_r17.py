"""Mature spreading figs built with the R16.2 wood and bark system."""

import math
import random

import numpy as np
from mathutils import Vector

from reuse_r16_r17 import TOOLS, scanned_bark, shared


UP = Vector((0., 0., 1.))


def flat(a):
    return Vector((math.cos(a), math.sin(a), 0.))


def mature_fig(form, detail, h, radius, dbh, bole, seed, drift, sectors, individual):
    r16 = shared('living161', TOOLS / 'living161.py')
    rng = random.Random(seed)
    quality = detail == 'near'
    compact = detail == 'context'
    root_kind = form == 'fig_buttressed'
    rot = rng.uniform(0., math.tau)
    shift = flat(rot + .72) * (radius * .06)
    drift = drift * .61 + shift
    stems = r16.Timber(rng, [scanned_bark('fig'), scanned_bark('rough'), scanned_bark('scar')])
    width = dbh * .50
    height_target = .70 if root_kind else .76
    top = height_target * h
    cross = flat(rot + math.pi / 2)
    knots = [UP * -.135, UP * .10,
             drift * .07 + cross * (.065 * width) + UP * (.07 * h),
             drift * .19 - cross * (.11 * width) + UP * (.16 * h),
             drift * .32 + cross * (.12 * width) + UP * (.27 * h),
             drift * .58 + cross * (.21 * width) + UP * (.43 * h),
             drift * .83 - cross * (.06 * width) + UP * (.55 * h),
             drift * 1.03 + cross * (.45 * width) + UP * top]
    shaft = r16.curve(knots, 5 if quality else 3)
    ratios = np.interp(np.linspace(0, 1, len(shaft)), [0., .13, .28, .43, .58, .74, .89, 1.],
                       [1.60, 1.31, 1.09, .94, .77, .52, .29, .044])
    stems.tube(shaft, width * ratios, 34 if quality else 21 if not compact else 15, .21 if root_kind else .157,
               aspect=.89, grain=1.31, compression=.24)

    def bole_point(height):
        for a, b in zip(shaft, shaft[1:]):
            if a.z <= height <= b.z:
                return a.lerp(b, (height - a.z) / (b.z - a.z))
        return shaft[0].copy()

    def bole_radius(height):
        positive = [(v.z, float(r)) for v, r in zip(shaft, ratios) if v.z >= 0]
        return width * np.interp(height, [p[0] for p in positive], [p[1] for p in positive])

    def crown_limit(p):
        theta = math.atan2(p.y - drift.y * .43, p.x - drift.x * .43)
        profile = sectors[round(theta * 12 / math.tau) % 12] if sectors else 1.
        p.z = max(bole + .31, min(h * .977, p.z))
        norm = (p.z / h - .74) / .31
        layer = max(.48, (1 - min(.83, norm * norm)) ** .58)
        centre = drift * (.25 + .38 * (p.z / h))
        axis = flat(rot + .23)
        normal = UP.cross(axis)
        local = p - centre
        stretch = math.hypot(local.dot(axis) / 1.16, local.dot(normal) / .94)
        limit = max(.54, profile) * radius * layer
        if stretch > limit:
            p -= Vector((local.x, local.y, 0)) * (1 - limit / stretch)
        return p

    knees = (.284, .382, .321, .449, .362, .517, .419) if root_kind else (.214, .304, .382, .329, .452, .503)
    if compact:
        knees = knees[:5]
    main = []
    sprays = []
    for i, start in enumerate(knees):
        a = rot + i * math.tau / len(knees) + rng.uniform(-.39, .39)
        direction = flat(a)
        side = UP.cross(direction)
        ankle = bole_point(min(top - .27, max(h * start, bole * .94)))
        drive = radius * rng.uniform(.72, 1.10) * (1.03 if i in (0, 2, 4) else .89)
        lateral = direction * drive
        tip = crown_limit(lateral + side * (radius * rng.uniform(-.19, .17)) + drift * .65
                          + UP * (h * (rng.uniform(.72, .83) if i % 3 else rng.uniform(.79, .90))))
        rise = tip.z - ankle.z
        bough = r16.curve([ankle - direction * (.15 * width),
                           ankle + lateral * .19 + UP * (rise * rng.uniform(.21, .43)),
                           ankle + lateral * rng.uniform(.39, .59) + UP * (rise * rng.uniform(.44, .62)) + side * (radius * rng.uniform(-.1, .12)),
                           tip.lerp(ankle, .19) + side * (radius * rng.uniform(-.15, .12)) - UP * (rise * .06),
                           tip], 5 if quality else 3)
        thick = width * rng.uniform(.38, .68) * (1.12 if i in (0, 2) else .96)
        sizes = np.interp(np.linspace(0, 1, len(bough)), [0, .11, .25, .47, .66, .86, 1],
                          [1.27, 1.04, .82, .62, .35, .18, .028]) * thick
        stems.tube(bough, sizes, 18 if quality else 12 if not compact else 8,
                   .13, aspect=.88, grain=rng.uniform(1.16, 1.56), compression=.14)
        main.append((bough, direction, thick))
        if quality:
            for sign in (-1, 1):
                stay = side * (sign * thick * .68)
                fold = r16.curve([ankle - UP * (.33 * width) + direction * (.70 * width),
                                  ankle + direction * (.72 * width) + stay * .76,
                                  r16.sample(bough, .12) + stay * .92,
                                  r16.sample(bough, .32) + stay * .42], 4)
                stems.tube(fold, np.interp(np.linspace(0, 1, len(fold)), [0, .36, .62, 1],
                                           [.018, .124, .084, .007]) * max(.65, dbh), 9, .17, aspect=.84)
            if i in (0, 2, 4):
                for j in range(rng.randrange(5, 10) if individual else rng.randrange(2, 5)):
                    high = r16.sample(bough, .31 + .061 * j)
                    bottom = high - UP * min(high.z - (bole + .10), rng.uniform(.35, 2.41)) + side * rng.uniform(-.17, .12)
                    if bottom.z <= 2.42 or (bottom - high).length <= .11:
                        continue
                    path = r16.curve([high, high.lerp(bottom, .43) + side * rng.uniform(.022, .081), bottom], 5)
                    stems.tube(path, np.linspace(rng.uniform(.009, .041), .0019, len(path)), 6, .13, mat=1, grain=.82)

    def spray(p, direction, size):
        if direction.length < 1e-7:
            return
        q = direction.to_track_quat('X', 'Z').to_euler()
        scale = size * rng.uniform(.84, 1.33)
        sprays.append((crown_limit(p), rng.randrange(5),
                       (scale, scale * rng.uniform(.83, 1.14), scale * rng.uniform(.84, 1.14)), q))

    main.append((shaft[len(shaft) // 2:], flat(rot + 1.), width * .27))
    for _, (limb, direction, main_width) in enumerate(main):
        fan_a = math.atan2(direction.y, direction.x)
        n = 8 if individual and quality else 7 if quality else 5 if not compact else 4
        m = 4 if quality else 3 if not compact else 2
        for i in range(n):
            span = .25 + .74 * (i + rng.uniform(.27, .76)) / n
            anchor = r16.sample(limb, span)
            a = fan_a + (-1 if i % 2 else 1) * rng.uniform(.45, 1.54)
            way = flat(a)
            side = UP.cross(way)
            length = radius * rng.uniform(.25, .50) * (1.18 - .37 * span)
            end = crown_limit(anchor + way * length + UP * (h * rng.uniform(-.071, .094)))
            branches = r16.curve([anchor, anchor.lerp(end, .33) + side * rng.uniform(-.14, .22),
                                  anchor.lerp(end, .66) - UP * rng.uniform(.022, .19), end], 3)
            r = max(.010, main_width * (.39 - .22 * span))
            if (end - anchor).length > .044:
                stems.tube(branches, np.interp(np.linspace(0, 1, len(branches)), [0, .22, .7, 1], [r, r * .73, r * .32, .004]), 9 if quality else 6, .10)
            else:
                continue
            for j in range(m):
                p = r16.sample(branches, .33 + .65 * (j + rng.uniform(.23, .83)) / m)
                theta = a + (-1 if j % 2 else 1) * rng.uniform(.49, 1.57)
                fork = (flat(theta) + UP * rng.uniform(-.38, .82)).normalized()
                q = crown_limit(p + fork * (radius * rng.uniform(.087, .24)))
                if (q - p).length > .035:
                    twig = r16.curve([p, p.lerp(q, .46) + UP * .035, q], 3 if quality else 2)
                    stems.tube(twig, np.linspace(max(.0038, r * .39), .0014, len(twig)), 5, .072)
                    spray(p.lerp(q, .40), fork, 1.11 if quality else 1.13)
                spray(q, fork, 1.24 if quality else 1.42)
                if quality and rng.random() < .73:
                    f = q.lerp(p, .28)
                    direction2 = (fork * .67 + side * rng.uniform(-.68, .71) + UP * rng.uniform(-.45, .63)).normalized()
                    tip2 = crown_limit(f + direction2 * (radius * rng.uniform(.056, .14)))
                    if (tip2 - f).length > .03:
                        stems.tube([f, f.lerp(tip2, .55), tip2], [r * .19, r * .11, .0013], 4, .063)
                        spray(tip2, direction2, 1.12)
            spray(end, way + UP * rng.uniform(-.09, .49), 1.21)
    if individual and quality:
        for i in range(2 if root_kind else 1):
            h0 = min(h * .24, bole - .22) * rng.uniform(.61, .93)
            centre = bole_point(h0)
            a = rot + (.25 if not i else 2.62) + rng.uniform(-.4, .41)
            d = flat(a)
            axis = (d + UP * rng.uniform(-.059, .28)).normalized()
            actual = bole_radius(h0)
            ring_centre = centre + axis * (actual * rng.uniform(.857, .938))
            rings = [ring_centre + axis * t for t in (-.077, -.047, -.022, .003, .021)]
            caliper = width * rng.uniform(.102, .184)
            stems.tube(rings, [caliper * t for t in (1.03, 1.24, 1.06, .83, .67)], 16, .21, aspect=.73)
            stems.tube([rings[-2] + axis * .010, rings[-1] + axis * .001, rings[-1] + axis * .002],
                       [caliper * .56, caliper * .51, caliper * .42], 16, .18, mat=2, aspect=.72)
    return stems, sprays
