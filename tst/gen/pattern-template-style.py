"""pattern-template-style: the style a pattern's content cloned from a
template inherits: the using pattern's, as its own children's (D9)."""
from unitgen import Unit

unit = Unit("pattern-template-style", 38, 14, """Each lime square fills its
black outline, and nothing red shows. A pattern with nothing but an href
draws its template's content as its own children, which inherit from it,
not from the template (D9): a fill in the template's style, as Inkscape
writes its stock patterns, or on a group around the template, does not
colour the content; one on the using pattern, or around it, does.""")
unit.common('<defs><pattern id="stock" patternUnits="userSpaceOnUse" width="10" height="10" style="fill:red"><rect width="10" height="10"/></pattern>'
            '<g fill="red"><pattern id="grouped" patternUnits="userSpaceOnUse" width="10" height="10"><rect width="10" height="10"/></pattern></g>'
            '<g fill="lime"><pattern id="link" href="#stock" patternTransform="scale(0.5)"/></g>'
            '<pattern id="link-lime" href="#stock" style="fill:lime"/>'
            '<g fill="lime"><pattern id="link-grouped" href="#grouped"/></g></defs>', "")
for k, (name, paint) in enumerate((("stock", "link"), ("pattern-style", "link-lime"), ("template-context", "link-grouped"))):
    x = 2 + 12 * k
    plain = f'<rect x="{x}" y="2" width="10" height="10" fill="lime"/>'
    unit.cell(name, (x - 1, 1, 12, 12), f'<rect x="{x}" y="2" width="10" height="10" fill="url(#{paint})"/>', plain, plain.replace(' fill="lime"', ""))
unit.write()
