#!/usr/bin/env python3
"""Drawings at the edge of a precision, each at every precision (D61).

usage: precision_probes.py SVG

Each tst/precision/X.svg is drawn at its own size at float, double, long
double and precise. Float, double and long double each draw what precise
does, or fail for want of precision; never anything else. What precise
does is within the positions the modes keep to, the flattening tolerance
of 0.025 px (D1, D61): a coverage of 6.4 of 255, and a level for the
rounding, 8 of 255 premultiplied. Where tst/precision/X.expect.svg is
there, precise draws X as it draws that, a plain drawing of the same
thing. A dash along a long random walk is made
here rather than kept: its rounding gathers over sixty thousand segments.
"""
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import canon

HERE = Path(__file__).resolve().parent / 'precision'


def walk():
    # A walk of short steps near (1850, 1850), then a long run, dashed.
    state = 12345
    x, y = 1850.0, 1850.0
    points = ['M 1600 1840']

    for _ in range(60000):
        state = (state * 1103515245 + 12345) % 2147483648
        angle = state / 2147483648 * 6.283185307179586
        x += 0.4 * math.cos(angle)
        y += 0.4 * math.sin(angle)
        points.append(f'L {x:.6f} {y:.6f}')

    points.append('L 1910 2000 L 2090 2000')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200"><g transform="translate(-1900,-1900)">'
            f'<path d="{" ".join(points)}" fill="none" stroke="black" stroke-width="20" stroke-linejoin="round" stroke-dasharray="3.3 2.9"/></g></svg>')


def size(path):
    head = path.read_text()[:600]
    found = [re.search(rf'<svg[^>]*?\s{name}="([\d.]+)', head) for name in ('width', 'height')]
    return [str(int(float(f.group(1)))) if f else '256' for f in found]


def differ(a, b, levels=8):
    _, _, x = canon.decode(a)
    _, _, y = canon.decode(b)

    for k in range(0, len(x), 4):
        if abs(x[k + 3] - y[k + 3]) > levels or any(abs(x[k + c] * x[k + 3] - y[k + c] * y[k + 3]) > levels * 255 for c in range(3)):
            return True

    return False


def main():
    binary = str(Path(sys.argv[1]).resolve())
    failures = []
    count = 0

    with tempfile.TemporaryDirectory(prefix='svg-precision-') as temporary:
        root = Path(temporary)
        probes = sorted(p for p in HERE.glob('*.svg') if not p.name.endswith('.expect.svg'))
        generated = root / 'dash-random-walk.svg'
        generated.write_text(walk())

        for probe in probes + [generated]:
            w, h = size(probe)

            def draw(precision, path, out):
                return subprocess.run([binary, f'--precision={precision}', 'render', str(path), str(out), w, h], capture_output=True, text=True, timeout=1200)

            precise = root / 'precise.png'

            if draw('precise', probe, precise).returncode:
                failures.append(probe.stem + ' (no drawing)')
                continue

            for precision in ('long-double', 'double', 'float'):
                out = root / f'{precision}.png'
                done = draw(precision, probe, out)

                if done.returncode == 3 and 'needs more precision' in done.stderr:
                    pass
                elif done.returncode or differ(out, precise):
                    failures.append(f'{probe.stem} ({precision})')

            expect = probe.with_name(probe.stem + '.expect.svg')

            if expect.exists():
                plain = root / 'expect.png'

                if draw('precise', expect, plain).returncode or differ(plain, precise, 2):
                    failures.append(probe.stem + ' (expected)')

            count += 1

        unstable = root / 'unstable.svg'
        unstable.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="6" height="1" shape-rendering="crispEdges">'
            '<rect x="calc(0px + (2 - sqrt(2) * sqrt(2)) * pow(2, 96) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '<rect x="calc(1px + (2 - sqrt(2) * sqrt(2)) * pow(2, 192) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '<rect x="calc(2px + (2 - sqrt(2) * sqrt(2)) * pow(2, 384) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '<rect x="calc(3px + (2 - sqrt(2) * sqrt(2)) * pow(2, 768) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '<rect x="calc(4px + (2 - sqrt(2) * sqrt(2)) * pow(2, 1536) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '<rect x="calc(5px + (2 - sqrt(2) * sqrt(2)) * pow(2, 3072) * 1px - 0.5px)" y="0" width="1" height="1" fill="#000"/>'
            '</svg>\n'
        )
        done = subprocess.run([binary, '--precision=precise', 'render', str(unstable), str(root / 'unstable.png'), '6', '1'], capture_output=True, text=True, timeout=60)
        if done.returncode != 4 or 'no stable drawing' not in done.stderr:
            failures.append('unstable (expected rc=4)')

        midfilter = root / 'midfilter.svg'
        midfilter.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4" enable-background="new">'
            '<defs><filter id="f" x="0" y="0" width="1" height="1">'
            '<feColorMatrix in="BackgroundImage" color-interpolation-filters="sRGB" type="saturate" values="0.5" result="a"/>'
            '<feColorMatrix in="BackgroundImage" color-interpolation-filters="linearRGB" type="saturate" values="0.5" result="b"/>'
            '<feGaussianBlur in="a" stdDeviation="0.0001" result="c"/>'
            '<feColorMatrix in="BackgroundImage" color-interpolation-filters="linearRGB" type="saturate" values="0.5" result="d"/>'
            '<feComposite in="c" in2="b" result="e"/>'
            '<feComposite in="e" in2="d"/>'
            '</filter></defs>'
            '<g opacity="0.5" enable-background="new">'
            '<image width="2" height="2" href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="/>'
            '<rect width="4" height="4" fill="#804020"/>'
            '<rect width="4" height="4" fill="blue" filter="url(#f)"/>'
            '</g>'
            '</svg>\n'
        )
        done = subprocess.run([binary, '--precision=precise', 'render', str(midfilter), str(root / 'midfilter.png'), '4', '4'], capture_output=True, text=True, timeout=60)
        if done.returncode != 4 or 'no stable drawing' not in done.stderr:
            failures.append('midfilter (expected rc=4)')

        huge_five = root / 'huge-five.svg'
        huge_five.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2">'
            '<path d="M 1 0 l 1e-1000000 0 L 1 1 L 0 1 Z" fill="#000"/>'
            '</svg>\n'
        )
        done = subprocess.run([binary, '--precision=precise', 'render', str(huge_five), str(root / 'huge-five.png'), '2', '2'], capture_output=True, text=True, timeout=60)
        if done.returncode != 4 or 'no stable drawing' not in done.stderr:
            failures.append('huge-five (expected rc=4)')

        huge_exp = root / 'huge-exp.svg'
        huge_exp.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2">'
            '<rect width="calc(exp(5000000000000000000) * 1px)" height="2" fill="#000"/>'
            '</svg>\n'
        )
        done = subprocess.run([binary, '--precision=precise', 'render', str(huge_exp), str(root / 'huge-exp.png'), '2', '2'], capture_output=True, text=True, timeout=60)
        if done.returncode != 4 or 'no stable drawing' not in done.stderr:
            failures.append('huge-exp (expected rc=4)')

        plain_tiny = root / 'tiny.svg'
        plain_tiny.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"><rect width="2" height="2" fill="red"/></svg>\n')
        done = subprocess.run([binary, '--x87-double', '--precision=long-double', 'render', str(plain_tiny), str(root / 'x87.png'), '2', '2'], capture_output=True, text=True, timeout=60)
        if done.returncode != 3 or 'needs more precision' not in done.stderr:
            failures.append('x87-double (expected rc=3)')

    if failures:
        sys.exit('precision_probes failed: ' + ', '.join(failures))

    print(f'checked {count} drawings at every precision')


if __name__ == '__main__':
    main()
