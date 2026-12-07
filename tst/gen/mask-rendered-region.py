"""mask-rendered-region: a mask's region clips its rendered content. The unit
is written by hand; this writes its expected drawing.

Each pixel is cut into the pieces between the edges of the masked shape, of
the mask's content and of its region; a piece takes the masked shape's
colour scaled by the mask's value there, the content's luminance where the
piece is in both the content and the region, none elsewhere (D64). The
mask's content is a white rectangle, or two at half opacity, which compose
to three quarters where both are; the region starts on the content's edge
and so leaves it whole.
"""
from fractions import Fraction as F

from pieces import Region, pixels, rectangle, straight
from unitgen import expect, png

LIME = [0, 1, 0, 1]
q = F('1.25')
content = (q, q, F('3.25'), F('3.25'))
# The stroke of half a unit round the rectangle: its mitered outline.
stroke = Region([rectangle(F(1), F(1), F('3.5'), F('3.5')), rectangle(F('1.5'), F('1.5'), F(3), F(3))], 'evenodd')
# Dashes of two along the perimeter from the top left corner: the top side,
# whose dash ends at a corner and keeps its join there, and the bottom side
# the same way round; butt caps add nothing.
dashes = Region([rectangle(q, F(1), F('3.25'), F('1.5')), rectangle(F('3.25'), F(1), F('3.5'), q),
                 rectangle(q, F(3), F('3.25'), F('3.5')), rectangle(F(1), F('3.25'), q, F('3.5'))], 'union')
whole = Region([rectangle(F(0), F(0), F(8), F(8))])


def masked(shape, region, value=F(1), opacity=F(1)):
    """shape in lime under a mask of value within its content and region,
    at opacity: an 8 by 8 cell as a PNG."""
    x0, y0, x1, y1 = region
    kept = (max(content[0], x0), max(content[1], y0), min(content[2], x1), min(content[3], y1))
    clip = Region([rectangle(*kept)])
    rows = pixels([('group', [('shape', shape, LIME)], value * opacity, clip)], 8, 8)
    return png(straight(rows))


everywhere = (F(0), F(0), F(8), F(8))
box = (q, q, F('5.25'), F('5.25'))
cells = [
    ('containing-region', masked(stroke, everywhere)),
    ('bbox-region', masked(stroke, box)),
    ('user-region', masked(stroke, box)),
    ('use-inheritance', masked(stroke, box)),
    ('dashed-stroke', masked(dashes, box)),
    ('composed-content', masked(whole, box, F(3, 4))),
    ('alpha-mask', masked(stroke, box)),
    ('opacity', masked(stroke, box, opacity=F(1, 2))),
]
expect('mask-rendered-region', [
    (name, (i * 8, 0, 8, 8), f'<image x="{i * 8}" width="8" height="8" href="{uri}"/>')
    for i, (name, uri) in enumerate(cells)
])
