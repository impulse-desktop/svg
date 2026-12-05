#!/usr/bin/env python3
"""Check that a drawing at another size stretches the root's box.

The root's box is the document's own size, its px the document's,
stretched onto the raster (D51): a document drawn at another size lays out
its background images, border-radius, transform, clip-path and mask as the
same document of that size does at its own size, every px of its box
stretched by the scale of its axis. The two drawings are compared exactly,
but for rounding."""
from pathlib import Path
import subprocess
import sys
import tempfile

import canon

WIDTH = 16
HEIGHT = 8
SCALES = [(2, 2), (3, 3), (2, 1), (1, 3)]
IMAGE = "url(&quot;data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%224%22 height=%222%22 viewBox=%220 0 4 2%22 preserveAspectRatio=%22none%22%3E%3Crect width=%222%22 height=%222%22 fill=%22lime%22/%3E%3C/svg%3E&quot;)"
LIME = '<rect width="{w}" height="{h}" fill="lime"/>'
# Each case, at a scale of each axis: the root's style, and its content.
CASES = {
    "stripes": lambda x, y: (f"background-color: white; background-size: {4 * x}px {4 * y}px; background-image: linear-gradient(to right, blue {x}px, transparent {x}px)", ""),
    "placed": lambda x, y: (f"background: linear-gradient(lime, lime) right {2 * x}px bottom {y}px / {4 * x}px {4 * y}px no-repeat, linear-gradient(blue, blue) 0 0 / {2 * x}px {2 * y}px repeat-y white", ""),
    "image": lambda x, y: (f"background: {IMAGE} {x}px {3 * y}px / {4 * x}px {2 * y}px", ""),
    "clip-path": lambda x, y: (f"background: blue; clip-path: inset({2 * y}px {3 * x}px {y}px {x}px)", LIME),
    "radius": lambda x, y: (f"background: blue; border-radius: {6 * x}px / {3 * y}px", LIME),
    "mask": lambda x, y: (f"background: blue; mask: linear-gradient(black, black) {2 * x}px {y}px / {8 * x}px {4 * y}px no-repeat", LIME),
    "transform": lambda x, y: (f"background: blue; transform: translate({3 * x}px, {2 * y}px)", LIME),
}


def draw(program, source, output, width, height):
    subprocess.run([program, "render", str(source), str(output), str(width), str(height)], check=True, timeout=30)
    drawn = canon.decode(output)
    if drawn[:2] != (width, height):
        sys.exit(f"wrong image size {drawn[0]}x{drawn[1]}")
    return drawn[2]


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: tst/canvas_scale.py SVG")
    program = str(Path(sys.argv[1]).resolve())
    checked = 0
    failures = []
    with tempfile.TemporaryDirectory(prefix="svg-canvas-scale-") as work:
        source = Path(work) / "case.svg"
        output = Path(work) / "case.png"
        for name, case in CASES.items():
            for kx, ky in SCALES:
                width, height = WIDTH * kx, HEIGHT * ky
                style, content = case(1, 1)
                source.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" style="{style}">{content.format(w=WIDTH, h=HEIGHT)}</svg>')
                scaled = draw(program, source, output, width, height)
                style, content = case(kx, ky)
                source.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" style="{style}">{content.format(w=width, h=height)}</svg>')
                own = draw(program, source, output, width, height)
                worst = max(abs(a - b) for a, b in zip(scaled, own))
                if not any(own[i] < 100 and max(own[i + 1], own[i + 2]) > 200 for i in range(0, len(own), 4)):
                    failures.append(f"{name} at {kx}x{ky}: nothing drawn")
                elif worst > 1:
                    failures.append(f"{name} at {kx}x{ky}: off by up to {worst}")
                checked += 1
    if failures:
        sys.exit(f"{len(failures)} failed cases:\n" + "\n".join(failures))
    print(f"checked {checked} roots drawn at other sizes")


if __name__ == "__main__":
    main()
