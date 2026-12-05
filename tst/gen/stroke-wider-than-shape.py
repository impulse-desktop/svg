"""stroke-wider-than-shape: a small closed or returning open subpath stroked
wider than its curve, its stroke the sweep of its normals (D49)."""
from unitgen import Unit

unit = Unit("stroke-wider-than-shape", 93, 24, """Each lime disk fills its black
circle, and the last cell is lime all over. A stroke is what the normals of
its subpath sweep, a half width to each side (svg2/painting.md, StrokeShape;
D49): a circle of radius 3 stroked 10 wide sweeps a disk of radius 8, as a
circle element and as closed or returning open path data, whose butt caps
add nothing. A circle of radius 2 stroked 40 wide sweeps a disk of 22,
past its viewport, which it fills.""")


def disk(cx, cy, r):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="lime"/>'


def outline(cx, cy, r):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"/>'


unit.cell("circle", (1, 1, 22, 22), '<circle cx="12" cy="12" r="3" fill="none" stroke="lime" stroke-width="10"/>', disk(12, 12, 8), outline(12, 12, 8))
unit.cell("path", (24, 1, 22, 22), '<path d="M 38 12 A 3 3 0 0 1 32 12 A 3 3 0 0 1 38 12 Z" fill="none" stroke="lime" stroke-width="10"/>', disk(35, 12, 8), outline(35, 12, 8))
unit.cell("open-path", (47, 1, 22, 22), '<path d="M 61 12 A 3 3 0 0 1 55 12 A 3 3 0 0 1 61 12" fill="none" stroke="lime" stroke-width="10"/>', disk(58, 12, 8), outline(58, 12, 8), tolerance=4)
unit.cell("filled", (70, 1, 22, 22), '<svg x="71" y="2" width="20" height="20"><circle cx="10" cy="10" r="2" fill="none" stroke="lime" stroke-width="40"/></svg>', '<rect x="71" y="2" width="20" height="20" fill="lime"/>', '<rect x="71" y="2" width="20" height="20"/>')
unit.write()
