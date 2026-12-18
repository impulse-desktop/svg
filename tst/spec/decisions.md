# Decisions

Where the renderer reads the specs one way among several, departs from them,
or leaves a statement out: each entry names the statement (a link into
`dev/spec`), what was decided and why. Newest last.

## D1. Approximations the specs permit are kept

- Filter Effects 1, `filter-effects-1.md#feGaussianBlurElement`: for a
  deviation of 2 or more, three box blurs "can be used". Kept: an exact
  kernel costs a third more time on files that blur much, and the text
  allows the boxes.
- SVG 2, `svg2/painting.md#StrokeShape`: the ideal stroke shape gives
  "implementations ... some leeway to deviate from this description for
  performance reasons". Curves are flattened within a tolerance.

The cubic-band controls in `raster-area-bands` use the existing 0.025px
flattening target. Their x coordinate is linear in the curve parameter,
so each boundary's vertical error is at most 0.025px. The two boundaries
can change the area inside a unit-wide pixel by at most 0.05; one byte
level covers rounding. Their expected PNGs contain exact polynomial
integrals and allow this derived bound of 14 byte levels. Straight bands
and the flat cubic retain the ordinary two-level comparison tolerance.

`stroke-semicircle-area` integrates an open circular stroke with butt caps
as an annulus cut by a half plane. Its independent PNGs use exact disk/pixel
areas. Eroding and dilating both radii and the cap plane by the same existing
0.025px target gives the comparison bound, including the two endpoints.
The cells cover both sweeps, two radii, and stroke opacity.

`filter-small-gaussian` checks the existing kernel below a deviation of
two pixels: normalized samples of the specification's exponential over
`ceil(3 * sigma)` pixels on each side. Its independent PNG references
convolve literal premultiplied input pixels, with the ordinary two-level
tolerance. The cells cover unequal and zero axes, a deviation just below
two, source alpha, group opacity, transparent or duplicated edges, and
unequal device deviations and zero blur under nonuniform transforms.

`filter-blur-hard-edges` checks fractional source boundaries when that
kernel copies its input, or copies along one axis alone. A kernel which
reads no adjacent samples keeps the input's existing hard edge in that
axis; it does not clip the same coverage again. Exact rectangular stroke
areas and independent exponential convolutions cover tiny positive
deviations, a squared deviation which underflows, duplicate edges,
transforms, SourceAlpha, opacity and primitive chains.

`filter-inner-shadow-arithmetic` follows the small blur through a complete
inner-shadow chain. Literal PNG inputs independently check fractional and
negative offsets, `max(0, SourceAlpha - blurredAlpha)`, a white colour matrix
and the final merge in linearRGB, including input and group alpha.

## D2. A filter primitive's subregion is snapped out to whole pixels where it meets its content's edge

`filter-effects-1.md#FilterPrimitiveSubRegion`: the subregion restricts the
result to a rectangle. Where a side lies inside the content (an offset's
input, a flood, a blur's tails) the pixels it crosses keep the part of them
it covers; where it lies on the content's own edge (a filter whose region is
the element's box) the edge's antialiasing is left as it is, as the pixel
cannot tell the two apart.

The content's edge is the painted edge, including stroke, nested filters,
clips and masks; it is carried through a filter chain with its pixels. The
geometric object box used for objectBoundingBox units still excludes stroke.
`filter-source-paint-edges` checks this distinction with exact rectangular
fill/stroke coverage and fractional subregions, including nested effects.

`fe-image-gradient-subregion` checks the same edge rule for an embedded SVG
gradient rectangle. Exact fractional coverage and independent straight
colour/alpha interpolation feed `in` and normal-over in both filter colour
spaces; a containing frame does not apply coverage twice.

`BackgroundImage` is an already composited pixel plane. Its integer storage
box also holds pixels partly inside the filter region, so those input pixels
retain the region's fractional coverage before alpha extraction or colour
conversion. `filter-background-fractional` checks this with literal PNGs,
exact rectangle areas and independent copy, blend, XOR-related alpha,
shift and Gaussian equations, including multiple readers and tiny regions.

## D3. Vector effects are computed in output pixels at any size

`svg2/painting.md#non-scaling-stroke`: the outline is computed in "the
viewport coordinate system of the furthest ancestral SVG viewport", so that
the width depends on neither the element's transforms "and zoom level";
`svg2/coords.md#VectorEffects` takes the same host coordinate space for every
vector effect. `svg_document_render` stretches the document's own size to the
pixels asked for, a zoom: the host is the output's pixels, and a stroke 2 wide
is 2 pixels at any size, a non-scaling-size shape as many pixels, a
fixed-position one at its pixels. A unit drawn at its own size shows the same
either way.

## D4. stroke-linejoin arcs is drawn as the spec constructs it

`svg2/painting.md#TermLineJoinShape`, `#CurvatureCalculation`,
`#ArcsLinejoinFallback`: arcs extends each outer edge past the corner along
the circle of its curvature there, concentric with the path's osculating
circle, or along its line where the segment is straight, to the
intersection nearest the corner; circles that do not meet change their
radii by one amount, each kept tangent to its edge, the enclosing one
shrinking and the other growing or both growing, till they touch; edges
that turn back parallel and can never touch end in a rectangle half the
limit times the width long. The join is clipped where the arc that leaves
the corner along the bisector and passes through the join's tip has run
half the width times the limit. Both curvatures zero, it is a miter-clip;
either above 2/width, a round join. The renderer draws all of it. The
curvature of an elliptical arc is the arc's own, which its cubics only come
near, and a cubic's comes from its points: the spec's formula for a
quadratic repeats its start's for its end, and the renderer takes the
curve's curvature, which a quadratic raised to a cubic keeps. Where the
text leaves a choice: of two intersections as near, to the rounding, the
one the first edge reaches first; at an exact turn back, whose sides the
text does not tell apart, the side the curves part to, the turn they make a
step on (-(k0 + k1) over half the step). `stroke-linejoin-arcs` compares
every branch with the ideal stroke drawn by `tst/gen/sweep.py`. Float
falls back where a join has a curved edge: circles meet at an angle whose
sine their roundings are divided by (D61); two files of the corpus use
arcs. miter-clip itself is drawn as written, including a limit under 1
cutting into the bevel and a turn back running on a limit's half width.
Before, arcs was drawn as miter-clip everywhere.

## D5. A rect with square corners is a closed subpath

`svg2/shapes.md#RectElement` "defines a rectangle", and the basic shapes are
"equivalent to a path element that would construct the same shape". Its
equivalent path folds the closing into step 9, the last rounded corner's arc
"with a segment-completing close path", which it takes only when rx and ry
are above zero: to the letter, a rect of square corners is an open subpath,
capped where it starts, the outline of no rectangle. The text contradicts
itself, and its evident intent is the rectangle: SVG 1.1 closes the same
path with closepath whatever the radii, and SVG 2's list of changes to the
chapter (`svg2/changes.md#shapes`) names no change to a rect's outline. The
renderer closes it: four joins; its markers' last vertex is the start, and
its start marker turns halfway between the closing and the first segment.

## D6. A dash of no length at a corner is one square, along the segment after

`svg2/painting.md#TermCapShape`: a dash's start cap goes along the subpath that
starts at its position, its end cap along the one that ends there; a zero
length dash exactly at a corner would be half a square each way. The renderer
draws the whole square along the segment after the corner, as the dash's start
cap has it. Elsewhere the two caps agree.

## D7. A pattern's overflow is drawn when visible

`svg2/pservers.md#PatternNotes`: with overflow visible "the rendering
behavior for the pattern outside the bounds of the pattern is currently
undefined", and "SVG implementers are encouraged to render the overflow as
this is the behavior expected by authors. If overflow is rendered, the
pattern tiles should be rendered left to right in rows and the rows from
top to bottom." The renderer draws it so: each tile's content unclipped,
the tiles in that order, the later over the earlier. The paint stays
periodic, so the tile at the origin takes, in order, the content of every
tile that reaches it, a whole number of tiles away, which the extent of
what the content draws says (`pattern-tiles#overflow-visible`). Overflow
hidden, the user agent's, clips the content to its tile. Before, the
renderer clipped to the tile whatever the overflow.

## D8. A paint server in error takes the fallback; one that is disabled paints nothing

`svg2/painting.md#DataTypePaint` uses the fallback when the reference is to
"an element that does not exist or which is not a valid paint server". A
pattern of zero width or height, or of a viewBox of none, "disables
rendering of the element (i.e., no paint is applied)"
(`svg2/pservers.md#PatternElementWidthAttribute`, `svg2/coords.md`): no
paint, its fallback not either. A pattern with no content paints a clear
tile, nothing, and one whose transform is singular is not displayed
(`css-transforms-1.md`), its tiles of no area: no paint either. A negative
radius of a radial gradient or a pattern's negative size is an error
(`#RadialGradientElementRAttribute`, `svg2/conform.md#ErrorProcessing`), the
element in error no valid paint server: the fallback paints if there is
one, else nothing. A box needed and missing ignores the effect
(`svg2/coords.md`), and the fallback paints too. What the text says paints
nothing does: a gradient without stops paints as none, a radial gradient
whose start circle covers its end circle draws nothing
(`pattern-tiles#zero-size`).

`svg2/pservers.md#StopNotes` resolves the stop count before gradient
coordinates: zero stops paint as none and one stop paints its solid colour
and opacity. Neither needs an object-box map or an invertible gradient
transform, a one-stop gradient being a field of one colour. Only a genuine
gradient effect, with two or more stops, can need a missing box or fail its
coordinate map and take the fallback. `gradient-single-stop-box` checks
these distinctions with plain rectangles, including explicit fallback
colours.

## D9. A template's content is cloned under the server that uses it

`svg2/pservers.md#PaintServerTemplates`: the content taken from a template
forms a shadow tree whose host is the paint server using it, "as if they were
the paint server's own children", and inherits from it: stop-color
currentColor is the using gradient's color, an unfilled shape in a pattern
fills as the using pattern says, not as the template does
(`gradient-templates#cloned-stops`, `pattern-template-style`). Inkscape's
stock patterns set their fill on the template and are used through link
patterns that set none, so through a link they fill black (D44).

## D10. A document's size comes from itself, with no host

`svg2/coords.md#SizingSVGInCSS` leaves a width or height given as auto or a
percentage to the host's CSS default sizing, with the viewBox's ratio as the
intrinsic aspect ratio. The renderer has no host and its API gives each
document a size (README): an absolute width and height as given; one of them
open, from the other and the viewBox's ratio; both open, the viewBox's size;
and with no viewBox the right and bottom edges of what the document draws.


## D11. The user's language is en

`svg2/struct.md#ConditionalProcessingSystemLanguageAttribute` tests
systemLanguage against "the language tags indicated by user preferences".
The renderer has no user and takes no locale; its preference is en, so en,
EN, en-US and "fr, en" hold and eng, de and "" do not. A program that needs
another language has the document to change.

## D12. A symbol a use instances draws, whatever its own display

`svg2/struct.md#SymbolNotes`: the instance of a symbol that is a use's
referenced element "must always have a computed value of inline for the
display property", which the user agent style sheet
(`svg2/styling.md#UAStyleSheet`) makes important over any author style,
`:host(use) > symbol { display: inline !important }`. The renderer draws it.
The web platform test use-symbol-display-none expects a symbol with
display="none" to draw nothing, against the text, which is explicit; the
corpus has no other such file. Conditional processing on the symbol still
leaves it out: it sets the used display, not the computed one.

## D13. The output keeps its transparency

`svg2/render.md#ParentCompositing`: a top-level document is the page group,
composited over an opaque white backdrop. The renderer is a library that
returns RGBA pixels, not premultiplied (README); the page, and a white
backdrop if any, is the embedding program's.

## D14. A clipPath child hidden by visibility adds nothing to the clip

`svg2/render.md#VisibilityControl` says a hidden graphics element still
"contributes to bounding box calculations and clipping paths";
`css-masking-1.md#ClipPathElement` says of the clipPath's own children that
one "made invisible by display or visibility ... does not contribute to the
clipping path". The masking text speaks of the clipping path itself and is
the newer, so the renderer follows it; a hidden element still counts in its
group's bounding box.

## D15. @import loads nothing

`svg2/styling.md#RequiredCSSFeatures` requires @import. The renderer fetches
no resource (README: images come from the embedding program); an imported
style sheet is not loaded and the rule is skipped, the rest of the sheet
applying. An xml-stylesheet instruction likewise cannot fetch an external
resource; its data: URL, already present in the document's bytes, is decoded
and applied before the document's style elements.

## D16. An invalid presentation attribute is its initial value

`svg2/types.md#syntax`: an attribute that fails to parse "is assumed to have
been specified as the given initial value", and of a presentation attribute
"this value can override values that come from lower priority style sheet
rules, such as those from the user agent style sheet". `#TermInvalidValue`
says that "a CSS declaration with an invalid value is ignored": a
declaration, of a sheet or a style attribute, which css-syntax-3 drops. The
renderer takes each where it speaks. An invalid presentation attribute is
its property's initial value, in the cascade where the attribute is: over
the user agent's rules and inheritance, under every author rule
(`attribute-values#invalid-overflow`, `#paint-1`,
`paint-order-values#invalid-initial`, `stroke-width-values#negative`). An
invalid declaration is dropped, the one under it applying
(`css-sheet-recovery#invalid-declaration`). Both check the value against its
property's grammar, every property's. An attribute that is no property (a
gradient's x1, a pattern's width) takes its initial value, as written.

Before, an invalid presentation attribute was dropped as a declaration is,
and 34 properties took any value as valid, so an invalid one won the cascade
and left the value inherited. The initial value of overflow was hidden; it
is visible, the user agent's hidden a rule of its own.

## D17. min-width and max-width do not constrain SVG geometry

`svg2/geometry.md#Sizing`: the used width "may be constrained" by min-width
and max-width. It is a permission; SVG elements have no CSS box here, and the
renderer reads no min- or max- property.

## D18. A conforming viewer, without colour management

`svg2/conform.md#ConformingHighQualitySVGViewers` asks a high-quality viewer
for ICC colour management. The renderer draws in sRGB, as the conforming
viewer of `#ConformingSVGViewers` does: antialiased, resampling as
image-rendering asks, within a pixel and a component value, CTMs in doubles.

For embedded PNGs, the test renderer uses a valid `gAMA` as the transfer
fallback when it cannot use `iCCP`, as [PNG 3](https://www.w3.org/TR/png-3/#11iCCP)
recommends for decoders without ICC support. `cHRM` describes primaries and
does not suppress the transfer fallback; this viewer still performs no
primary conversion. `sRGB` and `cICP` keep precedence over `gAMA`.
The independent `image-png-gamma-fallback` unit covers the color and alpha
values, palette transparency, 16-bit samples and chunk precedence. It also
covers positive gamma values found in real files (`2.19998`, `0.45` and
`0.45453`) and a `gAMA` chunk with an invalid CRC. That invalid ancillary
chunk contributes no transfer; the stored color samples remain unchanged.

## D19. A percent: media fragment is a percent of the image's own coordinates

`svg2/linking.md#SVGFragmentIdentifiersDefinitions`: with "percent:" the
"resulting 'viewBox' transformation is calculated against referenced SVG
resolved size (width and height)", while a pixel fragment's numbers replace
the viewBox as they are, in user units. Taken literally, percent of a size
in CSS pixels used as a viewBox in user units would pick a different part of
a document whose viewBox is not its size. The renderer reads it as media
fragments mean it, a part of the image: percentages of the root's viewBox,
else of its size, so percent:0,0,50,50 is always the top left quarter.

## D20. A mask reference to nothing, or to no mask, is transparent black

`css-masking-1.md#the-mask-image`: a mask reference that "is not a reference
to a mask element, is non-existent, or ... cannot be displayed still counts
as an image layer of transparent black", which hides the element.
`svg2/linking.md#processingURL-validity` says, for properties that take an
element or an image file such as mask, that a target of a wrong element type
makes "the entire document file" the image: of the same document, the
document the element is in, a reference that cannot be displayed, and of
another, a file the renderer does not fetch (D15); either way transparent
black. So a reference to no element, or to one that is no mask, is a layer
of transparent black, alone too (`mask-values#missing`,
`mask-values#not-a-mask`, `mask-properties#not-a-mask`). Before, the
renderer took either as none and drew the element unmasked.

## D21. One stroke bounding box, as CSS Masking computes it

`svg2/coords.md#TermStrokeBoundingBox` names the box that tightly contains
the stroke shape; `css-masking-1.md#compute-stroke-bounding-box` computes
it, for clip-path, mask-clip, mask-origin and mask-border, as the fill box
grown by half the stroke width, times the miter limit for a miter join and
the root of two for a square cap on shapes other than rect, circle and
ellipse, a container's box the union of its children's mapped up. The
renderer takes the algorithm for every stroke-box, transform-box's too, so
one element has one stroke box and none needs a stroke outline built to
measure it. The algorithm predates two cases, read as their geometry asks:
a miter-clip join, and arcs drawn as one (D4), grow as a miter does, and a
miter limit under one counts as one, as no miter shorter than the stroke's
half width can show.

## D22. The clip property does not cut the outermost svg

`css-masking-1.md#clip-property`: clip "applies only to absolutely
positioned elements. In SVG, it applies to elements which establish a new
viewport". The outermost svg establishes one, but it is the element with a
CSS box, not absolutely positioned, so the CSS rule governs it and the
renderer ignores clip there; a nested svg, a symbol's instance, a pattern
and a mask are cut.

## D23. mask-image none alone masks nothing

`css-masking-1.md#the-mask-image`: "A value of none counts as a transparent
black image layer." Read alone it would hide every element, none being the
initial value. The renderer counts none as such a layer only within a list
of layers, where mask-composite decides what it does; a value of none alone
is no mask, as CSS keeps it for every other property whose initial value is
none.

## D24. A clipPath whose use names no shape is ignored, as the spec says

`css-masking-1.md#ClipPathElement`: a use in a clipPath "must directly
reference path, text or basic shapes elements. Indirect references are an
error and the clipPath element must be ignored", and an ignored clipPath
applies no clipping (`#the-clip-path`). The renderer follows the text: the
element draws unclipped. Inkscape writes such clipPaths, a use of a group,
and its files show their content.

## D25. Turbulence and spot lights as Filter Effects writes them

`filter-effects-1.md#elementdef-feturbulence`: "The C code below shows the
exact algorithm used for this filter effect." Filter Effects' code draws a
lattice gradient again while it is zero or longer than one ("Make
feTurbulence algorithms respect uniformity"); SVG 1.1's code normalizes
whatever it draws. The renderer runs Filter Effects' code as it is
written, at each precision in its numbers; float, double and long double
compute the same within their error bounds, past which they fall back
(D61).

`#elementdef-fespotlight`: no light where -L.S is below the cosine of
limitingConeAngle, and the light's focus is pow(-L.S, specularExponent);
`#assert_userAgentLightingConeSmoothing`: "User agents should apply a
smoothing technique such as anti-aliasing at the boundary of the cone." The
renderer anti-aliases it exactly: a pixel's light is that of its centre
times the share of the pixel, its surface at its height, inside the cone.
The share is found by splitting the pixel until each part is surely inside
or outside, the edge taken straight across parts of a 64th of a pixel,
within a thousandth of the pixel's area (`fe-lighting-formulas#spot-focus`,
its reference the formulas with the share solved row by row). A cone of any
given angle limits, zero included, which has no area and lights nothing
(`#spot-cone`); one of half a turn or more limits nothing. The focus takes
any exponent, a light past a float as bright as it can be. Before, the cone
was cut sharp at the pixel's centre.

## D26. BackgroundImage is the isolation group's backdrop; enable-background is gone

`filter-effects-1.md#attr-valuedef-in-backgroundimage`: BackgroundImage is
"the back drop defined by the current isolation group behind the filter
region"; `#AccessBackgroundImage`: "This specification does not support the
enable-background property. UAs must support the isolation property
instead." The renderer had kept SVG 1.1's enable-background, a background
gathered from the nearest group marked new. It now reads the pixels the
filtered element's isolation group drew before it, transparent at the start
of an isolated group, and ignores enable-background; the tests written for
enable-background, W3C SVG 1.1's among them, draw differently.

## D27. Colours are mapped into sRGB as they are read

`css-color-4.md#color-convert-intro`: conversions are not clamped, and CSS
gamut mapping happens "only for display", so a colour outside sRGB keeps
its values through computation, a gradient's interpolation included. The
renderer draws in sRGB and keeps colours as sRGB values, so it maps each
colour into sRGB by the Binary Search with local MINDE algorithm when it
reads it, and a gradient between two colours outside sRGB interpolates
their mapped values. Every colour inside sRGB, all of SVG 1.1's and the
legacy functions' in range, is unchanged by this.

## D28. Tiles of a fractional period are drawn from one rasterized tile

`css-backgrounds-3.md#valdef-background-repeat-space` and `#background-size`
(round) place tiles at exact, often fractional, offsets: space spreads the
room left between whole copies, round rescales a tile to a whole count. The
renderer draws a tiled mask layer, as a pattern, by rasterizing one tile
and sampling it at the period, so where the period is no whole number of
pixels a tile's edges blur and move within a pixel of their exact place. A
tile of a whole period, an image tiled edge to edge and a single tile are
drawn exactly.

For feTile, the reference subregion retains its declared origin and period
before clipping or rounding to the intermediate pixel buffer. Rounding the
period itself accumulates a displacement on every copy and is not this
approximation. The buffer's clipped edge pixels represent their average
colour within the subregion; their fractional coverage must not become a
translucent seam when a constant tile is repeated. `filter-tile-period`
checks the period independently with rational interior probes, including
transforms and opaque and translucent tiles smaller than one pixel.

## D29. A font's metrics are the fallbacks of a font without them

`css-values-4.md#font-relative-lengths`: ex, cap, ch, ic and lh are metrics
of the first available font. The renderer draws no text and has no fonts,
so it takes the fallbacks the units give: ex "a value of 0.5em must be
assumed", ch "0.5em wide", ic "1em". cap falls back to "the font's ascent"
and lh is line-height normal, metrics of a font too; SVG 1.1 gives a font
without them an ascent of its units-per-em and a descent of 0
(`svg11/fonts.md#FontFaceElementAscentAttribute`), so cap and lh are 1em.
line-height, a text property, is not read. The root forms (rex, rch, ric,
rcap, rlh) are the same of the root's font size. Before, ex was 0.459em and
lh 1.149em, the metrics of one serif font; tests of ex, lh and rlh written
for a particular font draw differently.

## D30. Math functions go where CSS's value syntax does

`css-values-4.md#calc-type-checking`: a math function "can be used anywhere
a value of that type is allowed". The renderer reads them where a property
or attribute is written in CSS's value definition syntax
(`svg2/types.md#syntax`): lengths, numbers and integers, percentages,
angles, colour channels, number lists, points, viewBox, a transform
property's functions, filter functions, media queries. Path data and the
transform attribute have grammars of their own (`svg2/paths.md#PathDataBNF`,
`css-transforms-1.md#svg-syntax`) and take none. A math function that needs
the viewport or the font (a percentage of a length, em, vw) is evaluated
each time its length is resolved; where a number is resolved as it is read
(opacity, an integer, a colour channel), one that needs them is invalid.
An infinity is clamped to 3e38, the largest number the parser keeps, and a
negative result where a plain negative value is invalid is clamped to zero
(`#calc-range`): rx calc(-5px) is 0, rx -5 is auto. round(line-width) snaps
to whole px, the renderer's device pixel before its output scale.

## D31. The viewport units are of the document's own size

`css-values-4.md#viewport-relative-lengths`: vw, vh and the rest are of the
initial containing block. The document's own size (D10) is what it lays out
in, stretched to the pixels it is drawn into (README, D51), so the viewport
units are of that size. Before, they were of the output pixels, and a
document drawn at twice its size had twice the vw in its user units.

Width and height media queries likewise see that logical viewport, not
the number of output pixels or the viewBox's user-coordinate dimensions.
The C API unit renders a 64 by 16 document with a 16 by 16 viewBox into
both 16 by 16 and 256 by 32 pixels; the same width/height condition applies
to both. Five real responsive diagrams in the review selection distinguish
these contexts: at a 256 px viewport their small-screen branch changes
opacity, stroke width or the selected geometry, and at the document's 1400
px the large-screen branch applies.

## D32. A value is read from its tokens, its escapes in them

`css-syntax-3.md#syntax-description`: any code point may be escaped in an
identifier, and the tokenizer keeps an escaped delimiter part of its token.
The renderer reads every CSS value from its tokens (css-syntax-3 4 and 5):
fill: \6c ime is lime, an identifier of four letters, and rgb\28 0 255
0\29 no colour but an identifier, numbers and a dimension, invalid. Before
the renderer had a tokenizer it read values from their text and undid a
value's escapes first, which made rgb\28 0 255 0\29 green. Presentation
attributes are read as CSS too (`svg2/types.md#presentation-attribute-css-value`),
their comments and escapes as the tokenizer reads them; so are other
attributes written in CSS's value syntax, viewBox, points and number lists.

## D33. Dynamic pseudo-classes are valid and never match; a link is unvisited

`selectors-4.md#invalid` leaves open whether a pseudo-class a renderer never
activates is unsupported, invalidating its selector list, or always false.
The renderer has no pointer, focus, target or history, and takes :hover,
:active, :focus and :target as valid and never matching, so the other
selectors of their list still apply. An a element with an href, in either
namespace, forms a link (`svg2/linking.md`), and so acts as the source
anchor of a hyperlink (`selectors-4.md#any-link-pseudo`): :any-link and
:link match it. Every link is unvisited, as `selectors-4.md#link` allows,
so :visited never matches (`css-link-state`).

## D34. Presentation attributes are below every author rule, layered or not

`css-cascade-5.md#preshint` lets a document language put its presentational
hints in the author origin, "for example, SVG11 maps its presentation
attributes into the author origin", and SVG 2 says they "contribute to the
author level of the cascade, followed by all other author-level style
sheets" (`svg2/styling.md#PresentationAttributes`). With cascade layers that
reads as an unlayered sheet, which beats every layered rule; the same
module's changes, though, record that "presentational hints use the author
presentational hint origin instead of layers" (issue 6659), an origin below
the author's. The spec says both; the change is the later word, made for
this very question, and the renderer takes it: presentation attributes
are of the author presentational hint origin, below every author rule,
layered or not, and above the user agent's. revert rolls them back with the
author origin; revert-layer reaches them after the earliest layer.

## D35. A color() of an unknown space is no color, as its grammar has it

`css-color-4.md#color-function` says a color() whose space name matches none
of the predefined ones is an invalid color, whose used value is opaque
black, and shows it with a misspelt profoto-rgb. Its grammar, though, takes
only the predefined names, <predefined-rgb> and <xyz-space>, so such a
color() does not parse, and a declaration of it is invalid and ignored. The
spec says both: the prose speaks of an <ident> naming the space, which the
grammar, the definition of what parses, no longer takes. The renderer takes
the grammar: the declaration is dropped, and the property keeps what it
had, an inherited or initial value or a presentation attribute under it.

## D36. A percentage dash is a length, which pathLength scales

`svg2/paths.md#PathLengthAttribute` says pathLength "has no effect on
percentage distance-along-a-path calculations", and that zero scales "any
non-percentage value" to infinity. The percentages it means are those of
the path's own length: text on a path's startOffset, motion's key points,
which text and animation draw, both out of scope. A percentage of
stroke-dasharray or stroke-dashoffset is not of the path but of the
viewport's normalized diagonal, a length, and painting says that "each dash
and gap length is interpreted relative to the author's path length" with
no exception, its stroke shape scaling every dash position alike. The
renderer scales it as any other dash; the statement is left out as text's
and animation's.

## D37. A use whose reference resolves to nothing has an empty box

`svg2/coords.md#TermBoundingBox` says an element in the rendering tree
referencing an unresolved resource still has a bounding box from its
attributes, "`<use href="#bad" x="10" y="10"/>` would have a bounding box
with an x and y of 10 and a width and height of 0". Its algorithm, though,
gives a use the union of its shadow tree's children, starting from
(0, 0, 0, 0), and a use that references nothing has none: an empty box,
which adds nothing to an ancestor's. The spec says both: the sentence
describes a box the algorithm, the text's way to compute it, does not
make. The renderer computes it: such a use has no box, and its group's
box is what the rest of the group makes. A shape whose paint resolves to nothing keeps the
box of its geometry, which both readings give it.

## D38. A viewport whose overflow clips flattens a preserve-3d

`css-transforms-2.md#grouping-property-values` makes overflow of any value
but visible or clip flatten an element with transform-style preserve-3d;
clip does not. An SVG viewport that clips, though, cuts what it holds at
its edge in its own plane, while the planes of a 3D rendering context it
established would be laid over its parent's space past that cut, the
renderer drawing each plane apart. It flattens on overflow clip as on
hidden: its content is drawn in its plane, cut there, as its overflow says.

## D39. The outermost svg's CSS box draws nothing

CSS gives the root element a box with border, padding, margin, an outline
and a shadow; SVG 2 says nothing of them for an outermost svg. The renderer
has no host to lay that box out in (D10): the box is the document's own
size, stretched onto the raster (D51). Border, padding, margin and
box-shadow draw nothing and take no room from the viewport, and an outline,
which lies outside the box, falls past the raster.

An outline on the root must not become an outline of its content bounding
box. The outer CSS box is outside this API, including inset outlines;
explicitly inherited outline values still apply to graphic descendants.
`outline-root-box` checks a transparent, partly empty viewport and both
forms of inheritance, so a full-viewport background cannot hide the error.

This does not discard the curved content edge of a root image. CSS
Backgrounds 3's corner-clipping rule clips replaced content to that edge,
even with visible overflow. `border-radius` and its corner longhands use
the root's box (D46), its px the document's, stretched onto the raster
(D51); there is no border or padding to subtract. The root's background is
the canvas's and stays unrounded (D52). `root-border-radius` and
`root-border-radius-box` check the curve and its intersection with a root
clip-path independently of the viewBox. Graphic descendants have no CSS
layout box, so these properties do not round their geometry.

## D40. Languages are matched as written; an instance's is its host's

`selectors-4.md#the-lang-pseudo` canonicalizes the content language and
each range, and converts them to extlang form (RFC 5646, 4.5), before the
extended filtering. Both need the IANA subtag registry, its preferred
values and extlang prefixes, which the renderer does not carry: it filters
the tags as written, ASCII case-insensitively, and an ill-formed tag or
range matches nothing. `svg2/struct.md#LangSpaceAttrs` takes an element's
language from xml:lang, then lang, then its parent; SVG does not say where
an instance of a use's shadow tree gets its language past its root. DOM
gives a shadow tree's root its host's, so an instance's language is the
use's, not that of the element it copies.

## D41. feImage draws an element as a use of its subregion

`filter-effects-1.md#elementdef-feimage` renders a referenced element
"according to the behavior of the use element", in the user space
primitiveUnits gives, and says no more of the feImage's x, y, width and
height than that they are its subregion. The renderer takes the subregion
for the use's x, y, width and height: the element moves to the subregion's
corner, a symbol or an svg becomes a viewport of the subregion's size, and
the element inherits from the feImage. With primitiveUnits objectBoundingBox
the element lies in the bounding box's units, as the spec says. Before,
an element of percentage lengths was stretched from the viewport to the
subregion, and a symbol drew nothing.

## D42. A length of a unit in bounding box units is of the box's user space

`svg2/coords.md#ObjectBoundingBoxUnits` speaks of fractions and
percentages of the box, and puts the box's matrix into the transforms as
"a new user coordinate system"; the attributes' grammar takes lengths. A
percentage is the fraction it names; a number is a fraction; any other
length is resolved as lengths are, its px a user unit, its em the element's
font-size, and is a distance in that user space, so the box's matrix scales
it. Before, its unit was dropped and 0.25em read as 0.25.

## D43. A declaration's plain number is a length, as in the attribute

`svg2/types.md#presentation-attribute-css-value` lets a presentation
attribute give a length as a plain number and disallows it in the
property's values, so style="font-size:10" would be invalid. Its meaning
is plain, a number of px as the attribute reads it (README, the goal,
rule 3), so a declaration takes a plain number where the attribute does,
in a style attribute or a style sheet alike: a sheet's width: 128 is 128px
(`presentation-numbers#sheet`). Before, a sheet's width or height of a plain
number was dropped.

## D44. A template's content inherits from the server that uses it (D9)

Inkscape writes its stock patterns with the colour in the template's style
and its content without one, used through a pattern of nothing but an href
and a patternTransform; `svg2/pservers.md#PaintServerTemplates` makes the
content that pattern's own children, inheriting from it, so they paint
black, the initial fill (D9). The renderer had drawn such content
inheriting from the template, where it is in the document; it follows the
spec now (`pattern-template-style#stock`).

## D45. A code point past ASCII is an ident code point in the spec's ranges

`css-syntax-3.md#non-ascii-ident-code-point` lists the code points past
ASCII an identifier takes, the ranges of HTML's custom element names:
U+00D7, U+00F7, U+00A0, U+2000 to U+206F and others are not in it. The
tokenizer reads UTF-8 by code point and takes those ranges: é is an ident
code point, and ×, a no-break space or U+2000 between two letters of a
class selector is a delim, which fails the selector and drops its rule
(`css-sheet-recovery#non-ascii`). Before, every byte past ASCII was taken
as part of an ident code point, as CSS 2 did.

## D46. The outermost svg's boxes are its CSS box

`css-masking-1.md#the-clip-path` and `#the-mask-origin` map the geometry
boxes of an element with a CSS layout box onto its CSS boxes: fill-box is
the content box, stroke-box and view-box the border box. The outermost svg
has one, the document's own size stretched onto the raster (D51), and its
clip-path, mask layers, mask border and filter apply in that box's space,
the viewBox aside, as a userSpaceOnUse clipPath does: a basic shape, a mask
layer's origin and clip and a mask border on the root are sized against
the box, in the document's px. Before, the renderer took the root's content
bounding box in its viewBox's units, which clipped
github/25__2544b1fee055fdd8, a 24 px icon with a circle on its root, wrongly
at any size but 24.

objectBoundingBox units, a clipPath's, a mask's or a filter's, name the
element's bounding box (`svg2/coords.md#bounding-box`), the box of its
content in its user space. On the root the renderer maps that box into the
root's box by the root's viewBox, where its clip, mask and filter apply.

## D47. An HTML style element is a style sheet

SVG 2 has HTML's link element bring style sheets into an SVG document
(`svg2/styling.md#LinkElement`) but says nothing of HTML's style element;
HTML processes a style element in its namespace wherever it is connected,
in any document, its sheet the document's. Real files write one: 6 harvested files of the corpus (spaCy's displaCy among
them, whose arrows its sheet colours), which drew their elements
unstyled. The renderer reads an element of the XHTML namespace named style
as a style element of its nearest SVG ancestor, its media and type
attributes as SVG's; any other element of that namespace stays foreign
and drawn by nothing.

## D48. A duplicated edge that cuts a pixel holds the inside's colour

`filter-effects-1.md#attr-valuedef-fegaussianblur-edgemode-duplicate`:
duplicate extends the input image "by duplicating the color values at the
given edge". Where the edge of the input lies inside a pixel, as a filter
region on a bounding box drawn at most sizes does, that pixel stores the
part of it inside the region, its colour scaled by its share; duplicating
it as stored put a pale or transparent band one pixel in from the edge of
a feConvolveMatrix whose kernel sums to 1 and a blur with edgeMode
duplicate (W3C filters-conv-05-f). The colour at the edge is the inside's:
such a pixel is read as what it stores over its inside share, the part
outside the edge holding the same colour, as the mode says. Wrap and
mirror bring other pixels across the edge and keep the pixels as stored.

## D49. A stroke is the sweep of its normals, with no hole

`svg2/painting.md#StrokeShape` defines the stroke as the union of what each
segment's normals sweep, a half width to each side, of the joins at its
corners and of the caps at its ends: a circle stroked wider than its
diameter is a disk, and a tight loop or a returning tip is covered wherever
a normal reaches. The text gives leeway for speed (D1), which the renderer
takes only in flattening curves within its tolerance; it leaves no hole
where an outline of offset curves would turn its inner side inside out.
The units compare with the sweep itself, drawn as polygons filled nonzero
by `tst/gen/sweep.py`, through the fill rasterizer and not the stroker:
`stroke-folded-open#opposed-bends`, `stroke-hairpin-tip`,
`stroke-hairpin-subdivision`; circles and windows inside the sweep are
plain shapes (`stroke-wider-than-shape`, `stroke-shape-union#circle`,
`stroke-closed-curve-bands#tight-circle`, `#tight-ellipse`), and the
witnesses certify interior squares by the normal equation
(`stroke-normal-witnesses`, `stroke-returning-cap-witnesses`,
`stroke-closed-normal-bands`, `stroke-closed-curve-bands`). Before, the
renderer kept the inverted inner offset, and its hole, on closed curves
tighter than the half width, on tiny open loops and at returning tips,
with exceptions where that cut ink the normals cover.

## D50. A focal point is on the end circle only when it is

`svg2/pservers.md#RadialGradientNotes` draws a focal circle outside the end
circle as a cone, areas outside it untouched, and gives a focal point on
the end circle its own rule. On is exactly on: the circles as resolved,
within eight roundings of their distance in the values derived from the
document's, none in the precise mode (D61). A focal point a hair
outside, as an editor's rounding may leave one, is outside, and draws the
cone, its later circles sweeping back over the end circle when padded
(`gradient-radial-focal#focal-rounded`). Before, one within 1/4096 of the
radius was taken as on.

## D51. The root's box is the document's size, its px stretched with it

`css-backgrounds-3.md#root-background` sizes and positions the root's
background images in the root's box and paints them over the whole canvas.
The renderer's root box is the document's own size in px (D10), and the
document is drawn stretched onto the raster it is given (README): the box
and its px stretch with it, as the content stretches with the viewBox. A
background-size of 15px is 15 px of the document, 30 pixels when it is
drawn at twice its size, and a side stretched more than the other
stretches its px more. Every length of the root's box takes the same
stretch: its border-radius (D39), its transform, its clip-path, mask and
filter (D46), as the viewport units do (D31), one model of the document
laid out at its own size and drawn at another. `tst/canvas_scale.py` draws
backgrounds, a clip-path, a radius, a mask and a transform on a root at
other sizes, uniform and not, against the same document of that size.
Before, a px of the root's box was a pixel of the raster.

## D52. The canvas is painted into the root element group, under its effects

`compositing-1.md#pagebackdrop`: "The canvas background is painted into the
root element group, and any filter, clip-path, mask and and opacity for the
root element is then applied, before compositing into the root group";
`css-backgrounds-3.md#root-background` has the root element not paint it
again. The renderer draws so: a root of opacity .5 fades its background
with its shapes (`render-root-background-opacity#canvas`), its clip-path
clips the canvas (`root-border-radius-box`), its content blends with the
canvas, its backdrop in the group (`render-root-background-backdrop#child`),
and its own blend mode composites the group into the root group, which is
clear, so it changes nothing (`render-root-background-blend#canvas`). The
rounded corners of the root's box clip the image the root draws, its
content, and not the canvas, which extends past the box; they clip inside
the root's effects, as an element's overflow clip does. Before, the canvas
was drawn under the root group, outside the root's effects.

## D53. Path data takes a number's trailing point

`svg2/paths.md#PathDataBNF` drops SVG 1.1's numbers with a point and no
digit after it, "23.", and lets user agents accept them where the parse is
unambiguous; such a number's meaning is plain, the digits before the point
(README, the goal, rule 3). Inkscape writes them in its own stock patterns,
Ermine's spots among them ("M 675.437,501. C 637.586,501. ..."), in 30
harvested files. The renderer read the digits and failed on the point after
them, which drew the command the number ended and nothing after. It takes a point after a number of digits alone as that
number's end now, and in a number with a point or an exponent still as
the next number's start.

## D54. A pass draws and measures a bounded number of elements

SVG sets no bound on how often a document instances its content: a group
of two uses of the group before it, 40 deep, is 2^40 instances in 2 KB,
and patterns and markers of patterns and markers multiply the same way.
The renderer drew and measured them all, 22 levels taking 44 seconds.
Each pass over a document, a drawing or a measure of its size, now visits
at most each of its own nodes twice and 2^19 elements more, and draws or
measures nothing past that; a use's box for context paints is measured
only when a context paint asks for it. The allowance is fixed rather than
by the source's length: 32 elements a byte let the fuzzer splice a 277 KB
map into the 40-deep chain and draw 9 million elements, 3.3 GB of
operations, while a rotation fractal of the corpus, 13 824 instances of one
polyline in 3.4 KB, needs 135 224 and lost the last of them. The fractal is
the most any file of the corpus visits; the spliced chain stops in a fifth
of a second.

A complete standalone pattern program may be reused without visiting its
nodes again. Its tile geometry, viewport, reference chain, and use, marker
or image binding must match; placement, opacity and the sampled tile window
remain each paint's own. A partial program, or one that changes reference
or binding state, is not shared. This keeps the same visit budget while a
finite graph of repeated patterns can finish instead of expanding as a tree.

Nor is anything drawn that is nested past 256 levels. What an element holds
is a level deeper than it: its children, and what clips, masks and filters
it, so that a chain of masks, of clip paths or of filters' images is as
deep as it is long, as one of uses, patterns or markers is. Those three
were followed as far as the document made them, and a chain of 4000
overflowed the stack in every mode. Of each kind the longest chain that
draws and the one past it are in `render_boundaries` (`deepest-*`,
`too-deep-*`, `long-*`).

The renderer goes down the nesting a call a level, and a level keeps on the
stack only what its content is lowered with: the element's style, the map
to its space and the groups it opened. What is found before the content,
of the element, its clip, mask, filters, pattern tile, layer or plane, is
found by functions that return before the content is entered, and so is
the style of an ancestor a referenced element takes its own from. With all
of an element on the stack, 256 levels took in the precise mode, whose
numbers are 48 bytes each, 8.9 MB of plain groups and 16.2 MB of the planes
of a 3D rendering context, where a stack has 8: three units drawn in it
ended in a segmentation fault, and in double a chain of 300 patterns under
filters took 8.2 MB. At the limit of depth the deepest of every kind takes
now at most 0.9 MB in float, 1.2 in double, 2.0 in long double and 5.3 in
the precise mode, there a chain of filters' images, plain groups 1.2
(`precise-deepest-*`).

## D55. A Bézier that turns back at a cusp ends flat there

`svg2/paths.md#TermPathDirection`: at a cusp of a Bézier the direction is
undefined, and one between the incoming and the outgoing directions should
be used. One direction has one normal line, and the swept stroke of
`svg2/painting.md#TermStrokeShape` ends flat at the cusp, its points' normals
near it all along that line: a cubic or quadratic whose speed is none where
it turns back ends square there, with butt caps or not
(`stroke-cubic-cusp#cubic`, `path-direction#cusp-fold`). A turn whose speed
is not none, however tight, is smooth, and its normals sweep round it.
Before, a cusp with nearly opposed tangents swept a half-circle.

## D56. A distant light's azimuth is of the local frame

`filter-effects-1.md#element-attrdef-fedistantlight-azimuth` gives the
azimuth in degrees from the x axis, and the filter region's axes are those
of the local coordinate system (`filter-effects-1.md#FilterEffectsRegion`);
`#operating-coordinate-space` scales relative values to the operating space.
The azimuth is the local frame's, as a point or spot light's position is
in primitiveUnits: turning or reflecting the element turns its light with
it. The source's Sobel slope is mapped to primitive units, where the light
is. `fe-distant-light-transform` tests reflections, a quarter turn, diffuse
and specular light, the point-light case and retained scale. Before, the
azimuth was fixed in the output frame.

## D57. Meshes are drawn as the SVG 2 draft of 2016 defines them

The current SVG 2 paint-server chapter omits meshes; its Candidate
Recommendation of 15 September 2016 defines them, and that chapter is kept
in `dev/spec/svg2-2016/pservers.md`. The renderer draws meshes as it says,
each patch a Coons patch, `S = S_C + S_D - S_B`, its corner colours
interpolated over the unit square bilinearly or bicubically
(`#MeshPatchPainting`). Bicubic takes the draft's derivatives along the
grid's rows and columns: the secants over the distances between corners,
their mean inside, none at an extremum, at most three times either secant;
at the ends the derivative of the quadratic through the end and the next
corner, and along a line of one patch the secant; the cross derivatives
none; each corner's derivative times the patch's side there, in the Hermite
patch, opacity a channel as the colours are. The draft's end formulas carry
two slips, a condition of n > 2 that leaves n = 2 out and a first index of
1, whose evident meaning the renderer takes. The first stop of every patch
past the first has its corner's colour from a patch before (`#MeshStructure`)
and a stop of no colour is black, as stop-color's initial value. In box
units a percentage of x or y is of the box. The draft names the mesh's own
transform `transform`; the other gradients' name for it, gradientTransform,
which real files write, is read where transform is not given (README, the
goal, rule 3). `mesh-reference-bilinear` and `mesh-reference-bicubic`
compare with the formulas at pixel centres, written independently.

Before, the renderer took Inkscape's bicubic, Hermite colours sampled on an
eight by eight grid between which it interpolated bilinearly, doubled the
end derivative of a line of one patch, let a later patch's first stop
recolour a corner, made a stop of no colour transparent, read percentages
of the viewport and no transform attribute.

## D58. A row whose exact sweep costs too much is sampled

The rasterizer integrates each row exactly, sweeping a line down it from
event to event: an edge starting or ending, two edges crossing. Edges
that keep crossing within a row make that work grow with the crossings: a
line dashed every 0.0005 with round caps is 48 000 dots, each overlapping
the thousand beside it, and the two rows it covers took twelve seconds
with the exact bands before. SVG 2 leaves leeway to deviate from the
ideal stroke shape for performance (`svg2/painting.md#StrokeShape`, D1).
A row whose sweep would take more than 2^21 steps, its events, the edges
they move or pass and the sorts of them, over two and a half times the
most crowded row of the corpus drawn at the size of its references
(791 979, inkscape/70eb5ff5fffa5a9a), is drawn again on scanlines, sixteen, or down
to four where many edges cross them, each with its exact coverage along
x. The order of the edges goes on from row to row; it is sorted afresh
only at the top of the raster or below a sampled row, and that sort
counts toward the limit too. No corpus file reaches the limit.
`raster-work-limit` draws a row of the dots, too many to sort, and a
column of them, crossing past the limit in every row, against the plain
lines the dots unite into; and a wide line dashed into a hundred thousand
slivers, too many to sort into an order, against the band it half covers.

## D59. A drawing paints a bounded area

D54 bounds the elements a pass visits, not what they paint: gecko's
explosive-use draws a full disk at every one of the 2^50 instances its
uses make, and the visits D54 allows were some 30 000 disks over the whole
canvas, 4.2 of the corpus's 87 seconds at 512 pixels. Fills now paint at
most 2^11 times the area of the canvas, each counted by what of its box the
layer it draws on holds; a fill past that, and every fill after it, is not
drawn. The most any file of the corpus paints is 305 canvases
(openclipart/173885); explosive-use draws some 2 600 disks in a tenth of
its time, and only the rim pixels a disk barely covers come out lighter
than after 30 000. `paint-budget` paints 1024 canvases and then 4096
halves of one with a few dozen elements: a fill after the first shows, one
after the second does not.

## D60. A stroke's outline keeps to the chords of its hair-fine points

The outline of a stroke of a flattened curve has two offset points at
every smooth point, the end of one segment's offset and the start of the
next's, a small step apart, and the chord between a point's neighbours
lies within a sagitta of the arc they stand in for. SVG 2 leaves leeway to
deviate from the ideal stroke shape for performance
(`svg2/painting.md#StrokeShape`, D1). A point of a stroke's outline within
2^-9 px of the chord from the last point kept to the one after it, and
between them, is left out, as are those before it while each keeps as
near; a run of them ends at sixteen. The outline moves by under 2^-9 px, a
twelfth of the flattening tolerance of 0.025 px the curves already take.
Fills keep every point: the rasterizer's units measure slivers finer than
that, and an aliased shape takes its pixel centres, which a hair's move may
carry across an edge. A fifth of the corpus's stroke outline points go, and
with them the edges they made: 65.2 to 62.9 seconds at 512. Of the corpus,
two thirds of the files come out the same, the rest within 2/255 but five
within 4/255. `stroke-outline-chords` draws a wide stroke of a circle
against its annulus, a polyline that wiggles by a thousandth of a pixel
against its band, and a cubic hooked back a hair at its start, whose tip's
outline points lie thousandths of a pixel apart, some behind the chord.

The precise mode passes over the same points: it draws with the same
algorithms (D62), and this test is one of them. Made of its numbers
alone the test was dear. A point of a stroke's outline is there a
fraction of a thousand bits and more, its denominator its own, and with
the test's products of four such lengths the units and expected drawings
took 1.35 times as long and a sample of the corpus, every hundredth
file, 1.77 times. So a contour's points are first placed in whole steps
of a power of two, each between two steps a word holds, and the test is
made of those brackets in words of 128 and 256 bits: where it holds, or
fails, for every number in the brackets it does for the points, and
where the brackets do not tell, at a right angle or a point on the
test's very bound, the numbers themselves are taken. The decisions are
the numbers' own: each of the 1574 drawings and 188 corpus files that
the test made of the numbers alone draws comes out the same, and a
build that makes both tests of every point found none they differ on.
In the corpus sample the brackets tell 95 tests of 100, and the placing
and the tests left to the numbers are a third of a hundredth of the
mode's work. The units and expected drawings take 0.96 of the time they
took with every point kept and the corpus sample 1.05: a chord between
two points kept is a longer fraction than the short steps it stands
for, and the exact pixels (D64) cost more to cut by it, in some
drawings twice the work. Of the 1579 drawings the mode drew with every
point kept, 65 come out otherwise; `outline-points-passed` in
`tst/render_boundaries.py` is a ring two of whose pixels were a level
off the other modes'. A contour wider than 2^50 px has no such places,
and points nearer each other than 2^-59 of their contour's width are
one to them: there every test is made of the numbers.

## D61. A drawing is made at a precision it reports it lacks

`svg_document_render` takes a precision: float, double, long double
(D67), or precise (D62). The first three compute by the same algorithms:
the renderer is one template on its numbers. Each draws what the next
precision draws or fails with `SVG_RENDER_PRECISION`, long double's next
precise, so a client draws at float, then at double, then at long double,
then at precise, as the driver does by default (`--precision=auto`). A mode fails
where a decision or a position it computes could come out otherwise at
the next precision: the renderer notes it as it goes and fails at the end
of the lowering or of the raster, so no layer or plane is left behind.
Its margin is how much more it rounds than the next: float the difference
of float's unit roundoff and double's, double that of double's and long
double's, and long double its own, precise not rounding.

A decision on a computed value takes its outcome only where the value is
further from the bound than the margin can carry it: eight margins of the
magnitudes it is computed from. Within that band the mode notes that it
lacks precision and decides as the value says. The exact cases the
renderer recognizes in computed geometry take a tolerance, by what a
wrong outcome costs:

- Coverage, 2^-10 px: whole tile and repeat counts, a layer placed on
  whole pixels; a dash that ends at a vertex; tiles that fill a
  background or border image area, and one that passes it. Taking the
  case wrongly moves coverage by under 2^-10 px.
- A box's side, 2^-17 px: a layer's or a pixel box's side that near a
  whole pixel is on it, else the box takes the pixel the side reaches
  into. That is half a stored unit of coverage, the most of a pixel no
  stored value shows; a side taken onto the pixel's edge from further in
  left out a share that what is drawn next may make opaque, as a gamma
  does the alpha of a flood 0.00009 px wide (`filter-pixel-box-epsilon`).
  A side is noted only where the two pixels it could take are apart
  within the limit it is clamped to.
- Sampling, 2^-20 px: an image on its native grid or placed on whole
  pixels, a pixelated image at a whole multiple, a nearest texel on a
  boundary, a kernel unit of one pixel. These change the filter, and an
  image shifted by 4.0001 px must stay smooth (`image-native-grid`), as a
  kernel unit of 1.0001 must stay spaced.

The degeneracies the specs define on values are decided on the values as
authored and resolved, in double: an arc to where it starts, a gradient
vector of no length, radii of no size or below zero, a kernel that sums to
zero and its divisor, a paint server's singular transform. A map is
singular where its determinant is exactly zero, that of its rows scaled
by powers of two with the products' difference to the last bit; one within
the rounding of zero, or whose inverse is past the range, is noted.

Values derived from the document's compute in double, or in long double's
numbers in long double: CSS math, colours, units and transform functions,
and path data keeps its points in double until they are stored, so each
rounds to float once. Long double reads the document's numbers as written,
each cast to it once (D67), and the precise mode computes them exactly,
from the decimals as written (D62). A length given by a math function is
evaluated again where long double resolves it. The specs' decimal
constants, a filter region's -10% and 120%, the ratios of absolute units,
the colour spaces' matrices and transfer functions, the filters' colour
matrices, are their decimals rounded once to each mode, long double's to
its own bits, where double's of the same digits would be off past them;
pi and e are long double's to its own bits, and so is an exact ratio of
whole numbers. So do the cubics of a path's arcs, the corners of
a mesh, which add relative edges along its rows, a gradient's frame (a
linear one's vector over its length squared, a radial one's centre from
its focus and the leading term of its quadratic) and the edges a border
image's slices cut through its texels. An angle is read in double and its
whole turns taken off before it rounds, as a dash offset is its whole
patterns, of the pattern's length as authored: rounded first, a large one
would turn or move by its rounding. A coordinate of path data past the
floats' range, of which the spec asks a viewer for the finite floats at
least (`svg2/types.md`), is drawn as it is, as is an arc within the range
though a float's squares of its radii overflow: double holds them, and
float notes that it lacks the range (`stroke-infinite`,
`path-arc-infinite`). An angle in degrees within 32 roundings of the
values derived from the document's of a multiple of 90, as a unit's
conversion leaves 100grad, is that multiple,
its sine and cosine exactly 0 and ±1: of a transform, an arc's axis, a
marker, a distant light, a spot light's cone, a hue rotation and a CSS
gradient. A marker's direction along an axis is a multiple of 90 exactly. A parsed
number, point or matrix entry that is finite and not zero but that the
mode holds no normal number for is noted.

Positions, which the mode computes in its own precision, maps included,
are noted where their rounding can move them by over the flattening
tolerance of 0.025 px: the curves already keep to the shapes they stand
for only so closely (D1), and two precisions that flatten a curve each
its own way within it draw it up to 8/255 apart, so a mode that kept its
positions closer than that would fail for differences of its own
approximations. Over the corpus at 256 px double lacks precision in 4
files and long double in 3 of them, which precise draws; wherever double
draws, long double draws within 8/255 of it. A map keeps the magnitudes of the terms it was
multiplied from, entry by entry, which a cancellation leaves larger than
its entries: a product's are the product of its factors' magnitudes, so
that a scale along one axis does not weigh the other, and a viewBox's
scale, where its size is the difference of its sides, the magnitudes of
those; the root's viewBox and that of a box of the document's own lengths
map by the size as read, in every mode, which carries none of them; a fill's points, a stroke's reach, an image's texels and a gradient's
or pattern's paint are weighed by them against their reach from their
origin. Where the mode's numbers are narrower than the document's,
as float's are, a map of the document's values keeps them beside its own:
a transform as parsed, the root's viewBox and its stretch onto the raster
of the numbers and the size as read, an svg's or a symbol's of its own
lengths, a use's x and y, in a clip as well, a filter layer's origin and
its axes permuted, and the products and inverses of such maps,
made in double and rounded once, whose terms are then their entries and
the rounding of the products they stand for. A map of a value this
precision made, a percentage of its viewport, a bounding box, a marker's
place or a transform's origin, is not one. A path read from data, a
polyline's and a polygon's points too, keeps its points from its first,
of the numbers as read and rounded once, and a rectangle, a circle, an
ellipse and a line of the document's own place keep theirs from it,
built there; where its space's origin leaves
its positions short of the position tolerance and its first point bounds
them tighter, its fill, stroke, markers and clips are drawn from there, by
the map moved there exactly; an aliased shape's wherever its first point
bounds them tighter, as its pixels go by their centres, which any rounding
of its positions can carry across an edge. A gradient of the document's lengths is
placed so from its start, a radial one from its focus, its pixels' t
then of their reach from it; where that is still past the tolerance,
from the middle of the surface in its space, an exact value of the mode
there, where that is tighter. A drawing whose transforms move it back from
tens of thousands of units, which double draws as it is, needs no more
than float. A fill whose points reach so far past the surface it is
drawn on that their rounding takes that bound past the tolerance is
weighed, in float, where it is drawn: an edge is off where it crosses the
surface as its ends are, in the proportions its points there take of
them, and along its normal; one left of the surface only along y, for the
rows it spans; one past its right side, above it or below it not at all,
where no error carries it in across a pixel; a cubic by the most any of
its controls is off. Its edges are then cut in double to the surface grown
by a pixel, a part past a side taken onto that side along the rows it
spans, so that the raster computes with the surface's magnitudes, not the
points'; each point of an edge cut so is taken from the end nearer it,
so that a part next to the surface keeps its place however far the other
end is. A stroke's outline is not weighed so: past the surface its joins
are decided on points its rounding moves by more than the stroke is
wide, which no bound on its positions covers. Its path is cut instead,
in float and double, where its reach takes its positions past the
tolerance and it is not dashed: to the surface grown by the stroke's
reach and two pixels, its lines where they cross that, each point of a
cut from the end nearer it and a part's step the share of the line's it
is, its cubics that reach into it whole, a closed subpath taken round
from a point outside, through its start; and stroked from the surface's
middle. Within the surface the stroke is the whole path's, a cut end's
cap past it. A gradient's places are
weighed where they land on the surface, within the reach in its space of
the surface's corners; a padded one none of whose stops lands on the
surface, its t there past its ends by more than it can be off, or a
radial one's surface outside its end circle by more than a point of it
can be off, its focal circle within that, has no places to weigh: its
colour there is one end's. A path's points come with their steps, the vectors to them from
the points before them, made where and in the precision the points were
and rounded once: path data's from its numbers as read, in double in
every precision, so the next precision makes the same step from the same
numbers. A subpath's close takes the step from its last point back to its start,
which path data makes as it makes the others: a close whose step is none
comes back along the last segment, though the points' rounding left them
apart, and one whose step has length is a segment of its own along it,
though the rounding put them together. A close after a close of its
subpath has no length, whatever step the first took. A shape's steps are of its own
size, a rectangle's sides its width and height, a rounded one's less its
radii, an ellipse's arcs of its radii alone, and round as they do, not as
the shape's place; a line's, a polyline's and a polygon's are its
numbers' differences, made as path data's are. A stroke takes its segments' directions, its close's
and its cubics' arms, powers and chords from them, a marker its
directions and a dash the lengths it measures; a direction turns by its
step's own rounding, not by its points' over its length, which in float,
past a few hundred units from the origin, turned a segment of a twentieth
of a unit by a thousandth of a radian. A step a map takes rounds as the
terms of the map do, which a cancellation leaves larger than the step:
their excess over it is of its rounding too. Where a step is its points'
difference, as a mapped path's is, a stroke's direction along a line
segment turns by its points' rounding over the segment's length, which
moves the outline by as many half widths: a bevel's ends as far, a miter's tip by as much over one and
the cosine of the turn, a round join or cap not at all; a curve's tangents
turn so over its extent. A dash's pieces carry the arms, leans and
reaches of the points they take, and its joins where it is cut at a
vertex weigh them as a stroke's corners do. A cubic of a stroke is straight only where its
controls are exactly on its chord; one whose controls are off it by no
more than the rounding of its points, each within a rounding of the
largest of its coordinates and so the products off the chord within 20
roundings of that by the chord's length, could be straight in another
precision. It is taken as the values say, and taken as curved its ends'
tangents run along its arms, as far from the chord's direction as their
controls are from the chord over the arms' lengths: the corners there
weigh that turn with their points' rounding, as the straight cubic's
would be weighed. Where the mode's points round coarser than the steps,
as float's do, the controls are measured from the start by the steps,
their rounding that of the cubic's own size. Whether a cubic of path
data lies along a line, which decides whether a stroke turns back on
it with a cusp or sweeps round, and so whether a stroked one is
straight, is decided where the data is read, on its numbers as
written: the decimals' differences from its start and their cross
products, exact in 128 bits, each decimal of no trailing zeros one way
written. Where a number has more digits than that holds, it is decided
on the doubles read, their differences exact where they are near and
their cross products by Kahan's product, none exactly where the product
is none. Every precision takes that answer, precise too: a cubic whose
decimals lie on a line lies on it in every precision, though the
doubles they are read as leave it off the line by their rounding, and
none draws a curve of it that another draws straight. Where neither
decides, a cubic within the rounding of its powers of a line that turns
back on it is noted, a float's powers of its rounded steps. The
miter limit is decided past the turn's wobble. A dash's cuts carry the
rounding of the distances that advance them: a segment's by its step's
reach, a part of a cubic by its steps' reach over its share of the
parameter, the sums of the dashes advanced by their roundings as they
fall, which a sum and its rounding, two terms that add to the terms
exactly, give, and a path length that scaled the dashes by its own. A
dash cut where a cubic ends, which a precision may not tell from its end,
leaves the end alone, come to along the cubic: the piece of no parameter
had left its end the way the cubic leaves it, past the end, and turned
back there in a half circle of the stroke. A box
with no extent along an axis its path's steps go along, its place's
rounding having taken it away, is noted where a decision rests on its
having none: a paint, a clip, a mask or a filter of its bounding box; and
so is a viewBox whose size the rounding of the sides it makes takes away,
which every use of it would take as empty. A
stroke past the finite numbers and a fill whose bounds are lost are noted
too. A shape's extent its place's rounding takes away, and two points of
path data apart that the mode puts together, are not: their steps keep
their directions, and the rounding moves their positions by no more than
it may wherever they are within the position tolerance.

The raster's sweep computes in the mode as well, and decides so that its
roundings cannot carry an order past the edges' own extent. Whether two
edges cross before the first of them ends is decided along x where it
ends, at its end point exactly, not by where their lines meet along y: an
edge level but for a rounding of its ends, as a stroke's chord over its
merged collinear points is, rises by a rounding or two in all, at any
precision, and its line meets a wall pixels past its end within a
rounding of that end. Taken as a crossing, the wall kept the wrong side of
the edge after it down the raster (`raster-level-rise`,
`openclipart/314715` in double). Decided so, the sweep's roundings move an
edge in the order by a rounding of its own width, and float needs no more
than its edges.

Computations that would lose their digits at any precision are taken
another way in every mode. A miter's cosine of half the turn is half the
normals' sum, and an inner corner's cut back over the square of the
directions' sum, where 1 + dot has no digits left near a turn back. A
vector's length whose square leaves the normal numbers is its larger
side's, scaled by the root of one and the square of the smaller over it.
A turbulence's lattice cell is its point's floor, and its place in the cell
the point less that, the spec's offset of 4096 added to the cell, not to
the point first, which rounds the place, in float to a 2048th of the
cell. An
arc's centre comes from how far apart its ends are for its radii, past 1
the chord's middle exactly, within it from 1 - s and 1 + s. A radial
gradient's roots are taken from the one whose terms add. A marker's
bisector turns the way the directions' cross product does; one within 32
roundings of its points of a turn back is one, a quarter turn short of
the way in. Whether the steps of path data into a vertex and out
of it, a close's too, turn back on each other, along one line the opposite
ways, is decided where the data is read, on its decimals as written, and
so are a polyline's and a polygon's points; every precision takes a turn
back so found. A plane within 512 roundings of its column of edge on
shows its front to backface-visibility. An image's inverse and a vector effect's
area take invert's determinant. An edge past the floats' range is cut
along its line where it leaves it, not clamped at its ends. Thresholds
of ours that are no mathematics, a stroke's device width of one past which
crispEdges samples centres and a morphology radius of a half rounded up,
are recognized within a millionth and the coverage tolerance, and taken
alike in every mode.

Where a value's rounding can still carry a decision, the mode notes it: a
vector past the finite numbers; a corner's or an end's direction along a cubic's control arm, by the arm's length; a
dash's ends by their points' rounding and that of the segments it spans,
adding as squares; an automatic marker angle, through its turn's reach,
its directions' steps' own where the path gives them; a
gradient's t within its error of a jump of the colour, a repeat's across
its restart, or where the error could move its colour, along the stops
it reaches either way, by more than a pixel at an edge moves when the
edge moves by the position tolerance, 0.025 of the whole, as a stop that
steep is an edge between its colours, a conic one's for each pixel
by its point's rounding over its distance from the centre, its start a
seam, a radial one's for each pixel by its quadratic's rounding over the
rate the quadratic changes at the root, not over the cone's opening, the
worst a direction can take, which bounds nothing where a focus on the
circle has its circles run off along the tangent through it; a radial
gradient's edge; a nearest texel's sample within its rounding of where
the texel changes; a filter layer's frame taken as an axis permutation,
its entries none within a millionth, where the test comes out otherwise
at either end of their rounding; a pixel
centre of an aliased fill within the rounding of its positions of an edge,
a level one too, which a fill's map and their reach from its origin bound
and a stroke's outline's own points; a mesh's points and
the centres along its outside; a spot light's cone; a blur's box size; a
turbulence's lattice past a level over its octaves; and a 3D cut through
pixel centres.

The heuristic thresholds of D1 and their like (a blur's deviation of 2,
a gradient's 256 stops per pixel, an image's mip levels, an arc's count of
cubics) are decided as the value says: either side draws within the
leeway the specs give.

Long double's bits have their own end. A turbulence whose lattice
coordinates pass them, as a base frequency of 1e30 makes them, has noise
whose fraction long double does not hold: it notes the lack, and the
precise mode draws the noise as the reference code defines it.

## D62. The precise mode is the reference the others are measured against

`SVG_PRECISION_PRECISE` draws with the same algorithms in a class of its
own numbers, exact under addition, subtraction, multiplication, division
and comparison. A finite one is k·2^−x·5^−y/n, of integers k and n of
any size with no factor two or five and none in common, n above zero, so
it is written one way. A double has n one, and so has a decimal; their
sums and products keep it and need no common divisor found, and a
quotient makes one. Beside the finite numbers the class has the zeros of
either sign, the infinities and not-a-number, as the C library's
functions and CSS's math give them, under IEEE's rules, and pi and e,
which take their value where they are computed with. Square roots, sines,
cosines, arc tangents, exponentials, logarithms and powers, pi and e, are
computed by their plain series, or square and cube roots by integer
roots, at a precision taken from a context: so many bits past the value's
leading one, and 32 more. Nothing transcendental is taken as exact; a
value comes out as the series gives it.

The drawing is made with that precision at 64 bits, then at twice as
many and on: the drawing that comes out as the one before it is the
mode's, a stable drawing. One that does not by 4096 bits fails with
`SVG_RENDER_UNSTABLE`. The mode takes no tolerance of a precision: an
angle is a quarter turn only exactly, and its guards find nothing to
note, their error zero. Pi and ln 2 are computed once for a precision, at
256 bits more, and taken to fewer by their leading bits.

Its numbers are held by a state the drawing's context gives each drawing
at one precision; a number carries the context, which its constructor
takes, so the compiler finds every place the renderer makes one, and an
operation reaches the state through its operands. A number whose parts
fit its own words, k, x and y in 64, 32 and 32 bits and n in 64, is held
in them, and an operation on such numbers that fits them needs no state;
only zero is made without a context. A number past its words is a block
the state keeps, its limbs in it. The numbers an operation keeps are
taken back by a collector when nothing points to them, the drawing's stack and the memory its context has handed out read
for what does; an operation's own are taken back when it returns. The
mode parses a path for each drawing, and its tables of numbers are made
where they are used.

Every operation is carried out at once and exactly: nothing is put off
or bounded in doubles, and the mode holds no double. What it decides, it
decides in its own numbers, as it computes: how a stroke's cubic is
divided, where a dash is cut along one, and which pixels a mesh's
triangle takes and what they hold were for a time decided in doubles and
only then computed exactly, a triangle's pixels within a bound on the
doubles' error. The units and expected drawings took 7% less time so,
201 seconds for 216, and one of the 1576 drawn came out otherwise, in
one pixel by 1/255; but a drawing the mode is asked for is one the
doubles did not do for, and a decision made in them rests on their
rounding wherever it is near its bound. A drawing whose
exact numbers grow past 2^21 bits is not one it can draw, and fails as
unstable through the fail of its context: the sum of one and
e^(−5·10^7), which a Gaussian of deviation 10^−4 takes, has 72 million,
and that of 4 and the coordinate 10^−1000000 path data may write 3.3
million. The largest the units make otherwise has some 720 thousand, at
a deviation of 10^−3, and products of it twice that.

It is slow. A stroke's outline, divided by lengths that are square
roots, and the sums over it take denominators of thousands of bits, and
most of its time goes to the greatest common divisors that keep them in
lowest terms; left unreduced they grow past any use. The units and
expected drawings took 2.3 times as long as when operations were put
off and bounded in doubles.

Its work at one precision is bounded where its caller bounds it. The
limbs of the numbers it makes are counted, with the steps of their
common divisors, and a library is created with a limit on them, the
last argument of `svg_library_create`, as it is with its other
settings: a drawing of one of its documents that makes more at 64
bits, twice that at 128 and on, seven times at 4096, fails as unstable
too, through the fail of its context. Zero is no limit, and the mode
then draws for as long as its drawing takes. How long is the file's to
say, not the mode's: a ring of 2513 dashes, which double draws in 4
thousandths of a second, takes it 23 seconds, and a drawing of three
mesh gradients among the fuzzer's seeds 14 seconds at 64 pixels a side
and 209 at 256. So the limit is the caller's, who knows how long it
can wait, and no constant of the renderer's, which ended drawings the
mode would finish as well. The fuzzer draws its inputs 64 pixels a
side and gives each two minutes under the sanitizers, 15 to 45 times
the seconds counted here: it sets 50 million, and the slowest of its
169 seeds that a limit ends takes half a second, where under a
thousand million it took 7 and ran out of the two minutes. The test
driver sets none, or what `--work` gives. Without one the mode draws
five of the units and expected drawings that a thousand million ended,
in 23 to 308 seconds: `raster-work-limit`, `stroke-folded-open`,
`stroke-round-dash-union`, `raster-fan-scan` and
`stroke-half-ellipse-caps`. The unit `exact-work-limit`, the combs
made for the cut's bound below, it does not draw in a quarter of an
hour. The other modes draw the six, so no unit reaches the precise
mode for them. `precise-work-limit-reached` and `-none` of
`tst/render_boundaries.py` draw one ring under a limit of a thousand
and under none, and its `exact-work-limit` multiplies numbers of 62
thousand bits past a limit of a thousand million.

It reads the document's numbers as they are written, exactly: the decimal
of each number a token, a length, path data or a mesh's edges give,
where float and double read the double nearest it and long double its
own nearest (D67). A reader that
saturates, as CSS's does at 3·10^38, saturates it at the same bound. Its
path data sums relative numbers exactly, and puts a quadratic's controls
exactly two thirds of the way to its control. What the decimals of path
data decide of its structure it takes as the other modes do (D61). A
decimal is k 2^−x 5^−y with n one, no dearer than a double: the expected
drawing of `stroke-linejoin-arcs`, hundreds of thousands of decimal
points, takes 2.6 seconds read so, and 2.9 read in double.

The document's own size is a number of the document too. A drawing took
the float the API reports for it in every mode: of a document 100.1
wide drawn 10010 px wide, an edge that halves a pixel lay 0.00008 px
off, and the pixel was 127 of 255 for 128 in double, long double and
precise. A drawing takes the size the document was read with, in
double, and a finer mode reads it itself and measures a root that gives
none in its own numbers; float keeps to the float, which stretched is
the raster. An angle's whole turns come off before it is rounded to the
drawing's numbers, so the angle of a hue rotation and those of a light
are the double read in float alone, and what the mode reads in the
others, as a transform's angle is; a turbulence's seed likewise. The
root of two is computed where 1.41421356 stood, in the ellipse through
a box's corner and in the bound of a square cap. No unit, expected or
probe drawing differs for it in float; in double `mask-layers` has 17
pixels another by 1/255, and in long double and precise
`filter-fixed-sums` turns its hue by 3e38 degrees as written.
`precise-root-size-as-written`, `precise-root-size-measured`,
`precise-hue-angle-as-written` and `precise-light-angle-as-written` of
`tst/render_boundaries.py` draw a document 100.1 wide and angles of
10^23 degrees and some.

## D63. A clip cuts the pixels its edge crosses exactly

`css-masking-1.md#clipping-paths`: a clipping path "is a region (in the
absence of anti-aliasing)"; a clipPath's children "conceptually define a
1-bit mask (with the possible exception of anti-aliasing along the edge of
the geometry)", OR'd together. The renderer drew a clipped group, then
scaled each pixel of it by the share of the pixel the clip covers. Where a
pixel holds the group's colour unchanged across it, that is its exact
area; where an edge of the group's content crosses the pixel too, it is a
product of two coverages that knows nothing of where they lie: a shape on
the clip's edge kept a quarter of a pixel for a half, a shape under
another showed through along the edge, and clip children meeting inside a
pixel left a seam. A rectangle recogniser covered the most common case, a
clip that is an axis-aligned rectangle, within 2^-10 px; past it the
product came back, a tilt of the sides by a rounding switching the result.

The renderer now draws the group as before, and recomputes each pixel the
clip's edge crosses, where the clip covers a fraction of it: the pixel is
cut by the edges of every fill of the group and of the clip into
trapezoids, between the levels where an edge ends or crosses another or a
side of the pixel; each piece takes the colour the group's program lays
there, its fills by their paints at the pixel, its groups by their
opacity, blending and clips, where the piece is in the clip; the pixel is
the sum of the pieces by their areas. A pixel wholly inside the clip keeps
the group's colour, and the group's shapes are laid over each other by
their coverages there, as everywhere. The clip of a group with a filter
scales the filter's raster, whose pixels are what they are across them,
and a mask scales its group as the specification has it; a group that
holds a group with a filter, a mask or perspective, or a layer drawn
apart, is clipped as before. The rectangle recogniser is gone.

`clip-edges-exact` checks a shape on its clip's edge, level and sloping,
shapes under it, translucent and opaque, crossing edges, children meeting
inside a pixel, a nested clip, an even-odd hole and group opacity against
exact rational areas of literal rectangles and a triangle.
`marker-viewport-fractional` checks a marker's viewport so.

## D64. Elements that meet inside a pixel are cut exactly

`compositing-1.md#simplealphacompositing` composites the colours at a
point; how a pixel holding several elements' edges is shaded the specs
leave to the renderer, and exact mathematics answers it: the pixel is the
mean of the colours the drawing lays over it. The renderer laid each
element over the pixels by the share of each it covers, as if the parts
of the pixel the elements cover were unrelated. Where one element's edge
alone crosses a pixel, that is its exact area, as the rest of the drawing
is the same across the pixel (D63); where two or more cross it, the
product of their shares knows nothing of where they lie: two shapes that
meet in a pixel left a seam of the colour under them, a shape over its
twin showed the twin along its edge, a stroke on its fill's edge let the
fill's edge through, and an outline over a clipped marker showed the
marker under it. D63 cut the pixels a clip's edge crosses; everything
else stayed a product.

The renderer now counts, for each program it draws and for each group it
draws apart, the fills, clips' shapes, clips' programs and masks' regions
and contents that cover each pixel of it in part. When the program ends,
each pixel two or more of them cover in part is recomputed as D63 does
for a clip's edge: cut by every edge of the program's fills, clips and
masks into trapezoids, each piece taking the colour the program lays
there, its fills by their paints at the pixel, its groups by their
opacity, blending, clips and masks; the pixel is the sum of the pieces by
their areas. Where every fill the pixel holds lays its paint in linear
light, as `color-interpolation: linearRGB` asks of its compositing
(`svg2/painting.md`), the pieces add in linear light too: a fill alone
over part of a pixel lays its paint by its share of it there, and so
the pieces must, or the pixel would change as a rounding moves a second
edge into it or out of it. A clip of several shapes counts each shape, as shapes that
meet may cover the pixel whole. A mask's region clips its content
(`css-masking-1.md#MaskElement`), and a mask whose content is a program
of fills is taken piece by piece as a clip's program is, its value on a
piece its content's luminance or alpha there.

Pixels drawn apart are images, each pixel one colour across it: a
filter's result, which its primitives compute on pixels, and a plane of a
3D rendering context or a drawing in perspective, drawn on its layer and
resampled. A group with a filter is a program of its own, cut before its
filters read it; the program it is in lays its result as it is, taking
its clip and mask piece by piece, and so lays a layer's pixels. Where a
clip's program holds such pixels, the clip scales its group's as it did.
The paints a fill lets go after it, an image's or a pattern's, are kept
until the program that may cut its pixels ends.

`seams-exact` checks shapes that meet, of one colour and of two over a
third, a shape over its twin, translucent neighbours, group opacity, a
shape on a clip's edge, a stroke on its fill's edge, a masked group's
content meeting a shape outside it and a multiplying group, against the
exact rational areas of literal rectangles. The expectations that laid
separate elements over by their shares are now cut so too: repeated
fractional rectangles (`raster-covered-rectangle`), the strokes of a
pattern's tile within its one pixel (`pattern-program-reuse`), separate
stroked paths (`stroke-dense-subpaths`), dense bevel strokes over their
fills (`stroke-dense-bevel-areas`, by a polygon cut in `tst/gen/pieces.py`),
a diagram node's stroke over its fill as a filter's source
(`filter-subpixel-shadow`), identical masks composited
(`filter-source-paint-edges`) and masks' regions and contents
(`mask-rendered-region`). Where a unit's expectation drew a plain shape
for pixels the unit draws apart, and an outline or another shape meets
its edge, the shape is drawn apart as well, by a filter or a primitive
that changes nothing (`css-calc-edges`, `fe-displacement-formula`,
`fe-duplicate-edges`, `transform-3d-contexts`, `transform-3d-functions`).

A pixel's pieces are found part by part. Down a part, each of its edges
is left of it, within it or right of it, by where it crosses the part's
sides. Left of it, an edge changes the windings there where it begins and
where it ends, and the two changes cancel where two edges of a contour
meet; right of it, an edge changes nothing. So the edges left of a whole
pixel all along its row need not be followed down it: what they change
there is what the edges that reach the pixel change at their ends left of
it, reversed, and what the level edges that cross its left side change,
which the lowering keeps apart from the edges the raster takes. Of the
edges left of the pixel only those spanning the row's top are taken, for
the windings there, and an edge within one row that reaches no pixel to
cut of it is not taken at all. A part with no more than 16
edges within it is cut at the levels where one of them begins, ends or
crosses another. One with more, of no more than 64 slots, is swept: its
edges go in order across it, and as a gap's area is its right side's x
integrated down it less its left side's, each edge's x is integrated down
to where the slots of the gaps either side of it change, as an edge comes,
goes or changes places with its neighbour, and laid on those slots; an
edge that goes on in the next of its contour changes nothing. So the work
grows with the edges and their crossings rather than with their product. A part whose cut or sweep would take more than a share of
work for its edges, as one of many crossing edges does, is cut as four,
each with the windings of the edges left of it, down to parts a 16384th
of the pixel across; such a part takes the colour at its centre. It is at
most 2^-28 of the pixel, so its colour is off by at most a 4096th of a
stored unit, and a pixel's value is within half a stored unit of exact
unless more than 2048 of its parts are taken so. Over the corpus at
256 px, 2 of the 15.8 million pixels cut take any part so, 4 at most.

A program's cut is bounded too: the work of its cuts and sweeps is
counted, a level's by the edges kept across it and a sweep's gap by its
slots, and past 2^24 and 2^14 more for each pixel of the box it cuts in
the cut ends, the pixel it is in and those not yet cut staying as the
product of shares left them, in every mode and without a note. The bound
is for input made to be slow, as the fuzzer makes it: `exact-work-limit`,
combs of slivers laid over each other by `use` on 64 by 32 pixels, took
11 seconds in float and takes 0.5, and three of the fuzzer's 169 seeds,
drawn 64 pixels a side, take over four minutes without it and under
three seconds with it. It grows with the pixels as a drawing's work
does, so that no corpus file reaches it: the most a pass takes over the
corpus at 256 px is 250 million (inkscape/c69528e29bc146f2), a quarter
of what a pass over that many pixels may take, and at 1024 px 299
million (gecko's explosive-use), under a fiftieth. At 2^24 for a pass of
any size 8 files reached it at 256 px and 4 at 1024: at 256, up to 4961
of a file's pixels were left as products, off by up to 253/255, to spare
0.4 seconds at most.

The cut is past the speed budget (`tst/spec/README.md`: 1-2% in all, 10%
on a file). Over the corpus at 256 px the drawing takes 1.30 times as
long in all, 1.24 times as long per file at the median and 2.41 at the
90th percentile; 1514 files take more than twice as long. The time goes
to the pixels that two or more edges cross, about 10 thousand cycles each
where the whole drawing before took about 900 a pixel, everything
included: finding the edges that reach the pixel and the windings left of
it, cutting it, and compositing each piece. No cheaper way gives the
exact areas, as the pieces depend on where the elements lie in the pixel
and not only on how much of it each covers, and the seams the shares
leave are visible in common drawings: shapes that meet, strokes on their
fills, outlines over clipped content. The pixels to cut lie along edges,
so their share of a drawing falls as it grows: forty files near the
median take 1.19 times as long at 256 px and 1.10 at 1024 px, forty of
those that take two to five times as long 2.16 and 1.63.

## D65. An embedded SVG image that cannot be read fails the drawing

`svg.cpp` builds without exceptions: what the library cannot do goes to
the client's fail, which does not return, and every context the library
works in carries it, the library's, a document's and a drawing's. The
precise mode's numbers reach it through their context (D62), and the XML
parser through its document's.

An SVG image a document embeds, an `<image>` or `<feImage>` of a data URL
of type `image/svg+xml`, is read when a drawing or the measure of the
document's size reaches it. Where it is gzip input that does not
decompress, or no XML document, its reading fails as the document's own
would, through that context's fail, and the call fails with the error. SVG 2's error processing would leave only that
image empty (`svg2/conform.md#ErrorProcessing`), as resvg and librsvg do,
and the library did so until it built without exceptions; going on past
a failed parse needs a parser that returns from every place it can fail,
which this one does not. An embedded image whose root is not SVG is no
failed parse, and still leaves only its image empty.

## D66. A filter's colours not premultiplied are not taken out of premultiplied ones

A filter's results are stored premultiplied, 16 bits a channel, as
`filter-effects-1.md` assumes its inputs are. A primitive that works on
colours not premultiplied, a colour matrix, a component transfer, a
convolution that preserves alpha and a displacement's map, divides a
stored colour by its stored alpha, which turns a level of the colour's
rounding into as many levels as the alpha is short of a whole one: at an
alpha of 12 of 65535, five thousand. Every precision stores the same
levels but where a value lies within its rounding of the middle of two,
and there float's differ from double's: through such a division the
difference shows. `openclipart/213198` showed float 14/255 off double
where its turbulence's alpha is near nothing and a component transfer
gives it a half; `inkscape/share__examples__filters` 56/255 through a
convolution that preserves alpha, at a pixel of 12 of 65535; neither was
noted, and the other precisions draw them alike.

A turbulence makes its colours not premultiplied, its colour and its
alpha each the function's value (`filter-effects-1.md`, feTurbulence),
which the note on non-premultiplied data buffering lets a user agent
keep. Where such a primitive reads a turbulence, its colours are kept so
beside its premultiplied result, cut at the subregion as its alpha is,
and read as they are, a pixel of no alpha having no colour, as one
premultiplied has none; a reader of premultiplied colours, and the
result drawn, take the premultiplied result as before. A convolution that
preserves alpha takes a tap's colour as the stored pixel's own over its
own alpha, held across a duplicated edge or not (D48): the share that
holds it cancels there, where the held pixel would carry its rounding
over its alpha. Every precision draws `filter-turbulence-displacement` up
to 31/255 otherwise in two pixels, its map's channels now the
turbulence's own, and the two files above as double does.

## D67. Long double is the precision after double, as float and double are

`SVG_PRECISION_LONG_DOUBLE` draws in the platform's long double by the
same algorithms as float and double, and like them fails with
`SVG_RENDER_PRECISION` where a decision or a position it computes could
come out otherwise at the next precision, for it the precise mode (D61,
D62). It takes the place of a mode in double-double, some 106 bits, that
never failed: a value within its rounding of a bound it took for the
bound, and so it drew, with no lack noted, what precise does not:
`mask-conic` and `clipping-region` 255/255 off, `filter-runtime-edges`
51/255, and in the corpus tabler's `Food__mushroom` 170/255 and
graphviz's `g0143-osage-cairo` 15/255, which double draws as precise
does.

Long double is the platform's: x87's 64 bits of significand on x86,
binary128's 113 where it is that, double's where it is no wider; another
format does not compile. Its roundoff and its margin are its unit
roundoff, LDBL_EPSILON over two, the precise mode not rounding; double's
margin is its roundoff less long double's where that is wider, and its
own where it is not. A drawing at long double fails at once where the
processor rounds to fewer bits than the type has, as x87's control word
can set it.

It reads the document's numbers as written, each cast to long double
once by the C library's strtold, where float and double take the double
the parser rounds it to, and a relative coordinate of path data is its
decimal sum cast so. Precise reads them exactly, and a double's rounding
of a decimal is past long double's own: 45 times the 0.7 of a scale is
31.5, a pixel's centre, which long double finds within its rounding, as
precise has it, where the double nearest 0.7 puts it at
31.499999999999998 (`mesh-edge-on-centres`). The decimal constants are
rounded once to it, pi and e are its own.

The renderer asks a mode for its settings, not for its type: the type
its values derived from the document's compute in, double for float and
double, and that type's unit roundoff; whether its reals are narrower
than those, which then keeps them beside its own; whether it is finer
than the double the document is parsed in, which then reads the
document's numbers as written and computes its constants in its own;
and whether it rounds at all. A real type says in one place the bits of
its significand, whether its bits are a key, as a sort and a hash take
them, pi and e in it, a number as the document writes it cast to it, and
whether its numbers are made in a drawing's context, as the precise
mode's are; a number is taken as a type by what it says, not by which
type it is. A tie recognized within a rounding
takes the rounding of the numbers it is computed in: of the values
derived from the document's 32 for a quarter turn and a turn back, 512
for a plane edge on, 8 for circles that touch, double's in float and
double, long double's in long double, none in the precise mode; of the
mode's reals 8 for the margin of a sample's box.

The precision probes draw float, double and long double against
precise. Over the units long double notes a lack in 34 the double-double
mode drew, among them `mask-conic` and `filter-runtime-edges`, and draws
48 otherwise: 27 nearer precise, `clipping-region` by 255/255, 14 as
near, and 7 further, 6 of them by 1/255 and `filter-layers-more` by
9/255 where a blur's deviation is 2 to its rounding, a threshold either
side of which the specs allow (D61). Over the corpus at 256 px double
lacks precision in 4 files; long double draws one of them as precise
does and notes a lack in 3, which precise draws in 3 s at most. It draws
1228 files otherwise than the double-double mode, 1169 by 1/255; of the
four most moved tabler's mushroom is now 1/255 off precise and
graphviz's osage as precise. Transforms whose product passes the doubles
are drawn as precise draws them: a triangle scaled 1e342 covers half the
canvas, where it drew nothing (`render_boundaries`).
