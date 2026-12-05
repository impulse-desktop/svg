"""stroke-linejoin-arcs: the arcs line join of SVG 2 (D4), against the ideal
stroke with its arcs joins, drawn as polygons filled nonzero by sweep.py."""
from sweep import path_data
from unitgen import Unit

unit = Unit("stroke-linejoin-arcs", 320, 192, """Each lime stroke matches
the ideal stroke drawn by plain fills. An arcs join extends each outer edge
past the corner along the circle of its curvature there, concentric with
the path's, or along its line, to where the two meet nearest the corner;
circles that do not meet change their radii by one amount, staying tangent
to their edges, the enclosing one shrinking and the other growing, or both
growing, till they touch; edges that turn back parallel and never touch end
in a rectangle half the limit long. The join is cut across the arc that
leaves the corner along the bisector and passes through its tip, where that
arc has run half the width times the limit. Straight segments join as
miter-clip, a curve tighter than the half width as round, and an exact turn
back turns the way its curves part (D4).""")

# Each case: its path, width and limit, and the scale it is drawn at, about
# (40, 32) at 2 and from the cell's corner at 1.
CASES = [
    ("circles-meet", "M 44 25.071797 A 8 8 0 0 0 40 32 A 8 8 0 0 0 47.517541 34.736161", 6, 4, 2),
    ("circles-apart", "M 36 25.071797 A 8 8 0 0 1 40 32 A 8 8 0 0 1 46.928203 36", 6, 4, 2),
    ("circle-enclosed", "M 44 25.071797 A 8 8 0 0 0 40 32 A 8 8 0 0 1 46.928203 28", 6, 4, 2),
    ("turn-back-apart", "M 44 25.071797 A 8 8 0 0 0 40 32 A 8 8 0 0 0 36 25.071797", 6, 4, 2),
    ("line-meets-circle", "M 40 12 L 40 32 A 4 4 0 0 0 43.464102 34", 6, 4, 2),
    ("line-apart-from-circle", "M 40 12 L 40 32 A 4 4 0 0 1 42 35.464102", 6, 4, 2),
    ("line-turn-back", "M 40 12 L 40 32 A 30 30 0 0 0 25 6.019238", 6, 4, 2),
    ("pointed-arch", "M 10 50 A 34 34 0 0 1 40 14 A 34 34 0 0 1 70 50", 10, 8, 1),
    ("limit", "M 10 50 A 34 34 0 0 1 40 14 A 34 34 0 0 1 70 50", 10, 1.5, 1),
    ("tight-round", "M 10 50 A 5 5 0 0 1 20 50 L 40 14", 12, 8, 1),
    ("cubics", "M 8 50 C 20 10 30 10 40 20 C 50 10 60 10 72 50", 10, 6, 1),
    ("turn-back-curves", "M 10 30 A 20 20 0 0 1 50 30 A 10 10 0 0 0 30 30", 8, 8, 1),
]

for k, (name, d, width, limit, scale) in enumerate(CASES):
    x, y = k % 4 * 80, k // 4 * 64
    tx, ty = (x - 40, y - 32) if scale == 2 else (x, y)
    unit.cell(name, (x, y, 80, 64),
              f'<path transform="translate({tx} {ty}) scale({scale})" d="{d}" fill="none" stroke="lime" stroke-width="{width}" stroke-linejoin="arcs" stroke-miterlimit="{limit}"/>',
              f'<path d="{path_data(d, width, (scale, 0, 0, scale, tx, ty), join="arcs", limit=limit)}" fill="lime"/>',
              tolerance=12)

unit.write()
