"""A distant light turns with its source: its azimuth is of the local frame.

The expected cells draw the same symmetric source in its final position,
lit from the azimuth the transform turns the light's to.
The existing fe-lighting-formulas unit checks the lighting formula itself;
this one checks the coordinate frame independently of those formulas.
"""
from unitgen import Unit


u = Unit("fe-distant-light-transform", 254, 194,
         "Reflected and quarter-turned symmetric bumps turn their distant "
         "light's azimuth with them, as a point light follows its position "
         "in primitiveUnits. Scaling still scales the surface height in "
         "those units.")

# The azimuth 235 of the local frame, as each transform turns it: a
# reflection in x takes it to 180 - 235, one in y to -235, a quarter turn
# adds 90.
AZIMUTHS = {"identity": 235, "reflect-x": 305, "reflect-y": 125, "quarter-turn": 325}

for kind, primitive in (
    ("diffuse", '<feDiffuseLighting in="blur" surfaceScale="10" '
     'diffuseConstant="1" lighting-color="white" result="light">'
     '<feDistantLight azimuth="{}" elevation="13"/>'
     '</feDiffuseLighting>'),
    ("specular", '<feSpecularLighting in="blur" surfaceScale="10" '
     'specularConstant="1" specularExponent="5" lighting-color="white" '
     'result="light"><feDistantLight azimuth="{}" elevation="13"/>'
     '</feSpecularLighting>'),
):
    for azimuth in sorted(set(AZIMUTHS.values())):
        u.common(f'<filter id="{kind}-{azimuth}" filterUnits="userSpaceOnUse" '
                 'x="0" y="0" width="60" height="60" '
                 'color-interpolation-filters="sRGB">'
                 '<feGaussianBlur in="SourceGraphic" stdDeviation="3" result="blur"/>'
                 + primitive.format(azimuth) +
                 '<feComposite in="light" in2="SourceGraphic" '
                 'operator="arithmetic" k1="1" k3="0.6"/>'
                 '</filter>')

shape = '<rect x="10" y="10" width="40" height="40" fill="#9dab89" '
variants = (
    ("identity", ""),
    ("reflect-x", ' transform="translate(60 0) scale(-1 1)"'),
    ("reflect-y", ' transform="translate(0 60) scale(1 -1)"'),
    ("quarter-turn", ' transform="rotate(90 30 30)"'),
)

for row, kind in enumerate(("diffuse", "specular")):
    for column, (name, transform) in enumerate(variants):
        x, y = 2 + column * 63, 2 + row * 64
        open_group = f'<g transform="translate({x} {y})">'
        fixed = shape + f'filter="url(#{kind}-{AZIMUTHS[name]})"/>'
        turned = shape + f'filter="url(#{kind}-235)"{transform}/>'
        u.cell(f"{kind}-{name}", (x, y, 60, 60),
               open_group + turned + '</g>',
               open_group + fixed + '</g>')

for name, px, py in (("point-local", 15, 20),
                     ("point-reflected", 45, 20),
                     ("point-turned", 40, 15)):
    u.common(f'<filter id="{name}" filterUnits="userSpaceOnUse" '
             'x="0" y="0" width="60" height="60" '
             'color-interpolation-filters="sRGB">'
             '<feGaussianBlur in="SourceGraphic" stdDeviation="3" result="blur"/>'
             '<feDiffuseLighting in="blur" surfaceScale="10" '
             'diffuseConstant="1" lighting-color="white" result="light">'
             f'<fePointLight x="{px}" y="{py}" z="25"/>'
             '</feDiffuseLighting>'
             '<feComposite in="light" in2="SourceGraphic" '
             'operator="arithmetic" k1="1" k3="0.6"/>'
             '</filter>')

for column, (name, transform, target) in enumerate((
    ("point-reflect-x", variants[1][1], "point-reflected"),
    ("point-quarter-turn", variants[3][1], "point-turned"),
)):
    x, y = 2 + column * 63, 130
    open_group = f'<g transform="translate({x} {y})">'
    u.cell(name, (x, y, 60, 60),
           open_group + shape +
           f'filter="url(#point-local)"{transform}/></g>',
           open_group + shape +
           f'filter="url(#{target})"/></g>')

# A doubled source and a same-size direct source have the same surface
# height in output coordinates when the direct one's surfaceScale doubles.
for name, blur, surface in (("scale-local", 2, 5),
                            ("scale-output", 4, 10)):
    u.common(f'<filter id="{name}" color-interpolation-filters="sRGB">'
             f'<feGaussianBlur in="SourceGraphic" stdDeviation="{blur}" '
             'result="blur"/>'
             f'<feDiffuseLighting in="blur" surfaceScale="{surface}" '
             'diffuseConstant="1" lighting-color="white" result="light">'
             '<feDistantLight azimuth="235" elevation="13"/>'
             '</feDiffuseLighting>'
             '<feComposite in="light" in2="SourceGraphic" '
             'operator="arithmetic" k1="1" k3="0.6"/>'
             '</filter>')

x, y = 128, 130
open_group = f'<g transform="translate({x} {y})">'
u.cell("scale-boundary", (x, y, 60, 60),
       open_group + '<rect x="5" y="5" width="20" height="20" '
       'fill="#9dab89" filter="url(#scale-local)" '
       'transform="scale(2)"/></g>',
       open_group + '<rect x="10" y="10" width="40" height="40" '
       'fill="#9dab89" filter="url(#scale-output)"/></g>')

u.write()
