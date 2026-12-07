"""Elements that meet inside a pixel are cut exactly (D64).

A pixel two or more elements cover in part is cut into the pieces between
all their edges; each piece takes the colour the drawing lays there, its
shapes laid over in order where the piece is inside them, its groups'
opacity, clip, mask and blending applied to the piece, and the pixel is
the sum of the pieces by their exact rational areas. Two shapes that meet
leave no seam between them, a shape laid exactly over another hides it
whole, and a stroke hides the edge of the fill it outlines. The expected
PNG cells are computed from literal rectangles alone: no renderer or
browser pixels.
"""
from fractions import Fraction as F
import re

from unitgen import Unit, png


unit = Unit('seams-exact', 96, 72,
            'Elements that meet inside a pixel are cut exactly: abutting '
            'shapes leave no seam, a shape over its twin hides it whole, '
            'translucent neighbours keep their own alpha, a group\'s '
            'opacity, clip, mask and blending apply to the pieces, and a '
            'stroke hides the edge of its fill.', ground=False)

RED = (1, 0, 0)
LIME = (0, 1, 0)
BLUE = (0, 0, 1)
WHITE = (1, 1, 1)
YELLOW = (1, 1, 0)
CYAN = (0, 1, 1)


def box(x0, y0, x1, y1):
    return tuple(F(str(v)) for v in (x0, y0, x1, y1))


def inside(b, x, y):
    return b[0] < x < b[2] and b[1] < y < b[3]


def rect(b, rgb, alpha=F(1)):
    return ('shape', lambda x, y: inside(b, x, y), [b], rgb, alpha)


def frame(outer, inner, rgb, alpha=F(1)):
    return ('shape', lambda x, y: inside(outer, x, y) and not inside(inner, x, y), [outer, inner], rgb, alpha)


def group(children, opacity=F(1), clip=None, mask=F(1), blend='normal'):
    return ('group', children, opacity, clip, mask, blend)


def over(source, backdrop, blend):
    """source laid over backdrop, both premultiplied."""
    sa, da = source[3], backdrop[3]
    if blend == 'multiply':
        color = [s * (1 - da) + d * (1 - sa) + s * d for s, d in zip(source[:3], backdrop[:3])]
    else:
        color = [s + d * (1 - sa) for s, d in zip(source[:3], backdrop[:3])]
    return color + [sa + da * (1 - sa)]


def colour(items, x, y):
    """What items lay at the point x, y, premultiplied."""
    out = [F(0)] * 4
    for item in items:
        if item[0] == 'shape':
            _, test, _, rgb, alpha = item
            if test(x, y):
                out = over([rgb[0] * alpha, rgb[1] * alpha, rgb[2] * alpha, alpha], out, 'normal')
        else:
            _, children, opacity, clip, mask, blend = item
            if clip and not any(inside(b, x, y) for b in clip):
                continue
            k = opacity * mask
            out = over([v * k for v in colour(children, x, y)], out, blend)
    return out


def boxes(items):
    for item in items:
        if item[0] == 'shape':
            yield from item[2]
        else:
            yield from item[3] or []
            yield from boxes(item[1])


def drawing(items):
    """24 by 24 pixels of items, each cut at every edge; straight colours."""
    xs_all = {v for b in boxes(items) for v in (b[0], b[2])}
    ys_all = {v for b in boxes(items) for v in (b[1], b[3])}
    rows = []
    for y in range(24):
        row = []
        for x in range(24):
            xs = sorted({F(x), F(x + 1)} | {min(max(v, F(x)), F(x + 1)) for v in xs_all})
            ys = sorted({F(y), F(y + 1)} | {min(max(v, F(y)), F(y + 1)) for v in ys_all})
            total = [F(0)] * 4
            for a, b in zip(xs, xs[1:]):
                for c, d in zip(ys, ys[1:]):
                    piece = colour(items, (a + b) / 2, (c + d) / 2)
                    total = [t + (b - a) * (d - c) * v for t, v in zip(total, piece)]
            alpha = total[3]
            row.append(tuple(float(v / alpha) for v in total[:3]) + (float(alpha),) if alpha else (0, 0, 0, 0))
        rows.append(row)
    return f'<image width="24" height="24" href="{png(rows)}"/>'


def svg_rect(b, extra=''):
    return f'<rect x="{float(b[0]):g}" y="{float(b[1]):g}" width="{float(b[2] - b[0]):g}" height="{float(b[3] - b[1]):g}" {extra}/>'


def cell(name, content, items):
    i = len(unit.cells)
    x, y = i % 4 * 24, i // 4 * 24
    content = re.sub(r'(id="|#)([A-Za-z][\w-]*)', lambda m: m[1] + name + '-' + m[2], content)
    unit.cell(name, (x, y, 24, 24),
              f'<svg x="{x}" y="{y}" width="24" height="24">{content}</svg>',
              f'<g transform="translate({x} {y})">{drawing(items)}</g>')


whole = box(0, 0, 24, 24)
left = box(3.25, 4.5, 11.5, 19.75)
right = box(11.5, 4.5, 20.75, 19.75)
frame_box = box(3.25, 4.5, 18.75, 19.75)

# Two shapes that meet inside a pixel cover it whole there: no seam.
cell('abutting-same',
     svg_rect(left, 'fill="lime"') + svg_rect(right, 'fill="lime"'),
     [rect(left, LIME), rect(right, LIME)])

# Neighbours of two colours over a third: none of it shows between them.
cell('abutting-colors',
     svg_rect(whole, 'fill="blue"') + svg_rect(left, 'fill="red"') + svg_rect(right, 'fill="lime"'),
     [rect(whole, BLUE), rect(left, RED), rect(right, LIME)])

# A shape exactly over its twin hides it whole, at its edges too.
cell('coincident',
     svg_rect(frame_box, 'fill="red"') + svg_rect(frame_box, 'fill="lime"'),
     [rect(frame_box, RED), rect(frame_box, LIME)])

# Translucent neighbours keep their own alpha where they meet.
cell('translucent-abutting',
     svg_rect(whole, 'fill="white"') + svg_rect(left, 'fill="blue" fill-opacity=".5"') + svg_rect(right, 'fill="blue" fill-opacity=".5"'),
     [rect(whole, WHITE), rect(left, BLUE, F(1, 2)), rect(right, BLUE, F(1, 2))])

# A group's opacity scales its content cut whole.
cell('group-opacity',
     f'<g opacity=".5">{svg_rect(left, "fill=\"lime\"")}{svg_rect(right, "fill=\"lime\"")}</g>',
     [group([rect(left, LIME), rect(right, LIME)], opacity=F(1, 2))])

# A shape on a clipped group's clip edge hides what the clip kept there.
cell('outline-over-clip',
     f'<defs><clipPath id="c">{svg_rect(frame_box)}</clipPath></defs><g clip-path="url(#c)">{svg_rect(whole, "fill=\"red\"")}</g>{svg_rect(frame_box, "fill=\"lime\"")}',
     [group([rect(whole, RED)], clip=[frame_box]), rect(frame_box, LIME)])

# A stroke centred on its fill's edge hides that edge whole.
fill = box(4.25, 5.75, 18.25, 17.75)
outer = box(3.75, 5.25, 18.75, 18.25)
inner = box(4.75, 6.25, 17.75, 17.25)
cell('stroke-on-fill',
     svg_rect(fill, 'fill="lime" stroke="red" stroke-width="1"'),
     [rect(fill, LIME), frame(outer, inner, RED)])

# A masked group's content meets a shape outside it with no seam.
cell('mask-abutting',
     f'<defs><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24"><rect width="24" height="24" fill="white"/></mask></defs>'
     f'<g mask="url(#m)">{svg_rect(left, "fill=\"lime\"")}</g>{svg_rect(right, "fill=\"lime\"")}',
     [group([rect(left, LIME)]), rect(right, LIME)])

# A blended group's content cut whole: multiplied where it is whole.
cell('multiply-abutting',
     f'{svg_rect(whole, "fill=\"yellow\"")}<g style="mix-blend-mode: multiply">{svg_rect(left, "fill=\"cyan\"")}{svg_rect(right, "fill=\"cyan\"")}</g>',
     [rect(whole, YELLOW), group([rect(left, CYAN), rect(right, CYAN)], blend='multiply')])

unit.write()
