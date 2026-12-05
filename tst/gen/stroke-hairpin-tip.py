"""A long open stroke's short returning tip, its stroke the sweep of its
normals (D49)."""
from sweep import path_data
from unitgen import Unit

unit = Unit("stroke-hairpin-tip", 128, 128, """A long open stroke with a
sub-width reversal by its tip, whether the path runs towards or away from
it, is what its normals sweep with its joins and caps (svg2/painting.md,
StrokeShape; D49): its inverted inner offset leaves no opening inside the
tip. The expected drawing is that sweep as polygons filled nonzero.""")

end = 'M 10 20 H 50 C 50.2 19.2 49.9 18.8 49.8 19.4 L 49.5 20.2'
start = 'M 49.5 20.2 L 49.8 19.4 C 49.9 18.8 50.2 19.2 50 20 H 10'
for name, path, y in (("end", end, 0), ("start", start, 32)):
    unit.cell(name, (0, 2 * y, 128, 64),
              f'<path transform="translate(0 {2 * y}) scale(2)" d="{path}" fill="none" stroke="black" stroke-width="10"/>',
              f'<path d="{path_data(path, 10, (2, 0, 0, 2, 0, 2 * y))}"/>',
              tolerance=8)

unit.write()
