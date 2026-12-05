"""Independent pixel values for bicubic mesh patches, as the SVG 2 draft of
2016 defines them (svg2-2016/pservers.md, MeshPatchPainting; D57).

The patches are axis-aligned rectangles with straight sides, so a point's
place in its patch's unit square is its offset over the patch's size. The
corners' derivatives along each row and column of the grid are the draft's
monotone ones: the secants over the distances between corners, their mean
inside, none at an extremum, at most three times either secant, and at the
ends the derivative of the quadratic through the end and the next corner
with the next corner's derivative, or along a line of one patch the secant.
The colour is the bicubic Hermite patch of the corner values with those
derivatives times the patch's side, the cross derivatives none, clamped.
"""
from unitgen import Unit, png


def derivatives(values, places):
    """The draft's derivatives along one line of the grid."""
    n = len(values) - 1
    secants = [(values[k + 1] - values[k]) / (places[k + 1] - places[k]) if places[k + 1] != places[k] else 0.0 for k in range(n)]
    if n == 1:
        return [secants[0], secants[0]]
    slopes = [0.0] * (n + 1)
    for k in range(1, n):
        a, b = secants[k - 1], secants[k]
        if a * b <= 0:
            slopes[k] = 0.0
            continue
        d = (a + b) / 2
        if abs(d) > abs(3 * a):
            d = 3 * a
        if abs(d) > abs(3 * b):
            d = 3 * b
        slopes[k] = d
    slopes[0] = 2 * secants[0] - slopes[1]
    slopes[n] = 2 * secants[n - 1] - slopes[n - 1]
    return slopes


def hermite(t):
    return (2 * t ** 3 - 3 * t ** 2 + 1, -2 * t ** 3 + 3 * t ** 2, t ** 3 - 2 * t ** 2 + t, t ** 3 - t ** 2)


def mesh(xs, ys, colors, attributes='gradientUnits="userSpaceOnUse"', start=None):
    """The meshgradient of straight patches between xs and ys, its corners'
    colours colors[row][column], bicubic, of the attributes given, its x and
    y the first corner's or start."""
    rows, columns = len(ys) - 1, len(xs) - 1

    def stop(x, y, color=None):
        attributes = f' stop-color="rgb({color[0] * 100:.4f}% {color[1] * 100:.4f}% {color[2] * 100:.4f}%)" stop-opacity="{color[3]}"' if color else ""
        return f'<stop path="L {x} {y}"{attributes}/>'

    x, y = start or (xs[0], ys[0])
    out = [f'<meshgradient id="{{id}}" {attributes} x="{x}" y="{y}" type="bicubic">']
    for i in range(rows):
        out.append("<meshrow>")
        for j in range(columns):
            stops = []
            if i == 0:
                stops.append(stop(xs[j + 1], ys[i], colors[i][j]))
            stops.append(stop(xs[j + 1], ys[i + 1], colors[i][j + 1]))
            stops.append(stop(xs[j], ys[i + 1], colors[i + 1][j + 1]))
            if j == 0:
                stops.append(stop(xs[j], ys[i], colors[i + 1][j]))
            out.append("<meshpatch>" + "".join(stops) + "</meshpatch>")
        out.append("</meshrow>")
    out.append("</meshgradient>")
    return "".join(out)


def pixels(xs, ys, colors, size=32):
    rows, columns = len(ys) - 1, len(xs) - 1
    along = [[derivatives([colors[i][j][k] for j in range(columns + 1)], xs) for k in range(4)] for i in range(rows + 1)]
    down = [[derivatives([colors[i][j][k] for i in range(rows + 1)], ys) for k in range(4)] for j in range(columns + 1)]
    image = []
    for py in range(size):
        line = []
        for px in range(size):
            x, y = px + 0.5, py + 0.5
            if not (xs[0] <= x <= xs[-1] and ys[0] <= y <= ys[-1]):
                line.append((0, 0, 0, 0))
                continue
            j = max(k for k in range(columns) if xs[k] <= x)
            i = max(k for k in range(rows) if ys[k] <= y)
            w, h = xs[j + 1] - xs[j], ys[i + 1] - ys[i]
            u, v = (x - xs[j]) / w, (y - ys[i]) / h
            bu, bv = hermite(u), hermite(v)
            color = []
            for k in range(4):
                total = 0.0
                for row in range(2):
                    for column in range(2):
                        ci, cj = i + row, j + column
                        total += colors[ci][cj][k] * bu[column] * bv[row]
                        total += along[ci][k][cj] * w * bu[column + 2] * bv[row]
                        total += down[cj][k][ci] * h * bu[column] * bv[row + 2]
                color.append(min(max(total, 0.0), 1.0))
            line.append(tuple(color))
        image.append(line)
    return image


R, G, B, W, K = (1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1), (1, 1, 1, 1), (0, 0, 0, 1)
CASES = [
    # Three columns of unequal widths and two rows: monotone runs, an
    # extremum and the ends.
    ("grid", [0, 6, 20, 32], [0, 12, 32], [[R, (1, .5, 0, 1), G, B], [K, (.2, .2, .2, 1), W, (0, 1, 1, 1)], [B, G, R, K]]),
    # One patch: each line of the grid is the secant.
    ("one-patch", [0, 32], [0, 32], [[R, G], [B, W]]),
    # A steep run clamped at three times its secant.
    ("steep", [0, 4, 8, 32], [0, 32], [[K, (.05, .05, .05, 1), (.1, .1, .1, 1), W], [K, (.05, .05, .05, 1), (.1, .1, .1, 1), W]]),
    # An extremum in the middle of a row: none there.
    ("extremum", [0, 16, 32], [0, 32], [[K, W, K], [W, K, W]]),
    # Two rows of unequal heights.
    ("rows", [0, 32], [0, 8, 32], [[R, B], [G, R], [B, G]]),
    # Opacity is a channel interpolated so too.
    ("opacity", [0, 16, 32], [0, 32], [[(1, 0, 0, 0), (1, 0, 0, 1), (1, 0, 0, .2)], [(0, 0, 1, 1), (0, 0, 1, .1), (0, 0, 1, 1)]]),
]
# The draft's transform attribute, and percentages of the box in box units:
# each the mesh in its own units, its attributes and start, and where its
# corners land in the cell.
PLACED = [
    ("transform", [0, 8, 16], [0, 16], [[R, W, B], [G, K, R]], 'gradientUnits="userSpaceOnUse" transform="scale(2)"', None, [0, 16, 32], [0, 32]),
    ("box-percent", [.25, .5, .75], [0, 1], [[B, R, G], [W, B, K]], 'gradientUnits="objectBoundingBox"', ("25%", "0%"), [8, 16, 24], [0, 32]),
]

unit = Unit("mesh-reference-bicubic", 128, 64, """Bicubic mesh patches as the
SVG 2 draft of 2016 paints them: the corners' derivatives along the grid's
rows and columns monotone, from the secants over the distances between
corners, none at an extremum, at most three times a secant, at the ends from
a quadratic, along a line of one patch the secant; the colour the Hermite
patch of the corners with them, the cross derivatives none (D57). Expected
images are the formula at pixel centres.""", ground=False)
for k, (name, xs, ys, colors) in enumerate(CASES):
    x, y = k % 4 * 32, k // 4 * 32
    definition = mesh(xs, ys, colors).replace("{id}", f"b{k}")
    test = f'<g transform="translate({x} {y})"><defs>{definition}</defs><rect width="32" height="32" fill="url(#b{k})"/></g>'
    unit.cell(name, (x, y, 32, 32), test, f'<image x="{x}" y="{y}" width="32" height="32" href="{png(pixels(xs, ys, colors))}"/>', tolerance=3)
for k, (name, xs, ys, colors, attributes, start, dxs, dys) in enumerate(PLACED, len(CASES)):
    x, y = k % 4 * 32, k // 4 * 32
    definition = mesh(xs, ys, colors, attributes, start).replace("{id}", f"b{k}")
    test = f'<g transform="translate({x} {y})"><defs>{definition}</defs><rect width="32" height="32" fill="url(#b{k})"/></g>'
    unit.cell(name, (x, y, 32, 32), test, f'<image x="{x}" y="{y}" width="32" height="32" href="{png(pixels(dxs, dys, colors))}"/>', tolerance=3)
unit.write()
