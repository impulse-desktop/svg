"""stroke-dense-bevel-areas: dense bevel turns of two neighbouring map
boundaries. The unit is written by hand; this writes its expected drawing.

Each path's stroke is the union of its straight bands, each segment moved
half the width to either side, and of a bevel triangle at each turn, the
vertex and the two outer corners of the bands that meet there. Each pixel
is cut into the pieces between every edge of the fills and strokes; a
piece takes the paints over it laid in order, each path's fill then its
stroke (D64). The bands' corners are not rational, so the areas are of
doubles, within far less than a stored unit of exact.
"""
import math
import re

from pieces import Region, pixels, straight
from unitgen import ROOT, expect, png

text = open(f'{ROOT}/tst/unit/stroke-dense-bevel-areas.svg').read()
expected = open(f'{ROOT}/tst/expect/stroke-dense-bevel-areas.svg').read()
names = re.findall(r'<g id="([^"]+)" data-box="([^"]+)"', expected)


def colour(value, opacity):
    v = int(value[1:], 16)
    rgb = [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]
    return [c * opacity for c in rgb] + [opacity]


def polygon(d):
    numbers = [float(v) for v in re.findall(r'-?[\d.]+(?:e-?\d+)?', d)]
    assert re.fullmatch(r'M[^MZ]*Z', d.replace(' ', '')) or d.strip().endswith('Z')
    points = list(zip(numbers[0::2], numbers[1::2]))
    # A closing point on the first adds no segment.
    if points[-1] == points[0]:
        points.pop()
    return points


def stroke(points, width):
    """The stroke of a closed polygon with bevel joins, as convex pieces."""
    h = width / 2
    n = len(points)
    pieces = []

    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        return (dy / length * h, -dx / length * h)

    segments = [(points[i], points[(i + 1) % n]) for i in range(n) if points[i] != points[(i + 1) % n]]
    for a, b in segments:
        nx, ny = normal(a, b)
        pieces.append([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])
    for i in range(len(segments)):
        (u, v), (_, w) = segments[i - 1], segments[i]
        cross = (v[0] - u[0]) * (w[1] - v[1]) - (v[1] - u[1]) * (w[0] - v[0])
        if cross == 0:
            continue
        s = 1 if cross > 0 else -1
        (ax, ay), (bx, by) = normal(u, v), normal(v, w)
        pieces.append([v, (v[0] + s * ax, v[1] + s * ay), (v[0] + s * bx, v[1] + s * by)])
    return Region(pieces, 'union')


cells = []
for svg, (name, box) in zip(re.findall(r'<svg x="[^"]*" y="[^"]*" width="2" height="2" viewBox="0 0 2 2">(.*?)</svg>', text), names):
    items = []
    for path in re.findall(r'<path ([^>]*)/>', svg):
        attributes = dict(re.findall(r'([\w-]+)="([^"]*)"', path))
        points = polygon(attributes['d'])
        assert attributes['fill-rule'] == 'evenodd' and attributes['stroke-linejoin'] == 'bevel'
        items.append(('shape', Region([points], 'evenodd'), colour(attributes['fill'], float(attributes['fill-opacity']))))
        items.append(('shape', stroke(points, float(attributes['stroke-width'])), colour('#ffffff', float(attributes['stroke-opacity']))))
    x, y, w, h = map(int, box.split())
    cells.append((name, (x, y, w, h), f'<image x="{x}" y="{y}" width="2" height="2" href="{png(straight(pixels(items, 2, 2)))}"/>'))
expect('stroke-dense-bevel-areas', cells)
