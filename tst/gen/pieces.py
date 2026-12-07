"""Pixels cut into the pieces between all edges of the shapes over them.

A drawing here is a list of shapes laid over in order, each a region and a
premultiplied colour, optionally within groups. Each pixel is cut at every
edge of every region: between the heights where an edge ends, crosses a
side of the pixel or crosses another edge, the edges within the pixel keep
their order, and the pieces between them are trapezoids. A piece takes the
colour the drawing lays at a point inside it, and the pixel is the sum of
the pieces by their areas (D64). Coordinates may be Fractions, for exact
areas, or floats, where an edge's ends are not rational.
"""
from fractions import Fraction as F


class Region:
    """Polygons under a rule: 'nonzero' or 'evenodd' over all their edges
    together, or 'union', a point inside any of them by its own winding."""

    def __init__(self, polygons, rule='nonzero'):
        self.polygons = [p for p in polygons if len(p) >= 3]
        self.rule = rule
        self.edges = [(p[i], p[(i + 1) % len(p)]) for p in self.polygons for i in range(len(p))]

    def bounds(self):
        xs = [v[0] for p in self.polygons for v in p]
        ys = [v[1] for p in self.polygons for v in p]
        return (min(xs), min(ys), max(xs), max(ys)) if xs else None

    def contains(self, x, y):
        def winding(edges):
            w = 0
            for (ax, ay), (bx, by) in edges:
                if (ay <= y) != (by <= y):
                    cx = ax + (y - ay) * (bx - ax) / (by - ay)
                    if cx < x:
                        w += 1 if by > ay else -1
            return w

        if self.rule == 'union':
            return any(winding([(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]) != 0 for p in self.polygons)
        w = winding(self.edges)
        return w % 2 == 1 if self.rule == 'evenodd' else w != 0


def rectangle(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def over(source, backdrop):
    a = source[3]
    return [s + d * (1 - a) for s, d in zip(source, backdrop)]


def colour(items, x, y):
    """What items lay at x, y, premultiplied: ('shape', region, rgba) with
    rgba premultiplied, or ('group', items, factor, clip region or None)."""
    out = [0, 0, 0, 0]
    for item in items:
        if item[0] == 'shape':
            if item[1].contains(x, y):
                out = over(item[2], out)
        else:
            _, children, factor, clip = item
            if clip is not None and not clip.contains(x, y):
                continue
            out = over([v * factor for v in colour(children, x, y)], out)
    return out


def regions(items):
    for item in items:
        if item[0] == 'shape':
            yield item[1]
        else:
            if item[3] is not None:
                yield item[3]
            yield from regions(item[1])


def pixels(items, width, height, x0=0, y0=0):
    """The width by height pixels from x0, y0 of items, premultiplied."""
    edges = [e for r in regions(items) for e in r.edges]
    rows = []
    for py in range(y0, y0 + height):
        row = []
        top, bottom = py, py + 1
        band = [e for e in edges if max(e[0][1], e[1][1]) > top and min(e[0][1], e[1][1]) < bottom
                or top < e[0][1] == e[1][1] < bottom]
        for px in range(x0, x0 + width):
            left, right = px, px + 1
            near = [e for e in band if max(e[0][0], e[1][0]) >= left and min(e[0][0], e[1][0]) <= right]
            row.append(pixel(items, near, left, top))
        rows.append(row)
    return rows


def pixel(items, near, left, top):
    right, bottom = left + 1, top + 1

    def x_at(e, y):
        (ax, ay), (bx, by) = e
        return ax + (y - ay) * (bx - ax) / (by - ay)

    # A level edge within the pixel's height ends the pieces above it.
    levels = {top, bottom}
    for e in near:
        (ax, ay), (bx, by) = e
        for v in (ay, by):
            if top < v < bottom:
                levels.add(v)
        if ax != bx:
            for side in (left, right):
                y = ay + (side - ax) * (by - ay) / (bx - ax)
                if top < y < bottom and min(ay, by) < y < max(ay, by):
                    levels.add(y)
    for i, a in enumerate(near):
        for b in near[i + 1:]:
            lo = max(min(a[0][1], a[1][1]), min(b[0][1], b[1][1]), top)
            hi = min(max(a[0][1], a[1][1]), max(b[0][1], b[1][1]), bottom)
            if not hi > lo:
                continue
            fa, fb = x_at(a, lo) - x_at(b, lo), x_at(a, hi) - x_at(b, hi)
            if (fa < 0 < fb) or (fb < 0 < fa):
                y = lo + (hi - lo) * fa / (fa - fb)
                if lo < y < hi and left <= x_at(a, y) <= right:
                    levels.add(y)
    levels = sorted(levels)
    total = [0, 0, 0, 0]
    for ya, yb in zip(levels, levels[1:]):
        if not yb > ya:
            continue
        ym = (ya + yb) / 2
        inside = sorted((x_at(e, ym), e) for e in near
                        if min(e[0][1], e[1][1]) < ym < max(e[0][1], e[1][1]) and left < x_at(e, ym) < right)
        bounds = [(left, None)] + [(x, e) for x, e in inside] + [(right, None)]
        for (xl, el), (xr, er) in zip(bounds, bounds[1:]):
            la = min(max(x_at(el, ya), left), right) if el else left
            lb = min(max(x_at(el, yb), left), right) if el else left
            ra = min(max(x_at(er, ya), left), right) if er else right
            rb = min(max(x_at(er, yb), left), right) if er else right
            area = (yb - ya) * ((ra - la) + (rb - lb)) / 2
            if area > 0:
                c = colour(items, (xl + xr) / 2, ym)
                total = [t + area * v for t, v in zip(total, c)]
    return total


def straight(rows):
    """Premultiplied rows as straight colours for png()."""
    return [[tuple(float(v / p[3]) for v in p[:3]) + (float(p[3]),) if p[3] else (0, 0, 0, 0) for p in row] for row in rows]
