"""A marker's implicit viewport clip cuts its composed group exactly.

In a pixel the viewport's edge crosses, the pieces between the rectangles'
and the viewport's edges take the group's colour, its rectangles laid over
in order, where they are inside the viewport, each by its exact rational
area (D63). The lime rectangle's top edge lies on the viewport's, so those
pixels keep the lime's coverage once: half a pixel of lime over red, not a
quarter. A pixel wholly inside the viewport, and every pixel of the
unclipped marker, lays the rectangles over by their exact coverages, as
any drawing does. The unit is handwritten; this writes its expected
drawing.
"""
from fractions import Fraction as F

from unitgen import expect, png

RED = (1, 0, 0)
LIME = (0, 1, 0)


def area(box, x, y):
    """The area of a box within the pixel at x, y."""
    return max(F(0), min(box[2], F(x + 1)) - max(box[0], F(x))) * max(F(0), min(box[3], F(y + 1)) - max(box[1], F(y)))


def covered(rects, x, y):
    """The pixel at x, y with each rectangle laid over by its coverage."""
    color = [F(0)] * 4
    for r in rects:
        c = area(r, x, y) * r[5]
        source = [r[4][0] * c, r[4][1] * c, r[4][2] * c, c]
        color = [s + v * (1 - c) for s, v in zip(source, color)]
    return color


def drawing(rects, clip, opacity=F(1)):
    """The 12 by 12 pixels of a cell: rects (x0, y0, x1, y1, colour,
    alpha) laid over in order, clipped to clip (x0, y0, x1, y1) or not,
    the group scaled by opacity; straight colours."""
    rows = []
    edges = [r[:4] for r in rects] + ([clip] if clip else [])
    for y in range(12):
        row = []
        for x in range(12):
            inside = area(clip, x, y) if clip else F(1)
            if inside == 1 or inside == 0:
                sum_ = [v * inside * opacity for v in covered(rects, x, y)]
                alpha = sum_[3]
                row.append(tuple(float(v / alpha) for v in sum_[:3]) + (float(alpha),) if alpha else (0, 0, 0, 0))
                continue
            xs = sorted({F(x), F(x + 1)} | {min(max(v, F(x)), F(x + 1)) for e in edges for v in (e[0], e[2])})
            ys = sorted({F(y), F(y + 1)} | {min(max(v, F(y)), F(y + 1)) for e in edges for v in (e[1], e[3])})
            sum_ = [F(0)] * 4
            for a, b in zip(xs, xs[1:]):
                for c, d in zip(ys, ys[1:]):
                    mx, my = (a + b) / 2, (c + d) / 2
                    if clip and not (clip[0] < mx < clip[2] and clip[1] < my < clip[3]):
                        continue
                    color = [F(0)] * 4
                    for x0, y0, x1, y1, rgb, alpha in rects:
                        if x0 < mx < x1 and y0 < my < y1:
                            source = [rgb[0] * alpha, rgb[1] * alpha, rgb[2] * alpha, alpha]
                            color = [s + v * (1 - alpha) for s, v in zip(source, color)]
                    piece = (b - a) * (d - c)
                    sum_ = [s + piece * v * opacity for s, v in zip(sum_, color)]
            alpha = sum_[3]
            row.append(tuple(float(v / alpha) for v in sum_[:3]) + (float(alpha),) if alpha else (0, 0, 0, 0))
        rows.append(row)
    return rows


half = F(1, 2)
# The marker at the end of M2.25 4.5h1, its content in user units: the
# red rectangle, the lime one and the viewport, in the cell's pixels.
red = (F('2.25'), F('3.5'), F('8.25'), F('8.5'), RED, half)
lime = (F('4.25'), F('4.5'), F('8.25'), F('8.5'), LIME, half)
viewport = (F('3.25'), F('4.5'), F('7.25'), F('7.5'))
# Reversed at the start of M8.75 8.5h1: turned half round its origin.
reversed_red = (F('3.75'), F('4.5'), F('9.75'), F('9.5'), RED, half)
reversed_lime = (F('3.75'), F('4.5'), F('7.75'), F('8.5'), LIME, half)
reversed_viewport = (F('4.75'), F('5.5'), F('8.75'), F('8.5'))

cells = [
    ('default-hidden', (0, 0), [red, lime], viewport, F(1)),
    ('explicit-hidden', (12, 0), [red, lime], viewport, F(1)),
    ('overflow-visible', (24, 0), [red, lime], None, F(1)),
    ('start-reverse', (36, 0), [reversed_red, reversed_lime], reversed_viewport, F(1)),
    ('marker-opacity', (0, 12), [red, lime], viewport, half),
    # Stroke-width units scale the marker by 2, a viewBox of 8 by 6 by a
    # half about its reference point: the same rectangles in the cell.
    ('stroke-units', (12, 12), [red, lime], viewport, F(1)),
    ('viewbox-reference', (24, 12), [red, lime], viewport, F(1)),
    ('marker-inheritance', (36, 12), [red, lime], viewport, F(1)),
]

expect('marker-viewport-fractional', [
    (name, (x, y, 12, 12), f'<image x="{x}" y="{y}" width="12" height="12" href="{png(drawing(rects, clip, opacity))}"/>')
    for name, (x, y), rects, clip, opacity in cells
])
