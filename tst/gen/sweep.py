"""The ideal stroke of a path, as svg2/painting.md#StrokeShape defines it,
written as path data of polygons to fill nonzero (D49, D4).

The stroke is the union of what each segment's normals sweep, a half width
to each side, of the joins at its corners and of the caps at its ends. Each
step between two samples of a segment sweeps the quadrilateral between their
normals, or, where the two normals cross, the two triangles about the
crossing; a join is the region of its kind (svg2/painting.md,
TermLineJoinShape) on the outer side of the turn. Every polygon is oriented
positively, so the nonzero fill of all of them is their union, drawn by the
fill rasterizer and not by the stroker. Curves and arcs are sampled finely
enough that the chords part from the true boundary by far less than a
pixel's thousandth at the units' scales. An elliptical arc is the arc
itself, its curvature its own, not a cubic's."""
import math
import re


def parse(d):
    """The subpaths of path data of M, L, H, V, C, A and Z, absolute or
    relative: each a list of segments, a line (p0, p1), a cubic
    (p0, p1, p2, p3) or an arc ("arc", p0, p1, centre, rx, ry, phi, theta,
    delta), and whether it closes."""
    tokens = re.findall(r"[MmLlHhVvCcAaZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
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
        elif kind == "A":
            rx, ry, angle, large, sweep, x, y = [number() for _ in range(7)]
            p = (current[0] + x, current[1] + y) if relative else (x, y)
            segments.append(arc(current, p, rx, ry, angle, large != 0, sweep != 0))
            current = p
        else:
            values = [number() for _ in range(6)]
            points = [(values[k] + (current[0] if relative else 0), values[k + 1] + (current[1] if relative else 0)) for k in (0, 2, 4)]
            segments.append((current, points[0], points[1], points[2]))
            current = points[2]

    if segments:
        subpaths.append((segments, False))
    return subpaths


def arc(p0, p1, rx, ry, angle, large, sweep):
    """An elliptical arc from its endpoint form, as svg2/implnote.md has the
    conversion: a line where a radius is zero."""
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return (p0, p1)
    phi = math.radians(angle)
    c, s = math.cos(phi), math.sin(phi)
    hx, hy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = c * hx + s * hy, -s * hx + c * hy
    grow = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    coef = math.sqrt(max(0.0, num / den)) * (1 if large != sweep else -1)
    cx1, cy1 = coef * rx * y1 / ry, -coef * ry * x1 / rx
    centre = (c * cx1 - s * cy1 + (p0[0] + p1[0]) / 2, s * cx1 + c * cy1 + (p0[1] + p1[1]) / 2)
    ux, uy = (x1 - cx1) / rx, (y1 - cy1) / ry
    vx, vy = (-x1 - cx1) / rx, (-y1 - cy1) / ry
    theta = math.atan2(uy, ux)
    delta = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi
    return ("arc", p0, p1, centre, rx, ry, phi, theta, delta)


def is_arc(segment):
    return segment[0] == "arc"


def ends(segment):
    return (segment[1], segment[2]) if is_arc(segment) else (segment[0], segment[-1])


def point(segment, t):
    if is_arc(segment):
        _, p0, p1, (cx, cy), rx, ry, phi, theta, delta = segment
        if t == 0:
            return p0
        if t == 1:
            return p1
        a = theta + delta * t
        c, s = math.cos(phi), math.sin(phi)
        return (cx + rx * c * math.cos(a) - ry * s * math.sin(a), cy + rx * s * math.cos(a) + ry * c * math.sin(a))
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
    if is_arc(segment):
        _, p0, p1, centre, rx, ry, phi, theta, delta = segment
        a = theta + delta * t
        c, s = math.cos(phi), math.sin(phi)
        dx = (-rx * c * math.sin(a) - ry * s * math.cos(a)) * delta
        dy = (-rx * s * math.sin(a) + ry * c * math.cos(a)) * delta
    elif len(segment) == 2:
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


def curvature(segment, t):
    """A segment's signed curvature at its start (t 0) or end (t 1), as
    svg2/painting.md#CurvatureCalculation has it: an arc's its own, a
    cubic's from its points, none where an end's control point is on it,
    and a line's none."""
    if is_arc(segment):
        _, p0, p1, centre, rx, ry, phi, theta, delta = segment
        a = theta + delta * t
        q = rx * rx * math.sin(a) ** 2 + ry * ry * math.cos(a) ** 2
        return math.copysign(rx * ry / q ** 1.5, delta)
    if len(segment) == 2:
        return 0.0
    p0, p1, p2, p3 = segment
    if t == 0:
        a, b, c = p0, p1, p2
        sign = 1
    else:
        a, b, c = p3, p2, p1
        sign = -1
    ux, uy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(ux, uy)
    if length == 0:
        return 0.0
    return sign * 2 / 3 * (ux * (c[1] - b[1]) - uy * (c[0] - b[0])) / length ** 3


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


def clip(polygon, normal, origin):
    """A polygon's part where normal . (z - origin) <= 0."""
    kept = []
    for k, z in enumerate(polygon):
        y = polygon[(k + 1) % len(polygon)]
        fz = normal[0] * (z[0] - origin[0]) + normal[1] * (z[1] - origin[1])
        fy = normal[0] * (y[0] - origin[0]) + normal[1] * (y[1] - origin[1])
        if fz <= 0:
            kept.append(z)
        if (fz <= 0) != (fy <= 0):
            t = fz / (fz - fy)
            kept.append((z[0] + (y[0] - z[0]) * t, z[1] + (y[1] - z[1]) * t))
    return kept


def join_region(p, d0, d1, k0, k1, h, join, limit):
    """The line join shape at p, from d0 to d1, its segments' curvatures
    there k0 and k1 (svg2/painting.md, TermLineJoinShape), as a polygon,
    or None."""
    cross = d0[0] * d1[1] - d0[1] * d1[0]
    dot = d0[0] * d1[0] + d0[1] * d1[1]
    if abs(cross) < 1e-15 and dot > 0:
        return None
    s = -1 if cross > 0 else 1
    # A turn back of an arcs join turns the way its curves part, by
    # -(k0 + k1) over half a step on.
    if join == "arcs" and abs(cross) <= 1e-15 and dot < 0 and k0 + k1 != 0:
        s = -1 if k0 + k1 < 0 else 1
    n0, n1 = (-d0[1] * s, d0[0] * s), (-d1[1] * s, d1[0] * s)
    p1 = (p[0] + h * n0[0], p[1] + h * n0[1])
    p2 = (p[0] + h * n1[0], p[1] + h * n1[1])
    bevel = [p, p1, p2]
    if join == "arcs" and k0 == 0 and k1 == 0:
        join = "miter-clip"
    if join == "arcs" and (abs(k0) * h >= 1 or abs(k1) * h >= 1):
        join = "round"
    if join == "round":
        a0 = math.atan2(n0[1], n0[0])
        a1 = math.atan2(n1[1], n1[0])
        turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        if abs(cross) < 1e-15:
            # A turn back: the half disc ahead of the incoming segment.
            turn = -math.pi if (d0[0] * n0[1] - d0[1] * n0[0]) > 0 else math.pi
        return [p] + [(p[0] + h * math.cos(a0 + turn * k / 512), p[1] + h * math.sin(a0 + turn * k / 512)) for k in range(513)]
    if join in ("miter", "miter-clip"):
        theta = math.pi - math.atan2(abs(cross), dot)
        if 1 + dot > 1e-15:
            m = h / (1 + dot)
            tip = (p[0] + m * (n0[0] + n1[0]), p[1] + m * (n0[1] + n1[1]))
            if 1 / math.sin(theta / 2) <= limit:
                return [p, p1, tip, p2]
            if join == "miter":
                return bevel
            u = (n0[0] + n1[0], n0[1] + n1[1])
            ul = math.hypot(*u)
            u = (u[0] / ul, u[1] / ul)
            return clip([p, p1, tip, p2], u, (p[0] + u[0] * limit * h, p[1] + u[1] * limit * h))
        if join == "miter":
            return bevel
        # A turn back: the miter runs on along d0 for ever, clipped.
        far = (limit * h + 2 * h)
        region = [p, p1, (p1[0] + d0[0] * far, p1[1] + d0[1] * far), (p2[0] + d0[0] * far, p2[1] + d0[1] * far), p2]
        return clip(region, d0, (p[0] + d0[0] * limit * h, p[1] + d0[1] * limit * h))
    if join == "bevel":
        return bevel
    return arcs_region(p, d0, d1, k0, k1, h, limit, n0, n1, p1, p2)


def arcs_region(p, d0, d1, k0, k1, h, limit, n0, n1, p1, p2):
    """An arcs join (svg2/painting.md, TermLineJoinShape,
    CurvatureCalculation and ArcsLinejoinFallback)."""

    def circle(k, d, end):
        if k == 0:
            return None
        centre = (p[0] - d[1] / k, p[1] + d[0] / k)
        r = math.hypot(end[0] - centre[0], end[1] - centre[1])
        return [centre, r, ((end[0] - centre[0]) / r, (end[1] - centre[1]) / r)]

    c0, c1 = circle(k0, d0, p1), circle(k1, d1, p2)

    def grow(c, delta):
        return [(c[0][0] - delta * c[2][0], c[0][1] - delta * c[2][1]), c[1] + delta, c[2]]

    def roots(a, b, c):
        if abs(a) < 1e-14:
            return [-c / b] if b else []
        disc = b * b - 4 * a * c
        if disc < 0:
            return []
        return [(-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)]

    candidates = []
    if c0 and c1:
        (a, ra, _), (b, rb, _) = c0, c1
        dx, dy = b[0] - a[0], b[1] - a[1]
        dist = math.hypot(dx, dy)
        if 0 < dist <= ra + rb and dist >= abs(ra - rb):
            l = (ra * ra - rb * rb + dist * dist) / (2 * dist)
            hh = math.sqrt(max(ra * ra - l * l, 0))
            m = (a[0] + dx * l / dist, a[1] + dy * l / dist)
            candidates = [(m[0] - dy * hh / dist, m[1] + dx * hh / dist), (m[0] + dy * hh / dist, m[1] - dx * hh / dist)]
            arcs_region.branch = "circles meet"
        elif dist < abs(ra - rb):
            arcs_region.branch = "one encloses the other"
            big, small = (c0, c1) if ra >= rb else (c1, c0)
            span = big[1] - small[1]
            d0v = (big[0][0] - small[0][0], big[0][1] - small[0][1])
            ev = (big[2][0] + small[2][0], big[2][1] + small[2][1])
            ms = [m for m in roots(ev[0] ** 2 + ev[1] ** 2 - 4, 2 * (d0v[0] * ev[0] + d0v[1] * ev[1]) + 4 * span, d0v[0] ** 2 + d0v[1] ** 2 - span * span) if 0 <= m <= span / 2]
            if ms:
                m = min(ms)
                g, k = grow(big, -m), grow(small, m)
                big[:], small[:] = g, k
                gx, gy = k[0][0] - g[0][0], k[0][1] - g[0][1]
                gl = math.hypot(gx, gy)
                candidates = [(g[0][0] + gx / gl * g[1], g[0][1] + gy / gl * g[1])]
        else:
            arcs_region.branch = "circles apart"
            d0v = (c0[0][0] - c1[0][0], c0[0][1] - c1[0][1])
            ev = (c0[2][0] - c1[2][0], c0[2][1] - c1[2][1])
            total = c0[1] + c1[1]
            ms = [m for m in roots(ev[0] ** 2 + ev[1] ** 2 - 4, -2 * (d0v[0] * ev[0] + d0v[1] * ev[1]) - 4 * total, d0v[0] ** 2 + d0v[1] ** 2 - total * total) if m >= 0]
            if ms:
                m = min(ms)
                g, k = grow(c0, m), grow(c1, m)
                c0[:], c1[:] = g, k
                gx, gy = k[0][0] - g[0][0], k[0][1] - g[0][1]
                gl = math.hypot(gx, gy)
                candidates = [(g[0][0] + gx / gl * g[1], g[0][1] + gy / gl * g[1])]
    else:
        c = c0 or c1
        end, along = (p2, d1) if c0 else (p1, d0)
        wx, wy = c[0][0] - end[0], c[0][1] - end[1]
        t = wx * along[0] + wy * along[1]
        off = wx * along[1] - wy * along[0]
        if abs(off) <= c[1]:
            arcs_region.branch = "circle meets line"
            hh = math.sqrt(c[1] ** 2 - off ** 2)
            candidates = [(end[0] + along[0] * (t - hh), end[1] + along[1] * (t - hh)), (end[0] + along[0] * (t + hh), end[1] + along[1] * (t + hh))]
        else:
            arcs_region.branch = "circle apart from line"
            k = c[2][0] * along[1] - c[2][1] * along[0]
            deltas = []
            for delta in ((off - c[1]) / (1 + k) if 1 + k else None, (off + c[1]) / (k - 1) if k - 1 else None):
                if delta is not None and c[1] + delta > 0:
                    deltas.append(delta)
            if deltas:
                delta = min(deltas, key=abs)
                c[:] = grow(c, delta)
                s = (c[0][0] - end[0]) * along[0] + (c[0][1] - end[1]) * along[1]
                candidates = [(end[0] + along[0] * s, end[1] + along[1] * s)]

    if not candidates:
        arcs_region.branch += ", never touching"
        cross = d0[0] * d1[1] - d0[1] * d1[0]
        if cross == 0 and d0[0] * d1[0] + d0[1] * d1[1] < 0:
            return [p, p1, (p1[0] + d0[0] * limit * h, p1[1] + d0[1] * limit * h), (p2[0] + d0[0] * limit * h, p2[1] + d0[1] * limit * h), p2]
        return join_region(p, d0, d1, 0, 0, h, "miter-clip", limit)

    def far(x):
        return (x[0] - p[0]) ** 2 + (x[1] - p[1]) ** 2

    def onward(x):
        """How far on from the first edge's end it reaches x."""
        if not c0:
            t = (x[0] - p1[0]) * d0[0] + (x[1] - p1[1]) * d0[1]
            return t if t >= 0 else math.inf
        start = math.atan2(p1[1] - c0[0][1], p1[0] - c0[0][0])
        sweep = math.atan2(x[1] - c0[0][1], x[0] - c0[0][0]) - start
        way = (p1[0] - c0[0][0]) * d0[1] - (p1[1] - c0[0][1]) * d0[0]
        sweep = sweep if way >= 0 else -sweep
        return sweep + 2 * math.pi if sweep < 0 else sweep

    # The meeting nearest p; of two as near, the one reached first.
    tip = candidates[0]
    for x in candidates[1:]:
        fx, ft = far(x), far(tip)
        if fx < ft - 1e-9 * (fx + ft) or (fx <= ft + 1e-9 * (fx + ft) and onward(x) < onward(tip)):
            tip = x

    def run(c, a, b, at, heading):
        """Along circle c from a to b, the way it runs where it has the
        edge's heading, at the point at."""
        start = math.atan2(a[1] - c[0][1], a[0] - c[0][0])
        sweep = math.atan2(b[1] - c[0][1], b[0] - c[0][0]) - start
        way = (at[0] - c[0][0]) * heading[1] - (at[1] - c[0][1]) * heading[0]
        if way >= 0:
            while sweep < 0:
                sweep += 2 * math.pi
        else:
            while sweep > 0:
                sweep -= 2 * math.pi
        return [(c[0][0] + c[1] * math.cos(start + sweep * k / 1024), c[0][1] + c[1] * math.sin(start + sweep * k / 1024)) for k in range(1, 1024)]

    region = [p, p1] + (run(c0, p1, tip, p1, d0) if c0 else []) + [tip] + (run(c1, tip, p2, p2, d1) if c1 else []) + [p2]

    u = (n0[0] + n1[0], n0[1] + n1[1])
    ul = math.hypot(*u)
    u = (u[0] / ul, u[1] / ul) if ul > 1e-9 else d0
    w = (tip[0] - p[0], tip[1] - p[1])
    chord = math.hypot(*w)
    bend = u[0] * w[1] - u[1] * w[0]
    angle = math.atan2(abs(bend), u[0] * w[0] + u[1] * w[1])
    length = 0 if chord == 0 else (chord * angle / math.sin(angle) if angle > 1e-12 else chord)
    reach = limit * h
    if length > reach:
        if angle > 1e-12:
            radius = chord / (2 * math.sin(angle))
            phi = reach / radius
        else:
            radius, phi = None, 0.0
        side = 1 if bend >= 0 else -1
        v = (-u[1] * side, u[0] * side)
        if radius is None:
            q = (p[0] + u[0] * reach, p[1] + u[1] * reach)
        else:
            q = (p[0] + radius * math.sin(phi) * u[0] + radius * (1 - math.cos(phi)) * v[0],
                 p[1] + radius * math.sin(phi) * u[1] + radius * (1 - math.cos(phi)) * v[1])
        normal = (math.cos(phi) * u[0] + math.sin(phi) * v[0], math.cos(phi) * u[1] + math.sin(phi) * v[1])
        region = clip(region, normal, q)
    return region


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

    def corner(p, s0, s1):
        region = join_region(p, tangent(s0, 1.0), tangent(s1, 0.0), curvature(s0, 1), curvature(s1, 0), h, join, limit)
        if region:
            polygons.append(region)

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
        segments = [s for s in segments if ends(s)[0] != ends(s)[1] or (not is_arc(s) and len(s) == 4 and any(q != s[0] for q in s[1:]))]
        if not segments:
            continue
        for segment in segments:
            sweep(segment)
        for s0, s1 in zip(segments, segments[1:]):
            corner(ends(s1)[0], s0, s1)
        if closed:
            corner(ends(segments[0])[0], segments[-1], segments[0])
        else:
            end(ends(segments[0])[0], tangent(segments[0], 0.0), -1)
            end(ends(segments[-1])[1], tangent(segments[-1], 1.0), 1)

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
