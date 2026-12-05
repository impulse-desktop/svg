"""The ideal stroke of a path, as svg2/painting.md#StrokeShape defines it,
written as path data of polygons to fill nonzero (D49).

The stroke is the union of what each segment's normals sweep, a half width
to each side, of the joins at its corners and of the caps at its ends. Each
step between two samples of a segment sweeps the quadrilateral between their
normals, or, where the two normals cross, the two triangles about the
crossing; a join is the polygon of its kind on the outer side of the turn.
Every polygon is oriented positively, so the nonzero fill of all of them is
their union, drawn by the fill rasterizer and not by the stroker. Curves are
sampled finely enough that the chords part from the true boundary by far
less than a pixel's thousandth at the units' scales."""
import math
import re


def parse(d):
    """The subpaths of path data of M, L, H, V, C and Z, absolute or
    relative: each a list of segments, a line (p0, p1) or a cubic
    (p0, p1, p2, p3), and whether it closes."""
    tokens = re.findall(r"[MmLlHhVvCcZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    subpaths = []
    segments = None
    current = (0.0, 0.0)
    start = (0.0, 0.0)
    command = None
    i = 0

    def number():
        nonlocal i
        value = float(tokens[i])
        i += 1
        return value

    while i < len(tokens):
        if re.match(r"[A-Za-z]", tokens[i]):
            command = tokens[i]
            i += 1
        relative = command.islower()
        kind = command.upper()

        if kind == "Z":
            if segments is not None:
                if current != start:
                    segments.append((current, start))
                subpaths.append((segments, True))
                segments = None
            current = start
            continue

        if kind == "M":
            x, y = number(), number()
            if relative:
                x, y = current[0] + x, current[1] + y
            if segments:
                subpaths.append((segments, False))
            segments = []
            current = start = (x, y)
            command = "l" if relative else "L"
            continue

        if segments is None:
            segments = []
            start = current

        if kind == "L":
            x, y = number(), number()
            p = (current[0] + x, current[1] + y) if relative else (x, y)
            segments.append((current, p))
            current = p
        elif kind == "H":
            x = number()
            p = (current[0] + x if relative else x, current[1])
            segments.append((current, p))
            current = p
        elif kind == "V":
            y = number()
            p = (current[0], current[1] + y if relative else y)
            segments.append((current, p))
            current = p
        else:
            values = [number() for _ in range(6)]
            points = [(values[k] + (current[0] if relative else 0), values[k + 1] + (current[1] if relative else 0)) for k in (0, 2, 4)]
            segments.append((current, points[0], points[1], points[2]))
            current = points[2]

    if segments:
        subpaths.append((segments, False))
    return subpaths


def point(segment, t):
    if len(segment) == 2:
        (x0, y0), (x1, y1) = segment
        return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = segment
    u = 1 - t
    return (u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3,
            u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3)


def tangent(segment, t):
    """The direction of a segment at t, of unit length; at a cubic's end
    whose control point lies on it, the direction to the next distinct
    point."""
    if len(segment) == 2:
        (x0, y0), (x1, y1) = segment
        dx, dy = x1 - x0, y1 - y0
    else:
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = segment
        u = 1 - t
        dx = 3 * u * u * (x1 - x0) + 6 * u * t * (x2 - x1) + 3 * t * t * (x3 - x2)
        dy = 3 * u * u * (y1 - y0) + 6 * u * t * (y2 - y1) + 3 * t * t * (y3 - y2)
        if math.hypot(dx, dy) < 1e-12:
            points = segment if t < 0.5 else segment[::-1]
            for q in points[1:]:
                if math.hypot(q[0] - points[0][0], q[1] - points[0][1]) > 1e-12:
                    dx, dy = q[0] - points[0][0], q[1] - points[0][1]
                    if t >= 0.5:
                        dx, dy = -dx, -dy
                    break
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length else None


def area(polygon):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(polygon, polygon[1:] + polygon[:1])) / 2


def crossing(a, b, c, d):
    """Where segments ab and cd cross inside both, or None."""
    rx, ry = b[0] - a[0], b[1] - a[1]
    sx, sy = d[0] - c[0], d[1] - c[1]
    denominator = rx * sy - ry * sx
    if abs(denominator) < 1e-18:
        return None
    t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / denominator
    u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / denominator
    if 0 < t < 1 and 0 < u < 1:
        return (a[0] + rx * t, a[1] + ry * t)
    return None


def outline(d, width, join="miter", limit=4.0, cap="butt", steps=4000):
    """The polygons of the ideal stroke of path data, in its own space."""
    h = width / 2
    polygons = []

    def normal(direction):
        return (-direction[1], direction[0])

    def sweep(segment):
        n = 1 if len(segment) == 2 else steps
        previous = None
        for k in range(n + 1):
            t = k / n
            p = point(segment, t)
            direction = tangent(segment, t)
            if direction is None:
                continue
            m = normal(direction)
            a = (p[0] - h * m[0], p[1] - h * m[1])
            b = (p[0] + h * m[0], p[1] + h * m[1])
            if previous:
                pa, pb = previous
                x = crossing(pa, pb, a, b)
                if x:
                    polygons.append([pa, a, x])
                    polygons.append([pb, b, x])
                else:
                    polygons.append([pa, pb, b, a])
            previous = (a, b)

    def corner(p, d0, d1):
        cross = d0[0] * d1[1] - d0[1] * d1[0]
        dot = d0[0] * d1[0] + d0[1] * d1[1]
        if abs(cross) < 1e-12 and dot > 0:
            return
        s = -1 if cross > 0 else 1
        n0, n1 = normal(d0), normal(d1)
        e0 = (p[0] + s * h * n0[0], p[1] + s * h * n0[1])
        e1 = (p[0] + s * h * n1[0], p[1] + s * h * n1[1])
        if join == "round":
            a0 = math.atan2(e0[1] - p[1], e0[0] - p[0])
            a1 = math.atan2(e1[1] - p[1], e1[0] - p[0])
            turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            fan = [p] + [(p[0] + h * math.cos(a0 + turn * k / 256), p[1] + h * math.sin(a0 + turn * k / 256)) for k in range(257)]
            polygons.append(fan)
            return
        # The angle between the segments is pi less the turn; the miter's
        # length over the width is one over the sine of half of it.
        theta = math.pi - math.atan2(abs(cross), dot)
        if join == "miter" and math.sin(theta / 2) > 0 and 1 / math.sin(theta / 2) <= limit:
            k = h / (1 + dot) if 1 + dot > 1e-15 else None
            if k is not None:
                tip = (p[0] + s * k * (n0[0] + n1[0]), p[1] + s * k * (n0[1] + n1[1]))
                polygons.append([p, e0, tip, e1])
                return
        polygons.append([p, e0, e1])

    def end(p, direction, outward):
        if cap == "butt":
            return
        m = normal(direction)
        o = (direction[0] * outward, direction[1] * outward)
        a = (p[0] - h * m[0], p[1] - h * m[1])
        b = (p[0] + h * m[0], p[1] + h * m[1])
        if cap == "square":
            polygons.append([a, b, (b[0] + h * o[0], b[1] + h * o[1]), (a[0] + h * o[0], a[1] + h * o[1])])
        else:
            base = math.atan2(m[1], m[0])
            side = 1 if (m[0] * o[1] - m[1] * o[0]) < 0 else -1
            polygons.append([p] + [(p[0] + h * math.cos(base + side * math.pi * k / 256), p[1] + h * math.sin(base + side * math.pi * k / 256)) for k in range(257)])

    for segments, closed in parse(d):
        segments = [s for s in segments if any(math.hypot(q[0] - s[0][0], q[1] - s[0][1]) > 0 for q in s[1:])]
        if not segments:
            continue
        for segment in segments:
            sweep(segment)
        for s0, s1 in zip(segments, segments[1:]):
            corner(s1[0], tangent(s0, 1.0), tangent(s1, 0.0))
        if closed:
            corner(segments[0][0], tangent(segments[-1], 1.0), tangent(segments[0], 0.0))
        else:
            end(segments[0][0], tangent(segments[0], 0.0), -1)
            end(segments[-1][-1], tangent(segments[-1], 1.0), 1)

    return [p if area(p) > 0 else p[::-1] for p in polygons if abs(area(p)) > 0]


def path_data(d, width, transform=(1, 0, 0, 1, 0, 0), **options):
    """The ideal stroke as path data, each polygon mapped by an affine
    transform (a, b, c, d, e, f) as SVG has it, to fill nonzero."""
    a, b, c, dd, e, f = transform
    flip = a * dd - b * c < 0
    parts = []
    for polygon in outline(d, width, **options):
        mapped = [(a * x + c * y + e, b * x + dd * y + f) for x, y in (polygon[::-1] if flip else polygon)]
        parts.append("M" + "L".join(f"{x:.6f} {y:.6f}" for x, y in mapped) + "Z")
    return "".join(parts)
