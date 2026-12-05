"""css-link-state: the link and dynamic pseudo-classes of Selectors 4 in a
document drawn with no navigation (D33)."""
from unitgen import TARGET as T, Unit, squares

unit = Unit("css-link-state", 0, 0, """Each lime square fills its black
outline, and nothing red shows. An a element with an href, in either
namespace, is a link: :any-link and :link match it and :visited never does,
every link being unvisited. An a with none and any other element are no
links. :hover, :focus, :active and :target match nothing, nothing pointing,
focusing or navigating, yet each is valid, the other selectors of its list
applying (D33).""")
squares(unit, [
    ("links", [("{c} :visited > .t { fill: red } {c} :any-link > .t { fill: lime }", f'<a href="#x">{T}</a>'),
               ("{c} .t { fill: red } {c} a:link > .t { fill: lime }", f'<a xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#x">{T}</a>')]),
    ("not-links", [("{c} :any-link > .t { fill: red } {c} .t { fill: lime }", f"<a>{T}</a>"), ("{c} > :link { fill: red } {c} > .t { fill: lime }", T)]),
    ("valid", [("{c} :hover > .t, {c} :focus > .t, {c} :active > .t, {c} :target > .t { fill: red } {c} .t { fill: lime }", f'<a href="#x" id="x">{T}</a>'),
               ("{c} :visited > .t, {c} :hover > .t, {c} a > .t { fill: lime }", f'<a href="#x">{T}</a>')]),
])
unit.write()
