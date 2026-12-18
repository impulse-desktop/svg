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
    # A mask's content is a level deeper than what it masks: the pattern is
    # as deep under a mask on a shape in a group as under a mask in a mask
    # on a shape outside one, the two chains of references of one key.
    nested = ''.join('<g>' + RECT.replace('/>', f' mask="url(#m{k})"/>') + '</g>' + RECT.replace('/>', f' mask="url(#n{k})"/>') for k in range(256))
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
        f'rect::before[a] {{ fill: red; }} rect::after:is(rect) {{ fill: red; }} rect::first-line:hover {{ fill: red; }} rect::first-letter {{ fill: red; }} rect::bogus {{ fill: red; }} rect:not(123) {{ fill: red; }}\n'
        f'@media (resolution: calc(1dppx + 1%)) {{ rect {{ fill: red; }} }}\n'
        f'@media (resolution: calc(bad)) {{ rect {{ fill: red; }} }}\n'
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
        '<feFuncB type="gamma" amplitude="0" exponent="2" offset="1"/>'
        '<feFuncA type="table" tableValues="0"/>'
        '</feComponentTransfer>'
        '</filter>'
        '<filter id="fcm" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix type="matrix" values="1e30 0 0 0 0  0 1 0 0 0  0 0 -1e30 0 0  0 0 0 1 0"/>'
        '</filter>'
        '<filter id="flit" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feSpecularLighting specularConstant="1" specularExponent="-1" lighting-color="white" result="s1"><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="30"/></feSpecularLighting>'
        '<feSpecularLighting specularConstant="0" specularExponent="-1" lighting-color="white" result="s2"><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0"/></feSpecularLighting>'
        '<feSpecularLighting specularConstant="1" specularExponent="-1" lighting-color="white" result="s3"><feDistantLight azimuth="0" elevation="-90"/></feSpecularLighting>'
        '<feSpecularLighting specularConstant="0" specularExponent="-1" lighting-color="white" result="s4"><feDistantLight azimuth="0" elevation="-90"/></feSpecularLighting>'
        '<feDiffuseLighting diffuseConstant="1" lighting-color="white" result="d1"><feSpotLight x="4" y="4" z="2" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="45"/></feDiffuseLighting>'
        '<feDisplacementMap in="SourceGraphic" in2="SourceGraphic" scale="0" result="disp0"/>'
        '<feMerge><feMergeNode in="s1"/><feMergeNode in="s2"/><feMergeNode in="s3"/><feMergeNode in="s4"/><feMergeNode in="d1"/><feMergeNode in="disp0"/></feMerge>'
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
        'round(up, 5, infinity)', 'round(up, -5, infinity)', 'round(down, -5, infinity)', 'round(down, 5, infinity)',
        'round(line-width, 5, infinity)', 'round(line-width, -5, infinity)', 'round(nearest, 5, infinity)',
        'round(up, 0, infinity)', 'round(down, -0, infinity)',
        'min(pow(5, 60), pow(2, 139))', 'max(pow(2, 139), pow(5, 60))',
        '1 - infinity', '1 - -infinity', 'infinity - infinity', '1 + infinity', '1 + -infinity',
        'log(2, infinity)',
        'pow(0, pow(3, 50))', 'pow(0, -pow(3, 50))', 'pow(0, pow(3, 50) + 1 / 3)', 'pow(0, 0.2)', 'pow(0, pow(5, -40))', 'pow(2, 0)', 'pow(infinity, 3)',
        'pow(-0, pow(3, 50))', 'pow(-0, 2 * pow(3, 50))', 'pow(-infinity, pow(3, 50))',
        '0.3333333333333333 - 1 / 3',
        'abs(-infinity)', 'abs(infinity)', 'sin(calc(infinity * 1deg))', 'sin(calc(nan * 1deg))',
        'exp(0.5) + log(2.5) + pow(2.5, 0.3)', 'pow(-1, 2000001) + pow(-1, 2000000)',
        'pow(-1 / infinity, -1)', 'pow(-1 / infinity, 1)', 'pow(-1 / infinity, 3689348814741910323 * 5)',
        'round(line-width, 2.5px) / 1px',
        '+0.0001 + 1E+5 + 9999999999999999999 + 1e1000000000 * 0',
    ]
    exact_rects = ''.join(f'<rect x="calc(({e}) * 1em)" y="20" width="1" height="1" fill="red"/>' for e in exact_exprs)
    exact_px_exprs = [
        '-pow(2, 1050)', 'pow(2, 1050)', 'pow(5, 1800) / 3', 'pow(2, 2100) + 1',
        'pow(2, 54) + 1 + 1 / 3', 'pow(2, 54) + 1', 'pow(2, 54) + 3',
        'pow(2, -1075)', 'pow(2, -1200)', '-pow(5, -500)', 'pow(5, -450)',
    ]
    exact_px_rects = ''.join(f'<rect x="calc(({e}) * 1px)" y="20" width="1" height="1" fill="red"/>' for e in exact_px_exprs)
    # Trigger (double)Exact via readMathLength (* 1px) & PatternProgramKey::values, Exact::truncated() >2^63 words & big (+/-),
    # cbrt(0) & cbrt(-) via color-mix/oklab/xyz-d65, exactOfWritten edges, rint() halves, and exactFits/exactCanonical +-2^31 exponent bounds via arcTo.
    s70 = 'scaleX(1073741824) scaleX(1073741824) scaleX(1024)'
    exact_pats = (
        '<pattern id="ep0" width="calc(pow(2, 1050) * 1em)" height="4" viewBox="0 1 1 1" preserveAspectRatio="xMinYMin slice" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep1" width="calc(pow(2, -1050) * 1em)" height="4" viewBox="0 1 1 1" preserveAspectRatio="xMinYMin meet" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep2" width="calc(pow(2, -1200) * 1em)" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep3" width="calc(pow(5, -500) * 1em)" height="4" viewBox="0 1 1 1" preserveAspectRatio="xMinYMin meet" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep4" width="calc(pow(5, -450) * 1em)" height="4" viewBox="0 1 1 1" preserveAspectRatio="xMinYMin meet" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep5" width="calc(pow(5, 1800) / 3 * 1em)" height="4" viewBox="0 1 1 1" preserveAspectRatio="xMinYMin slice" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ep6" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
    )
    exact_pat_uses = ''.join(f'<rect x="0" y="0" width="2" height="2" fill="url(#ep{i})"/>' for i in range(7)) + '<rect x="0" y="0" width="2" height="2" fill="url(#ep6)"/>'
    exact_casts = (
        '<defs>'
        + exact_pats +
        '<filter id="f_bg_tr" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feBlend in="SourceGraphic" in2="BackgroundImage" mode="normal"/></filter>'
        '<filter id="f_turb_tr" filterUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><feTurbulence type="fractalNoise" baseFrequency="0.1" numOctaves="1" seed="2.5"/></filter>'
        '</defs>'
        '<g enable-background="new">'
        '<rect width="8" height="8" fill="lime"/>'
        f'<g filter="url(#f_bg_tr)" style="transform: translate(0.5px, 0.5px) matrix3d(1,0,0,0, 0,1,0,0.0009765625, 0,0,1,0, 0,0,0,1) {s70}">'
        '<rect x="-0.5" y="-0.53125" width="1" height="1" fill="lime"/>'
        '</g>'
        '</g>'
        '<rect x="calc((0.5e-536870911 * 0.5e-536870911 * 0.5e-536870911 * 0.5e-536870911) * 0 * 1em)" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc((0.2e-536870911 * 0.2e-536870911 * 0.2e-536870911 * 0.2e-536870911) * 0 * 1em)" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc((1 / 0.5e-536870911 / 0.5e-536870911 / 0.5e-536870911 / 0.5e-536870911) * 0 * 1em)" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc((1 / 0.2e-536870911 / 0.2e-536870911 / 0.2e-536870911 / 0.2e-536870911) * 0 * 1em)" y="20" width="1" height="1" fill="red"/>'
        '<path d="M +000.1 1E+5 L 9999999999999999999 0" fill="none" stroke="none"/>'
        '<path d="M 0.5 0 L 0.5 0.0000152587890625 L 0.5 0.00006103515625 L 0 0.00006103515625 Z" fill="lime"/>'
        + exact_px_rects + exact_pat_uses +
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_turb_tr)"/>'
        '<rect x="0" y="0" width="2" height="2" style="fill: color-mix(in oklab, black 50%, lime)"/>'
        '<rect x="0" y="0" width="2" height="2" fill="color(srgb -15482545565946354763693e-25 0 2170147727792583717044e-25)"/>'
        '<path d="M 0 0 L 8 0 L 8 0.000000000116415321826934814453125 L 0 0.000000000116415321826934814453125 Z M 0 1 L 8 1 L 8 1.000000000349245965480804443359375 L 0 1.000000000349245965480804443359375 Z" fill="lime"/>'
        '<rect x="0" y="0" width="2" height="2" fill="color(xyz-d65 -1 0 0)"/>'
        '<rect x="0" y="0" width="2" height="2" fill="oklab(0.01 -10 -10)"/>'
        '<rect x="0" y="2" width="2" height="2" fill="oklab(0.5 -0.4 -0.4)"/>'
        '<rect x="2" y="0" width="2" height="2" fill="color(xyz-d65 -0.1 0.5 0.5)"/>'
        '<rect x="0" y="0" width="4" height="8" fill="lime" fill-opacity="0.5"/>'
        '<rect x="4" y="0" width="4" height="8" fill="lime" fill-opacity="0.5"/>'
        '<rect x="0.5" y="0.5" width="2" height="2" fill="lime"/>'
        '<rect x="1.5" y="2.5" width="2" height="2" fill="lime"/>'
        '<g style="transform: perspective(10px) translate(1em, 1px)"><rect x="20" y="20" width="1" height="1" fill="red"/></g>'
        '<path d="M 0 4 C 2 0 6 8 8 4" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="2 1"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 1.00000000000000000001 0 1.00000000000000000001 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 2 0 3 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 1.00000000000000000001 2 1.00000000000000000001 3" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 2 2 3 3" fill="none" stroke="lime"/>'
        '<path d="M -1e7 2 L 2 2 A 4 4 0 0 1 6 6" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
    )
    yield 'exact-calc-precise', exact_rects + exact_casts + RECT, GREEN, ['--precision=precise']

    # Trigger ExactState GC bucket table resize (exactBucketsBuild delete + exactBucketAdd hash collision via mixed large >64KB pages).
    big24 = 'pow(2147483647, 2000) * pow(2147483629, 2000) * pow(2147483587, 2000)'
    adds2800 = ' + '.join(['1'] * 2800)
    big15 = 'pow(2147483647, 2000) * pow(2147483629, 1500)'
    adds4500 = ' + '.join(['1'] * 4500)
    big90 = 'pow(2147483647, 25000)'
    adds900 = ' + '.join(['1'] * 900)
    yield 'exact-gc-realloc', (
        f'<rect x="0" y="0" width="calc(({big24} + {adds2800}) * 0 + 8)" height="3" fill="lime"/>'
        f'<rect x="0" y="3" width="calc(({big15} + {adds4500}) * 0 + 8)" height="3" fill="lime"/>'
        f'<rect x="0" y="6" width="calc(({big90} + {adds900}) * 0 + 8)" height="2" fill="lime"/>'
    ), GREEN, ['--precision=precise']
    # Past a work limit of a thousand million words (SVG_RENDER_UNSTABLE, rc=4) without exceeding exactLimbLimit.
    wp = 'pow(2147483647, 2000)'
    for _ in range(5):
        wp = f'({wp} * {wp})'
    yield 'exact-work-limit', (
        ''.join(f'<rect x="calc(({wp}) * 0 * 1em)" y="0" width="8" height="8" fill="lime"/>' for _ in range(2))
    ), 'unstable', ['--precision=precise', '--work=1000000000']

    # Cover exactPass (lightOf, blendLinear on shape, flats heldRow, conic & windowed pattern & image paintAt).
    to_green_def = '<filter id="to_green" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 1  0 0 0 0 0  0 0 0 0 1"/></filter>'
    yield 'exact-linear-light', '<g color-interpolation="linearRGB"><polygon points="0,0 8,0 0,8" fill="lime"/><polygon points="8,0 8,8 0,8" fill="lime"/></g>', GREEN
    yield 'exact-linear-blend', (
        RECT
        + '<polygon points="0,0 8,0 0,8" fill="lime" color-interpolation="linearRGB" style="mix-blend-mode: multiply"/>'
        '<polygon points="8,0 8,8 0,8" fill="lime" color-interpolation="linearRGB" style="mix-blend-mode: multiply"/>'
        '<polygon points="0.2,0.2 7.8,0.2 0.2,7.8" fill="lime" fill-opacity="0.5" color-interpolation="linearRGB" style="mix-blend-mode: screen"/>'
    ), GREEN
    yield 'exact-pass-uncovered', document(
        '<defs>'
        + to_green_def +
        '<pattern id="ppart_ex" width="64" height="64" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="red"/><rect x="4" width="4" height="4" fill="blue"/></pattern>'
        '<radialGradient id="rtan_ex" cx="4" cy="4" r="2" fx="6" fy="4" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '<filter id="ff_small" filterUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><feOffset dx="0" dy="0"/></filter>'
        '<filter id="fp_off" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset in="FillPaint" dx="0" dy="0"/></filter>'
        '<mask id="mm_small" maskUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><rect width="4" height="4" fill="white"/></mask>'
        '</defs>'
        '<g filter="url(#to_green)">'
        '<rect x="1" y="0" width="6" height="2" fill="lime" shape-rendering="crispEdges"/>'
        '<g style="transform: perspective(10px) rotateX(20deg) translateZ(1px)"><rect x="20" y="20" width="1" height="1" fill="lime"/></g>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#ppart_ex)" filter="url(#fp_off)"/>'
        '<g mask="url(#mm_small)"><polygon points="0,0 8,0 8,8" fill="lime"/></g>'
        '<g filter="url(#ff_small)"><polygon points="0,0 8,0 8,8" fill="lime"/></g>'
        '<polygon points="0,0 8,0 0,8" fill="url(#ppart_ex)" fill-opacity="0.5"/>'
        '<polygon points="8,0 8,8 0,8" fill="url(#rtan_ex)" fill-opacity="0.5"/>'
        '<polygon points="0.2,0.2 7.8,0.2 0.2,7.8" fill="lime" fill-opacity="0.5"/>'
        '<polygon points="7.8,0.2 7.8,7.8 0.2,7.8" fill="lime" fill-opacity="0.5"/>'
        '</g>',
        f'style="background: conic-gradient(from 0deg at 4.5px 4.5px, red, blue), url(&quot;{uri}&quot;) 0 0 / 4px 4px no-repeat"',
    ), GREEN
    yield 'exact-pass-conic-double', document(
        '<defs>' + to_green_def + '</defs>'
        '<polygon points="0.2,0.2 7.8,0.2 0.2,7.8" fill="lime" fill-opacity="0.5"/>'
        '<polygon points="7.8,0.2 7.8,7.8 0.2,7.8" fill="lime" fill-opacity="0.5"/>',
        'filter="url(#to_green)" style="background: conic-gradient(from 0deg at 4.5px 4.5px, red, blue)"',
    ), GREEN

    # Isolated raster-phase float probes (zero lowering-phase imprecise, so runProgram always executes).
    def make_png(w, h, rgba):
        ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
        idat = zlib.compress((b'\0' + bytes(rgba) * w) * h)
        return 'data:image/png;base64,' + base64.b64encode(
            b'\x89PNG\r\n\x1a\n'
            + struct.pack('>I', 13) + b'IHDR' + ihdr + struct.pack('>I', zlib.crc32(b'IHDR' + ihdr))
            + struct.pack('>I', len(idat)) + b'IDAT' + idat + struct.pack('>I', zlib.crc32(b'IDAT' + idat))
            + struct.pack('>I', 0) + b'IEND' + struct.pack('>I', zlib.crc32(b'IEND'))
        ).decode()
    tiny_png = make_png(2, 2, (0, 255, 0, 255))
    yield 'raster-float-pbig-y', (
        '<defs><pattern id="py" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="scale(1 1.5e-38)"><rect width="1" height="1" fill="lime"/></pattern></defs>'
        '<rect width="8" height="8" fill="url(#py)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-pbig-x', (
        '<defs><pattern id="px" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="scale(1.5e-38 1)"><rect width="1" height="1" fill="lime"/></pattern></defs>'
        '<rect width="8" height="8" fill="url(#px)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-pbig-r', (
        '<defs><pattern id="pr" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="matrix(1.5e-38 1.5e-38 0 1.5e-38 0 0)"><rect width="1" height="1" fill="lime"/></pattern></defs>'
        '<rect width="8" height="8" fill="url(#pr)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-grep-repeat', (
        '<defs>' + to_green_def +
        '<linearGradient id="gr1" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1e-4" y2="0"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient>'
        '<linearGradient id="gr2" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0.4999999" y1="0" x2="0.5000001" y2="0"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#gr1)"/>'
        '<rect width="8" height="8" fill="url(#gr2)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-grep-steep', (
        '<defs>'
        '<linearGradient id="gr3" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0.5" y1="0" x2="100.5" y2="0"><stop offset="0" stop-color="red"/><stop offset="0.0001" stop-color="blue"/><stop offset="1" stop-color="green"/></linearGradient>'
        '<linearGradient id="gr4" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="-99.5" y1="0" x2="0.5" y2="0"><stop offset="0" stop-color="red"/><stop offset="0.9999" stop-color="blue"/><stop offset="1" stop-color="green"/></linearGradient>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#gr3)"/>'
        '<rect width="8" height="8" fill="url(#gr4)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-paintat-radial', (
        '<defs>'
        '<radialGradient id="rtan_f" cx="4.5" cy="4.5" r="3" fx="9.5" fy="4.5" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '<filter id="fp_rf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset in="FillPaint" dx="0" dy="0"/></filter>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#rtan_f)" filter="url(#fp_rf)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-paintat-pat-inf', (
        '<defs>'
        '<pattern id="pbi" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="scale(1.5e-38)"><rect width="1" height="1" fill="lime"/></pattern>'
        '<filter id="fp_pi" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset in="FillPaint" dx="0" dy="0"/></filter>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#pbi)" filter="url(#fp_pi)"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-paintat-image-pix', (
        f'<image x="-0.5" y="0" width="8" height="8" style="image-rendering: crisp-edges" href="{tiny_png}"/>'
        f'<image x="0" y="-0.5" width="8" height="8" style="image-rendering: crisp-edges" href="{tiny_png}"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-convolve-wrap-wide', (
        '<defs><filter id="fcw" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 0 0 0 0 20" divisor="1" targetX="1" kernelUnitLength="1e-18" edgeMode="wrap" in="SourceGraphic"/>'
        '</filter></defs><rect width="8" height="8" filter="url(#fcw)" fill="lime"/>' + RECT
    ), GREEN
    yield 'raster-float-lighting-inf', (
        '<defs>'
        '<filter id="fli1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting surfaceScale="-3e38"><fePointLight x="0" y="0" z="3e38"/></feDiffuseLighting></filter>'
        '<filter id="fli2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting surfaceScale="1"><fePointLight x="0.5" y="0.5" z="1"/></feDiffuseLighting></filter>'
        '<filter id="fli3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting surfaceScale="3e38" kernelUnitLength="0.01"><feDistantLight azimuth="45" elevation="45"/></feDiffuseLighting></filter>'
        '</defs>'
        '<rect width="4" height="8" filter="url(#fli1)" fill="lime"/>'
        '<rect width="4" height="8" filter="url(#fli2)" fill="lime"/>'
        '<rect width="4" height="8" filter="url(#fli3)" fill="lime"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-float-lighting-spot', (
        '<defs><filter id="fls" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting surfaceScale="1"><feSpotLight x="4" y="4" z="100000" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="0.002"/></feDiffuseLighting>'
        '</filter></defs><rect width="8" height="8" filter="url(#fls)" fill="lime"/>' + RECT
    ), GREEN, ['--precision=float']
    yield 'raster-turbulence-neg', (
        '<defs><filter id="ftn" filterUnits="userSpaceOnUse" x="-10" y="-10" width="20" height="20">'
        '<feTurbulence type="fractalNoise" baseFrequency="5000000000.3" numOctaves="1"/></filter></defs>'
        '<g transform="translate(1 1)"><rect width="8" height="8" filter="url(#ftn)" fill="lime"/></g>' + RECT
    ), GREEN
    yield 'raster-float-3d-cut-unsure', (
        '<g style="transform-style: preserve-3d; perspective: 100px">'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 3.5px 4px; transform: rotateY(45deg)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 3.5px 4px; transform: rotateY(-45deg)"/>'
        '</g>' + RECT
    ), GREEN, ['--precision=float']

    # exactCut words==1 empty quadrant + exactPiece (count>8), exactRest depth==14 (no opaque rect beneath), exactRow heldRow!=y.
    depth14_slots = ''.join(f'<rect x="{0.2 + i * 0.005:.4f}" y="{0.2 + i * 0.005:.4f}" width="0.1" height="0.1" fill="green" fill-opacity="0.05"/>' for i in range(65))
    depth14_strips = [
        'M 0.00001 0.0000012 L 0.00020 0.0000012 L 0.00020 0.0000022 L 0.00001 0.0000022 Z',
        'M 0.00001 0.0000016 L 0.00020 0.0000016 L 0.00020 0.0000026 L 0.00001 0.0000026 Z',
        'M 0.00001 0.000001 L 0.00020 0.000001 L 0.00020 0.000055 L 0.00001 0.000055 Z',
        'M 0.000062 0.0000005 L 0.000064 0.0000005 L 0.000064 0.000055 L 0.000062 0.000055 Z',
        'M 0.000070 0.0000005 L 0.000072 0.0000005 L 0.000072 0.000055 L 0.000070 0.000055 Z',
        'M 0.000080 0.0000005 L 0.000082 0.0000005 L 0.000082 0.000055 L 0.000080 0.000055 Z',
    ]
    for k in range(55):
        x0 = 0.000065 + k * 0.0000008333
        x1 = 0.000110 - k * 0.0000008333
        y0 = 0.000001 + (k % 7) * 0.00000005
        y1 = 0.000003 - (k % 7) * 0.00000005
        depth14_strips.append(f'M {x0:.10f} {y0:.10f} L {x1:.10f} {y1:.10f} L {x1 + 0.0000002:.10f} {y1:.10f} L {x0 + 0.0000002:.10f} {y0:.10f} Z')
    words1_slots = ''.join(f'<rect x="{2.05 + i * 0.03:.4f}" y="{0.05 + i * 0.03:.4f}" width="0.15" height="0.15" fill="green" fill-opacity="0.1"/>' for i in range(10))
    words1_strips = []
    for k in range(45):
        x0 = 2.05 + k * 0.015
        x1 = 2.85 - k * 0.015
        y0 = 0.05 + (k % 5) * 0.04
        y1 = 0.45 - (k % 5) * 0.04
        words1_strips.append(f'M {x0:.4f} {y0:.4f} L {x1:.4f} {y1:.4f} L {x1 + 0.01:.4f} {y1:.4f} L {x0 + 0.01:.4f} {y0:.4f} Z')
    yield 'exact-cut-words1-and-depth14', (
        '<defs>' + to_green_def + '</defs>'
        '<g filter="url(#to_green)">'
        + depth14_slots
        + '<rect x="0.00005" y="0.000001" width="0.0001" height="0.00005" fill="yellow" shape-rendering="crispEdges"/>'
        + f'<path d="{" ".join(depth14_strips)}" fill="purple" fill-opacity="0.5"/>'
        + '<rect x="1.5" y="0" width="2" height="1" fill="blue" fill-opacity="0.5"/>'
        + words1_slots
        + f'<path d="{" ".join(words1_strips)}" fill="purple" fill-opacity="0.5"/>'
        '</g>' + RECT
    ), GREEN
    yield 'exact-flats-heldrow', (
        '<defs>' + to_green_def + '</defs>'
        '<g filter="url(#to_green)">'
        '<rect x="0.2" y="0.5" width="7.6" height="0.3" fill="red" shape-rendering="crispEdges"/>'
        '<polygon points="3,0 4,0 3,1" fill="blue" fill-opacity="0.5"/>'
        '<polygon points="4,0 4,1 3,1" fill="green" fill-opacity="0.5"/>'
        '</g>' + RECT
    ), GREEN
    yield 'filter-bg-linear-srgb', (
        '<defs><filter id="fbg_both" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix in="BackgroundImage" color-interpolation-filters="sRGB" type="saturate" values="0.5" result="a"/>'
        '<feColorMatrix in="BackgroundImage" color-interpolation-filters="linearRGB" type="saturate" values="0.5" result="b"/>'
        '<feComposite in="a" in2="b"/>'
        '</filter></defs>'
        '<g enable-background="new">'
        '<rect width="8" height="8" fill="#804020"/>'
        '<rect width="8" height="8" fill="blue" filter="url(#fbg_both)"/>'
        '</g>' + RECT
    ), GREEN

    # Collinear cubics, PathDecimal overflow, arcTo edge cases, viewBox errors, zero-dash round cap, invalid angle/mesh,
    # singular pattern/clip, use cycle via image, root filter fallback, negative/huge turbulence, lighting, convolve, 3D cuts, CSS gradients.
    clear_png = make_png(8, 8, (0, 0, 0, 0))
    tall_png = make_png(1, 4, (0, 255, 0, 255))
    wide_png = make_png(4, 1, (0, 255, 0, 255))
    nested_vb_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8" clip-path="url(#nc)">'
        b'<defs><clipPath id="nc" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath></defs>'
        b'<rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    nested_vbx_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="1e10 0 1 1" clip-path="url(#nc)">'
        b'<defs><clipPath id="nc" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath></defs>'
        b'<rect x="0" y="0" width="8" height="8" fill="lime"/></svg>'
    ).decode()
    nested_vby_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 1e10 1 1" clip-path="url(#nc)">'
        b'<defs><clipPath id="nc" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath></defs>'
        b'<rect x="0" y="0" width="8" height="8" fill="lime"/></svg>'
    ).decode()
    geo_and_paint = (
        '<style>'
        'rect::bogus(x), rect::part(a), rect::before:is(rect), rect::before:first-child { fill: red; }'
        '</style>'
        '<defs>'
        '<marker id="mk" viewBox="0 0 2 2" markerWidth="1" markerHeight="1" orient="auto"><rect width="2" height="2" fill="lime"/></marker>'
        '<pattern id="pcyc1" width="4" height="4" patternUnits="userSpaceOnUse" href="#pcyc2"/>'
        '<pattern id="pcyc2" width="4" height="4" patternUnits="userSpaceOnUse"><use href="#pcyc1"/></pattern>'
        '<linearGradient id="gmid" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1e-38" y2="0" gradientTransform="translate(1e10, 0) scale(1e-38)"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="gmid_nw" gradientUnits="userSpaceOnUse" x1="-1e7" y1="0" x2="1e7" y2="0"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="grank1" gradientTransform="matrix(1 1 1 1 0 0)"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<pattern id="psing" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="matrix(1 1 1 1 0 0)"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="psing2" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="scale(1e-45)"><rect width="4" height="4" fill="lime"/></pattern>'
        '<pattern id="ppart" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="lime"/></pattern>'
        '<meshgradient id="mbad"><meshrow><meshpatch><stop path="l 4 0" stop-color="lime"/><stop path="l 0 4" stop-color="lime"/><stop path="l -4 0" stop-color="lime"/><stop path="c 0 0 1 0 abc 0" stop-color="lime"/></meshpatch></meshrow></meshgradient>'
        '<clipPath id="ch_flat"><path d="M 0 2 L 8 2 M 0 6 L 8 6"/></clipPath>'
        '<filter id="fconv_empty" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood x="20" y="20" width="0" height="0" result="e"/><feConvolveMatrix order="1" kernelMatrix="1" kernelUnitLength="1.5" in="e" x="0" y="0" width="8" height="8"/></filter>'
        '<filter id="flit_empty" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood x="20" y="20" width="0" height="0" result="e"/><feDiffuseLighting kernelUnitLength="2" in="e" x="0" y="0" width="8" height="8"><feDistantLight azimuth="45" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="fperm" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur stdDeviation="1"/></filter>'
        '<filter id="ftile_inf"><feTile/></filter>'
        '<filter id="fstraight" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" flood-opacity="0.5" result="f"/>'
        '<feComponentTransfer color-interpolation-filters="sRGB" in="f" result="a"><feFuncR type="identity"/></feComponentTransfer>'
        '<feComponentTransfer color-interpolation-filters="sRGB" in="f" result="b"><feFuncG type="identity"/></feComponentTransfer>'
        '<feGaussianBlur x="100" y="100" width="0" height="0" in="FillPaint" stdDeviation="1" result="c"/>'
        '<feComposite in="a" in2="b"/>'
        '</filter>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#pcyc1)"/>'
        '<rect width="8" height="8" fill="url(#gmid)"/>'
        '<g style="transform: perspective(100px) rotateX(10deg)"><rect width="8" height="8" fill="url(#gmid_nw)"/></g>'
        '<rect width="8" height="8" fill="url(#grank1)"/>'
        f'<image x="0" y="0" width="8" height="8" href="{nested_vb_svg}"/>'
        f'<image x="0" y="0" width="8" height="8" href="{nested_vbx_svg}"/>'
        f'<image x="0" y="0" width="8" height="8" href="{nested_vby_svg}"/>'
        '<rect width="8" height="8" clip-path="url(#ch_flat)" fill="lime"/>'
        '<rect width="8" height="8" filter="url(#fstraight)" fill="lime"/>'
        '<svg viewBox="abc"/><svg viewBox="0 0 8 8 9"/><svg viewBox="0 0 -1 8"/><svg viewBox="0 0 calc(-1) 8"/>'
        '<rect width="0" height="0" style="clip-path: circle(10%)" fill="lime"/>'
        '<path d="M -2e38 0 L 2e38 0 L 2e38 8 L -2e38 8 Z" style="clip-path: circle(10%)" fill="lime"/>'
        '<g style="transform: rotate3d(0, 0, 0, 45deg)"><rect width="1" height="1" fill="lime"/></g>'
        '<g style="transform: rotate3d(1e39, 0, 0, 45deg)"><rect width="1" height="1" fill="lime"/></g>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 1.00000000000000000001 0 1.00000000000000000001 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 0 2 0 3 0" fill="none" stroke="lime"/>'
        '<path d="M 1.00000000000000000001 0 C 1.00000000000000000001 1 1.00000000000000000001 2 1.00000000000000000001 3" fill="none" stroke="lime"/>'
        '<path d="M 0 0 C 1e-40 1e-40 0 0 1e38 1e38" fill="none" stroke="lime"/>'
        '<path d="M -100000 4 L 100000 4.0001 L 100000 8 L -100000 8 Z" fill="lime"/>'
        '<path d="M -1e13 4 L 4 4 L -1e13 4 M -1e13 2 L 2 2 A 4 4 0 0 1 6 6" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" marker-mid="url(#mk)"/>'
        '<path d="M 2.5 2 A 1.5 1.5 0 0 1 4 0.5 L 1 0 M 30 30 A 10 10 0 0 1 50 30 A 20 20 0 0 0 10 30" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" stroke-miterlimit="20"/>'
        '<path d="M 0 0 A 1e38 1e38 0 0 1 1e-290 0 M 0 0 A 1e38 1e-280 0 0 1 0 2e-281 M 0 0 A 1e-280 1e38 0 0 1 2e-281 0 M 10000000 0 A 1 1 0 0 1 10000000.1 0" fill="none" stroke="lime"/>'
        '<polyline points="92233720368547758079,0 1000000000000000000001,0 +1e100000,0 1E+5,0" fill="none" stroke="lime"/>'
        '<polyline points="5000000000000000000,0 -5000000000000000001,0 0,0" fill="none" stroke="lime" marker-mid="url(#mk)"/>'
        '<polyline points="-5000000000000000000,0 5000000000000000001,0 0,0" fill="none" stroke="lime" marker-mid="url(#mk)"/>'
        '<polyline points="0,0 10,1 10,2" fill="none" stroke="lime"/>'
        '<polyline points="0,0 0,5 0,2" fill="none" stroke="lime"/>'
        '<polyline points="0,-5000000000000000000 0,5000000000000000001 0,0" fill="none" stroke="lime"/>'
        '<polyline points="0,0 -5000000000000000000,0 5000000000000000001,0" fill="none" stroke="lime"/>'
        '<polyline points="0,0 0,-5000000000000000000 0,5000000000000000001" fill="none" stroke="lime"/>'
        '<path d="M 0 0 C 10 10.000002 2 2 10 10 M 0 0 C 0 5 0 2 0 8 M 0 0 C 5 0 2 0 8 0" fill="none" stroke="lime"/>'
        '<path d="M 0 4 L 8 4" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1e-10 1e-10" pathLength="1e38" stroke-linecap="round"/>'
        '<g stroke-dasharray="10%" stroke-linecap="round"><svg width="0" height="0" overflow="visible"><line x1="0" y1="4" x2="8" y2="4" stroke="lime" stroke-width="2"/></svg></g>'
        '<g transform="matrix(1 1 1 1 0 0)" style="mask-image: linear-gradient(white, white); mask-size: 4px 4px; mask-repeat: repeat"><rect width="8" height="8" fill="lime"/></g>'
        '<g transform="matrix(1 1 1 1 0 0)" style="mask-image: repeating-linear-gradient(red 0%, red 0%, 0%, blue 30%, 50%, green 70%, 100%, yellow 100%)"><rect width="8" height="8" fill="lime"/></g>'
        '<g transform="rotate(30) scale(0 1) rotate(15)" style="mask-image: linear-gradient(white, white); mask-clip: no-clip"><rect width="8" height="8" fill="lime"/></g>'
        '<rect width="1e-30" height="1e-30" style="mask-border-source: linear-gradient(white, white); mask-border-width: 1e30px" fill="lime"/>'
        '<rect width="1e30" height="1e30" style="mask-border-source: linear-gradient(white, white); mask-border-slice: 1e-30; mask-border-width: 1e30px" fill="lime"/>'
        f'<rect width="1.4e-45" height="1.4e-45" style="mask-border-source: url(&quot;{uri}&quot;); mask-border-slice: 4; mask-border-width: 1.4e-45px" fill="lime"/>'
        '<rect width="1.4e-45" height="8" style="clip-path: inset(0 round 1px)" fill="lime"/>'
        '<rect width="8" height="8" fill="url(#psing)"/>'
        '<rect width="8" height="8" fill="url(#psing2)"/>'
        '<rect width="8" height="8" fill="url(#ppart)"/>'
        '<rect width="8" height="8" fill="url(#mbad)"/>'
        '<rect width="8" height="8" style="fill: oklch(0.5 1e200 0); stroke: oklch(0.5 0.1 calc(1px))"/>'
        '<g style="transform: perspective(100px) rotateX(10deg) matrix3d(1,1,0,0, 1,1.0000005,0,0, 0,0,1,0, 0,0,0,1)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: matrix3d(1,0,0,1, 0,1,0,1, 0,0,1,0, 0,0,0,-200000000)"><rect x="99999984" y="99999984" width="16" height="16" fill="lime"/></g>'
        '<g style="transform: matrix3d(1,0,0,1, 0,1,0,0, 0,0,1,0, 0,0,0,-1e38)"><rect x="1e38" y="0" width="1e38" height="1e38" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(45deg)"><path d="M 4 4 L 4 4" fill="lime" stroke="none" stroke-width="0"/></g>'
        '<g style="transform-style: preserve-3d"><rect x="0" y="0" width="1e20" height="1e20" fill="lime" style="transform: rotateY(45deg)"/><rect x="0" y="0" width="1e20" height="1e20" fill="lime" style="transform: rotateY(-45deg)"/></g>'
        '<g style="transform-style: preserve-3d"><rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 4px 4px; transform: rotateY(45deg)"/><rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 4px 4px; transform: rotateY(-45deg)"/></g>'
        '<g transform="matrix(1 0 1 0 0 0)" filter="url(#fperm)"><rect width="8" height="8" fill="lime"/></g>'
        '<g transform="matrix(0 1 0 1 0 0)" filter="url(#fperm)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(89.9999deg)"><rect width="8" height="8" fill="lime"/></g>'
        '<g style="transform: perspective(10px) rotateX(89.9999deg) scale(1e-35)"><rect width="8" height="8" fill="lime"/></g>'
        '<rect x="0" y="0" width="1e30" height="1e30" fill="lime" style="transform: perspective(10px) rotateX(89.999deg) translateZ(9.999999px)"/>'
        '<path d="M 0 0 L 8 0" fill="lime" style="transform: perspective(10px) rotateX(20deg)"/>'
        '<path d="M 0 0 L 0 8" fill="lime" style="transform: perspective(10px) rotateX(20deg)"/>'
        '<g style="transform-style: preserve-3d; transform: perspective(100px) rotateY(30deg)">'
        '<g style="transform: scale3d(1e20, 1e20, 1) translateZ(1px)"><rect x="0" y="0" width="2" height="2" fill="lime"/></g>'
        '<g style="transform: rotateX(45deg)"><rect x="0" y="0" width="8" height="8" fill="lime"/></g>'
        '</g>'
        '<g transform="scale(-1 1) rotate(0.0000572957795)" filter="url(#fperm)"><rect width="8" height="8" fill="lime"/></g>'
        '<g transform="scale(1e38) scale(10)" filter="url(#ftile_inf)"><rect width="1" height="1" fill="lime"/></g>'
        '<g transform="scale(1e38) scale(10)"><rect width="1" height="1" vector-effect="non-scaling-size" fill="lime"/></g>'
        '<g transform="matrix(1 1 1 1.000001 0 0)"><rect width="1" height="1" vector-effect="non-scaling-size" fill="lime"/></g>'
        '<g transform="rotate(30) scale(0 1) rotate(15)"><rect width="1" height="1" vector-effect="non-scaling-size" fill="lime"/></g>'
        '<g transform="matrix(3e38 3e38 -3e38 3e38 0 0)"><rect width="1" height="1" vector-effect="non-rotation" fill="lime"/></g>'
        '<rect width="8" height="8" filter="url(#fconv_empty)" fill="lime"/>'
        '<rect width="8" height="8" filter="url(#flit_empty)" fill="lime"/>'
        f'<image x="0" y="0" width="7" height="7" href="{clear_png}"/>'
        f'<image x="0" y="0" width="1e38" height="1" style="object-fit: cover" href="{tall_png}"/>'
        f'<image x="0" y="0" width="1e38" height="1e38" style="object-fit: contain" href="{wide_png}"/>'
        + RECT
    )
    yield 'geometry-and-paint-edges', geo_and_paint, GREEN
    yield 'geometry-and-paint-edges-float', geo_and_paint, GREEN, ['--precision=float']
    yield 'geometry-and-paint-edges-double', geo_and_paint, GREEN, ['--precision=double']

    # Root filter fallback (singular non-axis-aligned matrix -> complex=true, lowerFilteredLayer fails -> fallback with paintCanvas & corner clip).
    yield 'root-filter-fallback-matrix', document(
        RECT,
        'style="border-radius: 2px; background: lime; transform: matrix(1, 1, 1, 1, 0, 0); filter: opacity(1); overflow: hidden"',
    ), GREEN
    yield 'root-filter-fallback-plain', document(
        RECT,
        'style="background: lime; transform: matrix(1, 1, 1, 1, 0, 0); filter: opacity(1)"',
    ), GREEN
    # Additional XML/XInclude/CSS/selector/math/unit/transform/aspect branches.
    yield 'xml-bad-entity-name', b'<!DOCTYPE svg [<!ENTITY 1bad "x">]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-unclosed-comment', b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><!-- --', CLEAR
    yield 'xml-bad-ndata-eof', b'<!DOCTYPE svg [<!ENTITY a SYSTEM "x" NDATA', CLEAR
    yield 'xml-bad-ndata-name', b'<!DOCTYPE svg [<!ENTITY a SYSTEM "x" NDATAx b>]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-attlist-eof', b'<!DOCTYPE svg [<!ATTLIST a b NOTATION ', CLEAR
    yield 'xml-bad-attlist-paren', b'<!DOCTYPE svg [<!ATTLIST a b NOTATION x>]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-dtd-tags', b'<!DOCTYPE svg [<!ENTITYx a "1"><!ATTLISTx a b CDATA "1">%pe]><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-pe-eof', b'<!DOCTYPE svg [%pe', CLEAR
    yield 'xml-bad-doctype-eof', b'<!DOCTYPE', CLEAR
    yield 'xml-bad-doctype-name', b'<!DOCTYPEx><svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-bad-attr-lt', b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:a="urn:x" width="8" height="8"><g a:k="1<2"/></svg>', CLEAR
    yield 'xml-bad-charref-high', b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">&#x110000;</svg>', CLEAR
    yield 'xml-bad-bom-fe00', b'\xfe\x00', CLEAR
    yield 'xml-bad-bracket-eof', b'<svg>]', CLEAR
    yield 'xml-utf8-short-bom', b'\xef\xbb', CLEAR
    yield 'xml-utf8-bad-bom', b'\xef\xbb\x00<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>', CLEAR
    yield 'xml-utf16be-nobom', '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="lime"/></svg>'.encode('utf-16-be'), GREEN
    yield 'xml-utf16le-bad-char', b'\xff\xfe' + '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">\x01</svg>'.encode('utf-16-le'), CLEAR
    ss_pis = ''.join(
        f'<?xml-stylesheet type="text/css" href="data:text/css;base64,{base64.b64encode(raw).decode()}"?>'
        for raw in [b'a', b'\xef\x00\x00', b'\xef\xbb\x00', b'\xef\xbb\xbfrect{fill:lime}']
    )
    yield 'xml-misc-valid', (
        ss_pis +
        '<!DOCTYPE svg [<!ATTLIST g x CDATA "1"><!ATTLIST g x CDATA "2"><!ATTLIST rect z CDATA "3">]>'
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xi="http://www.w3.org/2001/XInclude" xmlns:a="urn:x" xmlns:b="urn:x" xmlns:c="urn:y" width="8" height="8">'
        '<g a:k="1" c:k="2"/>'
        '<xi:include href="data:invalid"><xi:fallback><rect width="8" height="8" fill="lime"/></xi:fallback></xi:include>'
        '<x xmlns="urn:foo"><y>]]x&#x9;&#xd;&#xfffd;&#x10000;</y></x>'
        + RECT + '</svg>'
    ).encode('utf-8'), GREEN
    xi_data = [
        ('utf-16', b'\xff\xfe' + '/*\r*/\r\n\f\0'.encode('utf-16-le')),
        ('utf-16le', b'\xff\xfe' + '/*a*/'.encode('utf-16-le')),
        ('utf-8', b'\xff\xfe' + '/*b*/'.encode('utf-16-le')),
        (None, b'\xff\xfe' + '/*noenc-le*/'.encode('utf-16-le')),
        ('utf-16', b'\xfe\xff' + '/*c*/'.encode('utf-16-be')),
        ('utf-16be', b'\xfe\xff' + '/*d*/'.encode('utf-16-be')),
        ('utf-8', b'\xfe\xff' + '/*e*/'.encode('utf-16-be')),
        (None, b'\xfe\xff' + '/*noenc-be*/'.encode('utf-16-be')),
        ('utf-8', b'\xff\x00'),
        ('utf-8', b'\xfe\x00'),
        ('utf-8', b'\xef\x00\x00'),
        ('utf-8', b'\xef\xbb\xbf/*f*/'),
        ('utf-8', b'\xef\xbb'),
        ('utf-8', b'\xef\xbb\x00'),
        ('utf-8', b'/*cr*/\r'),
    ]
    xi_styles = ''.join(
        f'<style><xi:include xmlns:xi="http://www.w3.org/2001/XInclude" parse="text"'
        + (f' encoding="{enc}"' if enc is not None else '')
        + f' href="data:text/plain;base64,{base64.b64encode(raw).decode()}"/></style>'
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
        '<a style="x: 1px"/><switch style="x: 1px"/><g style="d: path(\'M 0 0\')"/>'
        '<defs>'
        '<linearGradient id="g_bad_so"><stop offset="0" stop-color="lime" style="stop-opacity: calc(10% + 1)"/></linearGradient>'
        '<marker id="mk_ctx" viewBox="0 0 2 2" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="context-stroke" stroke="context-fill"/></marker>'
        '<rect id="u_ctx" width="2" height="2" fill="context-stroke" stroke="context-fill"/>'
        '<pattern id="p_trans" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="lime"/></pattern>'
        '<filter id="f_blur_tp" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur in="FillPaint" stdDeviation="1"/></filter>'
        '<filter id="f_oct_ovf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence numOctaves="3000000000" baseFrequency="0.1" result="o1"/>'
        '<feTurbulence numOctaves="-3000000000" baseFrequency="0.1" result="o2"/>'
        '<feComposite in="o1" in2="o2"/></filter>'
        '<filter id="f_sr" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" result="r0"/><feFlood flood-color="red" result="r1"/>'
        '<feColorMatrix in="r0" type="saturate" values="1" result="cm"/>'
        '<feDisplacementMap in="r0" in2="r1" scale="1" result="dm"/>'
        '<feConvolveMatrix in="r0" order="1" kernelMatrix="1" preserveAlpha="false" result="c1"/>'
        '<feConvolveMatrix in="r1" order="1" kernelMatrix="1" result="c2"/>'
        '<feConvolveMatrix in="r0" order="1" kernelMatrix="1" preserveAlpha="true" result="c3"/>'
        '<feMerge><feMergeNode in="cm"/><feMergeNode in="dm"/><feMergeNode in="c1"/><feMergeNode in="c2"/><feMergeNode in="c3"/></feMerge></filter>'
        '</defs>'
        '<path d="M 0 0 L 4 4" fill="lime" stroke="lime" marker-start="url(#mk_ctx)"/>'
        '<use href="#u_ctx" fill="lime" stroke="lime"/>'
        '<rect width="8" height="8" fill="url(#p_trans)" filter="url(#f_blur_tp)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_oct_ovf)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_sr)"/>'
        + ''.join(
            f'<image width="8" height="8" href="data:image/svg+xml;base64,{base64.b64encode(s).decode()}"/>'
            for s in [
                b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="opacity: 0"><rect width="8" height="8" fill="red"/></svg>',
                b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="mask-border-source: linear-gradient(white, white); isolation: isolate; background: url(data:invalid)"><rect width="8" height="8" fill="lime"/></svg>',
                b'<svg xmlns="http://www.w3.org/2000/svg" font-size="-1" width="-1" height="-1" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>',
            ]
        )
        + f'<image width="-1" height="-1" href="{uri}"/>'
        + RECT + '</svg>'
    ), GREEN
    yield 'css-selector-math-branches-float', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<g transform="scale(1e-40)"><rect width="1" height="1" fill="lime"/></g>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    # CSS gradients: rgb/color() missing channels (srgb/xyz-d65), flatGradient dup stops & hints (0%/50%/100%), radial negative stops, conic bad stop angle.
    yield 'css-gradients-missing', document(
        '<defs>' + to_green_def + '</defs>',
        'filter="url(#to_green)" style="background: '
        'linear-gradient(rgb(0 255 0) 0%, rgb(none 255 0) 50%, rgb(255 255 0) 100%), '
        'linear-gradient(rgb(255 0 0) 0%, rgb(none 0 0) 50%), '
        'linear-gradient(oklab(none none none / none), oklab(none none none / none)), '
        'linear-gradient(rgb(10 20 30), rgb(10 40 30), rgb(10 40 50)), '
        'linear-gradient(color(srgb none 1 0 / none), color(xyz-d65 none 1 0))"',
    ), GREEN
    yield 'css-gradients-flat-hints', document(
        '<defs>' + to_green_def + '</defs>',
        'filter="url(#to_green)" style="background: '
        'repeating-radial-gradient(0px 0px, red 0px, red 0px, 0px, blue 2px, 3px, red 4px, 6px, blue 6px), '
        'repeating-linear-gradient(red 0px, 0px, blue 0.001px, 0.0005px, green 0.002px, 0.002px, yellow 0.002px), '
        'repeating-linear-gradient(red 0px, 0.00025px, blue 0.001px), '
        'repeating-linear-gradient(red 0px, 0.001px, blue 0.001px)"',
    ), GREEN
    # Deep nesting at depth 256 for inherited geometry/context hops, root display:none, and merged evenodd sideB > 0.
    yield 'deep-nesting-256', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="x: inherit; font-size: inherit">'
        + '<g style="x: inherit; font-size: inherit">' * 255
        + '<rect width="8" height="8" fill="lime" style="x: inherit"/>'
        + '</g>' * 255
        + '<g>' * 255 + '<use href="#dn_r"/>' + '</g>' * 255
        + '<defs><rect id="dn_r" width="1" height="1" fill="context-fill"/></defs>'
        + '<path d="M 1 1 L 1 7 M 1 1 L 1 7 M 6 7 L 6 1" fill="lime" fill-rule="evenodd"/>'
        + RECT + '</svg>'
    ), GREEN
    yield 'root-display-none', '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="display: none">' + RECT + '</svg>', CLEAR
    yield 'css-separate-transforms', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>'
        '.tr1 { translate: 1px 2px calc(0px); } .tr2 { translate: 1px 2px calc(1px); } .tr3 { translate: 1px 2px 0; } '
        '.sc1 { scale: 1 1 calc(1); } .sc2 { scale: 1 1 calc(100%); } .sc3 { scale: 1 1 calc(2); } '
        '.rt1 { rotate: 10deg; }'
        '</style>'
        '<rect class="tr1" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="tr2" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="tr3" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="sc1" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="sc2" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="sc3" x="20" y="20" width="1" height="1" fill="red"/>'
        '<rect class="rt1" x="20" y="20" width="1" height="1" fill="red"/>'
        + RECT + '</svg>'
    ), GREEN
    yield 'css-gradients-radial-neg', document(
        '<defs>' + to_green_def + '</defs>',
        'filter="url(#to_green)" style="background: '
        'radial-gradient(red -20px, blue -10px, red 0px, blue 10px), '
        'radial-gradient(red -10px, -10px, blue 10px), '
        'radial-gradient(red -10px, 10px, blue 10px), '
        'radial-gradient(red -10px, 0px, blue 10px), '
        'radial-gradient(transparent -10px, transparent 10px)"',
    ), GREEN
    yield 'css-conic-bad-angles', document(
        RECT,
        'style="background: conic-gradient(lime calc(1px), lime 100%); background: conic-gradient(lime calc(1em), lime 100%); background: conic-gradient(lime calc(10% + 1deg), lime 100%);"',
    ), GREEN
    yield 'css-round-inf-parse', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<rect x="calc(round(up, 5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(up, -5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(down, -5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(down, 5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(line-width, 5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(line-width, -5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        '<rect x="calc(round(nearest, 5px, calc(infinity * 1px)))" y="20" width="1" height="1" fill="red"/>'
        + RECT + '</svg>'
    ), GREEN
    # Batch 11-12: close all remaining DA=0 blocks, all F32/F64 split-coverage missed lines, and high-yield Exact/F32/F64/PR branches.
    # 1. surfaceMiddle !plain.wide (objectBoundingBox makes space.wide = false, large extent triggers surfaceMiddle).
    yield 'surface-middle-nonwide', (
        '<defs>'
        '<linearGradient id="g_nw" gradientUnits="objectBoundingBox" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/>'
        '</linearGradient>'
        '</defs>'
        '<rect x="-1000000" y="0" width="2000000" height="8" fill="url(#g_nw)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    # 2. rootContent viewBox overflow & invalid/zero sides via nested <svg> with objectBoundingBox clipPath (l.docRead == false).
    # Append #svgView(viewBox(0,0,8,8)) so loadImageFrom accepts the nested SVG while drawImage -> resolveClip -> rootContent parses the root viewBox directly.
    vb_clip = '<defs><clipPath id="c" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath></defs>'
    vb_x_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="1e8 0 1 1" clip-path="url(#c)">{vb_clip}<rect x="1e8" y="0" width="1" height="1" fill="lime"/></svg>').encode()
    ).decode() + '#svgView(viewBox(0,0,8,8))'
    vb_y_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 1e8 1 1" clip-path="url(#c)">{vb_clip}<rect x="0" y="1e8" width="1" height="1" fill="lime"/></svg>').encode()
    ).decode() + '#svgView(viewBox(0,0,8,8))'
    vb_zero_x_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 0 1" clip-path="url(#c)">{vb_clip}<rect width="1" height="1" fill="lime"/></svg>').encode()
    ).decode() + '#svgView(viewBox(0,0,8,8))'
    vb_zero_y_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 0" clip-path="url(#c)">{vb_clip}<rect width="1" height="1" fill="lime"/></svg>').encode()
    ).decode() + '#svgView(viewBox(0,0,8,8))'
    vb_bad_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="bad" clip-path="url(#c)">{vb_clip}<rect width="8" height="8" fill="lime"/></svg>').encode()
    ).decode()
    yield 'root-content-vb-overflow-x', f'<image width="8" height="8" href="{vb_x_uri}"/>' + RECT, 'imprecise', ['--precision=float']
    yield 'root-content-vb-overflow-y', f'<image width="8" height="8" href="{vb_y_uri}"/>' + RECT, 'imprecise', ['--precision=float']
    yield 'root-content-vb-zero-bad', (
        f'<image width="8" height="8" href="{vb_zero_x_uri}"/>'
        f'<image width="8" height="8" href="{vb_zero_y_uri}"/>'
        f'<image width="8" height="8" href="{vb_bad_uri}"/>'
        + RECT
    ), GREEN, ['--precision=float']
    # 3. lowerOnLayer empty area (stroke-width="0" so margin == 0 -> lw*lh == 0), outlinePad > 0, count < 3; plus separate rawScale overflow.
    yield 'lower-on-layer-empty', (
        '<path d="M 4 4 Z" fill="lime" stroke-width="0" style="transform: perspective(100px) rotateY(30deg)"/>'
        '<rect x="2" y="2" width="4" height="4" fill="lime" style="outline: 1px solid lime; transform: perspective(100px) rotateY(30deg)"/>'
        '<path d="M 4 0 L 4 8" fill="lime" stroke-width="0" style="transform: perspective(10px) translateZ(10px) rotateX(45deg)"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'lower-on-layer-rawscale', (
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform: perspective(100px) translateZ(99.999999px) scale(1e38)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    # 4. polygonPlane overflow (imprecise + zero normal) and underflow (large == 0 -> zero normal).
    yield 'polygon-plane-overflow', (
        '<g style="transform-style: preserve-3d">'
        '<rect width="8" height="8" fill="lime" style="transform: matrix3d(1,0,1e37,0, 0,1,0,0, 0,0,1,0, 0,0,1e37,1)"/>'
        '<rect width="8" height="8" fill="lime" style="transform: translateZ(1px)"/>'
        '</g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'polygon-plane-zero', (
        '<g style="transform-style: preserve-3d; transform: scale(1e25)">'
        '<rect width="8" height="8" fill="lime" style="transform: scale3d(1e-25, 1e-25, 1) translateZ(1px)"/>'
        '<rect width="8" height="8" fill="lime" style="transform: scale3d(1e-25, 1e-25, 1) translateZ(2px)"/>'
        '</g>'
        + RECT
    ), GREEN, ['--precision=float']
    # 5. paintSpan SpreadRepeat steep gradient crossing both t - error < 0 and t + error > 1 (plus interior false/false).
    yield 'paint-span-repeat-steep', (
        '<defs>'
        '<linearGradient id="g_rs1" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0.5" y1="0" x2="2.5" y2="0">'
        '<stop offset="0" stop-color="#000"/><stop offset="0.000001" stop-color="#fff"/><stop offset="0.5" stop-color="#fff"/><stop offset="0.999999" stop-color="#fff"/><stop offset="1" stop-color="#000"/>'
        '</linearGradient>'
        '<linearGradient id="g_rs2" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0.5000001" y1="0" x2="2.5000001" y2="0">'
        '<stop offset="0" stop-color="#000"/><stop offset="0.000001" stop-color="#fff"/><stop offset="0.5" stop-color="#fff"/><stop offset="0.999999" stop-color="#fff"/><stop offset="1" stop-color="#000"/>'
        '</linearGradient>'
        '</defs>'
        '<rect x="0" y="0" width="8" height="4" fill="url(#g_rs1)"/>'
        '<rect x="0" y="4" width="8" height="4" fill="url(#g_rs2)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    # 6. exactCut words==1 fast-path (inside==true + key match), exactCut words==2 key match, and exactRest depth==14 left windings in F32.
    # Put opaque RECT FIRST (underneath!) so opaque occlusion culling does NOT skip exactPass; semi-transparent lime on top blends to exact GREEN.
    # 35 stripes = 70 edges => 70*69/2 = 2415 >> 16*70+256 = 1376, forcing exactSweep to exceed budget and split into quadrants!
    # <rect x="0.3" .../> has its left edge inside pixel (0,0) (active slot!) and covers [0.5, 1] (no edges in right quadrants => withinCount==0 && inside==true!).
    cut_cross = ''.join(
        f'M {0.05 + i * 0.005:.4f} 0.05 L {0.25 - i * 0.005:.4f} 0.45 L {0.25 - i * 0.005 + 0.001:.4f} 0.45 L {0.05 + i * 0.005 + 0.001:.4f} 0.05 Z '
        for i in range(35)
    )
    # Bowtie with two upper edges ending at (0.15, 0.25) and two lower edges starting there (exactSweep taken[b] == 1).
    cut_cross += 'M 0.10 0.15 L 0.15 0.25 L 0.12 0.35 L 0.08 0.35 Z M 0.20 0.15 L 0.15 0.25 L 0.18 0.35 L 0.22 0.35 Z '
    yield 'exact-cut-words1-and-linear', (
        RECT
        + '<rect x="0.3" y="0" width="4" height="8" fill="lime" fill-opacity="0.5"/>'
        + '<rect x="0" y="0" width="0.4" height="0.4" fill="lime" fill-opacity="0.5"/>'
        + f'<path d="{cut_cross}" fill="lime" fill-opacity="0.5"/>'
    ), GREEN, ['--precision=float']
    # 66 active slots in pixel (0,0) (words==2) with edges restricted to x < 0.45, leaving right quadrants empty (words>1 key match at L43157).
    slots66 = ''.join(
        f'<rect x="{0.01 + i * 0.005:.4f}" y="{0.05 if i % 2 == 0 else 0.15:.2f}" width="4" height="4" fill="lime" fill-opacity="0.05"/>'
        for i in range(66)
    )
    yield 'exact-cut-words2-match', (
        RECT + slots66 + f'<path d="{cut_cross}" fill="lime" fill-opacity="0.5"/>'
    ), GREEN, ['--precision=float']
    # 7. exactRest depth==14 left-of-box input events (y <= sy & y > sy) and in-box edges crossing y == sy left/right of sx.
    # 40 stripes = 80 edges => 80*79/2 = 3160 >> 16*80+256 = 1536, ALL crossing inside [0.50001, 0.50005]^2 (single depth-14 cell [0.5, 0.500061035]^2!).
    star_d = ''.join(
        f'M {0.50001 + i * 0.0000009:.7f} 0.50001 L {0.50005 - i * 0.0000009:.7f} 0.50005 '
        f'L {0.50005 - i * 0.0000009 + 0.0000002:.7f} 0.50005 L {0.50001 + i * 0.0000009 + 0.0000002:.7f} 0.50001 Z '
        for i in range(40)
    )
    star_d += 'M 0.500005 0.500002 L 0.500008 0.500005 L 0.500002 0.500005 Z '
    star_d += 'M 0.500052 0.500055 L 0.500058 0.500058 L 0.500055 0.500059 Z '
    saw_d = ''.join(
        f'M 0.1 {0.500000 + i * 0.000002:.6f} L 0.15 {0.500000 + i * 0.000002:.6f} '
        f'L 0.15 {0.500001 + i * 0.000002:.6f} L 0.1 {0.500001 + i * 0.000002:.6f} Z '
        for i in range(30)
    )
    yield 'exact-rest-left-windings', (
        RECT
        + '<rect x="0.3" y="0" width="4" height="8" fill="lime" fill-opacity="0.5"/>'
        + f'<path d="{star_d}" fill="lime" fill-opacity="0.5"/>'
        + f'<path d="{saw_d}" fill="lime" fill-opacity="0.5"/>'
    ), GREEN, ['--precision=float']
    # 7b. exactProgram (op.filter in mask), exactSteps (layer.piece==false & nested Begin skip), exactState (!op.linear),
    # exactLay (factor==0 with blend/linear via opacity=0.000001 > 0 so group IS lowered while toUnit16==0!), exactPixel.
    yield 'exact-pixel-states-f32', (
        '<defs>'
        '<filter id="f_ex_id" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset/></filter>'
        '<mask id="mk_filt" maskUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<g filter="url(#f_ex_id)"><rect x="0" y="0" width="8" height="8" fill="white"/></g>'
        '</mask>'
        '<radialGradient id="rg_bey" gradientUnits="userSpaceOnUse" cx="1" cy="1" r="0.5" fx="6" fy="1" fr="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/>'
        '</radialGradient>'
        '</defs>'
        + RECT
        + '<rect x="0" y="0" width="8" height="8" fill="lime" color-interpolation="linearRGB"/>'
        + '<rect x="0" y="0" width="8" height="8" fill="url(#rg_bey)"/>'
        + '<g opacity="0.5">'
        + '<g filter="url(#f_ex_id)"><g opacity="0.5"><rect x="0" y="0" width="8" height="8" fill="lime"/></g></g>'
        + '<rect x="0" y="0" width="8" height="8" fill="lime" color-interpolation="linearRGB"/>'
        + '<rect x="0" y="0" width="8" height="8" fill="url(#rg_bey)"/>'
        + '<rect x="0.25" y="0.25" width="4" height="4" fill="lime" fill-opacity="0.5"/>'
        + '<rect x="0.5" y="0.5" width="4" height="4" fill="lime" fill-opacity="0.5"/>'
        + '</g>'
        + '<g mask="url(#mk_filt)"><rect x="0.25" y="0.25" width="4" height="4" fill="lime" fill-opacity="0.5"/></g>'
        + '<g color-interpolation="linearRGB"><rect x="0.25" y="0.25" width="4" height="4" fill="lime" fill-opacity="0.5"/></g>'
        + '<g color-interpolation="linearRGB" opacity="0.000001"><rect x="0.25" y="0.25" width="4" height="4" fill="red"/></g>'
        + '<g style="mix-blend-mode: multiply" opacity="0.000001"><rect x="0.25" y="0.25" width="4" height="4" fill="red"/></g>'
        + '<rect x="0.25" y="0.25" width="4" height="4" fill="lime" fill-opacity="0.5"/>'
        + '<rect x="0.5" y="0.5" width="4" height="4" fill="lime" fill-opacity="0.5"/>'
    ), GREEN, ['--precision=float']

    # Helper: 16x16 PNG with top-left 12x12 transparent (alpha=0) and bottom-right 4x4 lime (ensures 4x4 Mitchell tap has alphaOr==0).
    def make_rgba_png(w, h, fn):
        raw = bytearray()
        for y in range(h):
            raw.append(0)
            for x in range(w):
                raw.extend(fn(x, y))
        def chunk(tag, data):
            return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
        ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(bytes(raw))) + chunk(b'IEND', b'')
        return 'data:image/png;base64,' + base64.b64encode(png).decode()

    px16_alpha0_uri = make_rgba_png(16, 16, lambda x, y: (0, 255, 0, 255) if (x >= 12 and y >= 12) else (0, 0, 0, 0))
    px2x2_png_uri = make_rgba_png(2, 2, lambda x, y: (0, 255, 0, 255))
    px2_png_uri = green_png()
    sub_mask_svg_uri = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="white"/></svg>'
    ).decode()

    # 8. STRICT rc=0 Float32 split-coverage closures (filterConvolve wideWeights/preserveAlpha/bad, spacedAxis empty,
    # paintPatternSpan rotated winX/winY/!fullOpacity, wrapIndex, filterLighting spot/spec, imageMaskLayer no-clip,
    # boxOf root view-box, paintMitchellSpan alphaOr==0, consumesInput FillPaint, compositeLayer 3D shifted/cutCount).
    yield 'root-mask-svg-f32', (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="mask-image: url({sub_mask_svg_uri}); mask-origin: view-box">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'f32-clean-closures', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<defs>'
        '<filter id="fc_pa_w" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 10000 0 0 0 0" divisor="1" preserveAlpha="true"/>'
        '</filter>'
        '<filter id="fc_sp_w" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 10000 0 0 0 0" divisor="1" kernelUnitLength="2 2" preserveAlpha="true" edgeMode="duplicate" targetX="0"/>'
        '</filter>'
        '<filter id="fc_em" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood x="20" y="20" width="0" height="0" result="e"/>'
        '<feConvolveMatrix in="e" order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" kernelUnitLength="2 2"/>'
        '</filter>'
        '<filter id="fc_bad1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="3"/></filter>'
        '<filter id="fc_bad2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" divisor="0"/></filter>'
        '<filter id="fc_bad3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" targetX="5"/></filter>'
        '<filter id="fc_bad4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" targetY="-1"/></filter>'
        '<filter id="fl_spot" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="200"/></feDiffuseLighting>'
        '</filter>'
        '<filter id="fl_spot_away" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="10" limitingConeAngle="20"/></feDiffuseLighting>'
        '</filter>'
        '<filter id="fl_spec" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feSpecularLighting specularExponent="200" specularConstant="1"><feDistantLight azimuth="0" elevation="-90"/></feSpecularLighting>'
        '</filter>'
        '<filter id="fl_m1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting diffuseConstant="calc(1) 2"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="fl_m2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting diffuseConstant="bad"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="fl_m3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting/></filter>'
        '<filter id="fl_m4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feSpecularLighting specularExponent="0"><feDistantLight azimuth="0" elevation="45"/></feSpecularLighting></filter>'
        '<filter id="f_badxy" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feFlood x="bad" y="bad" width="8" height="8" flood-color="lime"/></filter>'
        '<filter id="f_ds_neg" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDropShadow stdDeviation="1 -1" flood-color="lime"/></filter>'
        '<filter id="f_comp_nan" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feComposite in="SourceGraphic" in2="SourceGraphic" operator="arithmetic" k1="calc(0 / 0)" k2="1" k3="0" k4="0"/>'
        '</filter>'
        '<pattern id="pat_meta" width="4" height="4" patternUnits="userSpaceOnUse"><metadata/><rect width="4" height="4" fill="lime"/></pattern>'
        '<linearGradient id="g_rot_only" style="rotate: 10deg"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<pattern id="pat_win" width="2000" height="2000" patternUnits="userSpaceOnUse" patternTransform="rotate(15) scale(0.501)">'
        '<rect width="2000" height="2000" fill="lime"/>'
        '</pattern>'
        '<pattern id="pat_neg1" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="matrix(-0.01, 0.99, 0, 1, 0, 0) translate(0.1, 0)">'
        '<rect width="10" height="10" fill="lime"/>'
        '</pattern>'
        '<pattern id="pat_neg2" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="matrix(-1e-10, 1, 0, 1, 0, 0) translate(0.3, 0)">'
        '<rect width="10" height="10" fill="lime"/>'
        '</pattern>'
        '<meshgradient id="mg_obb32" gradientUnits="objectBoundingBox" gradientTransform="translate(0.1, 0)" x="0" y="0">'
        '<meshrow><meshpatch>'
        '<stop path="l 0,0" stop-color="lime"/><stop path="l 0,1" stop-color="lime"/>'
        '<stop path="l 0,0" stop-color="lime"/><stop path="l 0,-1" stop-color="lime"/>'
        '</meshpatch></meshrow>'
        '</meshgradient>'
        '<filter id="f_obb" filterUnits="objectBoundingBox"><feOffset/></filter>'
        '<filter id="f_bsmall" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur stdDeviation="0.1"/></filter>'
        '<filter id="f_bbig" filterUnits="userSpaceOnUse" x="0" y="0" width="4" height="4"><feGaussianBlur stdDeviation="5"/></filter>'
        '<filter id="f_bfill" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur in="FillPaint" stdDeviation="1"/></filter>'
        '<filter id="f_bfill0" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feGaussianBlur in="FillPaint" x="20" y="20" width="2" height="2" stdDeviation="1"/></filter>'
        '<filter id="f_bpad" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood x="0" y="0" width="8" height="4" flood-color="lime" result="a"/>'
        '<feGaussianBlur in="a" stdDeviation="0 2" x="0" y="0" width="8" height="4"/>'
        '</filter>'
        '<filter id="f_cm_bad" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix type="123" result="a"/><feColorMatrix type="" result="b"/><feMerge><feMergeNode in="a"/><feMergeNode in="b"/></feMerge>'
        '</filter>'
        '<filter id="f_keep_lin" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feComposite in="SourceGraphic" in2="SourceGraphic" operator="arithmetic" k1="0" k2="2" k3="0" k4="0" color-interpolation-filters="linearRGB" result="c"/>'
        '<feComposite in="c" in2="SourceGraphic" operator="arithmetic" k1="0" k2="1" k3="0" k4="0" color-interpolation-filters="sRGB"/>'
        '</filter>'
        '<filter id="f_disp_obb" filterUnits="userSpaceOnUse" primitiveUnits="objectBoundingBox" x="0" y="0" width="8" height="8"><feDisplacementMap scale="1"/></filter>'
        '<radialGradient id="rg_b32" gradientUnits="userSpaceOnUse" cx="1" cy="1" r="0.5" fx="6" fy="1" fr="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/>'
        '</radialGradient>'
        '<filter id="f_str_ctx" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset in="StrokePaint"/></filter>'
        '<rect id="u_str_ctx" width="4" height="4" stroke="context-fill" filter="url(#f_str_ctx)"/>'
        '<symbol id="sym_lc1" width="8" height="8"><rect width="8" height="8" fill="lime"/></symbol>'
        '<symbol id="sym_lc2" x="10%" width="8" height="8"><rect width="8" height="8" fill="lime"/></symbol>'
        '<symbol id="sym_lc3" width="8" height="50%"><rect width="8" height="8" fill="lime"/></symbol>'
        '</defs>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" fill-opacity="0.5" filter="url(#fc_pa_w)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" fill-opacity="0.5" filter="url(#fc_sp_w)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_em)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_bad1)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_bad2)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_bad3)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_bad4)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_spot)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_spot_away)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_spec)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_m1)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_m2)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_m3)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fl_m4)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#f_badxy)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#f_ds_neg)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#f_comp_nan)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#pat_meta)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#g_rot_only)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#pat_win)" fill-opacity="0.5"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#pat_neg1)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#pat_neg2)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#mg_obb32)"/>'
        '<rect x="1mm" y="1pt" width="4" height="4" fill="lime"/>'
        '<rect x="bad" width="4" height="4" fill="lime"/>'
        '<path d="M 1 1 L 7 1 L 7 7" fill="none" stroke="lime" stroke-linejoin="arcs" filter="url(#f_obb)"/>'
        '<path d="M 0 4 L 8 4" fill="none" stroke="lime" stroke-dasharray="0 0" stroke-linecap="round"/>'
        '<polygon points="1,1 7,1 7,7" vector-effect="non-scaling-stroke" fill="none" stroke="lime" stroke-width="1"/>'
        '<polygon points="1,1 7,1 7,7" vector-effect="non-scaling-stroke" fill="none" stroke="lime" stroke-width="1" stroke-dasharray="2 1"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="mask-image: '
        'linear-gradient(in srgb, color(srgb none none none), color(srgb none none none)), '
        'linear-gradient(in srgb, color(srgb 0 none 0), color(srgb 0 1 0)), '
        'linear-gradient(in srgb, color(srgb 0 0 none), color(srgb 0 0 1)), '
        'repeating-linear-gradient(in srgb, color(srgb none 1 0) 20%, color(srgb 1 1 0) 80%), '
        'repeating-linear-gradient(in srgb, color(srgb 1 1 0) 20%, color(srgb none 1 0) 80%), '
        'linear-gradient(in srgb, color(srgb 1 1 0) 0%, color(srgb none 1 0) 100%), '
        'radial-gradient(0px at 0 0, color(srgb 1 1 0) -10px, color(srgb none 1 0) -5px)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" style="clip-path: shape(from 0px, 0px, line to 8px 0px, line to 8px 8px, close)"/>'
        f'<rect x="0" y="0" width="8" height="8" fill="lime" transform="scale(0)" style="mask-image: url({px2_png_uri}); mask-clip: no-clip"/>'
        f'<image x="0" y="0" width="4" height="4" href="{px16_alpha0_uri}"/>'
        f'<image width="bad" height="-1px" href="{sub_mask_svg_uri}"/>'
        f'<image href="{sub_mask_svg_uri}"/>'
        '<svg x="10%" width="8" height="8"><rect width="8" height="8" fill="lime"/></svg>'
        '<use href="#sym_lc1" height="4"/><use href="#sym_lc2"/><use href="#sym_lc3"/>'
        '<path d="M 0 0 L 4 4 L 8 0" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" style="transform: perspective(100px) rotateY(10deg)"/>'
        '<path d="M 4 4 Z" fill="lime"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" style="overflow: hidden visible"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" style="clip-path: shape(from 0px 0px, close, close, line to 4px 4px)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" style="clip-path: polygon(0 0,, 4px 0, 4px 4px)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_bsmall)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_bbig)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#rg_b32)" filter="url(#f_bfill)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#rg_b32)" filter="url(#f_bfill0)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_bpad)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_cm_bad)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_keep_lin)"/>'
        '<line x1="4" y1="0" x2="4" y2="8" stroke="lime" filter="url(#f_disp_obb)"/>'
        '<use href="#u_str_ctx" fill="lime"/>'
        '<switch><x:y xmlns:x="http://example.invalid"/><rect width="4" height="4" fill="lime"/></switch>'
        '<g style="transform-style: preserve-3d">'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 4px 4px; transform: rotateX(30deg)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" style="transform-origin: 4px 4px; transform: rotateX(-30deg)"/>'
        '</g>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    # Open-viewport nested SVGs for viewportExtent (L30261, L30266), explicitSide (L33999), imageRect (L35374).
    sub_open_vp = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg">'
        b'<svg viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
        b'<svg width="8" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
        b'<rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    sub_bad_sides = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="bad" height="-1px"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    sub_vb_auto = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    yield 'viewport-extent-open-f32', (
        f'<image width="8" height="8" href="{sub_open_vp}"/>'
        f'<image width="8" height="8" href="{sub_bad_sides}"/>'
        f'<image href="{sub_vb_auto}"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'root-filter-rotated-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" filter="url(#f_rf)" transform="rotate(10)">'
        '<defs><filter id="f_rf" filterUnits="userSpaceOnUse" x="-6" y="-6" width="20" height="20"><feOffset/></filter></defs>'
        '<rect x="-6" y="-6" width="20" height="20" fill="lime"/></svg>'
    ), GREEN, ['--precision=float']
    yield 'dash-non-scaling-max-f32', (
        '<polygon points="1,1 7,1 7,7" vector-effect="non-scaling-stroke" fill="none" stroke="lime" stroke-width="1" stroke-dasharray="1e-6 1e-6"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'dash-non-scaling-outline-imprecise', (
        '<polygon points="1,1 7,1 7,7" vector-effect="non-scaling-stroke" fill="none" stroke="lime" stroke-width="1" stroke-dasharray="0.0001 0.0001" stroke-linecap="round"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'root-preserve3d-overflow-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="transform-style: preserve-3d; overflow: hidden">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'composite-layer-bigshift-f32', (
        '<defs><filter id="f_bs" filterUnits="userSpaceOnUse" x="-10" y="-10" width="30" height="30"><feOffset/></filter></defs>'
        '<g transform="matrix(1, 0, 10000000, 1, -20000000, 0)" filter="url(#f_bs)"><rect x="0" y="2" width="8" height="1" fill="lime"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'invert-widedet0-f32', (
        '<g transform="matrix(1.0000000298023224, 1, 2.0000001192092898, 2.0000000596046448, 0, 0)">'
        '<path d="M 0 0 L 4 4" fill="none" stroke="lime" stroke-width="2"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'filter-lighting-singular-f32', (
        '<defs><filter id="fl_sing" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting>'
        '</filter></defs>'
        '<g transform="matrix(1, 1, 1, 1, 0, 0)" filter="url(#fl_sing)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'cutstroke-bent-arcs-imprecise', (
        '<path d="M -1000000 4 L 2 4 A 4 4 0 0 1 6 4 L 1000000 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M -1000000 4 L -500000 4 L 4 4 Z Z" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M 2 2 C -2000000 2 2 -2000000 6 2 Z" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M -1000000 0 L -1000000 4 Z M -1000000 4 L 2 4 Z" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M -1000000 4 L 2 4 C 2 4 4 4 1000000 4 L 4 6" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M -1000000 4 L 2 4 C 2 -1000000 4 -1000000 6 -1000000 C 6 1000000 4 1000000 2 1000000" fill="none" stroke="lime" stroke-width="2"/>'
        + RECT
    ), 'imprecise', ['--precision=float']

    # 9. STRICT rc=0 Float64 split-coverage closures (filterTurbulence, filterInputBuffer, straightRead,
    # paintAt radial-beyond & mesh p.y<0, coneShare exact slope==0 & radius>=length, @import at top of <style>).
    yield 'f64-clean-closures', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" xml:lang="en" style="background: conic-gradient(from 45deg extra, lime, lime)">'
        '<style>'
        '@import url(123) layer(a); @import url("x") layer(a) all;'
        '@media (aspect-ratio: -1/1) { rect { fill: red; } }'
        ':root { --empty: ; } .empty { display: var(--empty); outline: var(--empty); }'
        'g:first-child { --c: lime; } g:lang(en) { fill: lime; }'
        '</style>'
        '<defs>'
        '<filter id="ft_b1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="bad"/></filter>'
        '<filter id="ft_b2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="-1 0"/></filter>'
        '<filter id="ft_b3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="0 -1"/></filter>'
        '<filter id="ft_b4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence numOctaves="-1"/></filter>'
        '<filter id="ft_oct200" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="0.1" numOctaves="200"/></filter>'
        '<filter id="ft_obb_sing" filterUnits="userSpaceOnUse" primitiveUnits="objectBoundingBox" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="0.1"/></filter>'
        '<filter id="f_inbuf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feOffset in="StrokePaint" color-interpolation-filters="sRGB" result="s1"/>'
        '<feBlend in="FillPaint" in2="SourceGraphic" color-interpolation-filters="linearRGB" result="f1"/>'
        '<feBlend in="FillPaint" in2="SourceGraphic" color-interpolation-filters="linearRGB" result="f2"/>'
        '<feOffset in="BackgroundAlpha" result="ba1"/>'
        '<feOffset in="BackgroundAlpha" result="ba2"/>'
        '<feOffset in="BackgroundImage" color-interpolation-filters="sRGB" result="bg1"/>'
        '<feBlend in="SourceGraphic" in2="BackgroundImage" color-interpolation-filters="linearRGB" result="bg2"/>'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" color-interpolation-filters="linearRGB" result="t"/>'
        '<feColorMatrix in="t" type="saturate" values="1" color-interpolation-filters="sRGB" result="c1"/>'
        '<feColorMatrix in="t" type="saturate" values="1" color-interpolation-filters="sRGB" result="c2"/>'
        '<feFlood flood-color="lime" color-interpolation-filters="linearRGB" result="fl"/>'
        '<feBlend in="fl" in2="SourceGraphic" color-interpolation-filters="sRGB" result="o1"/>'
        '<feBlend in="fl" in2="SourceGraphic" color-interpolation-filters="sRGB" result="o2"/>'
        '<feMerge>'
        '<feMergeNode in="s1"/><feMergeNode in="f1"/><feMergeNode in="f2"/>'
        '<feMergeNode in="ba1"/><feMergeNode in="ba2"/><feMergeNode in="bg1"/>'
        '<feMergeNode in="bg2"/><feMergeNode in="c1"/><feMergeNode in="c2"/><feMergeNode in="o1"/><feMergeNode in="o2"/>'
        '</feMerge>'
        '</filter>'
        '<filter id="f_fill_none" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset in="FillPaint"/></filter>'
        '<filter id="f_sread" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" result="t1"/>'
        '<feColorMatrix in="SourceGraphic" type="saturate" values="1" result="cm0"/>'
        '<feDisplacementMap in="SourceGraphic" in2="t1" scale="1" result="d1"/>'
        '<feDisplacementMap in="t1" in2="SourceGraphic" scale="1" result="d2"/>'
        '<feConvolveMatrix in="SourceGraphic" order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" preserveAlpha="true" result="cv0"/>'
        '<feConvolveMatrix in="t1" order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" preserveAlpha="false" result="cv1"/>'
        '<feConvolveMatrix in="t1" order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" result="cv2"/>'
        '<feMerge><feMergeNode in="cm0"/><feMergeNode in="d1"/><feMergeNode in="d2"/><feMergeNode in="cv0"/><feMergeNode in="cv1"/><feMergeNode in="cv2"/></feMerge>'
        '</filter>'
        '<filter id="f_cone_near" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting surfaceScale="0" lighting-color="lime">'
        '<feSpotLight x="4.5078125" y="4.5078125" z="0.001" pointsAtX="4.5078125" pointsAtY="4.5078125" pointsAtZ="-1" limitingConeAngle="45"/>'
        '</feDiffuseLighting>'
        '</filter>'
        '<radialGradient id="rg_bey64" gradientUnits="userSpaceOnUse" cx="1" cy="1" r="1" fx="5" fy="1" fr="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/>'
        '</radialGradient>'
        '<meshgradient id="mg_py64" gradientUnits="userSpaceOnUse" x="0" y="2">'
        '<meshrow><meshpatch>'
        '<stop path="l 4,0" stop-color="lime"/><stop path="l 0,4" stop-color="lime"/>'
        '<stop path="l -4,0" stop-color="lime"/><stop path="l 0,-4" stop-color="lime"/>'
        '</meshpatch></meshrow>'
        '</meshgradient>'
        '<pattern id="pat_inf64" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="scale(1e-308)"><rect width="4" height="4" fill="lime"/></pattern>'
        '<filter id="f_pa64" filterUnits="userSpaceOnUse" x="0" y="-2" width="8" height="10"><feOffset in="FillPaint"/></filter>'
        '<linearGradient id="g_scale_only" style="scale: 2">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/>'
        '</linearGradient>'
        '</defs>'
        '<g style="d: path(\'M 0 0 L 8 8\')"/>'
        '<rect class="empty" width="4" height="4" fill="lime" style="rotate: atan2(10%, 10%); translate: 1px 2px badfn(1); scale: 1 2 badfn(1); fill: hsl(badfn(1) 50% 50%); stroke: hsl(calc(10px) 50% 50%); mask-image: linear-gradient(color(xyz-d50 none 0.5 0.5), lime)"/>'
        '<rect width="4" height="4" fill="lime" style="clip-path: shape(from 2px 2px, arc to 2px 2px of 4px)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_b1)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_b2)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_b3)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_b4)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_oct200)"/>'
        '<line x1="0" y1="4" x2="8" y2="4" stroke="lime" filter="url(#ft_obb_sing)"/>'
        '<g enable-background="new"><rect width="8" height="8" fill="lime"/>'
        '<rect width="8" height="8" fill="lime" stroke="lime" filter="url(#f_inbuf)"/></g>'
        '<rect width="8" height="8" fill="none" filter="url(#f_fill_none)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_sread)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_cone_near)"/>'
        '<rect width="8" height="8" fill="url(#rg_bey64)" filter="url(#f_pa64)"/>'
        '<rect width="8" height="8" fill="url(#mg_py64)" filter="url(#f_pa64)"/>'
        '<rect width="8" height="8" fill="url(#pat_inf64)" filter="url(#f_pa64)"/>'
        '<rect width="8" height="8" fill="url(#g_scale_only)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=double']
    # Exact Pythagorean spotlight in F64: d=(0.6, 0, -0.8), z=0, subsquare at=(4.5078125, 4.5078125) => w=(4,0,0) => slope==0!
    # Hits coneShare slope==0 with angle<=outer TRUE (53.14) and FALSE (53.12), plus shift=1.0 => imprecise!
    yield 'cone-share-slope0-f64-in', (
        '<defs><filter id="f_cs_in" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting surfaceScale="0" lighting-color="lime">'
        '<feSpotLight x="0.5078125" y="4.5078125" z="0" pointsAtX="3.5078125" pointsAtY="4.5078125" pointsAtZ="-4" limitingConeAngle="53.14"/>'
        '</feDiffuseLighting></filter></defs>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_cs_in)"/>' + RECT
    ), 'imprecise', ['--precision=double']
    yield 'cone-share-slope0-f64-out', (
        '<defs><filter id="f_cs_out" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting surfaceScale="0" lighting-color="lime">'
        '<feSpotLight x="0.5078125" y="4.5078125" z="0" pointsAtX="3.5078125" pointsAtY="4.5078125" pointsAtZ="-4" limitingConeAngle="53.12"/>'
        '</feDiffuseLighting></filter></defs>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_cs_out)"/>' + RECT
    ), 'imprecise', ['--precision=double']
    yield 'filter-turb-inf-f64', (
        '<defs><filter id="ft_b5" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="1e308"/></filter></defs>'
        '<g transform="scale(1e-308)"><rect width="8" height="8" fill="lime" filter="url(#ft_b5)"/></g>'
        '<rect width="8" height="8" fill="lime" filter="url(#ft_b5)"/>'
        + RECT
    ), 'imprecise', ['--precision=double']
    yield 'filter-turb-singular-f64', (
        '<defs><filter id="ft_sing" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feTurbulence baseFrequency="0.1"/></filter></defs>'
        '<g transform="matrix(1, 1, 1, 1, 0, 0)" filter="url(#ft_sing)"/>'
        + RECT
    ), 'imprecise', ['--precision=double']

    # 10. Dedicated imprecise probes (spacedAxis wrap, turnPoints reversal, invert a/b/c/d rounding, paintAt double u/v imprecise).
    yield 'spaced-axis-wrap-imprecise', (
        '<defs><filter id="fc_spw" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" kernelUnitLength="2 2" edgeMode="wrap" targetX="0"/>'
        '</filter></defs>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_spw)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'spaced-axis-wrap-inf-imprecise', (
        '<defs><filter id="fc_spw_inf" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix order="3" kernelMatrix="0 0 0 0 1 0 0 0 0" kernelUnitLength="1e38 1e38" edgeMode="wrap" targetX="0"/>'
        '</filter></defs>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" filter="url(#fc_spw_inf)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'turnpoints-float-imprecise', (
        '<path d="M 0 2 C 6 2 2 2 8 2 M 2 0 C 2 6 2 2 2 8" fill="none" stroke="lime" stroke-width="1"/>'
        '<g transform="rotate(30)"><path d="M 0 0 C 8 0 2 0 6 0" fill="none" stroke="lime" stroke-width="1" vector-effect="non-scaling-stroke"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'invert-float-imprecise-a', '<g transform="matrix(1.00000001, 1, 1, 1, 0, 0)"><path d="M 0 0 L 4 4" fill="none" stroke="lime" stroke-width="2"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'invert-float-imprecise-b', '<g transform="matrix(1, 1.00000001, 1, 1, 0, 0)"><path d="M 0 0 L 4 4" fill="none" stroke="lime" stroke-width="2"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'invert-float-imprecise-c', '<g transform="matrix(1, 1, 1.00000001, 1, 0, 0)"><path d="M 0 0 L 4 4" fill="none" stroke="lime" stroke-width="2"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'invert-float-imprecise-d', '<g transform="matrix(1, 1, 1, 1.00000001, 0, 0)"><path d="M 0 0 L 4 4" fill="none" stroke="lime" stroke-width="2"/></g>' + RECT, 'imprecise', ['--precision=float']
    # samplingTolerance = 2^-20 = 0.00000095367431640625; 2x2 PNG at width=2, x=0.5+2^-20 lands u=-2^-20 == uChange in paintAt.
    yield 'paintat-double-imprecise-x', (
        f'<image x="0.50000095367431640625" y="0" width="2" height="2" style="image-rendering: pixelated" href="{px2x2_png_uri}"/>'
        + RECT
    ), 'imprecise', ['--precision=double']
    yield 'paintat-double-imprecise-y', (
        f'<image x="0" y="0.50000095367431640625" width="2" height="2" style="image-rendering: pixelated" href="{px2x2_png_uri}"/>'
        + RECT
    ), 'imprecise', ['--precision=double']

    # 11. Exact/Precise branch closures: paintHash ((double)Exact on <linearGradient x1>), shared gradient (sameValues),
    # filter device box (Exact::truncated / exactTruncatedSlow), tan(pi)/tan(90deg) (exactDivideKinds), exp(1e100) (log2Series),
    # pow(0, pow(3,41)/5) (powOf), written scale overflow (exactOfWritten), filterLighting (PR), straightStored, fixedCoefficient, etc.
    yield 'exact-branches-batch13', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<defs>'
        '<filter id="f_ex_cm" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix type="hueRotate" values="1e400"/>'
        '</filter>'
        '<filter id="f_ex_ss" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence x="2" y="2" width="4" height="4" baseFrequency="0.1" numOctaves="1" result="t"/>'
        '<feColorMatrix in="t" x="0" y="0" width="8" height="8" type="saturate" values="1"/>'
        '</filter>'
        '<filter id="f_ex_nan" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feComposite in="SourceGraphic" in2="SourceGraphic" operator="arithmetic" k1="calc(0 / 0)" k2="1" k3="0" k4="0"/>'
        '</filter>'
        '<filter id="f_ex_trunc1" filterUnits="userSpaceOnUse" x="calc(1e40 * 1em)" y="0" width="8" height="8"><feOffset/></filter>'
        '<filter id="f_ex_trunc2" filterUnits="userSpaceOnUse" x="calc(-(1e40 + 1) / 1e40 * 1em)" y="0" width="8" height="8"><feOffset/></filter>'
        '<linearGradient id="g_ex_neginf" gradientUnits="userSpaceOnUse" x1="calc(-1e200 * 1e200 * 1em)" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="g_ex_tie" gradientUnits="userSpaceOnUse" x1="calc(31 / 9223372036854775279 * 1em)" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="g_ex_big" gradientUnits="userSpaceOnUse" x1="calc((1e700 + 1) * 1em)" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="g_ex_rat" gradientUnits="userSpaceOnUse" x1="calc((1e1300 + 1) / 3 * 1em)" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="g_ex_nan2" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="calc(0 / 0 * 1em)" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="g_sv_shared" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<meshgradient id="mg_pr_inf" gradientUnits="userSpaceOnUse" x="1e3000000000" y="0">'
        '<meshrow><meshpatch>'
        '<stop path="l 1,0" stop-color="lime"/><stop path="l 0,1" stop-color="lime"/>'
        '<stop path="l -1,0" stop-color="lime"/><stop path="l 0,-1" stop-color="lime"/>'
        '</meshpatch></meshrow>'
        '</meshgradient>'
        '</defs>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_ex_neginf)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_ex_tie)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_ex_big)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_ex_rat)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_ex_nan2)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_sv_shared)" style="transform: translate(calc(1 * 1em), 0)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_sv_shared)" style="transform: translate(calc((1 + 1e-30) * 1em), 0)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_sv_shared)" style="transform: translate(calc(0 / 0 * 1em), 0)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="url(#g_sv_shared)" style="transform: translate(calc(0 / 0 * 1em), 0)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_ex_trunc1)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_ex_trunc2)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_ex_ss)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_ex_nan)"/>'
        '<rect x="0" y="0" width="4" height="4" fill="lime" filter="url(#f_ex_cm)"/>'
        '<rect x="calc(tan(pi) * 1em)" y="calc(tan(90deg) * 1em)" width="1" height="1" fill="red"/>'
        '<rect x="calc(pow(0, pow(3, 41) / 5) * 1em)" y="0" width="1" height="1" fill="lime"/>'
        '<rect x="calc(50% + 1px)" y="0" width="2" height="2" fill="lime"/>'
        '<rect font-size="-1px" width="2" height="2" fill="lime"/>'
        '<svg x="1" y="calc(10% + 1px)" width="4" height="4"><rect width="4" height="4" fill="lime"/></svg>'
        '<path d="M 1e3000000000 0 L 8 8" fill="none" stroke="lime"/>'
        '<path d="M -1e50 0 L 8 0 L 8 8 L -1e50 8 Z" fill="lime" shape-rendering="crispEdges"/>'
        '<path d="M 1e50 0.5 L 2e50 0.5 L 2e50 2 L 1e50 2 Z" fill="lime" fill-opacity="0.5"/>'
        '<path d="M 1 4 L 5 4 L 1 4.01" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M 0 4 C 2 0 6 8 8 4" fill="none" stroke="lime" stroke-width="1" stroke-dasharray="2 1"/>'
        '<rect width="4" height="4" fill="url(#mg_pr_inf)"/>'
        f'<rect width="4" height="4" fill="lime" style="mask-border-source: url({px2_png_uri}); mask-border-slice: 1; mask-border-width: calc(1e3000000000 * 1em)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=precise']
    yield 'exact-exp-log2series-unstable', (
        '<rect x="calc(exp(1e100) * 1em)" y="0" width="1" height="1" fill="red"/>' + RECT
    ), 'unstable', ['--precision=precise']
    yield 'exact-ldexp-non-scaling-unstable', (
        '<g transform="matrix(1e-640000000, 0, 1e640000000, 1, 0, 0)"><rect width="4" height="4" fill="lime" vector-effect="non-scaling-size"/></g>'
        + RECT
    ), 'unstable', ['--precision=precise']
    yield 'filter-lighting-pr', (
        '<defs>'
        '<filter id="flp_1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting diffuseConstant="calc(1) 2"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting diffuseConstant="bad"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting><feSpotLight x="4" y="4" z="4" pointsAtX="4" pointsAtY="4" pointsAtZ="0" limitingConeAngle="200"/></feDiffuseLighting></filter>'
        '<filter id="flp_4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting kernelUnitLength="bad"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_5" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting kernelUnitLength="0 1"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_6" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting kernelUnitLength="1 0"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_7" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feDiffuseLighting kernelUnitLength="1 2"><feDistantLight azimuth="0" elevation="45"/></feDiffuseLighting></filter>'
        '<filter id="flp_8" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feSpecularLighting specularExponent="0"><feDistantLight azimuth="0" elevation="45"/></feSpecularLighting></filter>'
        '<filter id="flp_9" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feDiffuseLighting surfaceScale="0" lighting-color="lime">'
        '<feSpotLight x="0.5078125" y="4.5078125" z="0" pointsAtX="3.5078125" pointsAtY="4.5078125" pointsAtZ="-4" limitingConeAngle="53.14"/>'
        '</feDiffuseLighting></filter>'
        '</defs>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_1)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_2)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_3)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_4)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_5)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_6)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_7)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_8)"/>'
        '<rect width="8" height="8" fill="lime" filter="url(#flp_9)"/>'
        + RECT
    ), GREEN, ['--precision=precise']
    yield 'exact-ldexp-overflow', (
        '<g transform="matrix(1e-1000000000, 0, 1e600000000, 1, 0, 0)"><rect width="1" height="1" fill="lime"/></g>'
        + RECT
    ), 'unstable', ['--precision=precise']

    # 12. 255 partial-pixel saturation & restricted scope.box across F32, F64, PR.
    sat_rects = '<rect x="0.25" y="0.25" width="2" height="2" fill="lime" fill-opacity="0.01"/>' * 257
    sat_clips = '<rect x="0.25" y="0.25" width="2" height="2"/>' * 257
    yield 'partial-255-saturation', (
        '<defs>'
        f'<clipPath id="cp257">{sat_clips}</clipPath>'
        f'<mask id="mk257" maskUnits="userSpaceOnUse" x="2" y="2" width="4" height="4">'
        '<rect x="0" y="0" width="1" height="1" fill="white"/>'
        '<rect x="0.25" y="0.25" width="7.5" height="7.5" fill="white" fill-opacity="0.5"/>'
        + sat_rects + '</mask>'
        '<filter id="f_ex"><feOffset/></filter>'
        '</defs>'
        + RECT
        + f'<g clip-path="url(#cp257)">{sat_rects}</g>'
        + f'<g mask="url(#mk257)">{sat_rects}</g>'
        + '<g filter="url(#f_ex)"><rect x="0.25" y="0.25" width="2" height="2" fill="lime" fill-opacity="0.5"/></g>'
    ), GREEN, ['--precision=float']
    yield 'partial-255-f64', (
        '<defs>'
        '<mask id="mk257_64" maskUnits="userSpaceOnUse" x="2" y="2" width="4" height="4">'
        '<rect x="0" y="0" width="1" height="1" fill="white"/>'
        '<rect x="0.25" y="0.25" width="7.5" height="7.5" fill="white" fill-opacity="0.5"/>'
        + '<rect x="2.25" y="2.25" width="2" height="2" fill="white" fill-opacity="0.01"/>' * 257
        + '</mask>'
        '<filter id="f_ex64" filterUnits="userSpaceOnUse" x="2" y="2" width="4" height="4"><feOffset/></filter>'
        '</defs>'
        + RECT
        + '<g mask="url(#mk257_64)">'
        + '<rect x="2.25" y="2.25" width="2" height="2" fill="lime" fill-opacity="0.5"/>'
        + '</g>'
        + '<g filter="url(#f_ex64)"><g mask="url(#mk257_64)"><rect x="0.25" y="0.25" width="7.5" height="7.5" fill="lime" fill-opacity="0.5"/></g></g>'
    ), GREEN, ['--precision=double']
    yield 'partial-255-pr', (
        '<defs>'
        '<mask id="mk_pr" maskUnits="userSpaceOnUse" x="2" y="2" width="4" height="4">'
        '<rect x="0" y="0" width="1" height="1" fill="white"/>'
        '<rect x="0" y="2" width="1" height="2" fill="white"/>'
        + '<rect x="2.25" y="2.25" width="2" height="2" fill="white" fill-opacity="0.01"/>' * 257
        + '</mask>'
        '</defs>'
        + RECT
        + '<g mask="url(#mk_pr)">'
        + '<rect x="2.25" y="2.25" width="2" height="2" fill="lime" fill-opacity="0.5"/>'
        + '<rect x="2.5" y="2.5" width="2" height="2" fill="lime" fill-opacity="0.5"/>'
        + '</g>'
    ), GREEN, ['--precision=precise']

    # 13. elementExtent (F64), lowerUse & lowerImageContent (<feImage href="#id"/> in F32), instanceStyles (256 hops), shapeOwn (instance).
    yield 'element-extent-f64', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<defs>'
        '<filter id="fe_obb" filterUnits="objectBoundingBox"><feOffset/></filter>'
        '<marker id="mk_ee" markerWidth="2" markerHeight="2" filter="url(#fe_obb)"><rect width="2" height="2" fill="lime"/></marker>'
        '<symbol id="sym_ee" viewBox="0 0 4 4" style="display: none" filter="url(#fe_obb)"><rect width="4" height="4" fill="lime"/></symbol>'
        '<svg id="sub_ee" width="4" height="4" filter="url(#fe_obb)"><rect width="4" height="4" fill="lime"/></svg>'
        '<rect id="r_ee" width="2" height="2" fill="lime"/>'
        '</defs>'
        '<g filter="url(#fe_obb)">'
        '<circle cx="4" cy="4" r="0" fill="lime"/>'
        '<ellipse cx="4" cy="4" rx="2" ry="2" fill="lime"/>'
        '<path d="" fill="lime"/>'
        '<symbol><rect width="2" height="2" fill="lime"/></symbol>'
        '<marker><rect width="2" height="2" fill="lime"/></marker>'
        '<path d="M 1 1 L 7 7" stroke="lime" marker-start="url(#mk_ee)"/>'
        '<use href="#sym_ee" width="4" height="4"/>'
        '<use href="#sub_ee" width="4" height="4"/>'
        f'<image x="0" y="0" width="4" height="4" href="{px2_png_uri}"/>'
        '<switch><x:y xmlns:x="http://example.invalid"/><rect width="2" height="2" fill="lime"/></switch>'
        '</g>'
        '<use href="#sym_ee" width="4" height="4"/>'
        '<use href="#sub_ee" width="4" height="4"/>'
        '<use href="#sub_ee"/>'
        f'<image href="{px2_png_uri}" filter="url(#fe_obb)"/>'
        f'<image width="0" height="4" href="{px2_png_uri}" filter="url(#fe_obb)"/>'
        f'<image width="8" height="8" href="{sub_open_vp}"/>'
        '<image x="0" y="0" width="4" height="4" href="#r_ee" filter="url(#fe_obb)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=double']
    # Plain type selector 'svg' keeps doc.structural == false while setting doc.variables == true!
    yield 'element-extent-f64-var', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>svg { --v: lime; }</style>'
        '<defs><filter id="f_v" filterUnits="objectBoundingBox"><feOffset/></filter><g id="gv"><rect width="4" height="4" fill="var(--v)"/></g></defs>'
        '<use href="#gv" filter="url(#f_v)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=double']
    # Invalid :lang(123) sets doc.languages == true without adding a structural rule (doc.structural == false, doc.variables == false)!
    yield 'element-extent-f64-lang', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" xml:lang="en">'
        '<style>g:lang(123) { fill: red; }</style>'
        '<defs><filter id="f_l" filterUnits="objectBoundingBox"><feOffset/></filter><g id="gl"><rect width="4" height="4" fill="lime"/></g></defs>'
        '<use href="#gl" filter="url(#f_l)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=double']
    # lowerImageContent is called for <feImage href="#id"/>! Test context-fill/context-stroke & isolated doc.languages / doc.structural.
    yield 'use-image-ctx-lang-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" xml:lang="en">'
        '<style>g:lang(123) { fill: red; }</style>'
        '<defs>'
        '<g id="u_inner"><rect width="4" height="4" fill="context-fill" stroke="context-stroke"/></g>'
        '<filter id="fi_ctx1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feImage href="#u_inner" width="4" height="4" fill="context-stroke" stroke="context-fill"/>'
        '</filter>'
        '<filter id="fi_ctx2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feImage href="#u_inner" width="4" height="4" fill="context-fill" stroke="context-stroke"/>'
        '</filter>'
        '<g id="u_mid">'
        '<use href="#u_inner" fill="context-stroke" stroke="context-fill"/>'
        '<use href="#u_inner" fill="context-fill" stroke="context-stroke"/>'
        '<rect width="4" height="4" fill="lime" filter="url(#fi_ctx1)"/>'
        '<rect width="4" height="4" fill="lime" filter="url(#fi_ctx2)"/>'
        '</g>'
        '</defs>'
        '<use href="#u_mid" fill="lime" stroke="lime"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'instance-styles-lang-256-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>g:lang(en) { fill: lime; }</style>'
        '<defs><g id="u_256"><rect width="4" height="4" fill="lime"/></g></defs>'
        '<use href="#u_256"/>'
        + '<g>' * 258 + '<use href="#u_256"/>' + '</g>' * 258
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'use-image-structural-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>g:first-child { fill: lime; }</style>'
        '<defs>'
        '<filter id="f_inst" filterUnits="objectBoundingBox"><feOffset/></filter>'
        '<filter id="fi_st" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feImage href="#u_st" width="4" height="4"/></filter>'
        '<g id="u_st"><rect x="1" y="1" width="4" height="4" style="transform-origin: 50% 50%; transform: rotate(10deg)" filter="url(#f_inst)"/></g>'
        '<g style="x: 1px"><rect id="r_so_inst" style="x: inherit" width="4" height="4" fill="lime"/></g>'
        '</defs>'
        '<use href="#u_st"/>'
        '<use href="#r_so_inst"/>'
        '<rect width="4" height="4" fill="lime" filter="url(#fi_st)"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']

    # 14. addArcsJoin (F32 clean + F32 imprecise + F64 reach) closures.
    yield 'add-arcs-join-f32-clean', (
        '<g fill="none" stroke="lime" stroke-linejoin="arcs">'
        '<path d="M 0 4 L 4 4 A 1 1 0 0 1 6 4" stroke-width="4"/>'
        '<path d="M 0 0 A 0.0005 0.0005 0 0 1 0.001 0 A 0.0005 0.0005 0 0 0 0.002 0" stroke-width="0.0002"/>'
        '</g>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'add-arcs-join-f32-imprecise', (
        '<g fill="none" stroke="lime" stroke-linejoin="arcs">'
        '<path d="M 0 4 A 4 4 0 0 1 4 0 A 8 8 0 0 1 8 4" stroke-width="1"/>'
        '<path d="M 0 4 A 4 4 0 0 1 4 0 A 4 4 0 0 0 0 4" stroke-width="1"/>'
        '<path d="M 1 4 A 3 3 0 0 1 4 1 A 6 6 0 0 0 1 4" stroke-width="1"/>'
        '<path d="M 1 4 A 6 6 0 0 1 4 1 A 3 3 0 0 0 1 4" stroke-width="1"/>'
        '<path d="M 1 6 A 4 4 0 0 1 4 2 A 4 4 0 0 1 7 6" stroke-width="2" stroke-miterlimit="0.1"/>'
        '<path d="M 1 6 A 4 4 0 0 1 4 2 A 4 4 0 0 0 1 6" stroke-width="2" stroke-miterlimit="0.5"/>'
        '<path d="M 1 4 A 4 4 0 0 1 4 2 A 4 4 0 0 1 7 4" stroke-width="2" stroke-miterlimit="10"/>'
        '</g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'add-arcs-join-f64', (
        '<g fill="none" stroke="lime" stroke-linejoin="arcs">'
        '<path d="M 1 2 A 4 4 0 0 0 4 6 A 4 4 0 0 0 7 2" stroke-width="2" stroke-miterlimit="10"/>'
        '<path d="M 1 6 A 4 4 0 0 1 4 2 A 4 4 0 0 1 7 6" stroke-width="2" stroke-miterlimit="0.1"/>'
        '</g>'
        + RECT
    ), GREEN, ['--precision=double']

    # 15. gradientPaint + stopsOff + boxLost + vectorEffectMatrix closures.
    yield 'gradient-stops-off-and-own', (
        '<defs>'
        '<linearGradient id="go1" gradientUnits="userSpaceOnUse" x1="100" y1="0" x2="110" y2="0"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="go2" gradientUnits="userSpaceOnUse" x1="-110" y1="0" x2="-100" y2="0"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="go3" gradientUnits="userSpaceOnUse" x1="0" y1="10%" x2="8" y2="0"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="go4" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="8" y2="10%"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<linearGradient id="go_rep" spreadMethod="repeat" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="2" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="0.5" stop-color="lime"/><stop offset="0.5" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<radialGradient id="ro1" gradientUnits="userSpaceOnUse" cx="50%" cy="4" r="4"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient>'
        '<radialGradient id="ro2" gradientUnits="userSpaceOnUse" cx="4" cy="50%" r="4"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient>'
        '<radialGradient id="ro3" gradientUnits="userSpaceOnUse" cx="4" cy="4" r="4" fx="50%" fy="4"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient>'
        '<radialGradient id="ro4" gradientUnits="userSpaceOnUse" cx="4" cy="4" r="4" fx="4" fy="50%"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient>'
        '<meshgradient id="mg_zero" gradientUnits="userSpaceOnUse" x="0" y="0">'
        '<meshrow><meshpatch>'
        '<stop path="l 0,0" stop-color="lime"/><stop path="l 0,4" stop-color="lime"/>'
        '<stop path="l 0,0" stop-color="lime"/><stop path="l 0,-4" stop-color="lime"/>'
        '</meshpatch></meshrow>'
        '</meshgradient>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#go1)"/>'
        '<rect width="8" height="8" fill="url(#go2)"/>'
        '<rect width="8" height="8" fill="url(#go3)"/>'
        '<rect width="8" height="8" fill="url(#go4)"/>'
        '<rect width="8" height="8" fill="url(#go_rep)"/>'
        '<rect width="8" height="8" fill="url(#ro1)"/>'
        '<rect width="8" height="8" fill="url(#ro2)"/>'
        '<rect width="8" height="8" fill="url(#ro3)"/>'
        '<rect width="8" height="8" fill="url(#ro4)"/>'
        '<rect width="8" height="8" fill="url(#mg_zero)"/>'
        + RECT
    ), GREEN, ['--precision=float']
    # Separate boxLost tests so each of the 6 callers evaluates `imprecise || boxLost` with imprecise==false,
    # plus a paired test where imprecise is already true before gradientPaint & meshPaint.
    bl_x = 'x="1000000000%" y="0" width="1" height="8"'
    bl_g = '<linearGradient id="bl_g" gradientUnits="objectBoundingBox"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
    bl_p = '<pattern id="bl_p" patternUnits="objectBoundingBox" width="1" height="1"><rect width="1" height="1" fill="lime"/></pattern>'
    bl_m = (
        '<meshgradient id="bl_m" gradientUnits="objectBoundingBox" x="0" y="0"><meshrow><meshpatch>'
        '<stop path="l 1,0" stop-color="lime"/><stop path="l 0,1" stop-color="lime"/><stop path="l -1,0" stop-color="lime"/><stop path="l 0,-1" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
    )
    bl_c = '<clipPath id="bl_c" clipPathUnits="objectBoundingBox"><rect width="1" height="1"/></clipPath>'
    bl_k = '<mask id="bl_k" maskUnits="objectBoundingBox"><rect width="1" height="1" fill="white"/></mask>'
    bl_f = '<filter id="bl_f" filterUnits="objectBoundingBox"><feOffset/></filter>'
    yield 'box-lost-grad-imprecise', f'<defs>{bl_g}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="url(#bl_g)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-pat-imprecise', f'<defs>{bl_p}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="url(#bl_p)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-mesh-imprecise', f'<defs>{bl_m}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="url(#bl_m)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-clip-imprecise', f'<defs>{bl_c}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="lime" clip-path="url(#bl_c)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-mask-imprecise', f'<defs>{bl_k}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="lime" mask="url(#bl_k)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-filter-imprecise', f'<defs>{bl_f}</defs><g transform="translate(-8e7, 0)"><rect {bl_x} fill="lime" filter="url(#bl_f)"/></g>' + RECT, 'imprecise', ['--precision=float']
    yield 'box-lost-imprecise', (
        f'<defs>{bl_g}{bl_m}</defs>'
        f'<g transform="translate(-8e7, 0)"><rect {bl_x} fill="url(#bl_g)"/><rect {bl_x} fill="url(#bl_m)"/></g>'
        '<line x1="0" y1="0" x2="8" y2="0" stroke="url(#bl_g)" stroke-width="2"/>'
        '<rect x="0" y="0" width="8" height="8" fill="url(#bl_m)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'vector-effect-branches', (
        '<g transform="matrix(1, 0, 1, 0, 0, 0)"><rect width="4" height="4" fill="lime" vector-effect="non-scaling-size"/></g>'
        '<path d="M 0 0" vector-effect="non-scaling-stroke" stroke="lime" stroke-width="2"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'vector-effect-imprecise-0', (
        '<g transform="matrix(1, 1, 1, 1, 0, 0)"><rect width="4" height="4" fill="lime" vector-effect="non-rotation"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'vector-effect-imprecise-1', (
        '<g transform="rotate(45) scale(1, 0)"><rect width="4" height="4" fill="lime" vector-effect="non-rotation"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'vector-effect-imprecise-2', (
        '<g transform="matrix(1e-44, 1e-44, 1e-44, 1.1e-44, 0, 0)"><rect width="4" height="4" fill="lime" vector-effect="non-rotation"/></g>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'eval-row-imprecise', (
        '<defs><filter id="f_er" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feColorMatrix type="matrix" values="0 0 0 0 0  0 10000 0 0 -9999.5  0 0 0 0 0  0 0 0 1 0"/>'
        '</filter></defs>'
        '<rect width="8" height="8" fill="lime" filter="url(#f_er)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']

    # 16. rasterizeUnion (F64), sortCrossings (F32 & LD), and miscellaneous 1-line BRDA closures.
    many_edges = ''.join(f'M {0.1 + i * 0.2:.2f} 1 L {0.1 + i * 0.2:.2f} 7 L {0.2 + i * 0.2:.2f} 7 L {0.2 + i * 0.2:.2f} 1 Z ' for i in range(8))
    yield 'rasterize-union-f64', (
        '<defs><filter id="f_ru_off" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset/></filter></defs>'
        '<path d="M 2 1 L 2 4 L 6 4 L 6 1 Z M 2 1 L 2 6 L 6 6 L 6 1 Z" fill="lime"/>'
        f'<path d="M 2 1 L 2 4 L 6 4 L 6 1 Z M 2 1 L 2 6 L 6 6 L 6 1 Z {many_edges}" fill="lime"/>'
        '<path d="M 1 1 L 7 2 L 7 7 L 1 7 Z" fill="lime"/>'
        '<path d="M 1 1 L 7 1 L 7 6 L 1 7 Z" fill="lime"/>'
        '<path d="M 1 1 L 7 7 L 1 7 L 7 1 Z" fill="lime"/>'
        '<path d="M 1 1 L 7 1 L 7 7 L 1 7 Z M 1 1 L 7 1 L 7 7 L 1 7 Z" fill="red" fill-rule="evenodd"/>'
        '<g filter="url(#f_ru_off)"><rect x="1" y="20" width="6" height="4" fill="lime"/></g>'
        + RECT
    ), GREEN, ['--precision=double']
    # Non-aliased crossing sort: >4096 scrambled crossings trigger countCrossings (put RECT underneath so never occluded!).
    sc_parts = []
    for i in range(2200):
        x0 = 0.05 + (i / 2200.0) * 7.896
        x1 = 0.05 + (((i * 1009 + 17) % 2200) / 2200.0) * 7.896
        sc_parts.append(f'M {x0:.4f} 0 L {x0 + 0.001:.4f} 0 L {x1 + 0.001:.4f} 0.4 L {x1 + 0.001:.4f} 1 L {x1:.4f} 1 L {x1:.4f} 0.4 Z')
    sc_d = ' '.join(sc_parts)
    yield 'sort-crossings-f32', RECT + f'<path d="{sc_d}" fill="lime"/>', GREEN, ['--precision=float']
    # Long-double crossing sort with >4096 crossings & tied x in BOTH direction orders.
    ld_tie = (
        sc_d
        + ' M 3 0 L 3 1 L 2.5 1 L 2.5 0 Z M 3 1 L 3 0 L 3.5 0 L 3.5 1 Z'
        + ' M 4 1 L 4 0 L 4.5 0 L 4.5 1 Z M 4 0 L 4 1 L 3.5 1 L 3.5 0 Z'
        + ' M 5 0 L 5 1 L 5.5 1 L 5.5 0 Z M 5 1 L 5 0 L 4.5 0 L 4.5 1 Z'
        + ' M 5 0 L 5 1 L 5.2 1 L 5.2 0 Z M 5 1 L 5 0 L 4.8 0 L 4.8 1 Z'
    )
    yield 'sort-crossings-ld', RECT + f'<path d="{ld_tie}" fill="lime"/>', GREEN, ['--precision=long-double']

    # 17. Misc 1-line BRDA closures: XML/CSS/color/path/marker/image/3D/aliased/transformFont.
    sub_disp_none = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" display="none" width="8" height="8"><rect width="8" height="8" fill="red"/></svg>'
    ).decode()
    sub_iso_bg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="isolation: isolate; background-image: url(#bad)"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    sub_h0 = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="0"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    css_ff_uri = 'data:text/css;base64,' + base64.b64encode(b'\frect { fill: lime; }').decode()
    yield 'xml-stylesheet-ff', (
        f'<?xml-stylesheet type="text/css" href="{css_ff_uri}"?>'
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="red"/></svg>'
    ), GREEN, ['--precision=float']
    yield 'brda-misc-batch13', (
        '<!DOCTYPE svg [<!ENTITY empty_e ""><!ENTITY ext_e SYSTEM "a" >]>'
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xi="http://www.w3.org/2001/XInclude" width="bad" height="-5" viewBox="0 0 8 8" font-size="-5px" style="transform: inherit">'
        '<style>'
        '.c1 { color: hsl(calc(bad) 50% 50%); fill: hsl(calc(10px) 50% 50%); stroke: color(srgb calc(1 + 0%) 0 0); }'
        '.t1 { translate: 1px 2px bad; scale: 1 2 bad; }'
        '.t2 { translate: 1px 2px calc(1deg); scale: 1 2 calc(50%); }'
        '.a1 { background: conic-gradient(from 45deg extra, lime, lime); }'
        '</style>'
        '<defs>'
        '<marker id="m13" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="lime"/></marker>'
        '<symbol id="sym_refy" refY="1" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></symbol>'
        '<rect id="h_cond" requiredExtensions="http://example.invalid" width="4" height="4"/>'
        '<clipPath id="cp_cond"><use href="#h_cond"/></clipPath>'
        '</defs>'
        '<rect fill="" width="4" height="4"/>'
        '<rect fill="&empty_e;" width="4" height="4"/>'
        '<a id="x"/><use href="#%61"/>'
        '<use href="#no%20match"/>'
        '<xi:include href="missing.svg"><xi:fallback><rect width="4" height="4" fill="lime"/></xi:fallback></xi:include>'
        '<use href="#sym_refy" width="4" height="4"/>'
        '<rect width="4" height="4" fill="lime" clip-path="url(#cp_cond)"/>'
        '<rect class="c1 t1 t2 a1" width="4" height="4"/>'
        '<polyline points="0,0 1,1 2,11" fill="none" stroke="lime" marker-mid="url(#m13)"/>'
        '<polyline points="0,0 1,1 11,11" fill="none" stroke="lime" marker-mid="url(#m13)"/>'
        '<polyline points="4,0 4,4 4,0" fill="none" stroke="lime" marker-mid="url(#m13)"/>'
        '<path d="M 0 0 L 4 0 L 0 0 Z" fill="none" stroke="lime" marker-end="url(#m13)"/>'
        '<path d="M 0 0 L 1 1e50 L 2 1e50" fill="none" stroke="lime"/>'
        '<polygon points="4,4" fill="lime" marker-start="url(#m13)"/>'
        f'<image width="8" height="8" href="{sub_disp_none}"/>'
        f'<image width="8" height="8" href="{sub_iso_bg}"/>'
        f'<image width="8" height="8" style="object-fit: cover" href="{sub_h0}"/>'
        '<path shape-rendering="crispEdges" d="M 0 -5 L 8 -5 L 8 8 L 0 8 Z" fill="lime"/>'
        + '<g style="transform: inherit">' * 258 + '<rect width="1" height="1" fill="lime"/>' + '</g>' * 258
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'brda-misc-paths', (
        '<defs><marker id="m13b" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="lime"/></marker></defs>'
        '<polyline points="0,0 1,1e200 2,2" fill="none" stroke="lime" marker-mid="url(#m13b)"/>'
        '<polyline points="0,0 1,1 1e200,2" fill="none" stroke="lime" marker-mid="url(#m13b)"/>'
        '<polyline points="0,0 1,1 2,1e200" fill="none" stroke="lime" marker-mid="url(#m13b)"/>'
        '<polyline points="0,0 11111111111111111111111111,0" fill="none" stroke="lime"/>'
        '<path d="M 0 0 L 1000000000000000000000001 0 L 1e" fill="none" stroke="lime"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'aliased-flat-off-x', (
        '<path shape-rendering="crispEdges" d="M 0 0 L 8 0 L 8 8 L 0 8 Z M 10 4.5 L 12 4.5 L 12 6 L 10 6 Z" fill="lime"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'root-3d-complex', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="transform: perspective(100px) translateZ(1px)">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    # XML parse-error branch closures (readQName EOF after ':', isXmlChar > 0x10ffff, parseEntity NDATA, parseAttlist NOTATION, non-svg root).
    yield 'xml-err-non-svg-root', b'<foo/>', CLEAR
    yield 'xml-err-qname-eof', b'<svg xmlns="http://www.w3.org/2000/svg"><a:', CLEAR
    yield 'xml-err-char-range', b'<svg xmlns="http://www.w3.org/2000/svg">&#x110000;</svg>', CLEAR
    yield 'xml-err-entity-ndata', b'<!DOCTYPE svg [<!ENTITY x SYSTEM "a" NDATAy>]><svg xmlns="http://www.w3.org/2000/svg"/>', CLEAR
    yield 'xml-err-attlist-notation', b'<!DOCTYPE svg [<!ATTLIST svg a NOTATION>]><svg xmlns="http://www.w3.org/2000/svg"/>', CLEAR

    yield 'blur-cap-wide', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="4100" height="1">'
        '<defs><filter id="b_dup" filterUnits="userSpaceOnUse" x="0" y="0" width="4100" height="1">'
        '<feGaussianBlur stdDeviation="1 1" edgeMode="duplicate"/></filter></defs>'
        '<rect width="4100" height="1" fill="lime" filter="url(#b_dup)"/></svg>'
    ), (4100, 1)
    yield 'blur-cap-tall', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="4100">'
        '<defs><filter id="b_dup2" filterUnits="userSpaceOnUse" x="0" y="0" width="1" height="4100">'
        '<feGaussianBlur stdDeviation="1 1" edgeMode="duplicate"/></filter></defs>'
        '<rect width="1" height="4100" fill="lime" filter="url(#b_dup2)"/></svg>'
    ), (1, 4100)

    # 18. Batch 15: Deterministic closure of ALL remaining uncovered lines & branches across F32/F64/LD/PR.
    # 18a. CutEdge swap (L10091-10093, F32), placedOn (L9921 & L9985, F32), cutStroke y-cull (L10389, F32), emitEdges (L28026, F32).
    yield 'cutedge-swap-f32', (
        '<path d="M -1000000 8.5 L 1000000 3.5 L 1000000 8.5 Z" fill="lime"/>'
        '<path d="M -1000000 0 C -1000000 2 -1000000 6 -1000000 8 L 8 8 L 8 0 Z" fill="lime"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'placedon-ey-imprecise-f32', (
        '<path d="M 4 -20000000 L 4 20000000 L 8 20000000 L 8 -20000000 Z" fill="lime"/>'
        '<path d="M 1e20 1e20 M -1000000 0 L 8 0 L 8 8 L -1000000 8 Z" fill="lime"/>'
        '<path d="M -1000000 4 L 8 4 M 0 -100000 C 2 -100000 4 -100000 6 -100000 M 0 100000 C 2 100000 4 100000 6 100000" '
        'fill="none" stroke="lime" stroke-width="2"/>'
        + RECT
    ), 'imprecise', ['--precision=float']

    # 18b. exactRest input & edge (L44226-44235, F32), exactCut count==0 (L43161, F32), exactState/exactLay linear (L42633/L42695, F32),
    # exactSweep taken[b] (L44059, F32), exactNearOrder y1==y1 & x1<x1 (L44610, F32).
    # Put RECT underneath (FIRST) so opaque occlusion culling never skips exactPass!
    er_parts = []
    for i in range(600):
        x0 = 0.500005 + i * 0.00000008
        j = (i * 197 + 11) % 600
        x1 = 0.500005 + j * 0.00000008
        w = 0.0000005
        er_parts.append(f'M {x0:.9f} 0.500001 L {x1:.9f} 0.500100 L {x1 + w:.9f} 0.500100 L {x0 + w:.9f} 0.500001 Z')
    for k in range(25):
        yy = 0.500002 + k * 0.000004
        er_parts.append(f'M 0.1 {yy:.6f} L 0.2 {yy:.6f} L 0.2 {yy + 0.000001:.6f} Z')
    for i in range(60):
        x0 = 0.10 + i * 0.0025
        er_parts.append(f'M {x0:.6f} 0.500001 L {x0 + 0.001:.6f} 0.500100 L {x0 + 0.0015:.6f} 0.500100 L {x0 + 0.0005:.6f} 0.500001 Z')
    er_d = ' '.join(er_parts)
    yield 'exact-rest-f32', (
        RECT
        + f'<path d="{er_d}" fill="lime"/>'
        '<path d="M 0 0 L 1 1 L 0 1 Z" fill="lime" opacity="0.5"/>'
        '<path d="M 0 0 L 1 0 L 1 1 Z" fill="lime" opacity="0.5"/>'
    ), GREEN, ['--precision=float']
    # exactCut count==0 (top-left sub-quad [0..0.5]^2 empty, bottom-right [0.5..1]^2 has >16 edges)
    # + exactSweep taken[b] (two >16-edge polys sharing vertices at (0.5,0.5))
    # + exactNearOrder (V-shape starting at (0.5,0.1) with same y1=0.9 and x1=0.2 < 0.8).
    br_teeth = ' '.join(f'M {0.55 + i * 0.02:.4f} 0.55 L {0.56 + i * 0.02:.4f} 0.95 L {0.57 + i * 0.02:.4f} 0.55 Z' for i in range(18))
    sw_poly1 = 'M 0.5 0.5 L 0.2 0.9 L 0.8 0.9 Z ' + ' '.join(f'M {0.1 + i * 0.04:.4f} 0.1 L {0.12 + i * 0.04:.4f} 0.5 L {0.14 + i * 0.04:.4f} 0.1 Z' for i in range(18))
    sw_poly2 = 'M 0.5 0.5 L 0.2 0.9 L 0.8 0.9 Z M 0.5 0.1 L 0.2 0.9 L 0.8 0.9 Z M 0.5 0.1 L 0.3 0.9 L 0.7 0.9 Z'
    yield 'exact-cut-sweep-order-f32', (
        RECT
        + f'<path d="{br_teeth}" fill="lime" opacity="0.5"/>'
        '<path d="M 0.55 0.55 L 0.95 0.95 L 0.55 0.95 Z" fill="lime" opacity="0.5"/>'
        f'<path d="{sw_poly1}" fill="lime" opacity="0.5"/>'
        f'<path d="{sw_poly2}" fill="lime" opacity="0.5"/>'
    ), GREEN, ['--precision=float']
    tiny_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    yield 'exact-linear-state-lay-f32', (
        RECT
        + f'<image x="0.5" y="0.5" width="7" height="7" href="{tiny_svg}" color-interpolation="linearRGB"/>'
        '<rect x="0.5" y="0.5" width="7" height="7" fill="lime" opacity="0.000001" color-interpolation="linearRGB"/>'
        '<path d="M 0 0 L 8 8 L 0 8 Z" fill="lime" opacity="0.5"/>'
        '<path d="M 0 0 L 8 0 L 8 8 Z" fill="lime" opacity="0.5"/>'
    ), GREEN, ['--precision=float']

    # 18c. spacedAxis (L48825 extent<=0, L48862 !isfinite(rel), L48881 b0>=extent) + invert wideDet==0 (L10524) + filterTurbulence singular (L49381, F64).
    yield 'spaced-axis-extent0-f32', (
        '<defs><filter id="f_se0" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood x="0" y="0" width="0" height="0" result="z"/>'
        '<feConvolveMatrix in="z" x="0" y="0" width="8" height="8" kernelUnitLength="2 2" order="1" kernelMatrix="1"/>'
        '</filter></defs><rect width="8" height="8" fill="lime" filter="url(#f_se0)"/>'
        + RECT
    ), GREEN, ['--precision=float']
    yield 'spaced-axis-nanrel-f32', (
        '<defs><filter id="f_snr" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix kernelUnitLength="3e38 3e38" order="3" targetX="0" targetY="0" edgeMode="wrap" '
        'kernelMatrix="1 0 0 0 0 0 0 0 0"/>'
        '</filter></defs><rect width="8" height="8" fill="lime" filter="url(#f_snr)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'spaced-axis-b0ge-f32', (
        '<defs><filter id="f_sb0" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feConvolveMatrix kernelUnitLength="1e-20 1" order="3" targetX="2" targetY="1" edgeMode="wrap" '
        'kernelMatrix="0 0 1 0 0 0 0 0 0"/>'
        '</filter></defs><rect width="8" height="8" fill="lime" filter="url(#f_sb0)"/>'
        + RECT
    ), 'imprecise', ['--precision=float']
    yield 'invert-widedet0-exact-f32', (
        '<defs><linearGradient id="gi_wd0" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="8" y2="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient></defs>'
        '<g transform="matrix(1.0000000298023224, 1, 1.0000000596046457, 1.0000000298023224, 0, 0)">'
        '<rect width="8" height="8" fill="url(#gi_wd0)"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'filter-turbulence-singular-f64', (
        '<defs><filter id="ft_s64" filterUnits="userSpaceOnUse" primitiveUnits="objectBoundingBox" x="0" y="0" width="8e37" height="8e37">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1"/></filter></defs>'
        '<g transform="scale(1e-37)"><rect width="1e-300" height="1e-300" fill="lime" filter="url(#ft_s64)"/></g>'
        + RECT
    ), GREEN, ['--precision=double']

    # 18d. ExactState / Precise closures (exactCollect live*2>64MB, exactNearest neginf & eventie, bigToDouble>2000,
    # rationalToDouble>4000, Exact::truncated scaledFalse, exactTruncated neg, constantFixed log2Series,
    # straightStored s[3]==0, bandCoordinate v<=-limit, exactStrip xa==xb, cutOf dot<=0).
    gc_segs = ' '.join(f'L {(i % 7) + 1} {((i * 3) % 7) + 1}' for i in range(200000))
    yield 'exact-collect-live64m-pr', (
        f'<g transform="rotate(1)"><path d="M 0 0 {gc_segs}" fill="lime"/></g>'
        f'<g transform="rotate(2)"><path d="M 0 0 {gc_segs}" fill="lime"/></g>'
        + RECT
    ), GREEN, ['--precision=precise']
    sc44 = ' '.join(['scale(16777216)'] * 44)
    sc90 = ' '.join(['scale(16777216)'] * 90)
    sc180 = ' '.join(['scale(16777216)'] * 180)
    yield 'exact-math-closures-pr', (
        '<defs>'
        f'<meshgradient id="em1" gradientUnits="userSpaceOnUse" x="-1" y="-1" gradientTransform="{sc44}"><meshrow><meshpatch>'
        '<stop path="l 2,0" stop-color="lime"/><stop path="l 0,2" stop-color="lime"/><stop path="l -2,0" stop-color="lime"/><stop path="l 0,-2" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
        '<meshgradient id="em2" gradientUnits="userSpaceOnUse" x="0" y="0"><meshrow><meshpatch>'
        '<stop path="l 9007199254740993,0" stop-color="lime"/><stop path="l 0,8" stop-color="lime"/><stop path="l -9007199254740993,0" stop-color="lime"/><stop path="l 0,-8" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
        '<meshgradient id="em_st" gradientUnits="userSpaceOnUse" x="0" y="0"><meshrow><meshpatch>'
        '<stop path="l 6103515625005177743e-23,0" stop-color="lime"/><stop path="l 0,8" stop-color="lime"/><stop path="l -6103515625005177743e-23,0" stop-color="lime"/><stop path="l 0,-8" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
        f'<meshgradient id="em3" gradientUnits="userSpaceOnUse" x="-1" y="-1" gradientTransform="translate(1, 0) {sc90}"><meshrow><meshpatch>'
        '<stop path="l 2,0" stop-color="lime"/><stop path="l 0,2" stop-color="lime"/><stop path="l -2,0" stop-color="lime"/><stop path="l 0,-2" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
        f'<meshgradient id="em4" gradientUnits="userSpaceOnUse" x="calc(-1 / 3 * 1px)" y="-1" gradientTransform="translate(1, 0) {sc180}"><meshrow><meshpatch>'
        '<stop path="l 2,0" stop-color="lime"/><stop path="l 0,2" stop-color="lime"/><stop path="l -2,0" stop-color="lime"/><stop path="l 0,-2" stop-color="lime"/>'
        '</meshpatch></meshrow></meshgradient>'
        '<pattern id="pat_sv" patternUnits="userSpaceOnUse" width="4" height="4"><rect width="4" height="4" fill="lime"/></pattern>'
        '<filter id="em_tr1" filterUnits="userSpaceOnUse" x="2560000000" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="1 1" numOctaves="1"/></filter>'
        '<filter id="em_tr2" filterUnits="userSpaceOnUse" x="-2560000000" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="calc(sin(1)) 1" numOctaves="1"/></filter>'
        '<filter id="em_ss0" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence x="2" y="2" width="4" height="4" baseFrequency="0.1" numOctaves="1" result="t"/>'
        '<feConvolveMatrix in="t" x="0" y="0" width="8" height="8" order="1" kernelMatrix="1" preserveAlpha="true"/>'
        '</filter>'
        '</defs>'
        + RECT
        + '<rect x="0" y="0" width="2" height="4" fill="url(#em1)" opacity="0.5"/>'
        '<rect x="2" y="0" width="2" height="4" fill="url(#em2)" opacity="0.5"/>'
        '<rect x="4" y="0" width="2" height="4" fill="url(#em_st)" opacity="0.5"/>'
        '<rect x="6" y="0" width="2" height="4" fill="url(#em3)" opacity="0.5"/>'
        '<rect x="0" y="4" width="2" height="4" fill="url(#em4)" opacity="0.5"/>'
        '<g transform="translate(1, 0)"><rect width="4" height="4" fill="url(#pat_sv)" opacity="0.5"/></g>'
        '<g transform="translate(1.00000000000000000001, 0)"><rect width="4" height="4" fill="url(#pat_sv)" opacity="0.5"/></g>'
        '<g transform="translate(-2560000000, 0) translate(0.5, 0) translate(-1e-60, 0)" opacity="0.5"><rect x="2560000000" y="0" width="8" height="8" fill="lime" filter="url(#em_tr1)"/></g>'
        '<g transform="translate(2560000000, 0)" opacity="0.5"><rect x="-2560000000" y="0" width="8" height="8" fill="lime" filter="url(#em_tr2)"/></g>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#em_ss0)"/>'
        '<path d="M -2e9 0 L -3e9 2 L 8 2 L 8 0 Z" fill="lime" opacity="0.5"/>'
        '<path d="M 2e9 0.2 L 3e9 0.2 L 3e9 1.8 L 2e9 1.8 Z M 0 0 L 1 1 L 0 1 Z" fill="lime" opacity="0.5"/>'
        '<path d="M 0 0 L 1 0 L 1 1 Z" fill="lime" opacity="0.5"/>'
        '<g transform="scale(0.002)"><path d="M 0 0 C 100 1 100 -1 0 0" fill="none" stroke="lime" stroke-width="500"/></g>'
        '<g transform="scale(0.005)"><path d="M 0 0 C 100 1 100 -1 0 0" fill="none" stroke="lime" stroke-width="200"/></g>'
        '<path d="M 0 0 C 2 0 0 0 2 0" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1 0 1 10" stroke-linecap="round"/>'
    ), (8, 8), ['--precision=precise']
    yield 'exact-log2series-unstable-pr', (
        '<rect x="calc(exp(pow(10, 100)) * 1em)" width="8" height="8" fill="lime"/>'
    ), 'unstable', ['--precision=precise']

    # 18e. F64 closures (NO trailing opaque RECT so rasterization/filters/exactCount/straightRead are never occluded!).
    ec_tris = ''.join(f'<path d="M 0 0 L 8 {0.01 + i * 0.025:.3f} L 0 8 Z" fill="lime" opacity="0.5"/>' for i in range(260))
    d42 = '2.0000000000000000000000000000000000000001'
    yield 'f64-batch15-closures', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>'
        '@import url("unclosed\n);'
        'g:first-child { fill: lime; }'
        '.ca1 { background: conic-gradient(lime calc(bad), lime); }'
        '.ca2 { background: conic-gradient(lime calc(10px), lime); }'
        '.ca3 { background: conic-gradient(lime calc(0), lime); }'
        '</style>'
        '<defs>'
        '<linearGradient id="lg64_3d" style="transform: perspective(100px) rotateX(45deg)"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<filter id="f64_id" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset/></filter>'
        '<filter id="f64_c26" filterUnits="userSpaceOnUse" x="2" y="2" width="4" height="4"><feOffset/></filter>'
        '<clipPath id="cp64"><rect x="1" y="1" width="6" height="6"/></clipPath>'
        '<filter id="f64_ib" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" color-interpolation-filters="linearRGB" result="lin"/>'
        '<feBlend in="lin" in2="lin" color-interpolation-filters="sRGB" result="b1"/>'
        '<feBlend in="lin" in2="b1" color-interpolation-filters="sRGB"/>'
        '</filter>'
        '<filter id="f64_sr1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" result="a"/><feFlood flood-color="lime" result="b"/>'
        '<feDisplacementMap in="a" in2="b" scale="1"/></filter>'
        '<filter id="f64_sr2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" result="a"/><feFlood flood-color="lime" result="b"/>'
        '<feConvolveMatrix in="b" order="1" kernelMatrix="1" preserveAlpha="true"/></filter>'
        '<filter id="f64_sr3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" result="a"/>'
        '<feConvolveMatrix in="a" order="1" kernelMatrix="1"/></filter>'
        '<filter id="f64_sr4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feFlood flood-color="lime" result="a"/>'
        '<feConvolveMatrix in="a" order="1" kernelMatrix="1" preserveAlpha="false"/></filter>'
        '<g id="u64_g"><rect width="4" height="4" fill="lime"/></g>'
        '</defs>'
        + RECT
        + '<rect class="ca1 ca2 ca3" width="8" height="8" opacity="calc(50% / 1%)" fill="lime"/>'
        '<rect width="8" height="8" fill="url(#lg64_3d)" opacity="0.5"/>'
        '<use href="#u64_g" filter="url(#f64_id)" opacity="0.5"/>'
        # straightCubic (lined == 0 via 42-digit coordinate > i128!)
        f'<path d="M {d42} 2 C 0 2 4 2 6 2" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 2 C 4 2 8 2 6 2" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 2 C 5 2 3 2 6 2" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 2 C {d42} 2 4 2.0000000000001 6 2" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 2 C 0 2.0000000000001 4 2.0000000000001 6 2" fill="none" stroke="lime" stroke-width="2"/>'
        # addArcsJoin::reach way>=0 (symmetric equal-distance circle-circle & circle-line turns, both CCW & CW!)
        '<path d="M 1 1 Q 4 0 7 4 Q 4 8 1 7" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 7 Q 4 8 7 4 Q 4 0 1 1" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 4 A 2 2 0 0 1 5 4 A 2 2 0 0 1 1 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 4 A 2 2 0 0 0 5 4 A 2 2 0 0 0 1 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 4 A 2 2 0 0 0 4 1 A 2 2 0 0 0 7 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 4 A 2 2 0 0 1 4 7 A 2 2 0 0 1 7 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        # rasterizeUnion yb>ya False
        '<g filter="url(#f64_id)" opacity="0.5">'
        '<path d="M 0 0 L 4 0 L 4 4 L 0 4 Z M 0 0 L 0 4 L 4 4 L 4 0 Z M 0 20 L 4 20 L 4 24 L 0 24 Z" fill="lime"/>'
        '</g>'
        # exactCount x<b.x0 & y<b.y0 (filter box [2..6] with inner clip at [1..7] & opacity group, NOT occluded!)
        '<g filter="url(#f64_c26)" opacity="0.5"><g opacity="0.5"><g clip-path="url(#cp64)"><path d="M 0 0 L 8 8 L 0 8 Z" fill="lime"/></g></g></g>'
        f'<g>{ec_tris}</g>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f64_ib)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f64_sr1)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f64_sr2)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f64_sr3)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f64_sr4)"/>'
        '</svg>'
    ), GREEN, ['--precision=double']
    yield 'lattice-cell-inf-f64', (
        '<defs><filter id="f64_lat" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="1e308 1e308" numOctaves="2"/></filter></defs>'
        '<rect width="8" height="8" fill="lime" filter="url(#f64_lat)"/>'
    ), 'imprecise', ['--precision=double']

    # 18f. F32 CSS gradient stops (RECT FIRST so mask-image is never occluded; pure color(srgb) missing channels!).
    yield 'css-stops-batch15-f32', (
        RECT
        + '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb none 0.2 0.3) 20%, color(srgb none 0.5 0.6) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb 0.2 none 0.3) 20%, color(srgb 0.5 none 0.6) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb 0.2 0.3 none) 20%, color(srgb 0.5 0.6 none) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb 0.5 none 0.3) 20%, color(srgb 0.5 0.8 0.3) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb 0.5 0.2 none) 20%, color(srgb 0.5 0.2 0.9) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: repeating-linear-gradient(color(srgb none 0.5 0.5) 20%, color(srgb 0.8 0.5 0.5) 50%, color(srgb none 0.5 0.5) 80%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: linear-gradient(color(srgb 0.8 0.5 0.5) 20%, color(srgb none 0.5 0.5) 100%)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: radial-gradient(circle 0px at 4px 4px, color(srgb 0.8 0.5 0.5) 0px, color(srgb none 0.5 0.5) -1px)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: radial-gradient(circle 0px at 4px 4px, color(srgb 0.8 0.5 0.5) 0px, color(srgb none 0.5 0.5) 10px)"/>'
    ), GREEN, ['--precision=float']

    # 18g. F32 curves, strokes, dashes, arcs-joins, turnPoints, cubicExtremes, strokeRange, strokePolyline, lengthParameter.
    yield 'curves-strokes-batch15-f32', (
        '<defs><marker id="m15" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="lime"/></marker>'
        '<filter id="f15_sg"><feOffset/></filter></defs>'
        + RECT
        # turnsBackDecimals 42-digit y (> i128!)
        + f'<path d="M 0 0 L 1 {d42} L 2 0" fill="none" stroke="lime" stroke-width="2"/>'
        # shapeFrom shapeOwn(x)=true, shapeOwn(y)=false
        '<rect x="0" y="1em" width="4" height="4" fill="lime"/>'
        # shapeWord comma inside clip-path polygon/inset
        '<rect width="8" height="8" fill="lime" style="clip-path: polygon(0px, 0px, 8px, 0px, 8px, 8px, 0px, 8px)"/>'
        '<rect width="8" height="8" fill="lime" style="clip-path: inset(0px, 0px, 0px, 0px)"/>'
        # turnPoints: qa==0 && qb!=0 (lined==0 via 42-digit!), la==0, back[1] in (0,1)
        f'<path d="M {d42} 2 C 4 2 6 2 8 5" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 4 C 8 4 0 4 6 4" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M 4 {d42} C 4 8 4 0 4 6" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M 0 0 C 2 2.0000001 4 4 6 5.9999997" fill="none" stroke="lime" stroke-width="2"/>'
        '<path d="M 0 0 C 2 2 4 4 6 6" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M {d42} 4 C 1.5 3.500001 1.25 3.25 2.25 4.25" fill="none" stroke="lime" stroke-width="2"/>'
        f'<path d="M 4.0000000000000000000000000000000000000001 4 C 3.5 3.500001 3.25 3.25 4.25 4.25" fill="none" stroke="lime" stroke-width="2"/>'
        # strokeRange tb<=ta && length==0 + lengthParameter speed==0 (inflection cusp at t=0.5, arc-length=1.0!)
        '<path d="M 0 0 C 2 0 0 0 2 0" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1 0 1 10" stroke-linecap="round"/>'
        '<path d="M 0 0 C 6 4 2 4 4 0" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="3.5 1 4 1"/>'
        '<path d="M 0 0 C 6 4 2 4 4 0" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="3.8 1 4.2 1"/>'
        '<g transform="scale(0.01)"><path d="M 0 0 C 600 400 200 400 400 0" fill="none" stroke="lime" stroke-width="200" stroke-dasharray="350 10"/></g>'
        # strokePolyline::turn PointSmooth cross==0 && dot<0 + backOut && closingKind==PointSmooth (exact n==2 scales!)
        '<g transform="scale(0.002)"><path d="M 0 0 C 100 1 100 -1 0 0" fill="none" stroke="lime" stroke-width="500"/></g>'
        '<g transform="scale(0.005)"><path d="M 0 0 C 100 1 100 -1 0 0" fill="none" stroke="lime" stroke-width="200"/></g>'
        '<g transform="scale(0.025)"><path d="M 1 1 L 7 1 C 0 2 0 0 1 1 Z" fill="none" stroke="lime" stroke-width="80"/></g>'
        '<g transform="scale(0.05)"><path d="M 1 1 L 7 1 C 0 2 0 0 1 1 Z" fill="none" stroke="lime" stroke-width="40"/></g>'
        # dashPolyline closed >maxDashes
        '<path d="M 1 1 L 7 1 L 7 7 Z" fill="none" stroke="lime" stroke-width="1" stroke-dasharray="1e-6"/>'
        # markerVertices !closed && !steps (polygon with marker!)
        '<polygon points="1,1 7,1 4,7" fill="none" stroke="lime" stroke-width="2" marker-start="url(#m15)" marker-end="url(#m15)"/>'
        # lowerShape !boxValid(box) on non-scaling-stroke (single MoveTo!) + strokeGrowth JoinArcs (objectBoundingBox filter!)
        '<path d="M 4 4" vector-effect="non-scaling-stroke" stroke="lime" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M 1 1 L 7 1 L 4 7 Z" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" filter="url(#f15_sg)"/>'
        # addArcsJoin geometries (hairpin, enclosing, apart, circle+line, phi>pi miterlimit clipping)
        '<path d="M 1 4 L 7 4 L 1 4" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<path d="M 1 2 A 3 3 0 0 1 4 5 A 1 1 0 0 0 2 5" fill="none" stroke="lime" stroke-width="3" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
        '<path d="M 1 2 A 1 1 0 0 1 3 2 A 1 1 0 0 1 5 2" fill="none" stroke="lime" stroke-width="6" stroke-linejoin="arcs"/>'
        '<path d="M 1 2 A 3 3 0 0 1 4 5 A 3 3 0 0 1 1 2" fill="none" stroke="lime" stroke-width="6" stroke-linejoin="arcs"/>'
        '<path d="M 1 4 A 2 2 0 0 1 5 4 L 5 8" fill="none" stroke="lime" stroke-width="6" stroke-linejoin="arcs"/>'
    ), GREEN, ['--precision=float']
    yield 'arcs-join-chord0-f32', (
        '<g transform="translate(-1e8, 0)"><path d="M 100000000 4 A 1000 1000 0 0 1 100000004 4 A 1000 1000 0 0 1 100000000 4" '
        'fill="none" stroke="lime" stroke-width="1e-3" stroke-linejoin="arcs"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'arcs-join-seam0-f32', (
        '<path d="M 4 1 C 6 1 7 2 7 4 C 7 6 6 7 4 7 C 2 7 1 6 1 4 C 1 2 2 1 4 1 Z" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" stroke-dasharray="100 1"/>'
    ), 'imprecise', ['--precision=float']
    yield 'dash-closed-maxoutline-f32', (
        '<path d="M 1 1 L 7 1 L 7 7 Z" fill="none" stroke="lime" stroke-width="200" stroke-linecap="round" stroke-dasharray="0.0001"/>'
    ), 'imprecise', ['--precision=float']
    yield 'arcs-join-sharp4-f32', (
        '<path d="M 1 4 C 2 1 6 1 7 4 L 1 4" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
    ), 'imprecise', ['--precision=float']
    yield 'arcs-join-sharp1-f32', (
        '<path d="M 1 4 C 3 3.9 5 3.9 7 4 C 5 4.1 3 4.1 1 4" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
    ), 'imprecise', ['--precision=float']
    yield 'arcs-join-sharp2-f32', (
        '<path d="M 1 1 C 4 0.5 6 2 7 4 C 6 2.2 4 1.5 1 3" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
    ), 'imprecise', ['--precision=float']
    yield 'arcs-join-sharp3-f32', (
        '<path d="M 1 4 C 2 3.9 3 3.9 4 4 C 4.5 1 6.5 1 7 4" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1.01"/>'
    ), 'imprecise', ['--precision=float']
    # cubicExtremes a!=0 && sa==0 and c!=0 && sc==0 (p2 = 2*p1 so b == 0 exactly and does NOT short-circuit!)
    yield 'cubic-extremes-sa0-f32', (
        '<defs><linearGradient id="ce_g1"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient></defs>'
        '<path d="M 0 0 C 1e37 0 1e37 8 1e-38 8" fill="url(#ce_g1)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'cubic-extremes-sc0-f32', (
        '<defs><linearGradient id="ce_g2"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient></defs>'
        '<path d="M 0 0 C 1e-38 0 2e-38 8 1e37 8" fill="url(#ce_g2)"/>'
    ), 'imprecise', ['--precision=float']
    # addArcsJoin L24318 (imprecise)
    yield 'arcs-join-imprecise-f32', (
        '<g transform="scale(0.0001)"><path d="M 10000 10000 C 20000 10000 30000 20000 40000 40000 L 10000 40000" '
        'fill="none" stroke="lime" stroke-width="10000" stroke-linejoin="arcs"/></g>'
    ), 'imprecise', ['--precision=float']

    # 18h. F32 misc (RECT FIRST so nothing is occluded!).
    vb0_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    yield 'misc-batch15-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>g:first-child { fill: lime; x: 1px; } :lang(fr) { fill: red; }</style>'
        '<defs>'
        '<pattern id="p15_e" patternUnits="userSpaceOnUse" width="4" height="4" overflow="visible"><g/></pattern>'
        '<linearGradient id="g15_off" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="8" y2="0" gradientTransform="translate(10000000, 0)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<meshgradient id="m15_z" type="bicubic" gradientUnits="userSpaceOnUse" x="0" y="0"><meshrow>'
        '<meshpatch><stop path="l 0,0" stop-color="lime"/><stop path="l 0,8" stop-color="lime"/><stop path="l 0,0" stop-color="lime"/><stop path="l 0,-8" stop-color="lime"/></meshpatch>'
        '<meshpatch><stop path="l 8,0" stop-color="lime"/><stop path="l 0,8" stop-color="lime"/><stop path="l -8,0" stop-color="lime"/></meshpatch>'
        '</meshrow></meshgradient>'
        '<marker id="mk15_t" markerWidth="2" markerHeight="2"><rect transform="rotate(5)" width="2" height="2" fill="lime"/></marker>'
        '<g id="u15_leaf"><rect width="4" height="4" fill="lime"/></g>'
        '<g id="u15_c150">' + '<g>' * 140 + '<use href="#u15_leaf"/>' + '</g>' * 140 + '</g>'
        '<g id="u15_mk"><path d="M 1 1 L 7 1" stroke="lime" stroke-width="2" marker-start="url(#mk15_t)"/></g>'
        '<g id="u15_sh"><rect style="x: inherit" width="4" height="4" fill="lime"/></g>'
        '<filter id="f15_obb"><feOffset/></filter>'
        '<filter id="f15_disp" filterUnits="userSpaceOnUse" primitiveUnits="objectBoundingBox" x="0" y="0" width="8" height="8">'
        '<feDisplacementMap scale="1e-10"/></filter>'
        '<filter id="f15_lat" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="1e38 1e38" stitchTiles="stitch" numOctaves="1"/></filter>'
        '<mask id="mk15"><path d="M 0 0 L 8 8 L 0 8 Z" fill="white"/></mask>'
        '</defs>'
        + RECT
        + '<rect width="8" height="8" fill="url(#p15_e)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#g15_off)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#m15_z)" opacity="0.5"/>'
        # childExtent + transformAnchor (instance != null && instance[child] == null via marker inside <use>!)
        '<use href="#u15_mk" filter="url(#f15_obb)" opacity="0.5"/>'
        # shapeOwn l.instance && l.instance[source->index]
        '<use href="#u15_sh" opacity="0.5"/>'
        # borderMaskLayer: span[0]==0, span[1]==0
        f'<line x1="4" y1="0" x2="4" y2="8" stroke="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 2; mask-border-width: 2px"/>'
        f'<line x1="0" y1="4" x2="8" y2="4" stroke="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 2; mask-border-width: 2px"/>'
        # instanceStyles >256 hops (140 + 140 = 280 hops through geometryParent, XML depth < 150!)
        + '<g>' * 140 + '<use href="#u15_c150"/>' + '</g>' * 140
        # isAuto (objectBoundingBox filter forces elementExtent on <image> with bad & -5 sides!)
        + f'<g filter="url(#f15_obb)" opacity="0.5"><image width="bad" height="-5" href="{tiny_svg}"/><image width="8" height="-5" href="{tiny_svg}"/></g>'
        # imageRect autoWidth && source.width<=0 && source.hasViewBox==true
        f'<image href="{vb0_svg}"/>'
        # lowerOnLayer count<3 (w=0 on 2 corners, w>0 on 2 corners) & !isfinite(rawScale)
        '<rect x="0" y="0" width="8" height="8" fill="lime" opacity="0.5" style="transform: matrix3d(1,0,0,1, 0,1,0,0, 0,0,1,0, 0,0,0,0)"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" opacity="0.5" style="transform: matrix3d(1e30,0,0,0, 0,1e30,0,0, 0,0,1,0, 0,0,0,1e-20)"/>'
        # filterDisplacement sx==0 && sy!=0 (NOT occluded!)
        '<rect width="1e-35" height="8" fill="lime" opacity="0.5" filter="url(#f15_disp)"/>'
        # latticeCells NaN (tileX=0 * fx=+inf = NaN, NOT occluded!)
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f15_lat)"/>'
        # maskBuffer >= 255 comma-separated masks (NOT occluded!)
        '<rect width="8" height="8" fill="lime" style="mask-image: ' + ', '.join(['url(#mk15)'] * 260) + '"/>'
        # centreBetween last < 0 (aliased edge at y=-0.5 with error > 0, NOT occluded!)
        '<g transform="translate(0, 1000) translate(0, -1000.5)">'
        '<path shape-rendering="crispEdges" d="M 0 0 L 8 0 L 8 8 L 0 8 Z" fill="lime" opacity="0.5"/></g>'
        '</svg>'
    ), (8, 8), ['--precision=float']
    # Separate F32 tests that set imprecise=true or need specific root <svg> attributes:
    yield 'radial-surface-middle-false-f32', (
        '<defs><radialGradient id="rg15_1" gradientUnits="objectBoundingBox" cx="0.5" cy="0.5" r="0.5">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient></defs>'
        '<rect width="10000000" height="8" fill="url(#rg15_1)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'radial-surface-middle-worse-f32', (
        '<defs><radialGradient id="rg15_2" gradientUnits="userSpaceOnUse" cx="0" cy="0" fx="0" fy="0" r="1e8" '
        'gradientTransform="translate(4, 4) scale(1e7, 1e-7)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient></defs>'
        '<rect width="8" height="8" fill="url(#rg15_2)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'radial-disc-inf-f32', (
        '<defs><radialGradient id="rg15_inf" gradientUnits="userSpaceOnUse" cx="4" cy="0" fx="-1e-38" fy="0" r="4" fr="0" '
        'gradientTransform="translate(0.5, 4.5)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="blue"/></radialGradient></defs>'
        '<rect width="8" height="8" fill="url(#rg15_inf)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'radial-stops-off-sq0-f32', (
        '<defs><radialGradient id="rg15_sq0" gradientUnits="userSpaceOnUse" cx="4" cy="4" r="1" gradientTransform="scale(1e38, 1)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></radialGradient></defs>'
        '<rect width="8" height="8" fill="url(#rg15_sq0)"/>'
    ), 'imprecise', ['--precision=float']
    big_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800"><rect width="800" height="800" fill="lime"/></svg>'
    ).decode()
    yield 'border-mask-scale0-f32', (
        f'<rect width="8" height="8" fill="lime" style="mask-border-source: url({big_svg}); mask-border-slice: 800; mask-border-width: 1e-43px"/>'
    ), 'imprecise', ['--precision=float']
    yield 'border-mask-scaleinf-f32', (
        f'<g transform="scale(1e-29)"><rect width="1e30" height="1e30" fill="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 1e-15; mask-border-width: 1e30px"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'draw-image-boxw0-f32', (
        f'<g transform="translate(-10000000, 0)"><image x="10000000" y="0" width="0.01" height="8" href="{tiny_svg}"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'composite-layer-shift-f32', (
        '<defs><filter id="f15_cl" filterUnits="userSpaceOnUse" x="-20000004" y="0" width="16" height="8"><feOffset/></filter></defs>'
        + RECT
        + '<g transform="translate(20000000, 0)" filter="url(#f15_cl)" opacity="0.5"><rect x="-20000000" y="0" width="8" height="8" fill="lime"/></g>'
    ), GREEN, ['--precision=float']
    yield 'viewport-extent-root0-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" overflow="visible">'
        '<defs><filter id="f15_vp" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8"><feOffset/></filter></defs>'
        + RECT
        + '<g filter="url(#f15_vp)" opacity="0.5">'
        '<svg><rect width="8" height="8" fill="lime"/></svg>'
        '<svg viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
        '<svg width="8" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
        '<svg height="8" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></svg>'
        '</g>'
        # strokePath style.dashCount > 0 && period == 0 (via 1% dash on 0x0 root viewport!)
        '<path d="M 1 1 L 7 1" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1%" stroke-linecap="round"/>'
        '</svg>'
    ), GREEN, ['--precision=float']
    yield 'root-preserve3d-clip-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" style="transform-style: preserve-3d; overflow: clip">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'explicit-side-bad-zoom-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="bad" height="-5" style="zoom: 2">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']
    yield 'explicit-side-neg-zoom-f32', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="-5" height="bad" style="zoom: 2">'
        + RECT + '</svg>'
    ), GREEN, ['--precision=float']

    # 19. Batch 17: close all remaining per-instantiation and singleton coverage branches.
    yield 'misc-batch15-work-limit-f32', (
        '<defs><pattern id="p17_w" patternUnits="userSpaceOnUse" width="0.0005" height="0.0005" overflow="visible">'
        '<rect width="1" height="1" fill="lime"/></pattern></defs>'
        + RECT
        + '<rect width="8" height="8" fill="url(#p17_w)" opacity="0.5"/>'
    ), (8, 8), ['--precision=float']

    # 19a. Exact / Precise mode: truncated (L2727), ldexp overflow both ways (L5929),
    # straightStored alpha==0 (L9364), sameValues<Exact> (L28322), bandCoordinate (L38750), exactStrip (L42323).
    yield 'exact-truncated-p-false-pr', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<defs><filter id="f17_bg" filterUnits="objectBoundingBox" x="0" y="0" width="1" height="1">'
        '<feOffset in="BackgroundImage"/></filter></defs>'
        '<g style="isolation: isolate">' + RECT
        + '<g transform="matrix(1, 0, 1e40, 1, 0, 0)" filter="url(#f17_bg)">'
        '<rect x="0" y="0" width="8" height="2e-40" fill="lime"/></g>'
        '</g></svg>'
    ), (8, 8), ['--precision=precise']
    s_neg_ld = ' '.join(['scale(1, 1e-100000000)'] * 21 + ['scale(1, 1e-47483647)'])
    yield 'exact-ldexp-gt-pr', (
        f'<defs><linearGradient id="g17_gt" gradientUnits="userSpaceOnUse" gradientTransform="matrix(4, 4, 1, 0, 0, 0) {s_neg_ld}">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="red"/></linearGradient></defs>'
        '<rect width="8" height="8" fill="url(#g17_gt)"/>'
    ), 'unstable', ['--precision=precise']
    yield 'exact-ldexp-lt-pr', (
        f'<defs><linearGradient id="g17_lt" gradientUnits="userSpaceOnUse" gradientTransform="matrix(1, 0.5, 1, 0, 0, 0) {s_neg_ld}">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="red"/></linearGradient></defs>'
        '<rect width="8" height="8" fill="url(#g17_lt)"/>'
    ), 'unstable', ['--precision=precise']
    yield 'exact-straight-same-band-strip-pr', (
        '<defs>'
        '<filter id="f17_st" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence x="0" y="0" width="2" height="2" baseFrequency="0.2" numOctaves="1" result="t"/>'
        '<feComponentTransfer in="t" x="0" y="0" width="8" height="8"><feFuncR type="identity"/></feComponentTransfer>'
        '</filter>'
        '<pattern id="p17_sv" patternUnits="userSpaceOnUse" width="4" height="4"><rect width="4" height="4" fill="lime"/></pattern>'
        '</defs>'
        + RECT
        + '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_st)"/>'
        '<svg width="4" height="4"><rect width="4" height="4" fill="url(#p17_sv)" opacity="0.5"/></svg>'
        '<svg width="calc(4px + 1px / 1000000000000000000)" height="4"><rect width="4" height="4" fill="url(#p17_sv)" opacity="0.5"/></svg>'
        '<g transform="scale(1e20, 1)"><path d="M -1e20 0.5 L -2e20 2.5 L 4e-20 2.5 L 4e-20 0.5 Z" fill="red" opacity="0.5"/></g>'
        '<g transform="scale(1e20, 1)"><path d="M 1e20 0.5 L 2e20 0.5 L 2e20 2.5 L 1e20 2.5 Z M 0 0 L 1e-20 1 L 0 1 Z" fill="blue" opacity="0.5"/></g>'
        '<path d="M 0 0 L 1 0 L 1 1 Z" fill="lime" opacity="0.5"/>'
    ), (8, 8), ['--precision=precise']

    # 19b. LongDouble: countCrossings comparator ties (L38645 both branches).
    sc17_parts = []
    for i in range(2200):
        x0 = 0.05 + (i / 2200.0) * 7.896
        x1 = 0.05 + (((i * 1009 + 17) % 2200) / 2200.0) * 7.896
        sc17_parts.append(f'M {x0:.4f} 0 L {x0 + 0.001:.4f} 0 L {x1 + 0.001:.4f} 0.4 L {x1 + 0.001:.4f} 1 L {x1:.4f} 1 L {x1:.4f} 0.4 Z')
    ties17 = [
        'M -2 0 L -2 1 L 11 1 L 11 0 Z M -1 1 L -1 0 L 10 0 L 10 1 Z'
        for _ in range(50)
    ]
    yield 'count-crossings-ties-ld', (
        RECT + f'<path d="{" ".join(sc17_parts + ties17)}" fill="red" opacity="0.5"/>'
    ), (8, 8), ['--precision=long-double']

    # 19c. Float64: addArcsJoin::reach (L24345), viewportExtent (L30281/296/298/299),
    # filterInputBuffer cached (L46072), straightRead (L50231..50238), latticeCell nonfin (L49177).
    yield 'f64-reach-viewport-filter-straight', (
        '<defs>'
        '<filter id="f17_obb64"><feOffset/></filter>'
        '<symbol id="sy17_ref" refX="1" refY="1" viewBox="0 0 8 8"><rect width="8" height="8" fill="lime"/></symbol>'
        '<filter id="f17_cache" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.2" numOctaves="1" result="a"/>'
        '<feBlend in="a" in2="a" color-interpolation-filters="sRGB"/></filter>'
        '<filter id="f17_sr1" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" result="a"/><feFlood flood-color="lime" result="b"/>'
        '<feDisplacementMap in="a" in2="b" scale="1"/></filter>'
        '<filter id="f17_sr2" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" result="a"/><feFlood flood-color="lime" result="b"/>'
        '<feConvolveMatrix in="b" result="c" order="1" kernelMatrix="1" preserveAlpha="true"/>'
        '<feBlend in="a" in2="c"/></filter>'
        '<filter id="f17_sr3" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" result="a"/>'
        '<feConvolveMatrix in="a" order="1" kernelMatrix="1"/></filter>'
        '<filter id="f17_sr4" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="0.1" numOctaves="1" result="a"/>'
        '<feConvolveMatrix in="a" order="1" kernelMatrix="1" preserveAlpha="false"/></filter>'
        '</defs>'
        + RECT
        + '<path d="M 1 7 A 3 3 0 0 1 4 4 L 1 4.0000000001" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        '<g filter="url(#f17_obb64)" opacity="0.5">'
        '<svg viewBox="0 0 8 0"><rect width="8" height="8" fill="lime"/></svg>'
        '<use href="#sy17_ref" width="8" height="8"/>'
        '</g>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_cache)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_sr1)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_sr2)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_sr3)"/>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_sr4)"/>'
    ), (8, 8), ['--precision=double']
    s_dn8 = ' '.join(['scale(1e-35)'] * 8)
    s_up8 = ' '.join(['scale(1e35)'] * 8)
    yield 'lattice-cell-nonfin-f64', (
        '<defs><filter id="f17_lc64" filterUnits="objectBoundingBox" x="0" y="0" width="1" height="1">'
        '<feTurbulence baseFrequency="3e38" numOctaves="1"/></filter></defs>'
        f'<g transform="{s_dn8}" filter="url(#f17_lc64)"><g transform="{s_up8}"><rect width="8" height="8" fill="lime"/></g></g>'
    ), 'imprecise', ['--precision=double']

    # 19d. Float32 rc=0 tests: straightCubic, turnPoints, addArcsJoin ok, strokePolyline (L24818, L25082),
    # strokePath period==0 (L25763), meshSlopes (L29461), childExtent (L30242), strokeGrowth (L30328),
    # borderMaskLayer span<=0 (L32183, L32193), instanceStyles hops==256 (L32965), markerVertices (L33205),
    # imageRect hasViewBox (L35390), lowerOnLayer count<3 (L36316), polygonPlane large<=0 (L36616),
    # exactCount all 4 bounds (L42180), exactCut fallthrough (L43159), exactSweep (L44061),
    # exactRest (L44228, L44235), maskBuffer >=255 (L45640), filterDisplacement (L49588), compositeLayer (L50746).
    vb_uf_svg = 'data:image/svg+xml;base64,' + base64.b64encode(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="1e-30" viewBox="0 0 1e20 1"><rect width="8" height="8" fill="lime"/></svg>'
    ).decode()
    yield 'f32-curves-strokes-rc0', (
        '<defs><marker id="mk17" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="lime"/></marker></defs>'
        + RECT
        # straightCubic: off1==0 && off2!=0, start0==0, end0==0, along1<0, along2>length
        + '<path d="M 0 2 C 0 2 3 2.000001 6 2" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 0 2 C 3 2.000001 6 2 6 2" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 2 2 C 0 2 4 2 6 2" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 2 2 C 4 2 8 2 6 2" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        # turnPoints: qa==0 && qb!=0, axis_x & axis_y & near&&axis, la==0, back[1] in (0,1)
        '<path d="M 0 0 C 1 0 2 0 3 1" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 0 2 C 2 2 1 2 3 2 M 2 0 C 2 2 2 1 2 3" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 1 1 C 1 1 3 3 2 2" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        '<path d="M 4 4 C 3.75 3.75 3.5 3.5 4.25 4.25" fill="none" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        # addArcsJoin L24321 ok (slack*magnitude*1e4*scale <= positionTolerance)
        '<path d="M 0 0.001 A 0.001 0.001 0 0 1 0.001 0 L 0 0" fill="none" stroke="lime" stroke-width="0.0005" stroke-linejoin="arcs"/>'
        # strokePolyline L24818 dot<=0 & L25082 cross==0 && dot<0 in PointSmooth
        '<g transform="translate(0, 4)"><path d="M 0 0 C 4 0.5 4 -0.5 0 0" fill="none" stroke="lime" stroke-width="0.01"/></g>'
        '<g transform="translate(1, 4)"><path d="M 0 -0.0087890625 C 0.4 0.0126953125 0.4 -0.0126953125 0 0.0087890625" fill="none" stroke="lime" stroke-width="0.0001"/></g>'
        # strokePath L25763 period==0 & markerVertices L33205 !closed && !steps & strokeGrowth L30328 JoinArcs
        '<path d="M 2 2 L 2 2" pathLength="10" fill="none" stroke="lime" stroke-width="2" stroke-linecap="round" stroke-dasharray="1 1"/>'
        '<path d="M 1 1 L 5 1 L 5 5 Z" fill="none" stroke="lime" stroke-width="2" marker-start="url(#mk17)" vector-effect="non-scaling-stroke"/>'
        '<path d="M 1 1 L 7 1 L 4 7" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs" style="transform-box: stroke-box; transform-origin: 50% 50%; transform: rotate(1deg)"/>'
    ), 'imprecise', ['--precision=float']

    yield 'f32-misc-rc0', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<style>g:first-child { fill: lime; } :lang(fr) { fill: red; }</style>'
        '<defs>'
        '<meshgradient id="m17_z" type="bicubic" gradientUnits="userSpaceOnUse" x="0" y="0"><meshrow>'
        '<meshpatch><stop path="l 0,0" stop-color="lime"/><stop path="l 0,8" stop-color="lime"/><stop path="l 0,0" stop-color="lime"/><stop path="l 0,-8" stop-color="lime"/></meshpatch>'
        '</meshrow></meshgradient>'
        '<filter id="f17_obb"><feOffset/></filter>'
        '<g id="u17_leaf"><rect width="4" height="4" fill="lime"/></g>'
        '<marker id="mk17_u" markerWidth="4" markerHeight="4" overflow="visible"><g filter="url(#f17_obb)"><use href="#u17_leaf"/></g></marker>'
        '<g id="u17_mk"><path d="M 1 1 L 7 1" stroke="lime" stroke-width="2" marker-start="url(#mk17_u)"/></g>'
        '<g id="u17_c1">' + '<g>' * 126 + '<use href="#u17_leaf"/>' + '</g>' * 126 + '</g>'
        '<linearGradient id="g17_fp"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient>'
        '<filter id="f17_disp" filterUnits="userSpaceOnUse" primitiveUnits="objectBoundingBox" x="0" y="0" width="8" height="8">'
        '<feDisplacementMap scale="1e-15"/></filter>'
        '<filter id="f17_blur_fp" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feGaussianBlur in="FillPaint" stdDeviation="1" x="0" y="0" width="0" height="8"/></filter>'
        '<filter id="f17_blur_sp" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feGaussianBlur in="StrokePaint" stdDeviation="1" x="0" y="0" width="0" height="8"/></filter>'
        '<mask id="mk17_m"><path d="M 0 0 L 8 8 L 0 8 Z" fill="white"/></mask>'
        '<filter id="f17_c26" filterUnits="userSpaceOnUse" x="2" y="2" width="4" height="4"><feOffset/></filter>'
        '<clipPath id="cp17_all"><rect x="0.5" y="0.5" width="7" height="7"/></clipPath>'
        '</defs>'
        + RECT
        + '<rect width="8" height="8" fill="url(#m17_z)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#g17_fp)" stroke="url(#g17_fp)" stroke-width="2" opacity="0.5" filter="url(#f17_blur_fp)"/>'
        '<rect width="8" height="8" fill="url(#g17_fp)" stroke="url(#g17_fp)" stroke-width="2" opacity="0.5" filter="url(#f17_blur_sp)"/>'
        '<use href="#u17_mk" opacity="0.5"/>'
        + '<g>' * 127 + '<use href="#u17_c1"/>' + '</g>' * 127
        + f'<rect x="2" y="1" width="0" height="6" fill="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 1 fill; mask-border-width: 2px"/>'
        f'<rect x="1" y="2" width="6" height="0" fill="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 1 fill; mask-border-width: 2px"/>'
        f'<image href="{vb_uf_svg}"/>'
        '<rect x="0" y="0" width="8" height="8" fill="lime" opacity="0.5" style="transform: matrix3d(1,0,0,1e38, 0,1,0,-1e38, 0,0,1,0, 0,0,0,1)"/>'
        '<g style="transform: scale(1e25)"><g style="transform-style: preserve-3d">'
        '<rect width="8" height="8" fill="lime" style="transform: scale(1e-25) translateZ(1px)"/>'
        '<rect width="8" height="8" fill="red" style="transform: scale(1e-25) translateZ(2px)"/>'
        '</g></g>'
        '<rect width="1e-35" height="8" fill="lime" opacity="0.5" filter="url(#f17_disp)"/>'
        '<rect width="8" height="8" fill="lime" style="mask-image: ' + ', '.join(['url(#mk17_m)'] * 260) + '"/>'
        '<g filter="url(#f17_c26)" opacity="0.5"><g opacity="0.5"><g clip-path="url(#cp17_all)"><rect x="0" y="0" width="8" height="8" fill="lime"/></g></g></g>'
        '</svg>'
    ), (8, 8), ['--precision=float']

    # exactCut L43159 fallthrough, exactSweep L44061 d.y0!=y, exactRest L44228/L44235 in Float32 (rc=0)
    cut17_60 = ' '.join(
        f'M {0.55 + i * 0.005:.4f} 0 L {0.95 - i * 0.005:.4f} 0.4 L 2 0.4 L 2 0 Z'
        for i in range(60)
    )
    yield 'f32-exact-cut-fallthrough', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2">'
        f'<path d="{cut17_60}" fill="red" opacity="0.5"/>'
        '<rect x="-1" y="0.4" width="3" height="0.6" fill="cyan" opacity="0.5"/>'
        '</svg>'
    ), (2, 2), ['--precision=float']

    sw17_extra = ' '.join(f'M {0.1 + i * 0.04:.4f} 0.1 L {0.12 + i * 0.04:.4f} 0.5 L {0.14 + i * 0.04:.4f} 0.1 Z' for i in range(20))
    er17_1 = []
    er17_2 = []
    for i in range(600):
        x0 = 0.500005 + i * 0.00000008
        j = (i * 197 + 11) % 600
        x1 = 0.500005 + j * 0.00000008
        w = 0.0000005
        er17_1.append(f'M {x0:.9f} 0.500001 L {x1:.9f} 0.500100 L {x1 + w:.9f} 0.500100 L {x0 + w:.9f} 0.500001 Z')
        er17_2.append(f'M {1.0 + x0:.9f} 0.500001 L {1.0 + x1:.9f} 0.500100 L {1.0 + x1 + w:.9f} 0.500100 L {1.0 + x0 + w:.9f} 0.500001 Z')
    er17_1.append('M 0.50001 0.500095 L 0.50005 0.500095 L 0.50003 0.500099 Z')
    er17_2.append('M 1.1 0.500001 L 1.2 0.500001 L 1.2 0.500002 Z')
    yield 'f32-exact-sweep-and-rest', (
        RECT
        + f'<path d="{sw17_extra} M -0.5 0 L 0.5 1 L -0.5 1 Z" fill="lime" opacity="0.5"/>'
        + f'<path d="{" ".join(er17_1 + er17_2)}" fill="lime"/>'
        '<path d="M 0 0 L 2 1 L 0 1 Z" fill="lime" opacity="0.5"/>'
        '<path d="M 0 0 L 2 0 L 2 1 Z" fill="lime" opacity="0.5"/>'
    ), (8, 8), ['--precision=float']

    # compositeLayer L50746 lm.e/lm.f >= 16777216 in Float32 (rc=0)
    yield 'f32-composite-layer-lm-big', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="96">'
        '<defs><filter id="f17_lm" filterUnits="userSpaceOnUse" x="-18000000" y="90" width="4" height="0.0001">'
        '<feFlood flood-color="lime"/></filter></defs>'
        '<g transform="matrix(1, 0, 200000, 1, 0, 0)" filter="url(#f17_lm)"/>'
        '</svg>'
    ), (8, 96), ['--precision=float']

    # 19e. Float32 rc=3 ('imprecise') isolated tests:
    # turnsBackDecimals (L21385), strokeRange+lengthParameter (L23624, L25289, L25295),
    # cubicExtremes (L23966), addArcsJoin (L24393, L24424x2, L24431, L24477, L24556, L24597x2, L24601x2),
    # stopsOff+radialT+paintSpan (L28852, L28855, L38124, L41027), borderMaskLayer usable (L32226),
    # lowerShape box invalid (L33781), lowerOnLayer rawScale (L36343), centreBetween (L38514), latticeCells NaN (L49095).
    d42_17 = '2.0000000000000000000000000000000000000001'
    yield 'f32-turns-back-iny-unknown', (
        '<defs><marker id="m17_tb" markerWidth="2" markerHeight="2"><rect width="2" height="2" fill="lime"/></marker></defs>'
        + f'<path d="M 1 1 L 2 {d42_17} L 1 1" fill="none" stroke="lime" stroke-width="2" marker-mid="url(#m17_tb)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-length-param-and-stroke-range', (
        '<g transform="scale(1e-32)"><path d="M 0 0 A 1e34 1e34 0 0 0 1e33 0 L 0 1e30" '
        'fill="none" stroke="lime" stroke-width="2e32" stroke-dasharray="1e36 1" stroke-linejoin="arcs"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-cubic-extremes-sc0-exact', (
        '<defs><linearGradient id="g17_ce"><stop offset="0" stop-color="lime"/><stop offset="1" stop-color="lime"/></linearGradient></defs>'
        '<path d="M 0 0 C 1.1754943508222875e-38 0 2.350988701644575e-38 8 1e30 8" fill="url(#g17_ce)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-arcs-join-enclosing-and-clip', (
        # L24424 m<0
        '<path d="M -3 2.8561458 C -2 1.4280729 -1 0 0 0 C 0.999999871 0.00050789594 1.99996829 0.0629376635 2.99993671 0.125367431" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        # L24393 m>=best & L24424 m>span/2
        '<path d="M -3 2.15345371 C -2 1.07672685 -1 0 0 0 C 0.999999948 0.000323920828 1.99994273 0.177125719 2.99988551 0.353927517" fill="none" stroke="lime" stroke-width="2" stroke-linejoin="arcs"/>'
        # L24431 gl==0
        '<g transform="translate(-999996, 4)"><path d="M 0 0 M 999997.0 0.75 C 999998.0 0.375 999999.0 0 1000000.0 0 C 1000001.0 0.00100000 1000002.0 0.37700031 1000003.0 0.75300063" fill="none" stroke="lime" stroke-width="2" stroke-dasharray="1000 1" stroke-linejoin="arcs"/></g>'
        # L24477 !isfinite(delta)
        '<g transform="scale(1e-34)"><path d="M 0 0 A 1e34 1e34 0 0 1 1e34 1e34 L 1.001e34 0" fill="none" stroke="lime" stroke-width="2e33" stroke-linejoin="arcs"/></g>'
        # L24556 !(chord > 0)
        '<path d="M 1 5 L 1 1 A 4 4 0 0 1 5 5" fill="none" stroke="lime" stroke-width="1e-8" stroke-linejoin="arcs"/>'
        # L24597 & L24601 !(to > from)
        '<g transform="translate(4, 4) scale(5e-38)"><path d="M 0 0 A 5e37 5e37 0 0 1 5e37 5e37 L 1e38 0" fill="none" stroke="lime" stroke-width="9e37" stroke-linejoin="arcs" stroke-miterlimit="3.89"/></g>'
        # L24597 ay!= & L24601 by!=
        '<path d="M 1.7778 1.7778 A 2.2222 2.2222 0 0 0 4 4 L 6.9995 4.0524" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
        '<path d="M 6.9995 4.0524 L 4 4 A 2.2222 2.2222 0 0 1 1.7778 1.7778" fill="none" stroke="lime" stroke-width="4" stroke-linejoin="arcs" stroke-miterlimit="1"/>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-radial-disc-moved-stops-off', (
        '<defs>'
        '<radialGradient id="rg17_d" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1e12" fx="1e11" fy="0" gradientTransform="scale(1e-12)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '<radialGradient id="rg17_m" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1e20" fx="1e20" fy="0" fr="0">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '<radialGradient id="rg17_s1" gradientUnits="userSpaceOnUse" cx="0" cy="-10" r="1" gradientTransform="translate(0, 0)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '<radialGradient id="rg17_s2" gradientUnits="userSpaceOnUse" cx="0" cy="-10" r="1" gradientTransform="translate(1e9, 0)">'
        '<stop offset="0" stop-color="lime"/><stop offset="1" stop-color="blue"/></radialGradient>'
        '</defs>'
        '<rect width="8" height="8" fill="url(#rg17_d)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#rg17_m)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#rg17_s1)" opacity="0.5"/>'
        '<rect width="8" height="8" fill="url(#rg17_s2)" opacity="0.5"/>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-border-mask-nonfin-fill', (
        f'<g transform="scale(1e-29)"><rect width="3e30" height="3e30" fill="lime" style="mask-border-source: url({tiny_svg}); mask-border-slice: 1e-15 fill; mask-border-width: 1e30px"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-lower-shape-box-invalid', (
        '<g font-size="1e38"><g font-size="1e38em">'
        '<line x1="0em" y1="0em" x2="0em" y2="0em" stroke="lime" stroke-width="2" vector-effect="non-scaling-stroke"/></g></g>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-lower-on-layer-rawscale-d6', (
        '<rect x="0" y="0" width="8" height="8" fill="lime" opacity="0.5" style="transform: matrix3d(1e30,0,0,1e-30, 0,1e30,0,0, 0,0,1,0, 0,0,0,1e-20)"/>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-centre-between-last-lt0', (
        '<g transform="translate(0, 1000) translate(0, -1000.5)">'
        '<path shape-rendering="crispEdges" d="M 0 0 L 8 0 L 8 8 L 0 8 Z" fill="lime" opacity="0.5"/></g>'
    ), 'imprecise', ['--precision=float']
    yield 'f32-lattice-cells-nan', (
        '<defs><filter id="f17_lat" filterUnits="userSpaceOnUse" x="0" y="0" width="8" height="8">'
        '<feTurbulence baseFrequency="1e38 1e38" stitchTiles="stitch" numOctaves="1"/></filter></defs>'
        '<rect width="8" height="8" fill="lime" opacity="0.5" filter="url(#f17_lat)"/>'
    ), 'imprecise', ['--precision=float']

    # Deterministic ASLR-independent linear-probe collision in ExactState::exactBucketSlot:
    # 2048 Exact::k values in [0x6000_0000_0001, 0x6000_7ff0_0003] sit between a live 21KB brk
    # ExactPage and 1MB mmap ExactPages during exactCollect, covering all <=1024 bucket slots.
    bcol_pts = []
    for j in range(2048):
        v = 0x600000000001 + j * (1 << 20)
        if v % 5 == 0:
            v += 2
        bcol_pts.append(f'L {v} {j % 2}')
    bcol_d = 'M 0 0 ' + ' '.join(bcol_pts) + ' Z'
    big20_col = 'pow(2147483647, 5500)'
    yield 'exact-bucket-collision-pr', (
        f'<path d="{bcol_d}" fill="lime" opacity="0.5"/>'
        f'<rect x="0" y="0" width="calc(({big20_col} + ({big15} + {adds4500})) * 0 + 8)" height="8" fill="lime"/>'
    ), (8, 8), ['--precision=precise']

    # The precise mode's numbers taken to their nearest doubles, where a
    # pattern's key hashes them and a math function's length is kept: a
    # root font size of negative zero; a tile's map and its origin past
    # the doubles either way, in a number's own words, by a viewBox
    # 2^-1060 wide; a map past them of a number past its words, whole by
    # a tile 1e-700 wide and a fraction by one 3e-1300 wide; and lengths
    # half way between two doubles, 1 + 3 * 2^-53 with nothing left, which
    # goes to the even one above, and a quotient with a remainder left.
    hair = str(5 ** 1060)
    hair = '0.' + '0' * (1060 - len(hair)) + hair
    tiles = [('k_zero', '2', ''), ('k_far', '2', f' viewBox="1 0 {hair} 2" preserveAspectRatio="none"'), ('k_big', '1e-700', ''), ('k_third', '3e-1300', '')]
    yield 'exact-double-keys', (
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" font-size="-0">'
        '<defs>'
        + ''.join(f'<pattern id="{name}" width="{width}" height="2" patternUnits="userSpaceOnUse"{more}><rect width="{width}" height="2" fill="lime"/></pattern>' for name, width, more in tiles)
        + '</defs>'
        + ''.join(f'<rect width="4" height="4" fill="url(#{name})"/>' for name, width, more in tiles)
        + '<rect x="calc(9007199254740995px / 9007199254740992)" width="1" height="1" fill="lime"/>'
        '<rect x="calc(9016206453995733992px / 9016206453995732991)" width="1" height="1" fill="lime"/>'
        + RECT + '</svg>'
    ), GREEN, ['--precision=precise']

    # Nothing is drawn past 256 levels of nesting, and what an element holds
    # is a level deeper than it: its children, and what clips, masks and
    # filters it. A chain of references is as deep as it is long: of each
    # kind the longest that draws, and the one past it, which does not.
    # Chains of masks, of clip paths and of filters' images were followed
    # as far as the document made them, and overflowed the stack: one of
    # 4000 draws nothing.
    def chain(count, link, last, user):
        return '<defs>' + ''.join(link(i) for i in range(count)) + last(count) + '</defs>' + user

    def mark(i, fill, next=''):
        return f'<marker id="k{i}" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse"><path d="M0 0h8v8h-8z" fill="{fill}"{next}/></marker>'

    deepest = {
        'groups': (255, lambda n: '<g>' * n + RECT + '</g>' * n),
        'viewports': (255, lambda n: '<svg width="8" height="8" viewBox="0 0 8 8">' * n + RECT + '</svg>' * n),
        'filtered-groups': (255, lambda n: '<defs><filter id="f"><feOffset/></filter></defs>' + '<g filter="url(#f)">' * n + RECT + '</g>' * n),
        'planes': (255, lambda n: '<g style="transform-style:preserve-3d;transform:rotateY(0deg)">' * n + RECT + '</g>' * n),
        'uses': (126, lambda n: chain(n, lambda i: f'<g id="u{i}"><use href="#u{i + 1}"/></g>', lambda i: f'<g id="u{i}">{RECT}</g>', '<use href="#u0"/>')),
        'markers': (126, lambda n: chain(n, lambda i: mark(i, 'none', f' marker-start="url(#k{i + 1})"'), lambda i: mark(i, 'lime'), '<path d="M0 0h8v8h-8z" fill="none" marker-start="url(#k0)"/>')),
        'patterns': (254, lambda n: chain(n, lambda i: f'<pattern id="p{i}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="url(#p{i + 1})"/></pattern>', lambda i: f'<pattern id="p{i}" width="8" height="8" patternUnits="userSpaceOnUse">{RECT}</pattern>', '<rect width="8" height="8" fill="url(#p0)"/>')),
        'masks': (254, lambda n: chain(n, lambda i: f'<mask id="m{i}" mask-type="alpha"><rect width="8" height="8" mask="url(#m{i + 1})"/></mask>', lambda i: f'<mask id="m{i}" mask-type="alpha"><rect width="8" height="8"/></mask>', RECT.replace('/>', ' mask="url(#m0)"/>'))),
        'clip-paths': (254, lambda n: chain(n, lambda i: f'<clipPath id="c{i}" clip-path="url(#c{i + 1})"><rect width="8" height="8"/></clipPath>', lambda i: f'<clipPath id="c{i}"><rect width="8" height="8"/></clipPath>', RECT.replace('/>', ' clip-path="url(#c0)"/>'))),
        'clipped-shapes': (254, lambda n: chain(n, lambda i: f'<clipPath id="c{i}"><rect width="8" height="8" clip-path="url(#c{i + 1})"/></clipPath>', lambda i: f'<clipPath id="c{i}"><rect width="8" height="8"/></clipPath>', RECT.replace('/>', ' clip-path="url(#c0)"/>'))),
        'filter-images': (255, lambda n: chain(n, lambda i: f'<filter id="f{i}" x="0" y="0" width="8" height="8" filterUnits="userSpaceOnUse"><feImage href="#e{i + 1}"/></filter><rect id="e{i + 1}" width="8" height="8" fill="lime" filter="url(#f{i + 1})"/>', lambda i: f'<filter id="f{i}" x="0" y="0" width="8" height="8" filterUnits="userSpaceOnUse"><feOffset/></filter>', RECT.replace('/>', ' filter="url(#f0)"/>'))),
    }

    # Under a flat element of a 3D rendering context nothing takes part in
    # it: a transform in perspective there draws on a layer of its own.
    yield 'perspective-under-flat-in-context', '<g style="transform-style:preserve-3d;transform:rotateY(0deg)"><g><g>' + RECT.replace('/>', ' style="transform:perspective(100px)"/>') + '</g></g></g>', GREEN

    for name, (most, make) in deepest.items():
        yield 'deepest-' + name, document(make(most)), GREEN
        yield 'too-deep-' + name, document(make(most + 1)), CLEAR

    for name in ['masks', 'clip-paths', 'clipped-shapes', 'filter-images']:
        yield 'long-' + name, document(deepest[name][1](4000)), CLEAR

    # In the precise mode, whose numbers are the largest on the stack, each
    # level keeps only what its content is lowered with: with all of an
    # element on the stack 256 levels of any kind took more than the eight
    # megabytes a stack has. Chains of filters' images keep the most a
    # level, and under the sanitizers come too near that to be drawn here.
    for name, (most, make) in deepest.items():
        if name != 'filter-images':
            yield 'precise-deepest-' + name, document(make(most)), GREEN, ['--precision=precise']

    # The precise mode takes the document's numbers as they are written,
    # none through a float or a double. A document 100.1 wide, which no
    # float is, drawn a hundred times as large: the rectangle's left edge
    # at 50.045 halves a pixel exactly, as it does where the root gives no
    # size and has what it draws, 50.045 and 50.055. Through the float
    # nearest 100.1 the edge was 0.00008 px further and the pixel a level
    # under its half.
    half = {(5003, 0): (0, 0, 0, 0), (5004, 0): (0, 255, 0, 128), (5004, 7): (0, 255, 0, 128), (5005, 0): (0, 255, 0, 255)}
    wide = '<rect x="50.045" width="50.055" height="0.08" fill="lime"/>'
    yield 'precise-root-size-as-written', '<svg xmlns="http://www.w3.org/2000/svg" width="100.1" height="0.08">' + wide + '</svg>', (10010, 8, half), ['--precision=precise']
    yield 'precise-root-size-measured', '<svg xmlns="http://www.w3.org/2000/svg">' + wide + '</svg>', (10010, 8, half), ['--precision=precise']
    # An angle's whole turns come off the number written: 10^23 + 80 is
    # whole turns, and 10^23 + 170 a quarter turn past them, a light
    # straight above. The double nearest either is 248 degrees short.
    turned = '<filter id="turned" x="0" y="0" width="1" height="1"><feColorMatrix type="hueRotate" values="100000000000000000000080"/></filter>'
    yield 'precise-hue-angle-as-written', turned + RECT.replace('/>', ' filter="url(#turned)"/>'), GREEN, ['--precision=precise']
    lit = '<filter id="lit" x="0" y="0" width="1" height="1"><feDiffuseLighting lighting-color="lime"><feDistantLight azimuth="100000000000000000000080" elevation="100000000000000000000170"/></feDiffuseLighting></filter>'
    yield 'precise-light-angle-as-written', lit + RECT.replace('lime', 'red').replace('/>', ' filter="url(#lit)"/>'), GREEN, ['--precision=precise']
    # The precise mode passes over the points of a stroke's outline that
    # the others do, within 2^-9 px of a chord: a ring's pixels are theirs.
    # With every point kept two of them were a level off.
    ring = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><circle cx="4" cy="4" r="2" fill="none" stroke="lime" stroke-width="1.5"/></svg>'
    passed = {(3, 1): (0, 255, 0, 174), (3, 2): (0, 255, 0, 224), (0, 0): (0, 0, 0, 0)}
    for mode in ('double', 'long-double', 'precise'):
        yield 'outline-points-passed-' + mode, ring, (8, 8, passed), ['--precision=' + mode]
    # The work of a precise drawing is bounded by its caller alone, who
    # creates the library with a limit: the ring takes four million words,
    # more than a thousand; no limit lets it draw, and the other modes take
    # no notice of one.
    yield 'precise-work-limit-reached', ring, 'unstable', ['--precision=precise', '--work=1000']
    yield 'precise-work-limit-none', ring, (8, 8, passed), ['--precision=precise', '--work=0']
    yield 'precise-work-limit-other-modes', ring, (8, 8, passed), ['--precision=double', '--work=1']
    # A contour 2^67 px long has no places in whole steps a word holds, and
    # its points are tested as the numbers they are: the middle one of
    # three along a line is passed over.
    yield 'precise-outline-wide-contour', '<path d="M -1e20 4 L 4 4 L 1e20 4" fill="none" stroke="lime" stroke-width="20"/>', GREEN, ['--precision=precise']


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
                raw_svg = content.startswith('<svg ') or content.startswith('<!DOCTYPE') or content.startswith('<?xml')
                source.write_text(content if raw_svg else document(content))
            w, h = expected[:2] if isinstance(expected, tuple) else (SIDE, SIDE)
            cmd = [binary, *extra, 'render', str(source), str(output), str(w), str(h)]
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if expected == 'unstable':
                if done.returncode != 4:
                    failures.append(f'{name} (rc={done.returncode}, expected 4)')
                count += 1
                continue
            if expected == 'imprecise':
                if done.returncode != 3:
                    failures.append(f'{name} (rc={done.returncode}, expected 3)')
                count += 1
                continue
            if extra in (['--precision=float'], ['--precision=double']) and done.returncode == 3:
                count += 1
                continue
            if done.returncode != 0:
                failures.append(f'{name} (rc={done.returncode})')
                count += 1
                continue
            width, height, pixels = canon.decode(output)
            if isinstance(expected, tuple):
                # A size, and the pixels named at some places of it.
                named = expected[2] if len(expected) > 2 else {}
                if (width, height) != (w, h) or any(tuple(pixels[4 * (y * width + x):4 * (y * width + x) + 4]) != rgba for (x, y), rgba in named.items()):
                    failures.append(name)
            elif (width, height) != (SIDE, SIDE) or bytes(pixels) != expected:
                failures.append(name)
            count += 1
    if failures:
        sys.exit('render_boundaries failed: ' + ', '.join(failures))
    print(f'checked {count} CLI renders against exact RGBA pixels')


if __name__ == '__main__':
    main()
