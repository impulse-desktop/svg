#!/usr/bin/env python3
"""Boundary cases entered through the CLI, checked against literal pixels."""
import base64
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

import canon


SIDE = 8
GREEN = bytes((0, 255, 0, 255)) * (SIDE * SIDE)
CLEAR = bytes(4 * SIDE * SIDE)
RECT = '<rect width="8" height="8" fill="lime"/>'


def document(content, attributes=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIDE}" height="{SIDE}" {attributes}>{content}</svg>'


def green_png():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    pixels = (b'\0' + bytes((0, 255, 0, 255)) * 32) * 32
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 32, 32, 8, 6, 0, 0, 0))
    return 'data:image/png;base64,' + base64.b64encode(png + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b'')).decode()


def cases():
    # The opening '?' cannot close its own processing instruction.
    # Exercise the prolog, epilog, content, DTD and entity parsers by render.
    root = f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIDE}" height="{SIDE}">'
    drawing = root + RECT + '</svg>'
    for pi in ['<?', '<?>', '<?target>', '<?target?', '<?target?>', '<?target >?>', '<?target ? ?>']:
        expected = GREEN if pi.endswith('?>') and pi != '<?>' else CLEAR
        for at, source in enumerate([
            pi + drawing,
            drawing + pi,
            root + pi + RECT + '</svg>',
            '<!DOCTYPE svg [' + pi + ']>' + drawing,
            '<!DOCTYPE svg [<!ENTITY content "' + pi + '">]>' + root + '&content;' + RECT + '</svg>',
        ]):
            yield f'processing-instruction-{pi}-{at}', source.encode(), expected

    # Invalid declarations must leave the previous valid declaration intact.
    for value in ['bogus', 'calc(0)', 'calc(1 - 1)', '10%', '2', 'var(--bad)']:
        yield 'outline-offset-' + value, RECT.replace('/>', f' style="--bad:10%;outline-offset:0;outline-offset:{value}"/>'), GREEN
    for attr in ['border-top-left-radius', 'border-top-right-radius', 'border-bottom-right-radius', 'border-bottom-left-radius']:
        yield 'presentation-' + attr, RECT.replace('/>', f' {attr}="8px"/>'), GREEN
        yield 'unset-' + attr, f'<g style="{attr}:8px">' + RECT.replace('/>', f' style="{attr}:unset"/>') + '</g>', GREEN
    yield 'empty-radius-variable', RECT.replace('/>', ' style="--r:;border-radius:var(--r)"/>'), GREEN
    yield 'flat-radius', RECT.replace('/>', ' style="border-radius:4px / 0"/>'), GREEN
    yield 'root-flat-radius', document(RECT, 'style="border-radius:4px / 0"'), GREEN
    yield 'root-geometry-inherit', document('<circle style="r:inherit" fill="lime"/>', 'style="r:inherit"'), CLEAR
    yield 'instance-font-parent', '<defs><rect id="instance" style="width:inherit;--inside:var(--host)" height="8" fill="lime"/></defs><use href="#instance" style="width:1em;font-size:8px;--host:1"/>', GREEN
    yield 'instance-font-source', '<defs><g id="instance" style="width:1em;font-size:8px;fill:var(--host,lime)"><rect style="width:inherit" height="8"/></g></defs><use href="#instance" style="--host:lime"/>', GREEN

    # Inherited geometry computes font-relative lengths at the source node.
    for length in ['2ex', 'calc(1em)', 'calc(50% + 4px)']:
        yield 'inherited-' + length, f'<g style="width:{length};font-size:8px"><rect style="width:inherit;font-size:32px" height="8" fill="lime"/></g>', GREEN
    yield 'root-inherit-no-source', '<g style="r:inherit"><circle style="r:inherit" fill="lime"/></g>', CLEAR
    # The renderer's nesting limit is 256; include drawable and capped trees.
    for depth in [252, 257]:
        yield f'deep-font-{depth}', '<g font-size="8px">' + '<g>' * depth + '<g style="width:1em"><rect style="width:inherit" height="8" fill="lime"/></g>' + '</g>' * depth + '</g>', GREEN if depth == 252 else CLEAR
        yield f'deep-geometry-{depth}', '<g style="width:8px">' + '<g style="width:inherit">' * depth + '<rect style="width:inherit" height="8" fill="lime"/>' + '</g>' * (depth + 1), GREEN if depth == 252 else CLEAR

    # The four distant turns exercise culling without changing either
    # visible vertical leg. Here all legs are outside the canvas.
    for x, y in [(-100, 4), (100, 4), (4, -100), (4, 100)]:
        yield f'distant-stroke-{x}-{y}', f'<path d="M{x - 1} {y - 1}L{x} {y}L{x + 1} {y - 1}" fill="none" stroke="lime"/>', CLEAR
    yield 'zero-stroke-scale', '<path d="M0 0H8" transform="scale(0)" stroke="lime" shape-rendering="crispEdges"/>', CLEAR
    # This tiny cusp has less than half an 8-bit alpha unit of area.
    yield 'tiny-cusp-chords', '<path d="M3 3C3.125 3.125 3 3.125 3.125 3" fill="none" stroke="lime" stroke-width=".00001"/>', CLEAR
    # The closing vertical segment alone covers the canvas. A folded curve
    # elsewhere must not cancel its straight band, including short corners
    # whose two individually valid inner cuts overlap.
    yield 'fold-with-overlapping-cuts', '<path d="M0 0C0 -1.28 1.28 -1.28 1.28 0L32 0L32 32L0 32Z" fill="none" stroke="lime" stroke-width="48"/>', GREEN
    yield 'fold-with-wide-regular-arc', '<path d="M0 0C-.03 -.04 -.02 -.04 .04 0C1000000 0 1000000 1000000 0 1000000Z" fill="none" stroke="lime" stroke-width="400000"/>', GREEN
    yield 'negative-number-saturation', '<rect x="-1e300" width="8" height="8" fill="lime"/>', CLEAR
    # Closed retraces have no area. Many reversed crossings plus a finite
    # input that overflows after transformation exercise bounded sorting
    # and its NaN barriers without relying on a rasterizer as the oracle.
    for count in [80, 520]:
        retraces = ''.join(f'M{k} {-1 - k / 100}L{count - k} 8Z ' for k in range(count))
        for extreme in ['M3e38 0L0 8Z', 'M0 0L0 3e38Z']:
            yield f'retrace-sort-{count}-{extreme}', f'<path d="{retraces}{extreme}" transform="scale(2)" fill="lime"/>', CLEAR
    retraces = ''.join(f'M{k} {-1 - k / 100}L{80 - k} 8Z ' for k in range(80))
    yield 'retrace-sort-last-numeric-run', f'<path d="M3e38 0L0 8Z {retraces}" transform="scale(2)" fill="lime"/>', CLEAR
    yield 'retrace-sort-early-nan', f'<path d="M3e38 -8L0 80Z {retraces}" transform="scale(2)" fill="lime"/>', CLEAR
    yield 'rounded-away-opacity', '<g opacity=".00000001">' + RECT + '</g>', CLEAR

    # A referenced marker can have DOM ancestors deeper than the rendering
    # stack. Font and geometry inheritance have their own bounded walks.
    for inherited, expected in [(False, GREEN), (True, CLEAR)]:
        groups = ('<g style="width:inherit">' if inherited else '<g>') * 300
        marker = '<marker id="m" markerUnits="userSpaceOnUse" markerWidth="8" markerHeight="8" style="width:' + ('inherit' if inherited else '1em') + ';font-size:8px"><rect style="width:inherit" height="8" fill="lime"/></marker>'
        yield f'deep-marker-{inherited}', '<defs style="width:8px">' + groups + marker + '</g>' * 300 + '</defs><path d="M0 0H1" marker-start="url(#m)"/>', expected

    # Rectangular clip programs may nest, be empty, or have several children.
    clip = '<clipPath id="base">' + RECT + '</clipPath>'
    for content, expected, name in [
        ('<rect width="8" height="8" clip-path="url(#base)"/>', GREEN, 'one'),
        ('<rect width="8" height="8" clip-path="url(#base)"/>' * 2, GREEN, 'siblings'),
        ('<rect width="0" height="8" clip-path="url(#base)"/>', CLEAR, 'zero-width'),
        ('<rect width="8" height="0" clip-path="url(#base)"/>', CLEAR, 'zero-height'),
        ('<rect y="16" width="8" height="8" clip-path="url(#base)"/>', CLEAR, 'disjoint-y'),
        ('<path d="M0 0H8V8H0Z M-4 0H0" clip-path="url(#base)"/>', GREEN, 'left-retrace'),
        ('<path d="M0 0H8V8H0Z M0 -4V0" clip-path="url(#base)"/>', GREEN, 'top-retrace'),
        ('<path d="M0 0H8V8H0Z M0 8V12" clip-path="url(#base)"/>', GREEN, 'bottom-retrace'),
        ('<path d="M0 0H8V8H0Z M0 -4H4" clip-path="url(#base)"/>', GREEN, 'top-horizontal-retrace'),
        ('<path d="M0 0H8V8H0Z M0 12H4" clip-path="url(#base)"/>', GREEN, 'bottom-horizontal-retrace'),
        ('<path d="M0 0V8" clip-path="url(#base)"/>', CLEAR, 'vertical-retrace'),
        ('<path d="M0 0H8" clip-path="url(#base)"/>', CLEAR, 'no-fill'),
        ('', CLEAR, 'empty'),
    ]:
        yield 'clip-' + name, '<defs>' + clip + '<clipPath id="outer" clip-path="url(#base)">' + content + '</clipPath></defs>' + RECT.replace('/>', ' clip-path="url(#outer)"/>'), expected
    yield 'empty-clip-program', '<defs>' + clip + '<clipPath id="empty"><path clip-path="url(#base)"/></clipPath></defs>' + RECT.replace('/>', ' clip-path="url(#empty)"/>'), CLEAR
    nested = '<clipPath id="a"><rect width="8" height="8"/><rect width="8" height="8"/></clipPath><clipPath id="b" clip-path="url(#a)"><rect width="8" height="8" clip-path="url(#base)"/></clipPath>'
    yield 'nested-clip-program', '<defs>' + clip + nested + '<clipPath id="c" clip-path="url(#b)"><rect width="8" height="8"/></clipPath></defs>' + RECT.replace('/>', ' clip-path="url(#c)"/>'), GREEN

    # Finite input transforms past a float's range: geometry kept in double
    # keeps them, and the tiles, filled whole, still cover everything.
    for transform in ['scale(1e-40 1)', 'scale(1 1e-40)', 'translate(1e38 0) scale(1e-10 1)', 'translate(0 1e38) scale(1 1e-10)']:
        yield 'pattern-' + transform, f'<defs><pattern id="p" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="{transform}">{RECT}</pattern></defs>' + RECT.replace('lime', 'url(#p)'), GREEN
    stops = '<stop path="l 8 0" stop-color="lime"/><stop path="l 0 8" stop-color="lime"/><stop path="l -8 0" stop-color="lime"/><stop path="l 0 -8" stop-color="lime"/>'
    for transform, visible in [('translate(1e20 0)', False), ('translate(-1e20 0)', False), ('translate(0 1e20)', False), ('translate(0 -1e20)', False), ('scale(1)', True), ('scale(1e20)', True), ('matrix(-1e20 0 0 1e20 8 0)', True), ('scale(1e38)', True)]:
        yield 'mesh-' + transform, f'<defs><meshgradient id="m" gradientUnits="userSpaceOnUse" gradientTransform="{transform}"><meshrow><meshpatch>{stops}</meshpatch></meshrow></meshgradient></defs>' + RECT.replace('lime', 'url(#m)'), GREEN if visible else CLEAR

    # Past a double's range. A retrace to a point past a float leaves its x
    # not a number in a band, sorted apart and integrated with the rest,
    # one among many rows, past the edges merged or in a crowded row; a
    # retrace has no area either way. Transforms whose product passes the
    # doubles are drawn as the precise mode draws them, which the modes
    # that lack their range come to (D67): a square scaled 1e190 covers the
    # canvas, a triangle scaled 1e342 half of it and a mesh scaled 1e190
    # all of it, while a group measured through 1e342 and a projection
    # whose determinant is denormal draw nothing.
    def nested(count, transform, inner):
        return f'<g transform="{transform}">' * count + inner + '</g>' * count
    yield 'nan-retrace', '<path d="M0 0L1 3e38Z M2 0L5 3e38Z M7 8L3 3e38Z" transform="scale(2)" fill="lime"/>', CLEAR
    yield 'nan-retrace-many', '<path d="' + ''.join(f'M{k} {-1 - k / 100}L{20 - k} 8Z ' for k in range(20)) + 'M0 0L1 3e38Z" transform="scale(2)" fill="lime"/>', CLEAR
    yield 'nan-retrace-merged', '<path d="' + ''.join(f'M{k / 70} {-1 - k / 1000}L{8 - k / 70} 8Z ' for k in range(560)) + 'M0 -3e38L1 8Z" transform="scale(2)" fill="lime"/>', CLEAR
    yield 'nan-retrace-crowded', '<path d="' + ''.join(f'M{k / 200:.4f} 3L{k / 200 + 0.004:.4f} {3.001 + k / 1600:.5f}L{8 - k / 200:.4f} 3.5L{k / 200 + 0.004:.4f} {3.001 + k / 1600:.5f}Z ' for k in range(1500)) + 'M0 3.2L1 1.9e38Z" transform="scale(1 2)" fill="lime"/>', CLEAR
    yield 'overflow-stroke', nested(5, 'scale(1e38)', '<path d="M0 0H1V1Z" fill="lime" stroke="lime"/>'), GREEN
    half = b''.join(bytes((0, 255, 0, 255)) if x > y else (bytes((0, 255, 0, 128)) if x == y else bytes(4)) for y in range(SIDE) for x in range(SIDE))
    yield 'overflow-infinite', nested(9, 'scale(1e38)', '<path d="M0 0H1V1Z" fill="lime"/>'), half
    yield 'overflow-box', '<defs><clipPath id="c" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath></defs><g clip-path="url(#c)">' + nested(9, 'scale(1e38)', '<path d="M1 1H2V2Z" fill="lime"/>') + '</g>', CLEAR
    yield 'overflow-mesh', '<defs><meshgradient id="m" gradientUnits="userSpaceOnUse"><meshrow><meshpatch><stop path="l 8 0" stop-color="lime"/><stop path="l 0 8" stop-color="lime"/><stop path="l -8 0" stop-color="lime"/><stop path="l 0 -8" stop-color="lime"/></meshpatch></meshrow></meshgradient></defs>' + nested(5, 'scale(1e38)', '<rect width="8" height="8" fill="url(#m)"/>'), GREEN
    # A pattern's tiles a 1e-309 of a pixel wide, denormal in double, each
    # all lime, paint the canvas lime, as the precise mode draws them.
    for axis, scales in [('x', ['scale(1e-38 1)'] * 8 + ['scale(1e-5 1)']), ('y', ['scale(1 1e-38)'] * 8 + ['scale(1 1e-5)'])]:
        yield 'pattern-denormal-' + axis, f'<defs><pattern id="p" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="{" ".join(scales)}">{RECT}</pattern></defs>' + RECT.replace('lime', 'url(#p)'), GREEN
    # A raster tiled edge to edge finds its texel within one period in
    # doubles: tiles a 1e-20 of a pixel wide still cover the canvas.
    for size in ['1e-20px 1px', '1px 1e-20px']:
        yield 'background-thin-tiles-' + size, document('', f'style="background: url(&quot;{green_png()}&quot;) 0 0 / {size}"'), GREEN
    tiny = ' '.join(['scale3d(1e-38, 1e-38, 1)'] * 4) + ' scale3d(1e-3, 1e-3, 1)'
    yield 'projective-denormal', f'<g style="transform-style: preserve-3d"><g style="transform: perspective(8px) rotateX(20deg) {tiny}"><rect width="3e38" height="3e38" fill="lime"/></g></g>', CLEAR

    pattern = '<defs><pattern id="p" patternUnits="userSpaceOnUse" width="8" height="8">' + RECT + '</pattern></defs>'
    yield 'pattern-3d-context', pattern + '<g style="transform-style:preserve-3d">' + RECT.replace('lime', 'url(#p)') + '</g>', GREEN
    yield 'pattern-3d-children', pattern + '<g style="transform-style:preserve-3d">' + RECT.replace('/>', ' style="transform:translateZ(1px)"/>').replace('lime', 'url(#p)') + '</g>', GREEN

    # Empty primitive regions and transparent inputs must stay transparent.
    for attr in ['width="0"', 'height="0"']:
        yield 'empty-displacement-' + attr, f'<defs><filter id="f"><feDisplacementMap scale="2" {attr}/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), CLEAR
    yield 'empty-displacement-input', '<defs><filter id="f"><feFlood flood-opacity="0"/><feDisplacementMap scale="2"/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), CLEAR
    for name, inputs in [
        ('empty-source', '<feDisplacementMap in="SourceGraphic" scale="2"/>'),
        ('disjoint-source-y', '<feFlood y="20" height="8"/><feDisplacementMap scale="2"/>'),
        ('disjoint-source-x', '<feFlood x="20" width="8"/><feDisplacementMap scale="2"/>'),
    ]:
        yield 'displacement-' + name, f'<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">{inputs}</filter></defs><rect width="8" height="8" fill="none" filter="url(#f)"/>', CLEAR
    for dimension in ['width', 'height']:
        yield 'tile-empty-' + dimension, f'<defs><filter id="f"><feFlood flood-color="lime" {dimension}="0"/><feTile/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), CLEAR
    yield 'tile-singular-transform', '<defs><filter id="f"><feFlood flood-color="lime"/><feTile/></filter></defs>' + RECT.replace('/>', ' transform="matrix(1 1 1 1 0 0)" filter="url(#f)"/>'), CLEAR
    yield 'tile-outside-plane', '<defs><filter id="f" filterUnits="userSpaceOnUse" x="-8" y="-8" width="24" height="24"><feTile/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), GREEN
    yield 'tile-reference-clipped-right', '<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood width="16" flood-color="lime"/><feTile/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), GREEN
    # The FillPaint buffer covers the canvas, beyond this thin sheared
    # subregion. A repeated boundary tap can land on a pixel with no
    # overlap with the clip; its zero area must never divide the colour.
    yield 'tile-zero-area-tap', '<defs><filter id="f" filterUnits="userSpaceOnUse" x="3.1" y="3.000001" width="4" height=".000001"><feTile in="FillPaint"/></filter></defs><rect width="8" height="8" fill="none" transform="matrix(.3 .25 .1 .1 0 0)" filter="url(#f)"/>', CLEAR
    yield 'tile-wrapped-y-overflow', '<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood y="-1.5e38" height="1" flood-opacity="0" result="far"/><feFlood y="0" height="8" flood-opacity="0" result="near"/><feMerge><feMergeNode in="far"/><feMergeNode in="near"/></feMerge><feTile/></filter></defs>' + RECT.replace('/>', ' transform="scale(1 3)" filter="url(#f)"/>'), CLEAR
    yield 'displacement-one-vanishing-axis', '<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="1e31" height="8"><feDisplacementMap scale="2"/></filter></defs><rect width="1e31" height="8" fill="lime" transform="scale(1e-30 1)" filter="url(#f)"/>', bytes((0, 255, 0, 255)) * 56 + bytes(32)
    # 3e38 scaled by 1e-40 is .03 of a pixel: a sliver of lime, 8 of 255.
    sliver = bytes((0, 255, 0, 8))
    for axis in ['x', 'y']:
        width, height = ('3e38', '8') if axis == 'x' else ('8', '3e38')
        scale = '1e-40 1' if axis == 'x' else '1 1e-40'
        drawn = b''.join(sliver if (x if axis == 'x' else y) == 0 else bytes(4) for y in range(SIDE) for x in range(SIDE))
        yield 'tile-inverse-overflow-' + axis, f'<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{height}"><feFlood flood-color="lime"/><feTile/></filter></defs><rect width="{width}" height="{height}" transform="scale({scale})" filter="url(#f)"/>', drawn
    for interpolation in ['sRGB', 'linearRGB']:
        yield 'displacement-map-' + interpolation, f'<defs><filter id="f" filterUnits="userSpaceOnUse" x="-8" y="-8" width="24" height="24"><feFlood flood-color="lime"/><feDisplacementMap in2="SourceGraphic" scale="0.01" color-interpolation-filters="{interpolation}"/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), GREEN
    for paint in ['FillPaint', 'StrokePaint']:
        yield 'linear-paint-reuse-' + paint, f'<defs><filter id="f" x="0" y="0" width="1" height="1"><feBlend in="{paint}" in2="{paint}"/></filter></defs><rect width="8" height="8" fill="lime" stroke="lime" stroke-width="0" filter="url(#f)"/>', GREEN
    yield 'empty-measured-child', '<g transform-box="stroke-box" transform-origin="50% 50%" transform="rotate(0)"><g/>' + RECT + '</g>', GREEN
    for y, height in [(2, 6), (0, 6)]:
        yield f'convolve-wrap-y-{y}', f'<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood flood-color="lime" x="0" y="{y}" width="8" height="{height}"/><feConvolveMatrix order="1" kernelMatrix="1" edgeMode="wrap" x="0" y="0" width="8" height="8"/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), GREEN

    # A pattern must retain what it drew before exhausting the work budget.
    repeated = '<g id="g0">' + RECT + '</g>'
    for k in range(1, 21):
        repeated += f'<g id="g{k}"><use href="#g{k - 1}"/><use href="#g{k - 1}"/></g>'
    yield 'pattern-work-budget', '<defs>' + repeated + '<pattern id="p" patternUnits="userSpaceOnUse" width="8" height="8"><use href="#g20"/></pattern></defs>' + RECT.replace('lime', 'url(#p)'), GREEN
    # Instancing charges emitted edges as well as nodes, for fills and clips.
    for clip in [False, True]:
        shape = '<path id="shape" d="' + 'M0 0H8V8H0Z' * 256 + '"/>'
        content = RECT.replace('/>', ' clip-path="url(#clip)"/>') if clip else '<use href="#shape"/>'
        repeated = shape + '<clipPath id="clip"><use href="#shape"/></clipPath><g id="g0">' + content + '</g>'
        for k in range(1, 41):
            repeated += f'<g id="g{k}"><use href="#g{k - 1}"/><use href="#g{k - 1}"/></g>'
        yield f'repeated-geometry-budget-{clip}', '<defs>' + repeated + '</defs><use href="#g40" fill="lime"/>', GREEN
    # Each instance has a distinct custom-property set. Its invalid fill
    # consumes 8192 replacement tokens, without drawing any geometry.
    payload = 'lime,' * 4096
    uses = ''.join(f'<use href="#empty" style="--id:{k}"/>' for k in range(64))
    yield 'pattern-substitution-budget', f'<defs><g id="empty" style="fill:var(--payload)"/><pattern id="p" patternUnits="userSpaceOnUse" width="8" height="8" style="--payload:{payload}">{RECT}{uses}</pattern></defs>' + RECT.replace('lime', 'url(#p)'), GREEN
    repeated = ''.join('<g>' * depth + RECT.replace('lime', 'url(#p)') + '</g>' * depth for depth in range(200))
    yield 'pattern-cache-depths', pattern + repeated, GREEN
    repeated = ''.join(f'<rect width="80" height="80" transform="scale({k / 10})" fill="url(#p)"/>' for k in range(1, 201))
    yield 'pattern-cache-matrices', pattern + repeated, GREEN
    masks = ''.join(f'<mask id="m{k}" mask-type="alpha">' + RECT.replace('lime', 'url(#p)') + '</mask>' for k in range(256))
    masked = ''.join(RECT.replace('/>', f' mask="url(#m{k})"/>') for k in range(256))
    yield 'pattern-cache-active-chains', pattern + '<defs>' + masks + '</defs>' + masked, GREEN
    outer = ''.join(f'<mask id="n{k}" mask-type="alpha">' + RECT.replace('/>', f' mask="url(#m{k})"/>') + '</mask>' for k in range(256))
    nested = ''.join(RECT.replace('/>', f' mask="url(#m{k})"/>') + RECT.replace('/>', f' mask="url(#n{k})"/>') for k in range(256))
    yield 'pattern-cache-chain-lengths', pattern + '<defs>' + masks + outer + '</defs>' + nested, GREEN
    for operation in ['', '<feDisplacementMap x="0" y="0" width="8" height="8" scale="2"/>']:
        empty_filter = '<defs><filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood flood-color="lime" y="20" height="8"/>' + operation + '</filter><clipPath id="c">' + RECT + '</clipPath></defs>'
        yield 'empty-y-filter-' + operation, empty_filter + RECT.replace('/>', ' filter="url(#f)" clip-path="url(#c)"/>'), CLEAR
        yield 'empty-y-layer-' + operation, empty_filter + RECT.replace('/>', ' filter="url(#f)" transform="rotate(20)"/>'), CLEAR

    yield 'collapsed-css-repeat', document('', 'style="background:repeating-linear-gradient(30deg,lime 0px,lime 1e-44px)"'), GREEN

    # An opaque image is constant under these small grid perturbations;
    # its edges are well outside the canvas. Large translations are empty.
    uri = green_png()
    for transform, expected in [
        ('matrix(0 1 -1 0 .0001 0)', GREEN),
        ('matrix(0 1 -1 0 0 .0001)', GREEN),
        ('matrix(1 .00000001 0 1 0 0)', GREEN),
        ('matrix(1 0 .00000001 1 0 0)', GREEN),
        ('translate(1e20 0)', CLEAR),
        ('translate(0 1e20)', CLEAR),
        ('matrix(-1 0 0 1 1e20 0)', CLEAR),
    ]:
        yield 'native-grid-' + transform, f'<image x="-12" y="-12" width="32" height="32" transform="{transform}" href="{uri}"/>', expected
    for transform in ['matrix(1 .00000001 0 1 0 0)', 'matrix(1 0 .00000001 1 0 0)']:
        yield 'native-grid-far-' + transform, f'<image width="32" height="32" transform="{transform}" href="{uri}"/>', GREEN

    # Vertical separation makes a mask's support empty in y alone.
    for layers in [1, 2]:
        masks = '<mask id="a" maskUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><rect y="12" width="8" height="8" fill="white"/></mask>'
        masks += '<mask id="b"><rect width="8" height="8" fill="white"/></mask>'
        style = 'mask:url(#a)' if layers == 1 else 'mask-image:url(#a),url(#b);mask-composite:intersect'
        yield f'disjoint-mask-y-{layers}', '<defs>' + masks + '</defs>' + RECT.replace('/>', f' style="{style}"/>'), CLEAR
    masks = '<mask id="a" maskUnits="userSpaceOnUse" x="0" y="0" width="8" height="2"><rect y="4" width="8" height="2" fill="white"/></mask>'
    yield 'mask-region-disjoint-y', '<defs>' + masks + '</defs>' + RECT.replace('/>', ' mask="url(#a)"/>'), CLEAR
    masks = '<mask id="a"><rect width="8" height="2" fill="white"/></mask><mask id="b"><rect y="4" width="8" height="2" fill="white"/></mask>'
    yield 'mask-intersection-disjoint-y', '<defs>' + masks + '</defs>' + RECT.replace('/>', ' style="mask-image:url(#a),url(#b);mask-composite:intersect"/>'), CLEAR

    # feImage starts in sRGB even if the primitive requests linearRGB.
    # No conversion is needed until a later colour operation reads it.
    for interpolation in ['sRGB', 'linearRGB']:
        yield 'feimage-' + interpolation, f'<defs><rect id="image" width="8" height="8" fill="lime"/><filter id="f" x="0" y="0" width="1" height="1" color-interpolation-filters="{interpolation}"><feImage href="#image"/></filter></defs>' + RECT.replace('/>', ' filter="url(#f)"/>'), GREEN

    # XML 1.0 UTF-16/UTF-8 encodings, surrogates, BOMs, DTD, namespaces, XInclude.
    plain_doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIDE}" height="{SIDE}">' + '<!-- \t\n\r\ue000\U00010000\ufeff -->' + RECT + '</svg>'
    yield 'xml-utf16le-bom', b'\xff\xfe' + plain_doc.encode('utf-16-le'), GREEN
    yield 'xml-utf16be-bom', b'\xfe\xff' + plain_doc.encode('utf-16-be'), GREEN
    yield 'xml-utf16le-auto', plain_doc.encode('utf-16-le'), GREEN
    yield 'xml-utf16be-auto', plain_doc.encode('utf-16-be'), GREEN
    yield 'xml-utf8-bom', b'\xef\xbb\xbf' + drawing.encode('utf-8'), GREEN
    for bad_name, raw in [
        ('utf16-bad-low-small', b'\xff\xfe' + struct.pack('<HH', 0xd800, 0x0041)),
        ('utf16-bad-low-large', b'\xff\xfe' + struct.pack('<HH', 0xd800, 0xe000)),
        ('utf16-lone-low', b'\xff\xfe' + struct.pack('<H', 0xdc00)),
        ('utf16-bad-xml-char', b'\xff\xfe' + struct.pack('<H', 0x0001)),
        ('short-1b', b'<'),
        ('short-2b-ff00', b'\xff\x00'),
        ('short-2b-0000', b'\x00\x00'),
        ('doctype-eof', b'<!DOCTYPE'),
        ('dtd-entity-eof', b'<!DOCTYPE svg [<!ENTITY'),
        ('dtd-attlist-eof', b'<!DOCTYPE svg [<!ATTLIST'),
        ('dtd-attlist-space-eof', b'<!DOCTYPE svg [<!ATTLIST rect a '),
        ('dtd-attlist-notation-bad', b'<!DOCTYPE svg [<!ATTLIST rect a NOTATION x>]>' + drawing.encode()),
        ('dtd-pe-unterminated', b'<!DOCTYPE svg [%pe]>' + drawing.encode()),
        ('cdata-end-outside', (root + ']]>' + RECT + '</svg>').encode()),
        ('ns-default-xml', b'<svg xmlns="http://www.w3.org/XML/1998/namespace" width="8" height="8"/>'),
        ('ns-default-xmlns', b'<svg xmlns="http://www.w3.org/2000/xmlns/" width="8" height="8"/>'),
        ('ns-prefix-xmlns', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xmlns="urn:x" width="8" height="8"/>'),
        ('ns-prefix-empty', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="" width="8" height="8"/>'),
        ('ns-prefix-xmlns-uri', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="http://www.w3.org/2000/xmlns/" width="8" height="8"/>'),
        ('ns-prefix-xml-wrong', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xml="urn:x" width="8" height="8"/>'),
        ('ns-prefix-other-xml-uri', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="http://www.w3.org/XML/1998/namespace" width="8" height="8"/>'),
        ('ns-dup-attr', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="urn:x" xmlns:b="urn:x" width="8" height="8"><rect a:k="1" b:k="2" width="8" height="8" fill="lime"/></svg>'),
        ('non-svg-root', b'<html xmlns="http://www.w3.org/1999/xhtml"/>'),
    ]:
        yield 'xml-bad-' + bad_name, raw, CLEAR

    dtd_ok = (
        '<!DOCTYPE svg ['
        '<!ENTITY nd SYSTEM "u" NDATA png>'
        '<!ENTITY nd "dup">'
        '<!ELEMENT a \'b\'>'
        '<!ATTLIST rect x (a|b) #IMPLIED y NOTATION (a|b) #REQUIRED z CDATA #FIXED "1" z CDATA "2">'
        ']>'
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="urn:x" xmlns:b="urn:x" xmlns:xlink="http://www.w3.org/1999/xlink" width="{SIDE}" height="{SIDE}">'
        '<rect a:k="1&amp;2" b:m="3" xlink:other="4" width="8" height="8" fill="lime"/>'
        ']></svg>'
    )
    yield 'xml-dtd-and-ns-ok', dtd_ok.encode(), GREEN

    # XInclude parse="text" encoding branches and xml:lang inheritance.
    css_rule = 'rect{fill:lime}'
    def b64(data):
        return 'data:text/plain;base64,' + base64.b64encode(data).decode()
    xi_svg = 'data:image/svg+xml;base64,' + base64.b64encode(b'<rect xmlns="http://www.w3.org/2000/svg" width="8" height="8" fill="lime"/>').decode()
    xi_svg_lang = 'data:image/svg+xml;base64,' + base64.b64encode(b'<rect xmlns="http://www.w3.org/2000/svg" xml:lang="fr" width="8" height="8" fill="lime"/>').decode()
    xi_cases = [
        ('u16le-bom-u16', b'\xff\xfe' + css_rule.encode('utf-16-le'), 'utf-16', True),
        ('u16le-bom-u16le', b'\xff\xfe' + css_rule.encode('utf-16-le'), 'utf-16le', True),
        ('u16le-bom-bad', b'\xff\xfe' + css_rule.encode('utf-16-le'), 'utf-8', False),
        ('u16be-bom-u16', b'\xfe\xff' + css_rule.encode('utf-16-be'), 'utf-16', True),
        ('u16be-bom-u16be', b'\xfe\xff' + css_rule.encode('utf-16-be'), 'utf-16be', True),
        ('u16be-bom-bad', b'\xfe\xff' + css_rule.encode('utf-16-be'), 'utf-8', False),
        ('u8-bom-u8', b'\xef\xbb\xbf' + css_rule.encode('utf-8'), 'utf-8', True),
        ('u16be-nobom', css_rule.encode('utf-16-be'), 'utf-16be', True),
        ('u16-nobom', css_rule.encode('utf-16-be'), 'utf-16', True),
        ('u16le-nobom', css_rule.encode('utf-16-le'), 'utf-16le', True),
        ('ascii-ok', css_rule.encode('ascii'), 'ascii', True),
        ('us-ascii-bad', b'\x80' + css_rule.encode('ascii'), 'us-ascii', False),
        ('latin1', css_rule.encode('latin1'), 'latin1', True),
        ('iso-8859-1', css_rule.encode('latin1'), 'iso-8859-1', True),
        ('unknown-enc', css_rule.encode('ascii'), 'bogus-enc', False),
    ]
    xi_styles = ''.join(
        f'<style><xi:include parse="text" encoding="{enc}" href="{b64(payload)}"><xi:fallback>/*fb*/</xi:fallback></xi:include></style>'
        for _, payload, enc, _ in xi_cases
    )
    xi_doc = (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xi="http://www.w3.org/2001/XInclude" width="{SIDE}" height="{SIDE}">'
        + xi_styles
        + f'<g xml:lang="en"><xi:include href="{xi_svg}"/><xi:include href="{xi_svg_lang}"/></g>'
        + '</svg>'
    )
    yield 'xml-xinclude-encodings', xi_doc.encode(), GREEN

    # CSS lexer control chars, Unicode ident ranges, pseudo-elements, @media/@supports/@page/@keyframes/@font-face/@import, shorthands and invalid attrs.
    unicode_ids = 'a' + ''.join([
        '\u00b7', '\u00c0', '\u00d8', '\u00f8', '\u037f', '\u200c', '\u200d',
        '\u203f', '\u2040', '\u2070', '\u2c00', '\u3001', '\uf900', '\ufdf0', '\U00010000',
    ])
    unicode_gap_rules = ' '.join(
        f'.x{ch} {{ fill: red; }}' for ch in ['\u00d7', '\u00f7', '\u037e', '\u200b', '\u203e', '\u206f', '\u2bff', '\u3000', '\uf8ff', '\ufdef']
    )
    css_ctrl = b64(b'rect\r\n{\rfill:\flime;\x00}')
    css_mega = (
        f'@import url("a");\r\n@import 123;\r@font-face {{}}\n'
        f'@keyframes k {{}}\n@page {{}}\n'
        f'@supports (fill: lime) {{ .{unicode_ids} {{ fill: lime; }} }}\n'
        f'@media (grid: 0) and (color: calc(1 + 1)) and (color-index: 0) and (monochrome: 0) and (resolution: calc(1dppx)) {{ .{unicode_ids} {{ fill: lime; }} }}\n'
        f'@media (grid: 1) {{ rect {{ fill: red; }} }}\n'
        f'@media (grid: 2) {{ rect {{ fill: red; }} }}\n'
        f'@media (color: -1) {{ rect {{ fill: red; }} }}\n'
        f'@media (1 &lt; grid &lt; 2) {{ rect {{ fill: red; }} }}\n'
        f'@media (resolution: bogus) {{ rect {{ fill: red; }} }}\n'
        f'rect::before[a], rect::after:is(rect), rect::first-line:hover, rect::first-letter, rect::bogus, rect:not(123) {{ fill: red; }}\n'
        f'{unicode_gap_rules}\n'
        f'.{unicode_ids} {{ '
        'display: inline flow-root list-item; display: block block; display: table flow; display: grid list-item; display: inline; '
        'outline: thin solid currentcolor; outline: medium auto; outline: thick 2px red; outline: auto auto; outline: 2px 3px; outline: none; '
        'paint-order: fill stroke markers; paint-order: fill fill; paint-order: bogus; '
        'clip-path: inset(0); clip-path: bogus; clip-path: none; '
        'font-size: xx-large; font-size: bogus; '
        'fill-rule: evenodd; fill-rule: bogus; '
        'stroke-linecap: square; stroke-linecap: bogus; '
        'stroke-linejoin: bevel; stroke-linejoin: bogus; '
        'stroke-miterlimit: -1; '
        'clip: rect(0,8,8,0); clip: bogus; clip: auto; '
        'overflow: force-hidden; overflow: bogus; overflow: visible; '
        'zoom: 100%; zoom: -1; zoom: 1; '
        'image-rendering: high-quality; image-rendering: optimizequality; image-rendering: bogus; '
        'color-interpolation: auto; color-rendering: auto; color-rendering: bogus; '
        'mask-mode: luminance; mask-mode: bogus; '
        'background-color: currentcolor; '
        'vector-effect: non-scaling-stroke non-scaling-stroke; vector-effect: bogus; vector-effect: none; '
        'filter: blur(0px); filter: bogus; filter: none; '
        '}\n'
    )
    css_mega_doc = (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xi="http://www.w3.org/2001/XInclude" width="{SIDE}" height="{SIDE}">'
        f'<style><xi:include parse="text" href="{css_ctrl}"/></style>'
        f'<style>{css_mega}</style>'
        f'<rect class="{unicode_ids}" width="8" height="8" fill="red"/>'
        '</svg>'
    )
    yield 'css-mega-coverage', css_mega_doc.encode(), GREEN

    # Saturate u8 partial-coverage counter (>= 255 partial shapes in one pixel).
    tris = ''.join(f'<polygon points="0,0 1,0 0,{0.2 + (k % 50) * 0.015:.3f}" fill="lime" fill-opacity="0.01"/>' for k in range(260))
    yield 'partial-counter-saturate', RECT + tris + '<g opacity="0.5">' + tris + '</g>', GREEN

    # Absolute length units on geometry, transform-origin/individual transforms, preserveAspectRatio slice/meet, PathDecimal edges, CSS gradients & hints, base64 error paths, filter corners.
    yield 'units-and-transforms', (
        '<rect x="0.001in" y="0.001cm" width="10mm" height="10pt" fill="lime"/>'
        '<rect x="0.001pc" y="0.001Q" width="8px" height="8px" fill="lime"/>'
        '<g style="transform-origin: left right; transform-origin: top bottom; transform-origin: top left; transform-origin: center left; transform-origin: 0 0 calc(0px); transform-origin: 0 0 0; translate: 0px 0px calc(0px); scale: calc(1) calc(100%) calc(1); scale: 1 1 100%; scale: 1 1 1;">'
        '<svg x="0" y="0" width="8" height="8" viewBox="0 0 16 8" preserveAspectRatio="xMidYMid slice">' + RECT + '</svg>'
        '<svg x="0" y="0" width="8" height="8" viewBox="0 0 8 16" preserveAspectRatio="xMidYMid slice">' + RECT + '</svg>'
        '<svg x="0" y="0" width="8" height="8" viewBox="0 0 8 8" preserveAspectRatio="xMidYMid meet">' + RECT + '</svg>'
        '</g>'
        '<path d="M +0 +0 L 1e+1 0 L 1e+1 8 L 0 8 Z M 0 0 L 1000000000000000000000 0 L 0 0.000000000000000000001 L -9223372036854775808 0 Z" fill="lime"/>'
        + RECT
    ), GREEN

    # CSS gradients with missing channels, negative radial stops, color hints (0%, 50%, 100%).
    for gname, bg in [
        ('missing-oklab', 'linear-gradient(in oklab, oklab(none 0.1 0.1) 10%, oklab(0.8 none -0.1) 50%, oklab(0.8 -0.1 none / none) 90%)'),
        ('missing-rgb', 'linear-gradient(rgb(none 255 0 / none) 10%, rgb(0 none 0 / 1) 50%, rgb(0 255 none / 1) 90%)'),
        ('hints-linear', 'linear-gradient(lime 0%, 20%, lime 100%)'),
        ('hints-radial-neg', 'radial-gradient(circle, lime -10px, 0%, lime 10px, 100%, lime 20px)'),
        ('hints-radial-mid', 'radial-gradient(circle, lime -10px, 50%, lime 10px)'),
        ('hints-radial-allneg', 'radial-gradient(circle, lime -10px, lime -5px)'),
    ]:
        yield 'css-grad-' + gname, document(RECT, f'style="background: {bg}"'), GREEN

    # Malformed base64 data URIs exercise base64 decoder rejection paths.
    for bname, uri_tail in [('len1', 'A'), ('badpad', 'AA=A'), ('badpad3', 'A==='), ('badchar', '@@@@')]:
        yield 'base64-bad-' + bname, f'<image width="8" height="8" href="data:image/png;base64,{uri_tail}"/>' + RECT, GREEN

    # Filter edge cases: convolveMatrix preserveAlpha/spacedRow, turbulence huge/neg seed, gamma amplitude=0, specular negative exponent, spotlight, colorMatrix clamp.
    yield 'filters-edge-branches', (
        '<defs>'
        '<filter id="fconv" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" kernelUnitLength="2 2" preserveAlpha="true" edgeMode="none"/>'
        '</filter>'
        '<filter id="fturb" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.1" numOctaves="1" seed="1e16" result="t1"/>'
        '<feTurbulence type="turbulence" baseFrequency="1e20" numOctaves="1" seed="-5" result="t2"/>'
        '<feComposite in="t1" in2="t2"/>'
        '</filter>'
        '<filter id="fgamma" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feComponentTransfer>'
        '<feFuncR type="gamma" amplitude="0" exponent="-1" offset="0"/>'
        '<feFuncG type="gamma" amplitude="0" exponent="2" offset="1"/>'
        '<feFuncB type="table" tableValues="0"/>'
        '</feComponentTransfer>'
        '</filter>'
        '<filter id="fcm" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix type="matrix" values="1e30 0 0 0 0  0 1 0 0 0  0 0 -1e30 0 0  0 0 0 1 0"/>'
        '</filter>'
        '<filter id="flit" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feSpecularLighting specularConstant="1" specularExponent="-1" lighting-color="white" result="s1"><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="30"/></feSpecularLighting>'
        '<feSpecularLighting specularConstant="0" specularExponent="-1" lighting-color="white" result="s2"><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0"/></feSpecularLighting>'
        '<feDiffuseLighting diffuseConstant="1" lighting-color="white" result="d1"><feSpotLight x="4" y="4" z="2" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="45"/></feDiffuseLighting>'
        '<feMerge><feMergeNode in="s1"/><feMergeNode in="s2"/><feMergeNode in="d1"/></feMerge>'
        '</filter>'
        '</defs>'
        + RECT.replace('/>', ' filter="url(#fconv)"/>')
        + RECT.replace('/>', ' filter="url(#fturb)"/>')
        + RECT.replace('/>', ' filter="url(#fgamma)"/>')
        + RECT.replace('/>', ' filter="url(#fcm)"/>')
        + RECT.replace('/>', ' filter="url(#flit)"/>')
        + RECT
    ), GREEN

    # ExactState special values (NaN, +-Inf, +-0, negative bases, odd/even exponents, rounding ties, subnormals).
    # Use * 1em so readMathLength keeps the calc() AST and evaluates inside Render<Precise> (Exact)!
    exact_exprs = [
        'NaN + 1', '1 + NaN', 'infinity - infinity', 'infinity + infinity', '-infinity + 1',
        '-infinity', '-(-infinity)', '-NaN',
        'infinity * 0', '0 * infinity', '1 / infinity', 'infinity / 1', '0 / 0', '-1 / 0',
        'mod(infinity, 1)', 'mod(1, 0)', 'mod(1, infinity)', 'mod(0, 1)', 'rem(-5, 2)',
        'min(NaN, 1)', 'min(1, NaN)', 'max(NaN, 1)', 'max(1, NaN)',
        'sqrt(-1)', 'sqrt(0)', 'sqrt(infinity)', 'sqrt(NaN)',
        'hypot(infinity, 1)', 'hypot(1, infinity)', 'hypot(NaN, 1)', 'hypot(1, NaN)', 'hypot(0, 0)',
        'atan2(0, 0)', 'atan2(0, -1)', 'atan2(-0, -1)', 'atan2(1, 0)', 'atan2(-1, 0)',
        'atan2(infinity, 1)', 'atan2(1, infinity)', 'atan2(infinity, infinity)', 'atan2(-infinity, -infinity)',
        'atan2(NaN, 1)', 'atan2(1, NaN)',
        'asin(2)', 'asin(0)', 'asin(1)', 'asin(-1)', 'asin(infinity)', 'asin(NaN)',
        'acos(2)', 'acos(1)', 'acos(-1)', 'acos(0)', 'acos(infinity)', 'acos(NaN)',
        'atan(0)', 'atan(1)', 'atan(2)', 'atan(10)', 'atan(-10)', 'atan(infinity)', 'atan(-infinity)', 'atan(NaN)',
        'sin(0)', 'sin(infinity)', 'cos(0)', 'cos(-0)', 'cos(infinity)', 'tan(0)', 'tan(infinity)',
        'log(0)', 'log(-1)', 'log(1)', 'log(infinity)', 'log(NaN)', 'log(8, 2)',
        'exp(0)', 'exp(-0)', 'exp(10000)', 'exp(-10000)', 'exp(infinity)', 'exp(-infinity)', 'exp(NaN)',
        'pow(1, NaN)', 'pow(NaN, 0)', 'pow(NaN, 1)', 'pow(1, infinity)', 'pow(-1, infinity)',
        'pow(2, infinity)', 'pow(2, -infinity)', 'pow(0.5, infinity)', 'pow(0.5, -infinity)',
        'pow(0, -1)', 'pow(-0, -3)', 'pow(-0, -2)', 'pow(-0, 3)', 'pow(-0, 2)',
        'pow(-infinity, 3)', 'pow(-infinity, -3)', 'pow(-infinity, 2)', 'pow(-infinity, -2)',
        'pow(infinity, 2)', 'pow(infinity, -2)', 'pow(-2, 0.5)', 'pow(-2, 3)', 'pow(-2, 2)', 'pow(2, -3)',
        'round(nearest, 1.5, 1)', 'round(nearest, 2.5, 1)', 'round(nearest, -1.5, 1)', 'round(nearest, -2.5, 1)',
        'round(up, 1.2, 1)', 'round(up, -1.2, 1)', 'round(down, 1.2, 1)', 'round(down, -1.2, 1)',
        'round(to-zero, 1.2, 1)', 'round(to-zero, -1.2, 1)',
        'round(nearest, 1e20, 1)', 'round(nearest, -1e20, 1)', 'round(nearest, 0, 1)',
        'round(nearest, pow(3, 50) + 1 / 2, 1)', 'round(nearest, pow(3, 50) + 3 / 2, 1)',
        'round(up, pow(3, 50) + 1 / 3, 1)', 'round(down, -pow(3, 50) - 1 / 3, 1)',
        'round(to-zero, pow(3, 50) + 1 / 3, 1)',
        'sign(0)', 'sign(-0)', 'sign(5)', 'sign(-5)', 'sign(NaN)',
        'abs(-5)', 'abs(5)', 'abs(-0)', 'abs(NaN)',
        'pow(2, -1050) + pow(2, -1075)', 'pow(2, -1074)', 'pow(2, -1100)', 'pow(2, 1025)', '-pow(2, 1025)',
        'pow(2, 54) + 1', 'pow(2, 54) + 3', 'pow(2, 54) + 2',
        '(1000000000000000003 / 1000000000000000007) / (1000000000000000009 / 1000000000000000013)',
        'min(pow(10, 40) / 3, pow(2, 133) / 3)', 'max(pow(2, 133) / 3, pow(10, 40) / 3)',
        'sin(pow(10, 100))', 'log(1 + pow(2, -400))', 'sin(1 / 3) + cos(1 / 9) + atan(1 / 15) + exp(1 / 7) + log(10 / 9)',
        'pi', 'e', 'infinity', '-infinity', 'pow(2, 70)', '-pow(2, 70)',
        'pow(3, 50) + 1 / 3', '-pow(3, 50) - 1 / 3',
        'pow(3, -700)',
        'round(down, pow(3, -40), 1)',
        'min(-pow(3, 45), pow(3, 45))', 'max(pow(3, 45), -pow(3, 45))',
        '2 / 3 + 4 / 3',
        '0.3333333333333333 - 1 / 3',
    ]
    exact_rects = ''.join(f'<rect x="calc(({e}) * 1em)" y="20" width="1" height="1" fill="red"/>' for e in exact_exprs)
    # Also trigger (long long)Exact and (double)Exact on pi, e, Inf, -Inf, NaN, >2^63, and cbrt(0/Inf/NaN) via oklab/feTurbulence/image.
    exact_casts = (
        '<defs>'
        '<filter id="ft_inf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.1" numOctaves="1" seed="1"/>'
        '</filter>'
        '</defs>'
        '<rect x="20" y="20" width="1" height="1" fill="oklab(0 0 0)"/>'
        '<rect x="20" y="20" width="1" height="1" fill="oklab(calc(infinity) 0 0)"/>'
        '<rect x="20" y="20" width="1" height="1" fill="oklab(calc(NaN) 0 0)"/>'
        '<rect x="20" y="20" width="1" height="1" style="fill: oklch(calc(infinity) 0.5 0)"/>'
        '<rect x="20" y="20" width="calc(pi * 1em)" height="calc(e * 1em)" fill="red"/>'
        '<rect x="20" y="20" width="calc(infinity * 1em)" height="calc(pow(2, 70) * 1em)" fill="red"/>'
        '<rect x="calc(-infinity * 1em)" y="calc(-pow(2, 70) * 1em)" width="1" height="1" fill="red"/>'
        '<rect x="calc((pow(3, 50) + 1 / 3) * 1em)" y="calc((-pow(3, 50) - 1 / 3) * 1em)" width="1" height="1" fill="red"/>'
        '<g style="transform: perspective(10px) translate(1em, 1px)"><rect x="20" y="20" width="1" height="1" fill="red"/></g>'
        '<path d="M 0 4 C 2 0 6 8 8 4" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="2 1"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 1.00000000000000000001 0 1.00000000000000000001 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 2 0 3 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 1.00000000000000000001 2 1.00000000000000000001 3" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 2 2 3 3" fill="none" stroke="lime"/>'
    )
    yield 'exact-calc-precise', exact_rects + exact_casts + RECT, GREEN, ['--precision=precise']

    # Cover exactPass (lightOf, blendLinear, baked filter+clip, flats heldRow, out-of-box mask/source, Layer !step.source, conic & no-repeat image paintAt) WITHOUT an opaque rect on top!
    yield 'exact-linear-light', '<g color-interpolation="linearRGB"><polygon points="0,0 8,0 0,8" fill="lime"/><polygon points="8,0 8,8 0,8" fill="lime"/></g>', GREEN
    yield 'exact-linear-blend', (
        RECT
        + '<g color-interpolation="linearRGB" style="mix-blend-mode: multiply"><polygon points="0,0 8,0 0,8" fill="lime"/><polygon points="8,0 8,8 0,8" fill="lime"/></g>'
        '<g color-interpolation="linearRGB" style="mix-blend-mode: screen"><polygon points="0.2,0.2 7.8,0.2 0.2,7.8" fill="lime" fill-opacity="0.5"/></g>'
    ), GREEN
    yield 'exact-pass-uncovered', document(
        '<defs>'
        '<clipPath id="cb_non"><g opacity="0.5"><rect x="1" y="1" width="6" height="6"/></g></clipPath>'
        '<filter id="ff_small" filterUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><feOffset dx="0" dy="0"/></filter>'
        '<mask id="mm_small" maskUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><rect width="4" height="4" fill="white"/></mask>'
        '</defs>'
        + RECT
        + '<g filter="url(#ff_small)" clip-path="url(#cb_non)"><polygon points="0,0 8,0 0,8" fill="lime"/></g>'
        '<g mask="url(#mm_small)"><polygon points="0,0 8,0 8,8" fill="lime"/></g>'
        '<g filter="url(#ff_small)"><polygon points="0,0 8,0 8,8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(20deg) translateZ(1px)"><rect x="20" y="20" width="1" height="1" fill="lime"/></g>'
        '<rect x="20" y="2.5" width="5" height="4" fill="lime"/>'
        '<polygon points="0.2,0.2 7.8,0.2 0.2,7.8" fill="lime" fill-opacity="0.5"/>'
        '<polygon points="7.8,0.2 7.8,7.8 0.2,7.8" fill="lime" fill-opacity="0.5"/>',
        f'style="background: conic-gradient(lime, lime), url(&quot;{uri}&quot;) 0 0 / 4px 4px no-repeat"',
    ), GREEN

    # exactCut words==1 empty quadrant + exactPiece (count>8), and exactRest depth==14 with inputs[v].y <= sy and cut edge left of sx.
    depth14_strips = [
        'M 0.00002 0.00001 L 0.00020 0.00001 L 0.00020 0.00005 L 0.00002 0.00005 Z',
        'M 0.00007 0.000001 L 0.000072 0.000001 L 0.000072 0.000055 L 0.00007 0.000055 Z',
    ]
    for k in range(55):
        x0 = 0.000065 + k * 0.0000008333
        x1 = 0.000110 - k * 0.0000008333
        y0 = 0.000001 + (k % 7) * 0.00000005
        y1 = 0.000003 - (k % 7) * 0.00000005
        depth14_strips.append(f'M {x0:.10f} {y0:.10f} L {x1:.10f} {y1:.10f} L {x1 + 0.0000002:.10f} {y1:.10f} L {x0 + 0.0000002:.10f} {y0:.10f} Z')
    depth14_slots = ''.join(f'<rect x="{0.2 + i * 0.005:.4f}" y="{0.2 + i * 0.005:.4f}" width="0.1" height="0.1" fill="lime" fill-opacity="0.05"/>' for i in range(65))
    words1_slots = ''.join(f'<rect x="{2.1 + i * 0.04:.4f}" y="{0.1 + i * 0.04:.4f}" width="0.5" height="0.5" fill="lime" fill-opacity="0.1"/>' for i in range(12))
    words1_cross = (
        '<path d="M 2.1 0.1 L 2.9 0.9 L 2.9 0.88 L 2.12 0.1 Z M 2.9 0.1 L 2.1 0.9 L 2.1 0.88 L 2.88 0.1 Z" fill="lime" fill-opacity="0.5"/>'
    )
    yield 'exact-cut-words1-and-depth14', (
        RECT
        + depth14_slots
        + f'<path d="{" ".join(depth14_strips)}" fill="lime" fill-opacity="0.5"/>'
        + words1_slots + words1_cross
    ), GREEN

    # Collinear cubics, PathDecimal overflow, arcTo edge cases, viewBox errors, zero-dash round cap, invalid angle/mesh,
    # singular pattern/clip, use cycle via image, root filter fallback, negative/huge turbulence, lighting, convolve, 3D cuts, CSS gradients.
    clear_png = 'data:image/png;base64,' + base64.b64encode(
        b'\x89PNG\r\n\x1a\n'
        + struct.pack('>I', 13) + b'IHDR' + struct.pack('>IIBBBBB', 4, 4, 8, 6, 0, 0, 0) + struct.pack('>I', zlib.crc32(b'IHDR' + struct.pack('>IIBBBBB', 4, 4, 8, 6, 0, 0, 0)))
        + struct.pack('>I', len(zlib.compress((b'\0' + bytes(16)) * 4))) + b'IDAT' + zlib.compress((b'\0' + bytes(16)) * 4) + struct.pack('>I', zlib.crc32(b'IDAT' + zlib.compress((b'\0' + bytes(16)) * 4)))
        + struct.pack('>I', 0) + b'IEND' + struct.pack('>I', zlib.crc32(b'IEND'))
    ).decode()
    geo_and_paint = (
        '<style>'
        'rect::bogus(x), rect::part(a), rect::before:is(rect), rect::before:first-child { fill: red; }'
        '</style>'
        '<defs>'
        '<marker id="mk" viewBox="0 0 2 2" markerWidth="1" markerHeight="1" orient="auto"><rect width="2" height="2" fill="lime"/></marker>'
        '<g id="ic1"><image href="#ic2" width="4" height="4"/></g>'
        '<g id="ic2"><use href="#ic1"/></g>'
        '<pattern id="psing" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="matrix(1 1 1 1 0 0)"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ppart" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="pbig" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="scale(1e-35)"><rect width="4" height="4" fill="lime"/></pattern>'
        '<linearGradient id="grep" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1e-5" y2="0"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="gmid" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1e-38" y2="0" gradientTransform="translate(1e10, 0) scale(1e-38)"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="grank1" gradientTransform="matrix(1 1 1 1 0 0)"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<radialGradient id="rtan" cx="4" cy="4" r="2" fx="6" fy="4" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient>'
        '<meshgradient id="mbad"><meshrow><meshpatch><stop path="c 0 0 1 0 abc 0" stop-color="lime"/></meshpatch></meshrow></meshgradient>'
        '<filter id="fconv_empty" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="1" kernelMatrix="1" kernelUnitLength="1.5" in="SourceGraphic"/></filter>'
        '<filter id="fconv_wrap" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" targetX="1" kernelUnitLength="1e-8" edgeMode="wrap" in="SourceGraphic"/></filter>'
        '<filter id="ftneg" filterUnits="userSpaceOnUse" x="-10" y="-10" width="20" height="20"><feTurbulence type="fractalNoise" baseFrequency="1e10" numOctaves="1"/></filter>'
        '<filter id="flit_inf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting surfaceScale="1e38"><feDistantLight azimuth="45" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flit_empty" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting kernelUnitLength="2" in="SourceGraphic"><feDistantLight azimuth="45" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flit_spot" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting surfaceScale="1"><feSpotLight x="0" y="0" z="1" pointsAtX="8" pointsAtY="8" pointsAtZ="0" limitingConeAngle="0.01"/></feDiffuseLighting></filter>'
        '<filter id="fperm" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur stdDeviation="1"/></filter>'
        '</defs>'
        '<image href="#ic1" width="4" height="4"/>'
        '<svg viewBox="abc"/><svg viewBox="0 0 8 8 9"/><svg viewBox="0 0 -1 8"/><svg viewBox="0 0 calc(-1) 8"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 1.00000000000000000001 0 1.00000000000000000001 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 2 0 3 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 1.00000000000000000001 2 1.00000000000000000001 3" fill="none" stroke="lime"/>'
        '<path d="M 1e25 0 C 2e25 0 3e25 0 4e25 0" fill="none" stroke="lime"/>'
        '<path d="M -1e7 0 L 1e7 1e-10 L 1e7 8 L -1e7 8 Z" fill="lime"/>'
        '<path d="M -1e7 4 L 4 4 L -1e7 4 M -1e7 2 L 2 2 A 4 4 0 0 1 6 6" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" marker-mid="url(#mk)"/>'
        '<path d="M 0 4 A 4 4 0 0 0 4 4 L 8 6 M 0 2 A 10 10 0 0 0 4 2 A 10 10 0 0 1 8 2" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" stroke-miterlimit="10"/>'
        '<path d="M 0 0 A 1e38 1e38 0 0 1 1 0 M 0 0 A 1e38 1e38 0 0 1 1e30 0" fill="none" stroke="lime"/>'
        '<path d="m -9223372036854775808 0 l 1 0 l -1 0 m 9000000000000000000 0 l 9000000000000000000 0 m -9000000000000000000 0 l -9000000000000000000 0 M 100000000000000000001 0" fill="none" stroke="lime" marker-mid="url(#mk)"/>'
        '<path d="M 0 0 C 10 10.0000001 2 2 10 10" fill="none" stroke="lime"/>'
        '<path d="M 0 0 C 1e38 0 -1e38 0 1 0 M 0 0 C 1e-40 0 1e38 0 1 0" fill="none" stroke="lime"/>'
        '<path d="M 0 4 L 8 4" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1 1" pathLength="1e38"/>'
        '<path d="M 0 4 L 8 4" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="0 0" stroke-linecap="round"/>'
        '<path d="M 0 4 L 4 4 L 3.99 4.0001 M 0 6 L 4 6 L 3.99 5.9999" fill="none" stroke="lime" marker-mid="url(#mk)"/>'
        '<g transform="scale(10)"><path d="M 0 0 L 1e38 1e38" fill="none" stroke="lime"/></g>'
        '<g transform="matrix(1 1 1 1 0 0) scale(1)" style="clip-path: inset(0)"><rect width="8" height="8" fill="url(#grank1)"/></g>'
        '<rect width="1e-40" height="8" rx="1e-40" fill="lime"/>'
        '<rect width="8" height="8" fill="url(#psing)"/>'
        '<rect width="8" height="8" fill="url(#ppart)"/>'
        '<rect width="8" height="8" fill="url(#pbig)"/>'
        '<rect width="8" height="8" fill="url(#mbad)"/>'
        '<rect width="8" height="8" fill="url(#grep)"/>'
        '<rect width="8" height="8" fill="url(#gmid)"/>'
        '<rect width="8" height="8" fill="url(#rtan)"/>'
        '<rect width="8" height="8" style="fill: oklch(calc(infinity) 0.5 0); stroke: oklch(0.5 0.1 calc(1px))"/>'
        '<g style="transform: perspective(10px) rotateX(89.9999deg) scale(1e20)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(20deg) scale(1e-35)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) translateZ(20px)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(89deg) scale(0.001)"><rect width="1" height="1" fill="lime"/></g>'
        '<g style="transform-style: preserve-3d; perspective: 20px">'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform: translateX(4.5px) rotateY(45deg) translateX(-4.5px)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform: translateX(4.5px) rotateY(-45deg) translateX(-4.5px)"/>'
        '</g>'
        '<g transform="rotate(0.0000572957795)" filter="url(#fperm)"><rect width="8" height="8" fill="lime"/></g>'
        '<g transform="scale(1e38)"><rect width="1" height="1" fill="lime"/></g>'
        '<g transform="scale(1e-25)"><rect width="1" height="1" fill="lime"/></g>'
        '<g filter="url(#fconv_empty)"/>'
        '<g filter="url(#flit_empty)"/>'
        '<rect width="8" height="8" filter="url(#fconv_wrap)" fill="lime"/>'
        '<rect width="8" height="8" filter="url(#flit_inf)" fill="lime"/>'
        '<rect width="8" height="8" filter="url(#flit_spot)" fill="lime"/>'
        '<g transform="translate(-10, -10)"><rect width="8" height="8" filter="url(#ftneg)" fill="lime"/></g>'
        f'<image x="0" y="0" width="8" height="8" transform="rotate(15)" href="{clear_png}"/>'
        f'<image x="0" y="0" width="1e38" height="1" style="object-fit: cover" href="{clear_png}"/>'
        f'<image x="0" y="0" width="8" height="8" transform="scale(1e38)" href="{clear_png}"/>'
        f'<image x="0" y="0" width="8" height="8" transform="scale(1e-38)" href="{clear_png}"/>'
        + RECT
    )
    yield 'geometry-and-paint-edges', geo_and_paint, GREEN
    yield 'geometry-and-paint-edges-float', geo_and_paint, GREEN, ['--precision=float']

    # Root filter fallback (singular non-axis-aligned matrix -> complex=true, lowerFilteredLayer fails -> fallback with paintCanvas & corner clip).
    yield 'root-filter-fallback-matrix', document(
        RECT,
        'style="border-radius: 2px; background: lime; transform: matrix(1 1 1 1 0 0); filter: opacity(1); overflow: hidden"',
    ), GREEN
    # Additional XML/XInclude/CSS/selector/math/unit/transform/aspect branches.
    yield 'xml-bad-entity-name', b'<!DOCTYPE svg [<!ENTITY 1bad "x">]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-unclosed-comment', b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><!-- --', CLEAR
    yield 'xml-bad-ndata-eof', b'<!DOCTYPE svg [<!ENTITY a SYSTEM "x" NDATA]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-ndata-name', b'<!DOCTYPE svg [<!ENTITY a SYSTEM "x" NDATAx b>]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-attlist-eof', b'<!DOCTYPE svg [<!ATTLIST a b NOTATION]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-attlist-paren', b'<!DOCTYPE svg [<!ATTLIST a b NOTATION x>]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-dtd-tags', b'<!DOCTYPE svg [<!ENTITYx a "1"><!ATTLISTx a b CDATA "1">%pe]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-doctype-eof', b'<!DOCTYPE', CLEAR
    yield 'xml-bad-doctype-name', b'<!DOCTYPEx><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-attr-lt', b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><g a="1<2"/></svg>', CLEAR
    yield 'xml-utf8-short-bom', b'\xef\xbb', CLEAR
    yield 'xml-utf8-bad-bom', b'\xef\xbb\x00<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-utf16be-nobom', '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="lime"/></svg>'.encode('utf-16-be'), GREEN
    yield 'xml-utf16le-bad-char', b'\xff\xfe' + '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">\x01</svg>'.encode('utf-16-le'), CLEAR
    yield 'xml-misc-valid', (
        '<!DOCTYPE svg [<!ATTLIST g x CDATA "1"><!ATTLIST g x CDATA "2">]>'
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="urn:x" xmlns:b="urn:x" xmlns:c="urn:y" width="8" height="8">'
        '<g a:k="1" c:k="2"/>'
        '<x xmlns="urn:foo"><y>]]x&#x9;&#xd;&#xfffd;&#x10000;</y></x>'
        + RECT + '</svg>'
    ).encode('utf-8'), GREEN
    xi_data = [
        ('utf-16', b'\xff\xfe' + '/*\r*/\r\n\f\0'.encode('utf-16-le')),
        ('utf-16le', b'\xff\xfe' + '/*a*/'.encode('utf-16-le')),
        ('utf-8', b'\xff\xfe' + '/*b*/'.encode('utf-16-le')),
        ('utf-16', b'\xfe\xff' + '/*c*/'.encode('utf-16-be')),
        ('utf-16be', b'\xfe\xff' + '/*d*/'.encode('utf-16-be')),
        ('utf-8', b'\xfe\xff' + '/*e*/'.encode('utf-16-be')),
        ('utf-8', b'\xef\xbb\xbf/*f*/'),
        ('utf-8', b'\xef\xbb'),
        ('utf-8', b'\xef\xbb\x00'),
        ('utf-8', b'/*cr*/\r'),
    ]
    xi_styles = ''.join(
        f'<style><xi:include xmlns:xi="http://www.w3.org/2001/XInclude" parse="text" encoding="{enc}" href="data:text/plain;base64,{base64.b64encode(raw).decode()}"/></style>'
        for enc, raw in xi_data
    )
    yield 'css-selector-math-branches', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        + xi_styles +
        '<style>'
        '@import url("a" "b") layer;'
        '@import url(123) layer;'
        '@import "a" layer print;'
        '@media (color: -1), (color: foo), (resolution: calc(1dppx) extra), (resolution: calc(1px)), (color: calc(8) extra), (color: calc(1px)) { rect { fill: red; } }'
        ':scope, :last-child { opacity: 1; }'
        '.t { '
        'clip-path: url(#a) url(#b); clip-path: red; '
        'overflow: visible hidden clip; overflow: bogus; overflow: auto scroll; overflow: clip hidden; overflow: visible; '
        'marker-start: red; marker-start: url(#mk) extra; '
        'display: list-item list-item; display: block flex list-item; display: block flow list-item; display: ; '
        'outline: thin thick; outline: 50% solid; outline: -1px solid; outline: red blue; outline: auto auto auto; outline: dotted red; '
        'translate: 1px 2px calc(0px); translate: 1px 2px calc(1px); translate: 1px 2px 0; translate: 1px 2px 1; translate: 1px 2px 1deg; '
        'scale: 1 1 calc(1); scale: 1 1 calc(100%); scale: 1 1 calc(2); scale: 1 1 calc(1px); '
        'transform-origin: left right; transform-origin: top bottom; transform-origin: top 10px; transform-origin: 10px left; '
        'font-size: -1px; font-size: medium; '
        '}'
        '</style>'
        '<rect class="t" x="20" y="20" width="1" height="1"/>'
        '<defs><g id="u_sc"><rect width="1" height="1"/></g></defs>'
        '<use href="#u_sc" x="abc" y="def"/>'
        '<g style="background-color: currentcolor; color: lime"><rect width="1mm" height="1pt" style="background-color: inherit; marker: red"/><rect width="1pc" height="1cm" style="marker: url(#u_sc) extra"/></g>'
        '<g transform="scale(1e-40)"><rect width="1in" height="1Q" fill="lime"/></g>'
        '<svg viewBox="0 0 10 20" width="8" height="8" preserveAspectRatio="xMidYMid slice"/>'
        '<svg viewBox="0 0 20 10" width="8" height="8" preserveAspectRatio="xMidYMid slice"/>'
        '<svg viewBox="0 0 20 10" width="8" height="8" preserveAspectRatio="none"/>'
        '<rect x="1e-25" y="1e25" width="1" height="1" style="fill: hsl(0 50% 50%); stroke: hsl(1 50% 50%)"/>'
        + RECT + '</svg>'
    ), GREEN
    yield 'css-selector-math-branches-float', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<g transform="scale(1e-40)"><rect width="1" height="1" fill="lime"/></g>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    # CSS gradients: oklch missing channels, flatGradient dup stops & hints, radial negative stops & hints 0%/50%/100%, stopsRise hints, mask-border underflow.
    yield 'css-gradients-and-hints', document(
        RECT,
        'style="background: '
        'linear-gradient(in oklch, oklch(0.8 0.2 none), oklch(0.8 0.2 120), oklch(0.8 0.2 none)), '
        'radial-gradient(ellipse 8px 0px, lime 0%, 25%, lime 50%, lime 50%, 0%, lime 100%, 100%, lime 100%), '
        'radial-gradient(lime -20px, lime 0px, lime 10px), '
        'radial-gradient(lime -10px, 0%, lime 10px), '
        'radial-gradient(lime -10px, 50%, lime 10px), '
        'radial-gradient(lime -10px, 100%, lime 10px), '
        'radial-gradient(transparent -10px, transparent 10px), '
        'repeating-linear-gradient(lime 0px, 0%, lime 1e-44px, 50%, lime 1e-44px, 100%, lime 1e-44px), '
        'conic-gradient(from 0deg at 4.5px 4.5px, lime, lime)"',
    ), GREEN


def main():
    binary = str(Path(sys.argv[1]).resolve())
    failures = []
    count = 0
    with tempfile.TemporaryDirectory(prefix='svg-render-boundaries-') as temporary:
        source = Path(temporary) / 'case.svg'
        output = Path(temporary) / 'case.png'
        for item in cases():
            name, content, expected = item[:3]
            extra = item[3] if len(item) > 3 else []
            if isinstance(content, bytes):
                source.write_bytes(content)
            else:
                source.write_text(content if content.startswith('<svg ') else document(content))
            cmd = [binary, *extra, 'render', str(source), str(output), str(SIDE), str(SIDE)]
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if extra == ['--precision=float'] and done.returncode == 3:
                count += 1
                continue
            if done.returncode != 0:
                failures.append(f'{name} (rc={done.returncode})')
                count += 1
                continue
            width, height, pixels = canon.decode(output)
            if (width, height) != (SIDE, SIDE) or bytes(pixels) != expected:
                failures.append(name)
            count += 1
    if failures:
        sys.exit('render_boundaries failed: ' + ', '.join(failures))
    print(f'checked {count} CLI renders against exact RGBA pixels')


if __name__ == '__main__':
    main()
