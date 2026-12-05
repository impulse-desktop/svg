# SVG 2 Candidate Recommendation, 15 September 2016, Chapter 14: Paint Servers — mesh gradients (D57)

## Mesh structure: mesh-reference-bilinear, mesh-reference-bicubic

- [x] svg2-2016/pservers.md#MeshStructure: a mesh gradient is rows of meshpatch elements, each row with the first row's count; the first patch has four stops for its top, right, bottom and left edges, the rest of the first row three, the first patch of each later row three and the others two, the edges they leave out shared with the patches before [mesh-reference-bicubic#grid mesh-reference-bicubic#rows]
- [x] svg2-2016/pservers.md#MeshStructure: each stop's path is one c, C, l or L command from the end of the edge before, the first patch's first from the meshgradient's x and y [mesh-reference-bicubic#grid mesh-reference-bilinear#horizontal]
- [x] svg2-2016/pservers.md#MeshStructure: a stop's stop-color and stop-opacity are the colour of the corner its edge starts at; the first stop of every patch past the first has its corner's colour from a patch before [mesh-reference-bicubic#grid mesh-reference-bicubic#rows]

## Painting a patch: mesh-reference-bilinear, mesh-reference-bicubic

- [x] svg2-2016/pservers.md#MeshPatchPainting: the corner colours are interpolated over a unit square, bilinearly or bicubically, and the square is mapped onto the patch by the Coons formula S = S_C + S_D - S_B [mesh-reference-bilinear#horizontal mesh-reference-bilinear#saddle mesh-reference-bicubic#grid]
- [x] svg2-2016/pservers.md#MeshPatchPainting: bicubic interpolation takes derivatives along the grid's rows and columns, the cross derivatives none: the secants over the distances between corners, their mean inside, none at an extremum, at most three times either secant [mesh-reference-bicubic#grid mesh-reference-bicubic#extremum mesh-reference-bicubic#steep]
- [x] svg2-2016/pservers.md#MeshPatchPainting: the end derivatives fit a quadratic, 2 delta0 - d1 and 2 delta(n-1) - d(n-1); along a line of one patch both are the secant [mesh-reference-bicubic#one-patch mesh-reference-bicubic#rows]

## Attributes: mesh-reference-bilinear, mesh-reference-bicubic

- [x] svg2-2016/pservers.md#MeshGradientElementGradientUnitsAttribute: in objectBoundingBox units x, y and the path data are of the box, a percentage of x or y of the box [mesh-reference-bilinear#object-box mesh-reference-bicubic#box-percent]
- [x] svg2-2016/pservers.md#MeshGradientElementTransformAttribute: transform maps the mesh's coordinates onto the target's; gradientTransform, the other gradients' name for it, is read where transform is not given (D57) [mesh-reference-bicubic#transform mesh-reference-bilinear#affine]
- [x] svg2-2016/pservers.md#MeshGradientElementTypeAttribute: type is bilinear or bicubic, bilinear where not given [mesh-reference-bilinear#horizontal mesh-reference-bicubic#grid]
