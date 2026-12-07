"""A clip cuts the pixels its edge crosses exactly (D63).

In a pixel the clip's edge crosses, the pieces between the edges of the
clipped content and of the clip take the content's colour, its shapes laid
over in order, where they are inside the clip, each by its exact rational
area. A pixel wholly inside the clip lays the content's shapes over by
their exact coverages, as any drawing does. The expected PNG cells are
computed from literal rectangles alone: no clipPath, renderer or browser
pixels.
"""
from fractions import Fraction as F
import re

from unitgen import Unit, png


unit = Unit('clip-edges-exact', 96, 72,
            'A clip cuts the pixels its edge crosses exactly: a content edge '
            'on the clip edge keeps its coverage once, a shape under another '
            'shows nowhere the other covers, crossing edges take the area '
            'they cross, clip children that meet inside a pixel cover it '
            'whole, and nested clips, even-odd holes and group opacity cut '
            'the same way, a sloping edge as a level one.', ground=False)

RED = (1, 0, 0)
LIME = (0, 1, 0)
BLUE = (0, 0, 1)


def box(x0, y0, x1, y1):
    return tuple(F(str(v)) for v in (x0, y0, x1, y1))


def inside(b, x, y):
    return b[0] < x < b[2] and b[1] < y < b[3]


def area(b, x, y):
    return max(F(0), min(b[2], F(x + 1)) - max(b[0], F(x))) * max(F(0), min(b[3], F(y + 1)) - max(b[1], F(y)))


def drawing(shapes, clip, edges, opacity=F(1)):
    """24 by 24 pixels: shapes (box, colour, alpha) laid over in order,
    clip a test of points, edges the clip's boxes, the group scaled by
    opacity; straight colours."""
    xs_all = {v for b, _, _ in shapes for v in (b[0], b[2])} | {v for b in edges for v in (b[0], b[2])}
    ys_all = {v for b, _, _ in shapes for v in (b[1], b[3])} | {v for b in edges for v in (b[1], b[3])}
    rows = []
    for y in range(24):
        row = []
        for x in range(24):
            xs = sorted({F(x), F(x + 1)} | {min(max(v, F(x)), F(x + 1)) for v in xs_all})
            ys = sorted({F(y), F(y + 1)} | {min(max(v, F(y)), F(y + 1)) for v in ys_all})
            pieces = [(a, b, c, d) for a, b in zip(xs, xs[1:]) for c, d in zip(ys, ys[1:])]
            covered = sum((b - a) * (d - c) for a, b, c, d in pieces if clip((a + b) / 2, (c + d) / 2))
            sum_ = [F(0)] * 4
            if covered == 1:
                # wholly inside the clip: each shape by its coverage
                for b, rgb, alpha in shapes:
                    k = area(b, x, y) * alpha
                    source = [rgb[0] * k, rgb[1] * k, rgb[2] * k, k]
                    sum_ = [s + v * (1 - k) for s, v in zip(source, sum_)]
            elif covered:
                for a, b, c, d in pieces:
                    mx, my = (a + b) / 2, (c + d) / 2
                    if not clip(mx, my):
                        continue
                    color = [F(0)] * 4
                    for s, rgb, alpha in shapes:
                        if inside(s, mx, my):
                            source = [rgb[0] * alpha, rgb[1] * alpha, rgb[2] * alpha, alpha]
                            color = [p + v * (1 - alpha) for p, v in zip(source, color)]
                    piece = (b - a) * (d - c)
                    sum_ = [p + piece * v for p, v in zip(sum_, color)]
            sum_ = [v * opacity for v in sum_]
            alpha = sum_[3]
            row.append(tuple(float(v / alpha) for v in sum_[:3]) + (float(alpha),) if alpha else (0, 0, 0, 0))
        rows.append(row)
    return f'<image width="24" height="24" href="{png(rows)}"/>'


def rect(b, extra=''):
    return f'<rect x="{float(b[0]):g}" y="{float(b[1]):g}" width="{float(b[2] - b[0]):g}" height="{float(b[3] - b[1]):g}" {extra}/>'


def cell(name, content, shapes, clip, edges, opacity=F(1)):
    i = len(unit.cells)
    x, y = i % 4 * 24, i // 4 * 24
    content = re.sub(r'(id="|#)([A-Za-z][\w-]*)', lambda m: m[1] + name + '-' + m[2], content)
    unit.cell(name, (x, y, 24, 24),
              f'<svg x="{x}" y="{y}" width="24" height="24">{content}</svg>',
              f'<g transform="translate({x} {y})">{drawing(shapes, clip, edges, opacity)}</g>')


whole = box(0, 0, 24, 24)
frame = box(3.25, 4.5, 18.75, 19.75)

# A shape the size of its clip: each edge pixel keeps its coverage once.
cell('coincident-edge',
     f'<defs><clipPath id="c">{rect(frame)}</clipPath></defs>{rect(frame, "fill=\"lime\" clip-path=\"url(#c)\"")}',
     [(frame, LIME, F(1))], lambda x, y: inside(frame, x, y), [frame])

# A shape over another under the clip edge: the one below shows nowhere.
cell('background-under-edge',
     f'<defs><clipPath id="c">{rect(frame)}</clipPath></defs><g clip-path="url(#c)">{rect(whole, "fill=\"red\"")}{rect(whole, "fill=\"lime\"")}</g>',
     [(whole, RED, F(1)), (whole, LIME, F(1))], lambda x, y: inside(frame, x, y), [frame])

# Translucent shapes, one of them on the clip's left and top edges.
blue = box(3.25, 4.5, 14.5, 15.25)
cell('translucent-under-edge',
     f'<defs><clipPath id="c">{rect(frame)}</clipPath></defs><g clip-path="url(#c)">{rect(whole, "fill=\"red\" fill-opacity=\".5\"")}{rect(blue, "fill=\"blue\" fill-opacity=\".5\"")}</g>',
     [(whole, RED, F(1, 2)), (blue, BLUE, F(1, 2))], lambda x, y: inside(frame, x, y), [frame])

# Edges that cross: the area they cross, as a product of coverages has it.
band = box(0, 6.5, 24, 17.5)
columns = box(4.25, 0, 19.75, 24)
cell('crossing-edges',
     f'<defs><clipPath id="c">{rect(columns)}</clipPath></defs>{rect(band, "fill=\"lime\" clip-path=\"url(#c)\"")}',
     [(band, LIME, F(1))], lambda x, y: inside(columns, x, y), [columns])

# Two children of the clip that meet inside a pixel cover it whole.
left, right = box(2, 3, 9.5, 20.5), box(9.5, 3, 21.25, 20.5)
cell('children-meeting',
     f'<defs><clipPath id="c">{rect(left)}{rect(right)}</clipPath></defs>{rect(whole, "fill=\"lime\" clip-path=\"url(#c)\"")}',
     [(whole, LIME, F(1))], lambda x, y: inside(left, x, y) or inside(right, x, y) or (x == F('9.5') and 3 < y < F('20.5')), [left, right])

# A clip clipped by another, the shape on their shared left edge.
outer, inner = box(3.25, 4.5, 18.75, 19.5), box(3.25, 2, 20, 17.25)
shape = box(3.25, 2, 16.5, 22)
cell('nested-clip',
     f'<defs><clipPath id="o">{rect(outer)}</clipPath><clipPath id="c" clip-path="url(#o)">{rect(inner)}</clipPath></defs>{rect(shape, "fill=\"lime\" clip-path=\"url(#c)\"")}',
     [(shape, LIME, F(1))], lambda x, y: inside(outer, x, y) and inside(inner, x, y), [outer, inner])

# An even-odd hole: the frame between the two rectangles.
ring, hole = box(3.25, 3.5, 20.75, 20.5), box(8.25, 8.5, 15.75, 15.5)
path = (f'M{float(ring[0]):g} {float(ring[1]):g}H{float(ring[2]):g}V{float(ring[3]):g}H{float(ring[0]):g}Z'
        f'M{float(hole[0]):g} {float(hole[1]):g}H{float(hole[2]):g}V{float(hole[3]):g}H{float(hole[0]):g}Z')
cell('evenodd-hole',
     f'<defs><clipPath id="c"><path d="{path}" clip-rule="evenodd"/></clipPath></defs>{rect(ring, "fill=\"lime\" clip-path=\"url(#c)\"")}',
     [(ring, LIME, F(1))], lambda x, y: inside(ring, x, y) and not inside(hole, x, y), [ring, hole])

# The group's opacity scales what its clip keeps.
cell('group-opacity',
     f'<defs><clipPath id="c">{rect(frame)}</clipPath></defs><g clip-path="url(#c)" opacity=".5">{rect(whole, "fill=\"red\"")}{rect(frame, "fill=\"lime\"")}</g>',
     [(whole, RED, F(1)), (frame, LIME, F(1))], lambda x, y: inside(frame, x, y), [frame], F(1, 2))

def polygon_area(points, x, y):
    """The area of a convex polygon within the pixel at x, y: the polygon
    cut by the pixel's four sides, then the shoelace."""
    def cut(points, inside, cross):
        out = []
        for i, p in enumerate(points):
            q = points[(i + 1) % len(points)]
            if inside(p):
                out.append(p)
            if inside(p) != inside(q):
                out.append(cross(p, q))
        return out
    sides = [
        (lambda p: p[0] >= x, lambda p, q: (F(x), p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))),
        (lambda p: p[0] <= x + 1, lambda p, q: (F(x + 1), p[1] + (q[1] - p[1]) * (x + 1 - p[0]) / (q[0] - p[0]))),
        (lambda p: p[1] >= y, lambda p, q: (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), F(y))),
        (lambda p: p[1] <= y + 1, lambda p, q: (p[0] + (q[0] - p[0]) * (y + 1 - p[1]) / (q[1] - p[1]), F(y + 1))),
    ]
    for inside, cross in sides:
        if not points:
            return F(0)
        points = cut(points, inside, cross)
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1]))) / 2


# A triangle clipped by itself: its sloping edges keep their coverage once.
triangle = [(F('2.5'), F('20.75')), (F('12.25'), F('2.5')), (F('21.5'), F('17.25'))]
points = ' '.join(f'{float(x):g},{float(y):g}' for x, y in triangle)
i = len(unit.cells)
x, y = i % 4 * 24, i // 4 * 24
rows = [[(0, 1, 0, float(polygon_area(triangle, px, py))) for px in range(24)] for py in range(24)]
unit.cell('sloping-coincident', (x, y, 24, 24),
          f'<svg x="{x}" y="{y}" width="24" height="24"><defs><clipPath id="sloping-coincident-c"><polygon points="{points}"/></clipPath></defs>'
          f'<polygon points="{points}" fill="lime" clip-path="url(#sloping-coincident-c)"/></svg>',
          f'<g transform="translate({x} {y})"><image width="24" height="24" href="{png(rows)}"/></g>')

unit.write()
