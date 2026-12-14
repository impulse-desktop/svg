# Known rendering failures

Minimal static SVG cases found by reading `svg.cpp`, forming a hypothesis,
and rendering the input against an independent drawing. Text, animation,
script, foreignObject, documented design departures and budget exhaustion
are not test subjects.

Each top-level SVG has a same-named drawing in `expect/`. The expectations
use literal rectangles or an empty drawing; gradient ramps use one-pixel
strips calculated from their interpolation formulas. Test cells use the
existing oracle's `id` and `data-box` convention.

Run from the repository root, with a freshly built test driver:

```sh
./build svg
python3 tst/broken/check.py ./svg
```

The checker uses `tst/oracle.py` and its usual two-level premultiplied RGBA
tolerance. It exits 1 while differences remain, writes cell reports to
`.build/broken/`, and reports a case as PASS once it matches.

## Status

0 remaining failures (all 204 previously tracked counterexamples have been
fixed and promoted to `tst/unit/` and `tst/expect/`).
