"""Exact subdivision changes no stroke: the hairpin of stroke-hairpin-tip
split by de Casteljau, its expected drawing the sweep of the unsplit path's
normals (D49). An unequal split must not make a finite-radius return look
like an unresolved cusp.
"""
from sweep import path_data
from unitgen import Unit


def split(c, t):
    def mix(a, b):
        return tuple((1-t)*x + t*y for x, y in zip(a, b))
    a, b, d, e = c
    ab, bd, de = mix(a, b), mix(b, d), mix(d, e)
    abd, bde = mix(ab, bd), mix(bd, de)
    p = mix(abd, bde)
    return [a, ab, abd, p], [p, bde, de, e]


def point(p):
    return ' '.join(format(v, '.15g') for v in p)


u = Unit('stroke-hairpin-subdivision', 256, 128,
         'De Casteljau subdivision changes no curve geometry or endpoint direction. Both highly unequal and half splits stroke as the unsplit path, the sweep of its normals (D49), in either path direction.')
curve = [(50, 20), (50.2, 19.2), (49.9, 18.8), (49.8, 19.4)]
for i, (reverse, t) in enumerate([(False, 1/1024), (False, .5), (True, 1/1024), (True, .5)]):
    c = list(reversed(curve)) if reverse else curve
    middle = ''.join('C' + ' '.join(point(p) for p in s[1:]) for s in split(c, t))
    path = ('M49.5 20.2L49.8 19.4' + middle + 'H10') if reverse else ('M10 20H50' + middle + 'L49.5 20.2')
    whole = ('M49.5 20.2L49.8 19.4C' + ' '.join(point(p) for p in c[1:]) + 'H10') if reverse else ('M10 20H50C' + ' '.join(point(p) for p in c[1:]) + 'L49.5 20.2')
    x, y = i % 2 * 128, i // 2 * 64
    u.cell(('start' if reverse else 'end') + ('-unequal' if t < .5 else '-half'),
           (x, y, 128, 64),
           f'<path transform="translate({x} {y}) scale(2)" d="{path}" fill="none" stroke="black" stroke-width="10"/>',
           f'<path d="{path_data(whole, 10, (2, 0, 0, 2, x, y))}"/>', tolerance=8)
u.write()
