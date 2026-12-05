<!-- https://www.w3.org/TR/2016/CR-SVG2-20160915/pservers.html, as of 2026-12-05; written by dev/spec_text.py -->

# Chapter 14: Paint Servers: Solid Colors, Gradients, Patterns and Hatches

## <a id="Introduction"></a>14.1. Introduction

This section covers **Paint Servers**, a method which allows the [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) of an object to be defined by a resource found elsewhere. It allows resources to be reused throughout a document. See the section [Painting: Filling and Stroking](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html) for a general discussion of filling and stroking objects.

SVG defines several types of paint servers:

- [Solid colors](#Solidcolors),
- [Gradients](#Gradients),
- [Patterns](#Patterns),
- [Hatches](#Hatches).

[image: Image of three types of paint servers.]

Three types of paint servers. From left to right: A solid color ("MyLightPurple"). A linear gradient. A pattern.

Paint servers are used by including a [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) in a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property (i.e. fill="url(#MyLightPurple)").

[properties](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermProperty) inherit into a paint-server element from its ancestors; properties do *not* inherit from the element referencing the paint server element.

Paint-server elements are never rendered directly; their only usage is as something that can be referenced using the [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) and [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) properties. The [display](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#VisibilityControl) value for these elements must always be set to none by the [user agent style sheet](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#UAStyleSheet), and this declaration must have importance over any other CSS rule or presentation attribute. Paint-server elements are available for referencing even when the [display](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#VisibilityControl) property on the paint-server element or any of its ancestors is set to none.

### <a id="PaintServerTemplates"></a>14.1.1. Using paint servers as templates

Most paint server elements accept an ‘href’ attribute, which can be used to define a compatible paint server element as a template. Attributes defined for the template element are used instead of the initial value if corresponding attributes are not specified on the current element. Furthermore, if the current element does not have any child content other than [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement), than the child content of the template element is cloned to replace it.

The exclusion of descriptive content is new in SVG 2 for ‘[pattern](#PatternElement)’, consistent with the behavior of gradients, and with changes to make descriptive content valid for any SVG element.

Also new: template cross-references may be to external file resources (different chapters in SVG 1.1 had inconsistent guidance on this point), and the "inheritance" of child elements is represented through a shadow tree.

Templating can be indirect to an arbitrary level (subject to security limits on external file resources, which can make a reference invalid). Thus, if the referenced template element does not have relevant child content or does not define the specified attribute, then the attribute value or cloned content is derived from another element referenced by the template's own ‘href’ attribute.

The description of each ‘href’ attribute in this chapter defines the limits of the templating process, as follows:

- What type of element is a valid target for the reference
- Which attributes are duplicated from the template

If any of the specified attributes are not defined on the current element, or if the current element has no child elements other than [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement), the user agent must [process the URL](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#processingURL) to identify the referenced resource. If the URL reference is not [invalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInvalidValue), then the URL's target element is used as the template element, as follows:

-
For any of the specified attributes not defined on the current element, the user agent must determine the value of the attribute for the template element and use it as the value for the current element. The template value is derived from recursive cross-references if required. The initial value for the attribute is only substituted after all valid URL references are exhausted.
-
If the current element has no child elements other than [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement), the user agent must generate a [shadow tree](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermShadowTree) for this element, which must behave equivalently to a [use-element shadow tree](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermUseElementShadowTree), except that the host is the current paint server element. The [corresponding elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCorrespondingElement) for the [element instances](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermElementInstance) cloned into the shadow tree are:
  - the child content of the template element, if it has child elements other than [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement),
  - the [corresponding elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCorrespondingElement) that are used, or would be used, to generate the template element's own shadow tree, otherwise.

When a paint-server element has a shadow tree, the [element instances](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermElementInstance) in that tree must be used in rendering the paint server effect, as if they were the paint server element's own children.

The [use-element shadow tree](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermUseElementShadowTree) model for templating allows cloned content to inherit different styles than the original. This behavior is newly defined in SVG 2; SVG 1.1 did not define how styles applied to inherited paint server content.

## <a id="Solidcolors"></a>14.2. Solid colors

Solid Colors are new in SVG 2 (ported from SVG 1.2 Tiny).

The 'solidcolor' element is a paint server that provides a single color with opacity. It can be referenced any place a single color can be used. The 'solidcolor' element allows a palette to be defined and used consistently throughout a document. It is also useful as away of animating a palette colors. (See CSS3 Color for a more general discussion of color [[css3-color](https://www.w3.org/TR/2016/CR-SVG2-20160915/refs.html#ref-css3-color)].)

In SVG 1.1, *1-stop* gradients can be used to to produce a palette. This method for creating a palette fails, however, when a palette color is to be used for a gradient stop, a flood-fill, etc.

<a id="SolidcolorElement"></a>Solid colors are defined by a ‘[solidcolor](#SolidcolorElement)’ element.

‘*<a id="elementdef-solidcolor"></a>solidcolor*’

**Categories:**
: [Paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

animate, [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), set, [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’

**DOM Interfaces:**
:

- [SVGSolidcolorElement](#InterfaceSVGSolidcolorElement)

### <a id="SolidcolorProperties"></a>14.2.1. Properties

**<a id="SolidcolorProperty"></a>‘solid-color’**
:

The [solid-color](#SolidcolorProperty) property specifies the color of the ‘[solidcolor](#SolidcolorElement)’. The keyword currentColor and ICC colors can be specified in the same manner as within a [<paint>](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#SpecifyingPaint) specification for the [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) and [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) properties.

**Value**
: currentColor | <color> <icccolor>
**Initial**
: black
**Applies to**
: [solid-color](#SolidcolorProperty) elements
**Inherited**
: no
**Percentages**
: N/A
**Media**
: visual
**Animatable**
: yes
**<a id="SolidOpacityProperty"></a>‘solid-opacity’**
:

The [solid-opacity](#SolidOpacityProperty) property defines the opacity of the ‘[solidcolor](#SolidcolorElement)’. The value of 'solid-opacity' is independent of the opacity used to render the paint via [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty).

**Value**
: <number> | <percentage>
**Initial**
: 1
**Applies to**
: [solid-color](#SolidcolorProperty) elements
**Inherited**
: no
**Percentages**
: N/A
**Media**
: visual
**Animatable**
: yes
**<number>**
: The opacity of the [solid-color](#SolidcolorProperty). Any values outside the range 0.0 (fully transparent) to 1.0 (fully opaque) must be clamped to this range.
**<percentage>**
: The opacity of the [solid-color](#SolidcolorProperty) expressed as a percentage of the range 0 to 1.
```
<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 300 100" >

  <title>Example solidColor</title>
  <desc>Fill objects using a solidColor paint server.</desc>

  <defs>
    <solidColor id="MyLightPurple" solid-color="#a080ff" solid-opacity="0.5"/>
  </defs>

  <!-- The shapes are filled using a solidColor paint server -->
  <circle fill="url(#MyLightPurple)" cx="50" cy="50" r="40"/>
  <rect   fill="url(#MyLightPurple)" x="110" y="10" width="80" height="80"/>
  <path   fill="url(#MyLightPurple)" d="m 250 10 l 40 80 -80 0 z"/>
</svg>
```

[image: Example solidcolor.svg — fill objects using a solidcolor paint server]

Example solidcolor.svg

[View this example as SVG (SVG-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/solidcolor.svg)

## <a id="Gradients"></a>14.3. Gradients

Gradients consist of smooth color transitions between points on a drawing surface. SVG provides for three types of gradients:

- [linear gradients](#LinearGradients),
- [radial gradients](#RadialGradients),
- [mesh gradients](#MeshGradients).

Once a gradient is defined, a [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) can be filled or stroked with the gradient by setting the [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) properties to reference the gradient.

Color transitions for linear and radial gradients are defined by a series of color [stops](#GradientStops) along a gradient vector. A gradient normal defines how the colors in a vector are painted to the surface. For a linear gradient, a normal is a line perpendicular to the vector. For a radial gradient, a normal is a circle intersecting the vector at a right angle. Each gradient normal is painted with one color determined by the vector.

[image: Image of linear and radial gradients with vectors and normals indicated.]

Linear and radial gradients with the gradient vector indicated. The vector consists of three stops shown by small circles. One gradient normal is shown for each gradient.

For linear and radial gradients, the color value between two stops along the gradient vector is the linear interpolation, per channel, of the color for each stop, weighted by the distance from each stop.

V = C0 + ( C1 - C0 ) ( D - O0 O1 - O0 )

```
<a id="math-gradient-linear-interpolation"></a>
    $V = C0.rgba + (C1.rgba - C0.rgba) * ((D - C0.offset) / (C1.offset - C0.offset));
  
```

Where, for each channel:

- V is the interpolated result for that channel
- C_0 is the stop color for the stop with the lowest offset
- O_0 is the offset of C_0
- C_1 is the other stop color
- O_1 is the offset of C_1
- D is the distance along the gradient vector

When a [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) references a gradient, conceptually the [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) should take a copy of the gradient vector with gradient normals and treat it as part of its own geometry. Any transformations applied to the [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) geometry also apply to the copied gradient vector and gradient normals. Any gradient transforms that are specified on the reference gradient are applied before any [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) transformations are applied to the gradient.

Color transitions for mesh gradients are defined by an array of color [stops](#GradientStops). The mapping of colors to the drawing surface in this case is done by geometric data located in the stops. This is discussed in detail in the [mesh gradients](#MeshGradients) section.

### <a id="Definitions"></a>14.3.1. Definitions

**<a id="TermGradientElement"></a>gradient element**
: A gradient element is one that defines a gradient paint server. This specification defines the following gradient elements: ‘[linearGradient](#LinearGradientElement)’, ‘[meshgradient](#MeshGradientElement)’ and ‘[radialGradient](#RadialGradientElement)’.
### <a id="LinearGradients"></a>14.3.2. Linear gradients

<a id="LinearGradientElement"></a>Linear gradients are defined by a ‘[linearGradient](#LinearGradientElement)’ element.

‘*<a id="elementdef-linearGradient"></a>linearGradient*’

**Categories:**
: [Gradient element](#TermGradientElement), [never-rendered element](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#TermNeverRenderedElement), [paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

animate, animateTransform, [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), set, [stop](#StopElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- [deprecated xlink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs) — ‘[xlink:href](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkHrefAttribute)’, ‘[xlink:title](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkTitleAttribute)’
- ‘[x1](#LinearGradientElementX1Attribute)’
- ‘[y1](#LinearGradientElementY1Attribute)’
- ‘[x2](#LinearGradientElementX2Attribute)’
- ‘[y2](#LinearGradientElementY2Attribute)’
- ‘[gradientUnits](#LinearGradientElementGradientUnitsAttribute)’
- ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’
- ‘[spreadMethod](#LinearGradientElementSpreadMethodAttribute)’
- ‘[href](#LinearGradientElementHrefAttribute)’

**DOM Interfaces:**
:

- [SVGLinearGradientElement](#InterfaceSVGLinearGradientElement)

#### <a id="LinearGradientAttributes"></a>14.3.2.1. Attributes

Note that the ‘[x1](#LinearGradientElementX1Attribute)’,‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’ attributes on a ‘[linearGradient](#LinearGradientElement)’ are not presentation attributes; the used value is not affected by CSS styles. The ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’ attribute is a presentation attribute for the [transform](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#TransformProperty) property.

**<a id="LinearGradientElementGradientUnitsAttribute"></a>gradientUnits**
:

Defines the coordinate system for attributes ‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: objectBoundingBox
**Animatable**
: yes
**userSpaceOnUse**
:

If gradientUnits="userSpaceOnUse", ‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’, and ‘[y2](#LinearGradientElementY2Attribute)’ represent values in the coordinate system that results from taking the current user coordinate system in place at the time when the gradient element is referenced (i.e., the user coordinate system for the element referencing the gradient element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’. Percentages represent values relative to the current SVG viewport.

**objectBoundingBox**
:

If gradientUnits="objectBoundingBox", the user coordinate system for attributes ‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’ is established using the bounding box of the element to which the gradient is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’. Percentages represent values relative to the bounding box for the object.

When gradientUnits="objectBoundingBox" and ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’ is the identity matrix, the normal of the linear gradient is perpendicular to the gradient vector in object bounding box space (i.e., the abstract coordinate system where (0,0) is at the top/left of the object bounding box and (1,1) is at the bottom/right of the object bounding box). When the object's bounding box is not square, the gradient normal which is initially perpendicular to the gradient vector within object bounding box space may render non-perpendicular relative to the gradient vector in user space. If the gradient vector is parallel to one of the axes of the bounding box, the gradient normal will remain perpendicular. This transformation is due to application of the non-uniform scaling transformation from bounding box space to local coordinate system.

**<a id="LinearGradientElementGradientTransformAttribute"></a> gradientTransform **
:

Contains the definition of an optional additional transformation from the gradient coordinate system onto the target coordinate system (i.e., 'userSpaceOnUse' or 'objectBoundingBox'). This allows for things such as skewing the gradient. This additional transformation matrix is post-multiplied to (i.e., inserted to the right of) any previously defined transformations, including the implicit transformation necessary to convert from [object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox) to local coordinate system.

**Value**
: [<transform-list>](../css-transforms-1.md#typedef-transform-list)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: identity transform
**Animatable**
: yes
**<a id="LinearGradientElementX1Attribute"></a>x1**
:

‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’ define a *gradient vector* for the linear gradient. This *gradient vector* provides starting and ending points onto which the [gradient stops](#GradientStops) are mapped. The values of ‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’ can be either numbers or percentages.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%
**Animatable**
: yes
**<a id="LinearGradientElementY1Attribute"></a>y1**
:

See ‘[x1](#LinearGradientElementX1Attribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%
**Animatable**
: yes
**<a id="LinearGradientElementX2Attribute"></a>x2**
:

See ‘[x1](#LinearGradientElementX1Attribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 100%
**Animatable**
: yes
**<a id="LinearGradientElementY2Attribute"></a>y2**
:

See ‘[x1](#LinearGradientElementX1Attribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%
**Animatable**
: yes
**<a id="LinearGradientElementSpreadMethodAttribute"></a> spreadMethod **
:

Indicates what happens if the gradient starts or ends inside the bounds of the *target rectangle*.

**Value**
: pad | reflect | repeat
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: pad
**Animatable**
: yes
**pad**
: Use the terminal colors of the gradient to fill the remainder of the target region.
**reflect**
: Reflect the gradient pattern start-to-end, end-to-start, start-to-end, etc. continuously until the *target rectangle* is filled.
**repeat**
: Repeat the gradient pattern start-to-end, start-to-end, start-to-end, etc. continuously until the target region is filled.
[image: Image of the three possible values for 'spreadMethod'.]

Illustration of the three possible values for spreadMethod, from left to right: pad, reflect, repeat. The gradient vector spans from 40% to 60% of the bounding box width.

**<a id="LinearGradientElementHrefAttribute"></a> href **
:

A [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) to a template gradient element; to be valid, the reference must be to a different ‘[linearGradient](#LinearGradientElement)’ or a ‘[radialGradient](#RadialGradientElement)’ element.

Refer to the process for [using paint servers as templates](#PaintServerTemplates), and to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

The specified attributes that will be copied from the template are:

- ‘[x1](#LinearGradientElementX1Attribute)’
- ‘[y1](#LinearGradientElementY1Attribute)’
- ‘[x2](#LinearGradientElementX2Attribute)’
- ‘[y2](#LinearGradientElementY2Attribute)’
- ‘[gradientTransform](#LinearGradientElementGradientTransformAttribute)’
- ‘[gradientUnits](#LinearGradientElementGradientUnitsAttribute)’
- ‘[spreadMethod](#LinearGradientElementSpreadMethodAttribute)’

**Value**
: URL [[URL]](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#attribute-url)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: empty
**Animatable**
: yes
#### <a id="LinearGradientNotes"></a>14.3.2.2. Notes on linear gradients

If ‘[x1](#LinearGradientElementX1Attribute)’ = ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y1](#LinearGradientElementY1Attribute)’ = ‘[y2](#LinearGradientElementY2Attribute)’, then the area to be painted will be painted as a single color using the color and opacity of the last [gradient stop](#GradientStops).

<a id="ExampleLinGrad01"></a>Example lingrad01 shows how to fill a rectangle by referencing a linear gradient paint server.

```
<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     version="1.1"
     viewBox="0 0 300 200" >

  <title>Example lingrag01</title>
  <desc>Fill a rectangle using a linear-gradient paint server.</desc>

  <defs>
    <linearGradient id="MyGradient">
      <stop offset="5%" stop-color="#A8F" />
      <stop offset="95%" stop-color="#FDC" />
    </linearGradient>
  </defs>

  <!-- The rectangle is filled using a linear-gradient paint server -->
  <rect fill="url(#MyGradient)"
	stroke="black"
	stroke-width="2"
	x="25" y="25" width="250" height="150"/>
</svg>
```

[image: Example lingrad01 — Fill a rectangle by referencing a linear gradient paint server]

Example lingrad01

[View this example as SVG (SVG-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/lingrad01.svg)

### <a id="RadialGradients"></a>14.3.3. Radial gradients

<a id="RadialGradientElement"></a>Radial gradients are defined by a ‘[radialGradient](#RadialGradientElement)’ element.

‘*<a id="elementdef-radialGradient"></a>radialGradient*’

**Categories:**
: [Gradient element](#TermGradientElement), [never-rendered element](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#TermNeverRenderedElement), [paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

animate, animateTransform, [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), set, [stop](#StopElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- [deprecated xlink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs) — ‘[xlink:href](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkHrefAttribute)’, ‘[xlink:title](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkTitleAttribute)’
- ‘[cx](#RadialGradientElementCXAttribute)’
- ‘[cy](#RadialGradientElementCYAttribute)’
- ‘[r](#RadialGradientElementRAttribute)’
- ‘[fx](#RadialGradientElementFXAttribute)’
- ‘[fy](#RadialGradientElementFYAttribute)’
- ‘[fr](#RadialGradientElementFRAttribute)’
- ‘[gradientUnits](#RadialGradientElementGradientUnitsAttribute)’
- ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’
- ‘[spreadMethod](#RadialGradientElementSpreadMethodAttribute)’
- ‘[href](#RadialGradientElementHrefAttribute)’

**DOM Interfaces:**
:

- [SVGRadialGradientElement](#InterfaceSVGRadialGradientElement)

#### <a id="RadialGradientAttributes"></a>14.3.3.1. Attributes

Note that the ‘[cx](#RadialGradientElementCXAttribute)’,‘[cy](#RadialGradientElementCYAttribute)’, and ‘[r](#RadialGradientElementRAttribute)’ attributes on a ‘[radialGradient](#RadialGradientElement)’ are not presentation attributes; the used value is not affected by CSS styles. The ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’ attribute is a presentation attribute for the [transform](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#TransformProperty) property.

**<a id="RadialGradientElementGradientUnitsAttribute"></a> gradientUnits = "userSpaceOnUse | objectBoundingBox" **
:

Defines the coordinate system for attributes ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, ‘[r](#RadialGradientElementRAttribute)’, ‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’, and ‘[fr](#RadialGradientElementFRAttribute)’.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: objectBoundingBox
**Animatable**
: yes
**userSpaceOnUse**
:

If gradientUnits="userSpaceOnUse", ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, ‘[r](#RadialGradientElementRAttribute)’, ‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’, and ‘[fr](#RadialGradientElementFRAttribute)’ represent values in the coordinate system that results from taking the current user coordinate system in place at the time when the gradient element is referenced (i.e., the user coordinate system for the element referencing the gradient element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’. Percentages represent values relative to the current SVG viewport.

**objectBoundingBox**
:

If gradientUnits="objectBoundingBox", the user coordinate system for attributes ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, ‘[r](#RadialGradientElementRAttribute)’, ‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’, and ‘[fr](#RadialGradientElementFRAttribute)’ is established using the bounding box of the element to which the gradient is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’. Percentages represent values relative to the bounding box for the object.

When gradientUnits="objectBoundingBox" and ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’ is the identity matrix, then the rings of the radial gradient are circular with respect to the object bounding box space (i.e., the abstract coordinate system where (0,0) is at the top/left of the object bounding box and (1,1) is at the bottom/right of the object bounding box). When the object's bounding box is not square, the rings that are conceptually circular within object bounding box space will render as elliptical due to application of the non-uniform scaling transformation from bounding box space to local coordinate system.

**<a id="RadialGradientElementGradientTransformAttribute"></a> gradientTransform = "[<transform-list>](../css-transforms-1.md#typedef-transform-list)" **
:

Contains the definition of an optional additional transformation from the gradient coordinate system onto the target coordinate system (i.e., 'userSpaceOnUse' or 'objectBoundingBox'). This allows for things such as skewing the gradient. This additional transformation matrix is post-multiplied to (i.e., inserted to the right of) any previously defined transformations, including the implicit transformation necessary to convert from [object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox) to local coordinate system.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: identity transform
**Animatable**
: yes
**<a id="RadialGradientElementCXAttribute"></a> cx = "<length>" **
:

‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’ and ‘[r](#RadialGradientElementRAttribute)’ define the end circle for the radial gradient. The gradient will be drawn such that the 100% [gradient stop](#GradientStops) is mapped to the perimeter of this end circle.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 50%
**Animatable**
: yes
**<a id="RadialGradientElementCYAttribute"></a> cy = "<length>" **
:

See ‘[cx](#RadialGradientElementCXAttribute)’.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 50%
**Animatable**
: yes
**<a id="RadialGradientElementRAttribute"></a> r = "<length>" **
:

See ‘[cx](#RadialGradientElementCXAttribute)’.

A negative value is an error (see [Error processing](https://www.w3.org/TR/2016/CR-SVG2-20160915/implnote.html#ErrorProcessing)).

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 50%
**Animatable**
: yes
**<a id="RadialGradientElementFXAttribute"></a> fx = "<length>" **
:

‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’, and ‘[fr](#RadialGradientElementFRAttribute)’ define the start circle for the radial gradient. The gradient will be drawn such that the 0% [gradient stop](#GradientStops) is mapped to the perimeter of this start circle.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: see below
**Animatable**
: yes
If attribute ‘[fx](#RadialGradientElementFXAttribute)’ is not specified, ‘[fx](#RadialGradientElementFXAttribute)’ will coincide with the presentational value of ‘[cx](#RadialGradientElementCXAttribute)’ for the element whether the value for 'cx' was inherited or not. If the element references an element that specifies a value for 'fx', then the value of 'fx' is inherited from the referenced element.

[image: Diagram of various radial gradient attributes.]

This diagram shows how the geometric attributes are defined for the case where ‘[fr](#RadialGradientElementFRAttribute)’ is 50% of ‘[r](#RadialGradientElementRAttribute)’. The small circle marks the center of the outermost circle (‘[cx](#RadialGradientElementCXAttribute)’,‘[cy](#RadialGradientElementCYAttribute)’), while the cross marks the center of the innermost circle (‘[fx](#RadialGradientElementFXAttribute)’,‘[fy](#RadialGradientElementFYAttribute)’). The dashed lines show two gradient vectors. Vectors connect corresponding points on the inner and outer most circles. The region outside the outer circle is painted with the last [stop-color](#StopColorProperty) while the region inside the inner circle is painted with the first [stop-color](#StopColorProperty).

**<a id="RadialGradientElementFYAttribute"></a> fy = "<length>" **
:

See ‘[fx](#RadialGradientElementFXAttribute)’.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: see below
**Animatable**
: yes
If attribute ‘[fy](#RadialGradientElementFYAttribute)’ is not specified, ‘[fy](#RadialGradientElementFYAttribute)’ will coincide with the presentational value of ‘[cy](#RadialGradientElementCYAttribute)’ for the element whether the value for 'cy' was inherited or not. If the element references an element that specifies a value for 'fy', then the value of 'fy' is inherited from the referenced element.

**<a id="RadialGradientElementFRAttribute"></a> fr = "<length>" **
:

New in SVG 2. Added to align with Canvas.

‘[fr](#RadialGradientElementFRAttribute)’ is the radius of the focal circle. See ‘[fx](#RadialGradientElementFXAttribute)’.

A negative value is an error (see [Error processing](https://www.w3.org/TR/2016/CR-SVG2-20160915/implnote.html#ErrorProcessing)).

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%, see below
**Animatable**
: yes
If the attribute is not specified, the effect is as if a value of '0%' were specified. If the element references an element that specifies a value for 'fr', then the value of 'fr' is inherited from the referenced element.

**<a id="RadialGradientElementSpreadMethodAttribute"></a> spreadMethod = "pad | reflect | repeat" **
:

Indicates what happens if the gradient starts or ends inside the bounds of the object(s) being painted by the gradient. Has the same values and meanings as the ‘[spreadMethod](#LinearGradientElementSpreadMethodAttribute)’ attribute on ‘[linearGradient](#LinearGradientElement)’ element.

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: pad
**Animatable**
: yes
**<a id="RadialGradientElementHrefAttribute"></a> href = [[URL]](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#attribute-url) **
:

A [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) to a template gradient element; to be valid, the reference must be to a ‘[linearGradient](#LinearGradientElement)’ element or a different ‘[radialGradient](#RadialGradientElement)’ element.

Refer to the process for [using paint servers as templates](#PaintServerTemplates), and to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

The specified attributes that will be copied from the template are:

- ‘[cx](#RadialGradientElementCXAttribute)’
- ‘[cy](#RadialGradientElementCYAttribute)’
- ‘[r](#RadialGradientElementRAttribute)’
- ‘[fx](#RadialGradientElementFXAttribute)’
- ‘[fy](#RadialGradientElementFYAttribute)’
- ‘[fr](#RadialGradientElementFRAttribute)’
- ‘[gradientTransform](#RadialGradientElementGradientTransformAttribute)’
- ‘[gradientUnits](#RadialGradientElementGradientUnitsAttribute)’
- ‘[spreadMethod](#RadialGradientElementSpreadMethodAttribute)’

Refer to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: empty
**Animatable**
: yes
#### <a id="RadialGradientNotes"></a>14.3.3.2. Notes on radial gradients

Changed in SVG 2. SVG 1.1 required that the focal point, if outside the end circle, be moved to be on the end circle. The change was made to align with Canvas.

If the start circle defined by ‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’ and ‘[fr](#RadialGradientElementFRAttribute)’ lies outside the end circle defined by ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, and ‘[r](#RadialGradientElementRAttribute)’, effectively a cone is created, touched by the two circles. Areas outside the cone stay untouched by the gradient (transparent black).

If the start circle fully overlaps with the end circle, no gradient is drawn. The area stays untouched (transparent black).

[image: Image of a radial gradient with the focal (start circle) outside the start circle.]

A radial gradient with the focal (start) circle outside the end circle. The focal circle is the smaller circle on the right. The gradient has spreadMethod="reflect".

[image: Image of two radial gradients, one with the focus just inside the circumference and one with the focus on the circumference.]

Two radial gradients with spreadMethod="repeat". On the left, the focal point is just inside the right side of the circle defined by by ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, and ‘[r](#RadialGradientElementRAttribute)’. On the right, the focal point is on the circle. In this case, the area painted to the right of the circumference has a fill equal to the weighted average of the colors in the gradient vector.

The treatment of the area to the right of the gradient in the right-hand side of the above figure is different from that of Canvas where the area would be transparent black. The difference is to maintain compatibility with SVG 1.1.

<a id="ExampleRadGrad01"></a>Example radgrad01 shows how to fill a rectangle by referencing a radial gradient paint server.

```
<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 300 200" >
  <title>Example radgrad01</title>
  <desc>Fill a rectangle by referencing a radial gradient paint server.</desc>

  <defs>
    <radialGradient id="MyGradient"
		    gradientUnits="userSpaceOnUse"
		    cx="150" cy="100"
		    r="100">
      <stop offset="0%"   stop-color="#A8F" />
      <stop offset="50%"  stop-color="#FDC" />
      <stop offset="100%" stop-color="#A8F" />
    </radialGradient>
  </defs>

  <!-- The rectangle is filled using a radial gradient paint server -->
  <rect fill="url(#MyGradient)"
	stroke="black"
	stroke-width="2"
	x="25" y="25" width="250" height="150"/>
</svg>
```

[image: Example radgrad01 — Fill a rectangle by referencing a radial gradient paint server]

Example radgrad01

[View this example as SVG (SVG-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/radgrad01.svg)

### <a id="MeshGradients"></a>14.3.4. Mesh gradients

<a id="MeshGradientElement"></a>Mesh gradients are defined by a ‘[meshgradient](#MeshGradientElement)’ element.

New in SVG 2. Added to allow complex shadings. This is needed, for example, in creating life-like drawings or in interpolating data points on a two-dimensional grid.

The mesh gradients in SVG are based on an array of Coons Patches. A Coons Patch is a shading defined by colors place at the corners of an area enclosed by four Bézier curves. The interpolation of the corner colors into the patch can either be bilinear or bicubic.

[image: Image of single mesh patch.]

A single Coons-Mesh patch.

#### <a id="MeshStructure"></a>14.3.4.1. Mesh Structure

A mesh gradient consists of patches placed in an array. There are two reasons for using an array. The first is that an array of meshes is a natural result for most content creation processes (start with a path and then subdivide its area into rows and columns of patches). The second is that the data can be compacted by sharing sides and corners. The array structure is conceptual only. The actual mesh can be distorted in any way possible. The mesh gradient syntax is designed so that it is easy to simulate other types of gradients such as conical gradients or triangle meshes as shown in the examples below.

The structure of a mesh gradient:

```
<mesh x="100" y="100">
  <meshrow>
    <meshpatch>
      <stop .../>
        Up to four stops in first patch. See details below.
    </meshpatch>
    <meshpatch>
      Any number of meshpatches in row.
    </meshpatch>
  </meshrow>
  <meshrow>
    Any number of meshrows, each with the same number of meshpatches as in the first row.
  </meshrow>
</mesh>
```

The first ‘[meshpatch](#MeshpatchElement)’ in the first ‘[meshrow](#MeshrowElement)’ contains four ‘[stop](#StopElement)’ elements. These elements correspond conceptually, in order, to the top, right, bottom, and left edges of the first patch. The following patches in the first row contains three ‘[stop](#StopElement)’ elements, corresponding to the top, right, and bottom edges of the patch. The left edge of one of these patches is taken from the (reversed) right edge of the previous patch. The first patch of following rows contains three ‘[stop](#StopElement)’ elements, corresponding to the right, bottom, and left edges. The top edge is taken from the (reversed) bottom edge of the first patch in the row above. The remaining patches contain two ‘[stop](#StopElement)’ elements, corresponding to the right and bottom edges of the patch. The top edge is taken from the patch directly above in the array of patches while the left edge is taken from the previous patch in the same row.

Each ‘[stop](#StopElement)’ element contains a ‘[path](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#PathElement)’ attribute which consists of a single 'c', 'C', 'l', or 'L' path command. The initial point for the path command is taken from the last point of the previous edge of the patch (which for the first ‘[stop](#StopElement)’ in a patch is defined in the patch to the left or top), except for the first patch in the first row where the initial point is given by the ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’ attributes in the ‘[meshgradient](#MeshGradientElement)’ element. The path command in the last ‘[stop](#StopElement)’ element of a ‘[meshpatch](#MeshpatchElement)’ has one less point than normal as this "missing" point necessary to close the path is already defined.

For each ‘[stop](#StopElement)’ element there is a color and opacity that correspond to the patch corner at the initial point of the stop's edge. This color and opacity are defined inside the ‘[stop](#StopElement)’ by the [stop-color](#StopColorProperty) and [stop-opacity](#StopOpacityProperty) properties except for the first stop in all patches other than the first patch in the first row where the stop color and opacity are already defined by a previous patch.

Here is an annotated example of a two by two mesh gradient:

```
<meshgradient x="50" y="50" id="example"> <!-- x, y used for initial point in first patch. -->
  <meshrow> <!-- No attributes, used only to define begin/end of row. -->
	<meshpatch>
	  <stop path="c  25,-25  75, 25  100,0" stop-color="lightblue" />
	  <stop path="c  25, 25 -25, 75  0,100" stop-color="purple" />
	  <stop path="c -25, 25 -75,-25 -100,0" stop-color="red" />
	  <stop path="c -25,-25, 25,-75"        stop-color="purple" /> <!-- Last point not needed (closed path). -->
	</meshpatch>
	<meshpatch>
	  <stop path="c  25,-25  75, 25  100,0" /> <!-- stop-color from previous patch. -->
	  <stop path="c  25, 25 -25, 75  0,100" stop-color="lightblue" />
	  <stop path="c -25, 25 -75,-25"        stop-color="purple" /> <!-- Last point not needed (closed path). -->
	  <!-- Last path (left side) taken from right side of previous path (with points reversed). -->
	</meshpatch>
  </meshrow>
  <meshrow> <!-- New row. -->
	<meshpatch>
	  <!-- First path (top side) taken from bottom path of patch above. -->
	  <stop path="c  25, 25 -25, 75  0,100" /> <!-- stop-color from patch above. -->
	  <stop path="c -25, 25 -75,-25 -100,0" stop-color="purple" />
	  <stop path="c -25,-25, 25,-75"        stop-color="lightblue" /> <!-- Last point not needed (closed path). -->
	</meshpatch>
	<meshpatch>
	  <!-- First path (top side) taken from bottom path of patch above (with points reversed). -->
	  <stop path="c  25, 25 -25, 75  0,100" /> <!-- stop-color from patch above. -->
	  <stop path="c -25, 25 -75,-25"        stop-color="lightblue" /> <!-- Last point not needed (closed path). -->
	  <!-- Last path (left side) taken from right side of previous path (with points reversed). -->
	</meshpatch>
  </meshrow>
</meshgradient>
  
```

The above mesh gradient is rendered as:

[image: Rendering of a two by two mesh.]

The rendering for the above two by two mesh example. The overlaid paths show the order in which the patch edges are defined.

Coons patch meshes can simulate other types of gradients. Here is an example of a conic gradient:

[image: Rendering of a one by four mesh where each mesh covers a conic section.]

The rendering for a one row, four patch mesh that simulates a conic gradient. The bottom edge of each patch is of zero length.

#### <a id="MeshPatchPainting"></a>14.3.4.2. Painting a Mesh Patch

The corner colors are mapped to the patch area with a two step process. First the colors are placed at the corners of a unit square and the area inside the square is then colored using either bilinear interpolation or bicubic interpolation. Second, the points inside the square are mapped to points inside the patch using the following formula:

S = S C + S D − S B

```
<a id="math-meshpatch-equation-tex1"></a>
    $S = S_C + S_D - S_B$
  
```

where

S C ( u , v ) = ( 1 − v ) × C 1 ( u ) + v × C 2 ( u ) , S D ( u , v ) = ( 1 − u ) × D 1 ( v ) + u × D 2 ( v ) , S B ( u , v ) = ( 1 − v ) × [ ( 1 − u ) × C 1 ( 0 ) + u × C 1 ( 1 ) ] + v × [ ( 1 − u ) × C 2 ( 0 ) + u × C 2 ( 1 ) ] .

```
<a id="math-meshpatch-equation-tex2"></a>
    $$
    \begin{align}
    S_C(u,v) &= (1-v)×C_1(u) + v×C_2(u),\\
    S_D(u,v) &= (1-u)×D_1(v) + u×D_2(v),\\
    S_B(u,v) &= (1-v)×[(1-u)×C_1(0) + u×C_1(1)]\\
    &\qquad {}+  v×[(1-u)×C_2(0) + u×C_2(1)].
    \end{align}
    $$
  
```

C1 , C2 , D1 , and D2 are the curves at the top, bottom, left, and right of the patch, respectively; u and v are the coordinates inside the unit square. The subtraction term ensures that the boundary conditions are met.

<a id="issue5"></a>Come up with better explanation of the mapping with diagram.

One method of rendering a patch is to "divide and conquer." Check if the four corner colors of the patch are the same within a specified tolerance. If so, paint the patch with the average color using the normal path filling routine. If not, divide the patch into four smaller patches and repeat the color tolerance check. Repeat the process as many times as necessary.

Another way to render a patch is to first divide the patch vertically or horizontally into a series of smaller patches that are each less than one pixel high or wide. Then each resulting patch can be rendered as a path.

Bilinear interpolation of the corner colors depends only on the values of the corner colors. The color profile along two opposite edges is first computed and then corresponding points along those edges are interpolated to fill in the interior. The color profile across a patch boundary may not be smooth, leading to an optical phenomena known as Mach banding.

Bicubic interpolation requires knowing not only the value of the corner colors but also their derivatives. The derivatives are chosen to ensure a smooth transition across patch boundaries and that there are no color value minima or maxima in the patch interior (i.e. a *monotone cubic interpolation*). Only the derivatives in *x* and *y* (where the *x* and *y* are the directions along the rows and columns of the conceptual mesh grid) are used (the cross derivatives are set to zero).

To calculate the derivatives: Let ck be the color value at the point pk, where k=0, ... ,n.

1. First compute the secant lines:
Δ k = c k + 1 − c k ∣ p k + 1 − p k ∣
```
<a id="math-meshpatch-secant"></a>
	\Delta_k = {{c_{k+1}-c_k}\over{\lvert p_{k+1}-p_k\rvert}}
      
```

If pk = pk+1 , set Δ k = 0 .
2. The provisional derivative at pk is then
δ k = Δ k − 1 + Δ k 2
```
<a id="math-meshpatch-provisional-derivative"></a>
	$ \delta_k = {\Delta_{k-1} + \Delta_k\over 2}  $
      
```

for k=1, ... , n−1. The derivatives for k=0 and k=n are calculated later (see below).
3. If Δ k − 1 and Δ k are of opposite sign then set δ k = 0 . (This is a local minima or maxima.) Skip the remaining steps.
4. If ∣ δ k ∣ > ∣ 3 × Δ k − 1 ∣ then set δ k = 3 × Δ k − 1 . This step and the following step ensure that the interpolation is monotonic.
5. If ∣ δ k ∣ > ∣ 3 × Δ k ∣ then set δ k = 3 × Δ k .
6. Find the end point derivatives: If n>2 then:
δ 0 = 2 × Δ 0 − δ 1
```
<a id="math-meshpatch-endpoint1"></a>
	$ \delta_1 = 2\times\Delta_1 - \delta_2  $
      
```

δ n = 2 × Δ n − 1 − δ n − 1
```
<a id="math-meshpatch-endpointn"></a>
	$ \delta_n = 2\times\Delta_{n-1} - \delta_{n-1}  $
      
```

else δ 1 = δ n = Δ 0 .

The typical method for dealing with the start or end of a bicubic interpolation is to add an extra point before and an extra point after the given points. The value of the point before (after) is assigned either the value of the first (last) point or a value so that the secant before (after) is the same as the secant after (before) the first (last) point. The method described here does not rely on the addition of points but instead fits a quadratic curve to the color values and the already determined derivative at the other edge of the patch. This produces an interpolation that does not have an inflection point inside the patch.

Bicubic interpolation will produce smooth patch boundaries when a mesh is laid out on a rectangular grid and where the patch edges are linear. If the grid is distorted or the patch edges are not lines (i.e. they are Bézier curves), it is still possible to produce non-smooth transitions across patch boundaries.

<a id="MeshElement"></a>Mesh gradients are defined by a ‘[meshgradient](#MeshGradientElement)’ element.

Note that in case-sensitive contexts (XML parsing and scripting), the name of the element is all lowercase, unlike the older elements ‘[linearGradient](#LinearGradientElement)’ and ‘[radialGradient](#RadialGradientElement)’.

<a id="issue12"></a> The capitalization of ‘[meshgradient](#MeshGradientElement)’ posed a conflict of priorities. While inconsistency with the older elements is unfortunate, mixed-case names require special treatment in HTML contexts. Feedback from implementers and authors on the practicality of mixed-case versus all-lowercase names is welcomed during the implementation period.

‘*<a id="elementdef-meshgradient"></a>meshgradient*’

**Categories:**
: [Gradient element](#TermGradientElement), [never-rendered element](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#TermNeverRenderedElement), [paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

animate, animateTransform, [meshrow](#MeshrowElement), [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), set
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- ‘[x](#MeshGradientElementXAttribute)’
- ‘[y](#MeshGradientElementYAttribute)’
- ‘[gradientUnits](#MeshGradientElementGradientUnitsAttribute)’
- ‘[transform](#MeshGradientElementTransformAttribute)’
- ‘[href](#MeshGradientElementHrefAttribute)’
- ‘[type](#MeshGradientElementTypeAttribute)’

**DOM Interfaces:**
:

- [SVGMeshGradientElement](#InterfaceSVGMeshGradientElement)

#### <a id="MeshGradientAttributes"></a>14.3.4.3. Attributes

Note that the ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’ attributes on a ‘[meshgradient](#MeshGradientElement)’ are not presentation attributes; the used value is not affected by CSS styles. The ‘[transform](#MeshGradientElementTransformAttribute)’ attribute is a presentation attribute.

**<a id="MeshGradientElementGradientUnitsAttribute"></a>gradientUnits**
:

Defines the coordinate system for attributes ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: objectBoundingBox
**Animatable**
: yes
**userSpaceOnUse**
:

If gradientUnits="userSpaceOnUse", ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’ represent values in the coordinate system that results from taking the current user coordinate system in place at the time when the gradient element is referenced (i.e., the user coordinate system for the element referencing the gradient element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) or when the mesh is rendered on its own (i.e. not as a paint server) and then applying the transform specified by attribute ‘[transform](#MeshGradientElementTransformAttribute)’. Percentages represent values relative to the current SVG viewport.

**objectBoundingBox**
:

If gradientUnits="objectBoundingBox", the user coordinate system for attributes ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’, and for mesh path data is established using the bounding box of the element to which the gradient is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[transform](#MeshGradientElementTransformAttribute)’. For the ‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’ attributes, percentages represent values relative to the bounding box for the object. For mesh path data, coordinates represent fractions of the bounding box.

When a mesh is rendered on its own (i.e., not as a paint server) the current SVG viewport is used in place of the bounding box.

**<a id="MeshGradientElementTransformAttribute"></a> transform **
:

Contains the definition of an optional additional transformation from the mesh coordinate system onto the target coordinate system (i.e., 'userSpaceOnUse'). This allows for things such as skewing the gradient. This additional transformation matrix is post-multiplied to (i.e., inserted to the right of) any previously defined transformations.

**Value**
: [<transform-list>](../css-transforms-1.md#typedef-transform-list)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: identity transform
**Animatable**
: yes
**<a id="MeshGradientElementXAttribute"></a>x**
:

‘[x](#MeshGradientElementXAttribute)’ and ‘[y](#MeshGradientElementYAttribute)’ define the starting point of the mesh grid.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%
**Animatable**
: yes
**<a id="MeshGradientElementYAttribute"></a>y**
:

See ‘[x](#MeshGradientElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0%
**Animatable**
: yes
**<a id="MeshGradientElementHrefAttribute"></a> href **
:

A [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) to a template element, which must be a different ‘[meshgradient](#MeshGradientElement)’ element to be valid.

Refer to the process for [using paint servers as templates](#PaintServerTemplates), and to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

The specified attributes that will be copied from the template are:

- ‘[x](#MeshGradientElementXAttribute)’
- ‘[y](#MeshGradientElementYAttribute)’
- ‘[transform](#MeshGradientElementTransformAttribute)’
- ‘[gradientUnits](#MeshGradientElementGradientUnitsAttribute)’
- ‘[type](#MeshGradientElementTypeAttribute)’

**Value**
: URL [[URL]](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#attribute-url)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: empty
**Animatable**
: yes
**<a id="MeshGradientElementTypeAttribute"></a> type **
:

Determines the type of interpolation to use when painting a patch.

**Value**
: bilinear | bicubic
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: bilinear
**Animatable**
: no
<a id="MeshrowElement"></a>Mesh rows are defined by a ‘[meshrow](#MeshrowElement)’ element.

‘*<a id="elementdef-meshrow"></a>meshrow*’

**Categories:**
: None
**Content model:**
: Any number of the following elements, in any order:

- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

[meshpatch](#MeshpatchElement), [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’

**DOM Interfaces:**
:

- [SVGMeshrowElement](#InterfaceSVGMeshrowElement)

<a id="MeshpatchElement"></a>Mesh patches are defined by a ‘[meshpatch](#MeshpatchElement)’ element.

‘*<a id="elementdef-meshpatch"></a>meshpatch*’

**Categories:**
: None
**Content model:**
: Any number of [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement), ‘[script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement)’ and from two to four ‘[stop](#StopElement)’ elements.
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’

**DOM Interfaces:**
:

- [SVGMeshpatchElement](#InterfaceSVGMeshpatchElement)

### <a id="GradientStops"></a>14.3.5. Gradient stops

<a id="StopElement"></a>The vector (linear and radial gradients) or array (mesh gradients) of colors to use in a gradient is defined by the ‘[stop](#StopElement)’ elements that are child elements to a ‘[linearGradient](#LinearGradientElement)’, ‘[radialGradient](#RadialGradientElement)’, or ‘[meshpatch](#MeshpatchElement)’ element.

‘*<a id="elementdef-stop"></a>stop*’

**Categories:**
: None
**Content model:**
: Any number of the following elements, in any order:

animate, [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), set, [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- ‘[offset](#StopElementOffsetAttribute)’
- ‘[path](#StopElementPathAttribute)’

**DOM Interfaces:**
:

- [SVGStopElement](#InterfaceSVGStopElement)

#### <a id="GradientStopAttributes"></a>14.3.5.1. Attributes

**<a id="StopElementOffsetAttribute"></a> offset **
:

Indicates were the gradient stop is placed. For linear gradients, the ‘[offset](#StopElementOffsetAttribute)’ attribute represents a location along the *gradient vector*. For radial gradients, it represents a fractional distance from the edge of the innermost/smallest circle to the edge of the outermost/largest circle. This attribute does not apply to mesh gradients.

**Value**
: <number> | <percentage>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<number>**
: A number usually ranging from 0 to 1.
**<percentage>**
: A percentage usually ranging from 0% to 100%.
**<a id="StopElementPathAttribute"></a> path **
:

Gives the path for one side of a mesh gradient patch. This attribute applies only to mesh gradients.

**Value**
: mesh path data
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: see notes below
**Animatable**
: yes
Mesh path data consists of a single 'l', 'L', 'c', or 'C' path command (as defined for the [d](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#DProperty) property). See the ‘[mesh](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#MeshElement)’ section above for how the path data is interpreted.

#### <a id="StopColorProperties"></a>14.3.5.2. Properties

**<a id="StopColorProperty"></a>‘stop-color’**
:

The [stop-color](#StopColorProperty) property indicates what color to use at that gradient stop. The keyword currentColor and ICC colors can be specified in the same manner as within a [<paint>](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#SpecifyingPaint) specification for the [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) and [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) properties.

With respect to gradients, SVG treats the 'transparent' keyword differently than CSS. SVG does not calculate gradients in pre-multiplied space, so 'transparent' really means transparent black. Specifying a [stop-color](#StopColorProperty) with the value 'transparent' is equivalent to specifying a [stop-color](#StopColorProperty) with the value 'black' and a [stop-opacity](#StopOpacityProperty) with the value '0'.

**Value**
: currentColor | <color> <icccolor>
**Initial**
: black
**Applies to**
: ‘[stop](#StopElement)’ elements
**Inherited**
: no
**Percentages**
: N/A
**Media**
: visual
**Animatable**
: yes
**<a id="StopOpacityProperty"></a>‘stop-opacity’**
:

The [stop-opacity](#StopOpacityProperty) property defines the opacity of a given gradient stop. The opacity value used for the gradient calculation is the product of the value of [stop-opacity](#StopOpacityProperty) and the opacity of the value of [stop-color](#StopColorProperty). For [stop-color](#StopColorProperty) value types of that don't include explicit opacity information, the opacity of that component must be treated as 1.

**Value**
: <number> | <percentage>
**Initial**
: 1
**Applies to**
: ‘[stop](#StopElement)’ elements
**Inherited**
: no
**Percentages**
: N/A
**Media**
: visual
**Animatable**
: yes
**<number>**
: The opacity of the [stop-color](#StopColorProperty). Any values outside the range 0.0 (fully transparent) to 1.0 (fully opaque) must be clamped to this range.
**<percentage>**
: The opacity of the [stop-color](#StopColorProperty) expressed as a percentage of the range 0 to 1.
#### <a id="StopNotes"></a>14.3.5.3. Notes on gradient stops

- Gradient offset values less than 0 (or less than 0%) are rounded up to 0%. Gradient offset values greater than 1 (or greater than 100%) are rounded down to 100%.
- It is necessary that at least two stops defined to have a gradient effect. If no stops are defined, then painting shall occur as if 'none' were specified as the paint style. If one stop is defined, then paint with the solid color fill using the color defined for that gradient stop.
- Each gradient offset value is required to be equal to or greater than the previous gradient stop's offset value. If a given gradient stop's offset value is not equal to or greater than all previous offset values, then the offset value is adjusted to be equal to the largest of all previous offset values.
-
If two gradient stops have the same offset value, then the latter gradient stop controls the color value at the overlap point. In particular:
```
<stop offset="0" stop-color="white"/>
<stop offset=".2" stop-color="red"/>
<stop offset=".2" stop-color="blue"/>
<stop offset="1" stop-color="black"/>
```

will have approximately the same effect as:
```
<stop offset="0" stop-color="white"/>
<stop offset=".1999999999" stop-color="red"/>
<stop offset=".2" stop-color="blue"/>
<stop offset="1" stop-color="black"/>
```

which is a gradient that goes smoothly from white to red, then abruptly shifts from red to blue, and then goes smoothly from blue to black.

## <a id="Patterns"></a>14.4. Patterns

<a id="PatternElement"></a>A pattern is used to [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) an object using a pre-defined graphic object which can be replicated ("tiled") at fixed intervals in *x* and *y* to cover the areas to be painted. Patterns are defined using a ‘[pattern](#PatternElement)’ element and then referenced by properties [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) and [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) on a given [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) to indicate that the given element shall be filled or stroked with the pattern.

Attributes ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’, ‘[height](#PatternElementHeightAttribute)’ and ‘[patternUnits](#PatternElementPatternUnitsAttribute)’ define a reference rectangle somewhere on the infinite canvas. The reference rectangle has its top/left at (*x*, *y*) and its bottom/right at (*x* + *width*, *y* + *height*). The tiling theoretically extends a series of such rectangles to infinity in X and Y (positive and negative), with rectangles starting at (*x* + m**width*, *y* + n* *height*) for each possible integer value for *m* and *n*.

‘*<a id="elementdef-pattern"></a>pattern*’

**Categories:**
: [Container element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermContainerElement), [never-rendered element](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#TermNeverRenderedElement), [paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- animation elements — ‘animate’, ‘animateMotion’, ‘animateTransform’, ‘discard’, ‘set’
- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’
- [paint server elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement) — ‘[solidcolor](#SolidcolorElement)’, ‘[linearGradient](#LinearGradientElement)’, ‘[radialGradient](#RadialGradientElement)’, ‘[meshgradient](#MeshGradientElement)’, ‘[pattern](#PatternElement)’, ‘[hatch](#HatchElement)’
- [shape elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#TermShapeElement) — ‘[circle](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#CircleElement)’, ‘[ellipse](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#EllipseElement)’, ‘[line](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#LineElement)’, ‘[mesh](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#MeshElement)’, ‘[path](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#PathElement)’, ‘[polygon](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#PolygonElement)’, ‘[polyline](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#PolylineElement)’, ‘[rect](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#RectElement)’
- [structural elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermStructuralElement) — ‘[defs](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DefsElement)’, ‘[g](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#GElement)’, ‘[svg](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElement)’, ‘[symbol](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SymbolElement)’, ‘[use](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#UseElement)’

[a](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#AElement), [audio](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#HTMLElements), [canvas](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#HTMLElements), [clipPath](../css-masking-1.md#ClipPathElement), [cursor](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#CursorElement), filter, [foreignObject](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#ForeignObjectElement), [iframe](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#HTMLElements), [image](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#ImageElement), [marker](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#MarkerElement), [mask](../css-masking-1.md#MaskElement), [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement), [switch](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SwitchElement), [text](https://www.w3.org/TR/2016/CR-SVG2-20160915/text.html#TextElement), [video](https://www.w3.org/TR/2016/CR-SVG2-20160915/embedded.html#HTMLElements), [view](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#ViewElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- [deprecated xlink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs) — ‘[xlink:href](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkHrefAttribute)’, ‘[xlink:title](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkTitleAttribute)’
- ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’
- ‘[preserveAspectRatio](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#PreserveAspectRatioAttribute)’
- ‘[x](#PatternElementXAttribute)’
- ‘[y](#PatternElementYAttribute)’
- ‘[width](#PatternElementWidthAttribute)’
- ‘[height](#PatternElementHeightAttribute)’
- ‘[patternUnits](#PatternElementPatternUnitsAttribute)’
- ‘[patternContentUnits](#PatternElementPatternContentUnitsAttribute)’
- ‘[patternTransform](#PatternElementPatternTransformAttribute)’
- ‘[href](#PatternElementHrefAttribute)’

**DOM Interfaces:**
:

- [SVGPatternElement](#InterfaceSVGPatternElement)

### <a id="PatternElementAttributes"></a>14.4.1. Attributes

Note that the ‘[x](#PatternElementXAttribute)’,‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’ attributes on a ‘[pattern](#PatternElement)’ are not presentation attributes; the used value is not affected by CSS styles. The ‘[patternTransform](#PatternElementPatternTransformAttribute)’ attribute is a presentation attribute for the [transform](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#TransformProperty) property.

**<a id="PatternElementPatternUnitsAttribute"></a>patternUnits**
:

Defines the coordinate system for attributes ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: objectBoundingBox
**Animatable**
: yes
**userSpaceOnUse**
:

If patternUnits="userSpaceOnUse", ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’ represent values in the coordinate system that results from taking the current user coordinate system in place at the time when the ‘[pattern](#PatternElement)’ element is referenced (i.e., the user coordinate system for the element referencing the ‘[pattern](#PatternElement)’ element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[patternTransform](#PatternElementPatternTransformAttribute)’. Percentages represent values relative to the current SVG viewport.

**objectBoundingBox**
:

If patternUnits="objectBoundingBox", the user coordinate system for attributes ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’ is established using the bounding box of the element to which the pattern is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[patternTransform](#PatternElementPatternTransformAttribute)’. Percentages represent values relative to the bounding box for the object.

**<a id="PatternElementPatternContentUnitsAttribute"></a> patternContentUnits **
:

Defines the coordinate system for the contents of the ‘[pattern](#PatternElement)’. Note that this attribute has no effect if attribute ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’ is specified.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: userSpaceOnUse
**Animatable**
: yes
**userSpaceOnUse**
:

If patternContentUnits="userSpaceOnUse", the user coordinate system for the contents of the ‘[pattern](#PatternElement)’ element is the coordinate system that results from taking the current user coordinate system in place at the time when the ‘[pattern](#PatternElement)’ element is referenced (i.e., the user coordinate system for the element referencing the ‘[pattern](#PatternElement)’ element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[patternTransform](#PatternElementPatternTransformAttribute)’.

**objectBoundingBox**
:

If patternContentUnits="objectBoundingBox", the user coordinate system for the contents of the ‘[pattern](#PatternElement)’ element is established using the bounding box of the element to which the pattern is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[patternTransform](#PatternElementPatternTransformAttribute)’.

**<a id="PatternElementPatternTransformAttribute"></a> patternTransform **
:

Contains the definition of an optional additional transformation from the pattern coordinate system onto the target coordinate system (i.e., 'userSpaceOnUse' or 'objectBoundingBox'). This allows for things such as skewing the pattern tiles. This additional transformation matrix is post-multiplied to (i.e., inserted to the right of) any previously defined transformations, including the implicit transformation necessary to convert from [object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox) to local coordinate system.

**Value**
: [<transform-list>](../css-transforms-1.md#typedef-transform-list)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: identity transform
**Animatable**
: yes
**<a id="PatternElementXAttribute"></a>x**
:

‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’ indicate how the pattern tiles are placed and spaced. These attributes represent coordinates and values in the coordinate space specified by the combination of attributes ‘[patternUnits](#PatternElementPatternUnitsAttribute)’ and ‘[patternTransform](#PatternElementPatternTransformAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<a id="PatternElementYAttribute"></a>y**
:

See ‘[x](#PatternElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<a id="PatternElementWidthAttribute"></a>width**
:

See ‘[x](#PatternElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
A negative value is an error (see [Error processing](https://www.w3.org/TR/2016/CR-SVG2-20160915/implnote.html#ErrorProcessing)). A value of zero disables rendering of the element (i.e., no paint is applied).

**<a id="PatternElementHeightAttribute"></a>height**
:

See ‘[x](#PatternElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
A negative value is an error (see [Error processing](https://www.w3.org/TR/2016/CR-SVG2-20160915/implnote.html#ErrorProcessing)). A value of zero disables rendering of the element (i.e., no paint is applied).

**<a id="PatternElementHrefAttribute"></a>href**
:

A [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) to a template element, which must be a different ‘[pattern](#PatternElement)’ element to be valid.

Refer to the process for [using paint servers as templates](#PaintServerTemplates), and to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

The specified attributes that will be copied from the template are:

- ‘[x](#PatternElementXAttribute)’
- ‘[y](#PatternElementYAttribute)’
- ‘[width](#PatternElementWidthAttribute)’
- ‘[height](#PatternElementHeightAttribute)’
- ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’
- ‘[preserveAspectRatio](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#PreserveAspectRatioAttribute)’
- ‘[patternTransform](#PatternElementPatternTransformAttribute)’
- ‘[patternUnits](#PatternElementPatternUnitsAttribute)’
- ‘[patternContentUnits](#PatternElementPatternContentUnitsAttribute)’

**Value**
: URL [[URL]](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#attribute-url)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: empty
**Animatable**
: yes
### <a id="PatternNotes"></a>14.4.2. Notes on patterns

SVG's [user agent style sheet](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#UAStyleSheet) sets the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property for ‘[pattern](#PatternElement)’ elements to hidden, which causes a rectangular clipping path to be created at the bounds of the pattern tile. Unless the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property is overridden, any graphics within the pattern which goes outside of the pattern rectangle will be clipped. [Example pattern01](#ExamplePattern01) below shows the effect of clipping to the pattern tile.

Note that if the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property is set to to visible the rendering behavior for the pattern outside the bounds of the pattern is currently undefined. A future version of SVG may require the overflow to be shown. SVG implementers are encouraged to render the overflow as this is the behavior expected by authors. If overflow is rendered, the pattern tiles should be rendered left to right in rows and the rows from top to bottom.

The contents of the ‘[pattern](#PatternElement)’ are relative to a new coordinate system. If there is a ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’ attribute, then the new coordinate system is fitted into the region defined by the ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’, ‘[height](#PatternElementHeightAttribute)’ and ‘[patternUnits](#PatternElementPatternUnitsAttribute)’ attributes on the ‘[pattern](#PatternElement)’ element using the standard rules for ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’ and ‘[preserveAspectRatio](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#PreserveAspectRatioAttribute)’. If there is no ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’ attribute, then the new coordinate system has its origin at (*x*, *y*), where *x* is established by the ‘[x](#PatternElementXAttribute)’ attribute on the ‘[pattern](#PatternElement)’ element, and *y* is established by the ‘[y](#PatternElementYAttribute)’ attribute on the ‘[pattern](#PatternElement)’ element. Thus, in the following example:

```
<pattern x="10" y="10" width="20" height="20">
  <rect x="5" y="5" width="10" height="10"/>
</pattern>
```

the rectangle has its top/left located 5 units to the right and 5 units down from the origin of the pattern tile.

The ‘[viewBox](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ViewBoxAttribute)’ attribute introduces a supplemental transformation which is applied on top of any transformations necessary to create a new pattern coordinate system due to attributes ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’, ‘[height](#PatternElementHeightAttribute)’ and ‘[patternUnits](#PatternElementPatternUnitsAttribute)’.

[Event attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes) and [event listeners](https://www.w3.org/TR/2016/CR-SVG2-20160915/svgdom.html#EventListeners) attached to the contents of a ‘[pattern](#PatternElement)’ element are not processed; only the rendering aspects of ‘[pattern](#PatternElement)’ elements are processed.

<a id="ExamplePattern01"></a>Example pattern01 shows how to fill a rectangle by referencing a pattern paint server. Note how the blue stroke of each triangle has been slightly clipped at the top and the left. This is due to SVG's [user agent style sheet](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#UAStyleSheet) setting the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property for ‘[pattern](#PatternElement)’ elements to hidden, which causes the pattern to be clipped to the bounds of the pattern tile.

```
<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     version="1.1"
     viewBox="0 0 300 200" >

  <title>Example pattern01</title>
  <desc>Fill an ellipse using a pattern paint server.</desc>

  <defs>
    <pattern id="TrianglePattern"
	     patternUnits="userSpaceOnUse"
             x="0" y="0" width="50" height="50"
             viewBox="0 0 10 10" >
      <path d="M 0 0 L 7 0 L 3.5 7 z"
	    fill="plum"
	    stroke="blue" />
    </pattern> 
  </defs>

  <!-- The ellipse is filled using a triangle pattern paint server -->
  <ellipse fill="url(#TrianglePattern)"
	   stroke="black"
	   stroke-width="2"
           cx="150" cy="100" rx="125" ry="75" />
</svg>
```

[image: Example pattern01 — fill a rectangle by referencing a pattern paint server]

Example pattern01

[View this example as SVG (SVG-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/pattern01.svg)

## <a id="Hatches"></a>14.5. Hatches

Hatches are new in SVG 2. They were added to allow the kinds of patterns required for mapping, engraving, etc. where continuous lines are needed.

<a id="HatchElement"></a>A hatch is used to [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) an object using one or more pre-defined paths that are repeated at fixed intervals in a specified direction to cover the areas to be painted. Hatches are defined using a ‘[hatch](#HatchElement)’ element and then referenced by properties [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) and [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) on a given [graphics element](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermGraphicsElement) to indicate that the given element shall be filled or stroked with the hatch. Paths are defined by ‘[hatchpath](#HatchpathElement)’ elements.

Attributes ‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’, ‘[rotate](#HatchElementRotateAttribute)’, and ‘[hatchUnits](#HatchElementHatchUnitsAttribute)’ define an infinitely long reference strip on the infinite canvas. The strip has one edge at (*x*, *y*) and its other edge at a distance of *pitch* in the direction defined by *rotate*. This one-dimension tiling theoretically extends a series of such strips in the direction of 'rotate' to infinity (positive and negative), with strips starting at (*x* + m**pitch**cos(*rotate*), *y* + m**pitch**sin(*rotate*) for each possible integer value of *m*.

[image: A diagram showing the layout of a series of strips.]

Three adjacent strips separated by dashed lines showing their relationship to each other for a given *pitch* and *rotate*. The reference line determines the origin of ‘[hatchpath](#HatchpathElement)’s.

‘*<a id="elementdef-hatch"></a>hatch*’

**Categories:**
: [Never-rendered element](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#TermNeverRenderedElement), [paint server element](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#TermPaintServerElement)
**Content model:**
: Any number of the following elements, in any order:

- animation elements — ‘animate’, ‘animateMotion’, ‘animateTransform’, ‘discard’, ‘set’
- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

[hatchpath](#HatchpathElement), [script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- ‘[x](#HatchElementXAttribute)’
- ‘[y](#HatchElementYAttribute)’
- ‘[pitch](#HatchElementPitchAttribute)’
- ‘[rotate](#HatchElementRotateAttribute)’
- ‘[hatchUnits](#HatchElementHatchUnitsAttribute)’
- ‘[hatchContentUnits](#HatchElementHatchContentUnitsAttribute)’
- ‘[transform](#HatchElementTransformAttribute)’
- ‘[href](#HatchElementHrefAttribute)’

**DOM Interfaces:**
:

- [SVGHatchElement](#InterfaceSVGHatchElement)

### <a id="HatchElementAttributes"></a>14.5.1. Attributes

Note that the ‘[x](#HatchElementXAttribute)’ and ‘[y](#HatchElementYAttribute)’ attributes on a ‘[hatch](#HatchElement)’ are not presentation attributes; the used value is not affected by CSS styles. The ‘[transform](#HatchElementTransformAttribute)’ attribute is a presentation attribute.

**<a id="HatchElementHatchUnitsAttribute"></a>hatchUnits**
:

Defines the coordinate system for attributes ‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’ and ‘[rotate](#HatchElementRotateAttribute)’.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: objectBoundingBox
**Animatable**
: yes
**userSpaceOnUse**
:

If hatchUnits="userSpaceOnUse", ‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’, and ‘[rotate](#HatchElementRotateAttribute)’ represent values in the coordinate system that results from taking the current user coordinate system in place at the time when the ‘[hatch](#HatchElement)’ element is referenced (i.e., the user coordinate system for the element referencing the ‘[hatch](#HatchElement)’ element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[transform](#HatchElementTransformAttribute)’. Percentages represent values relative to the current SVG viewport.

**objectBoundingBox**
:

If hatchUnits="objectBoundingBox", the user coordinate system for attributes ‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’, and ‘[rotate](#HatchElementRotateAttribute)’ is established using the bounding box of the element to which the hatch is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[transform](#HatchElementTransformAttribute)’. Percentages represent values relative to the bounding box for the object.

**<a id="HatchElementHatchContentUnitsAttribute"></a> hatchContentUnits **
:

Defines the coordinate system for the contents of the ‘[hatch](#HatchElement)’.

**Value**
: userSpaceOnUse | objectBoundingBox
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: userSpaceOnUse
**Animatable**
: yes
**userSpaceOnUse**
:

If hatchContentUnits="userSpaceOnUse", the user coordinate system for the contents of the ‘[hatch](#HatchElement)’ element is the coordinate system that results from taking the current user coordinate system in place at the time when the ‘[hatch](#HatchElement)’ element is referenced (i.e., the user coordinate system for the element referencing the ‘[hatch](#HatchElement)’ element via a [fill](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#FillProperty) or [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property) and then applying the transform specified by attribute ‘[transform](#HatchElementTransformAttribute)’.

**objectBoundingBox**
:

If hatchContentUnits="objectBoundingBox", the user coordinate system for the contents of the ‘[hatch](#HatchElement)’ element is established using the bounding box of the element to which the hatch is applied (see [Object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox)) and then applying the transform specified by attribute ‘[transform](#HatchElementTransformAttribute)’.

**<a id="HatchElementTransformAttribute"></a> transform **
:

Contains the definition of an optional additional transformation from the hatch coordinate system onto the target coordinate system (i.e., 'userSpaceOnUse' or 'objectBoundingBox'). This allows for things such as skewing the hatch strips. This additional transformation matrix is post-multiplied to (i.e., inserted to the right of) any previously defined transformations, including the implicit transformation necessary to convert from [object bounding box units](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#ObjectBoundingBox) to local coordinate system.

**Value**
: [<transform-list>](../css-transforms-1.md#typedef-transform-list)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: identity transform
**Animatable**
: yes
**<a id="HatchElementXAttribute"></a>x**
:

‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’ and ‘[rotate](#HatchElementRotateAttribute)’ indicate how the hatch strips are placed and spaced. These attributes represent coordinates and values in the coordinate space specified by the combination of attributes ‘[hatchUnits](#HatchElementHatchUnitsAttribute)’ and ‘[transform](#HatchElementTransformAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<a id="HatchElementYAttribute"></a>y**
:

See ‘[x](#HatchElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<a id="HatchElementPitchAttribute"></a>pitch**
:

See ‘[x](#HatchElementXAttribute)’.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
A negative value is an error (see [Error processing](https://www.w3.org/TR/2016/CR-SVG2-20160915/implnote.html#ErrorProcessing)). A value of zero disables rendering of the element (i.e., no paint is applied).

**<a id="HatchElementRotateAttribute"></a>rotate**
:

See ‘[x](#HatchElementXAttribute)’.

**Value**
: <angle>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
**<a id="HatchElementHrefAttribute"></a>href**
:

A [URL reference](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#TermURLReference) to a template element, which must be a different ‘[hatch](#HatchElement)’ element to be valid.

Refer to the process for [using paint servers as templates](#PaintServerTemplates), and to the common handling defined for [URL reference attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#linkRefAttrs) and [deprecated XLink attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/linking.html#XLinkRefAttrs).

The specified attributes that will be copied from the template are:

- ‘[x](#HatchElementXAttribute)’
- ‘[y](#HatchElementYAttribute)’
- ‘[pitch](#HatchElementPitchAttribute)’
- ‘[rotate](#HatchElementRotateAttribute)’
- ‘[hatchUnits](#HatchElementHatchUnitsAttribute)’
- ‘[hatchContentUnits](#HatchElementHatchContentUnitsAttribute)’
- ‘[transform](#HatchElementTransformAttribute)’

**Value**
: URL [[URL]](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#attribute-url)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: empty
**Animatable**
: yes
### <a id="HatchNotes"></a>14.5.2. Notes on hatches

SVG's [user agent style sheet](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#UAStyleSheet) sets the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property for ‘[hatch](#HatchElement)’ elements to hidden, which causes an infinite strip clipping path to be created at the bounds of the hatch strip. Unless the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property is overridden, any graphics within the hatch which goes outside of the hatch strip will be clipped. Note that if the [overflow](https://www.w3.org/TR/2016/CR-SVG2-20160915/render.html#OverflowAndClipProperties) property is set to visible the area outside must be rendered (NB this is different from a ‘[pattern](#PatternElement)’ element). Strips with higher *x* (larger *m*) values must be rendered after strips with lower *x* (lower *m*) values.

The contents of the ‘[hatch](#HatchElement)’ are relative to a new coordinate system. The new coordinate system has its origin at (*x*, *y*), where *x* is established by the ‘[x](#HatchElementXAttribute)’ attribute on the ‘[hatch](#HatchElement)’ element, and *y* is established by the ‘[y](#HatchElementYAttribute)’ attribute on the ‘[hatch](#HatchElement)’ element. The coordinate system is rotated around the origin by the angle given by the ‘[rotate](#HatchElementRotateAttribute)’ attribute.

[Event listeners](https://www.w3.org/TR/2016/CR-SVG2-20160915/svgdom.html#EventListeners) attached to the contents of a ‘[hatch](#HatchElement)’ element are not processed; only the rendering aspects of ‘[hatch](#HatchElement)’ elements are processed.

The following illustrates a very simple ‘[hatch](#HatchElement)’ fill:

```
<hatch hatchUnits="userSpaceOnUse" pitch="5" rotate="135">
  <hatchpath stroke="#a080ff" stroke-width="2"/>
</hatch>
```

[image: A hatch example with parallel lines filling a rectangle at a 45 degree angle.]

A hatch with a single ‘[hatchpath](#HatchpathElement)’.

[View this example as SVG (SVG 2-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/hatch01.svg)

### <a id="Hatchpaths"></a>14.5.3. Hatch paths

<a id="HatchpathElement"></a>Hatch paths are defined by a ‘[hatchpath](#HatchpathElement)’ element.

‘*<a id="elementdef-hatchpath"></a>hatchpath*’

**Categories:**
: None
**Content model:**
: Any number of the following elements, in any order:

- animation elements — ‘animate’, ‘animateMotion’, ‘animateTransform’, ‘discard’, ‘set’
- [descriptive elements](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermDescriptiveElement) — ‘[desc](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#DescElement)’, ‘[title](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TitleElement)’, ‘[metadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#MetadataElement)’

[script](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#ScriptElement), [style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleElement)
**Attributes:**
:

- [core attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#TermCoreAttribute) — ‘[id](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#IDAttribute)’, ‘[tabindex](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#SVGElementTabindexAttribute)’, ‘[lang](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#LangAttribute)’, ‘[xml:space](https://www.w3.org/TR/2016/CR-SVG2-20160915/struct.html#XMLSpaceAttribute)’
- global event attributes — ‘[oncancel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncanplaythrough](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onclose](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oncuechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondblclick](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrag](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragexit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondragstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondrop](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ondurationchange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onemptied](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onended](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onerror](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onfocus](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninput](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[oninvalid](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeydown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeypress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onkeyup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onload](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadeddata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadedmetadata](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onloadstart](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousedown](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseenter](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseleave](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousemove](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseout](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseover](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmouseup](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onmousewheel](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onpause](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplay](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onplaying](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onprogress](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onratechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onreset](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onresize](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onscroll](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeked](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onseeking](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onselect](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onshow](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onstalled](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsubmit](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onsuspend](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontimeupdate](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[ontoggle](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onvolumechange](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’, ‘[onwaiting](https://www.w3.org/TR/2016/CR-SVG2-20160915/interact.html#EventAttributes)’
- [presentation attributes](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#TermPresentationAttribute) —
- style attributes — ‘[class](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#ClassAttribute)’, ‘[style](https://www.w3.org/TR/2016/CR-SVG2-20160915/styling.html#StyleAttribute)’
- ‘[d](#HatchpathElementDAttribute)’
- ‘[offset](#HatchpathElementOffsetAttribute)’

**DOM Interfaces:**
:

- [SVGHatchpathElement](#InterfaceSVGHatchpathElement)

#### <a id="HatchpathElementAttributes"></a>14.5.3.1. Attributes

**<a id="HatchpathElementDAttribute"></a>d**
:

Defines a single path in the ‘[hatch](#HatchElement)’.

Note that the ‘[d](#HatchpathElementDAttribute)’ attribute is not a presentation attribute for the [d](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#DProperty) property.

**Value**
: [Path data](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#PathData)
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: An infinite line, see below
**Animatable**
: yes
**<a id="HatchpathElementOffsetAttribute"></a>offset**
:

Defines the point along the reference line where a path begins.

**Value**
: <length>
**[initial value](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermInitialValue)**
: 0
**Animatable**
: yes
#### <a id="HatchpathNotes"></a>14.5.3.2. Notes on hatch paths

Hatch paths are defined with the same [Path data](https://www.w3.org/TR/2016/CR-SVG2-20160915/paths.html#PathData) used in the ‘[d](#HatchpathElementDAttribute)’ property. The path is defined relative to the origin of each strip translated in the *x* direction by the ‘[offset](#HatchpathElementOffsetAttribute)’ (the *y* direction is aligned along the infinite axis of the strip).

[image: A diagram showing the coordinate system for the 'd' attribute.]

The coordinate system for path data relative to a strip.

If a ‘[d](#HatchpathElementDAttribute)’ attribute is not provided, the path defaults to an infinitely long line aligned with the *y*-axis of the reference strip and passing through a point ‘[offset](#HatchpathElementOffsetAttribute)’ distance in the *x* direction from the strip origin (see above).

If a ‘[d](#HatchpathElementDAttribute)’ attribute is given, the hatch path is constructed by repeating the ‘[d](#HatchpathElementDAttribute)’ data, each time with an offset along the *y*-axis determined by the *y* value of the last path data point. (The offset must be positive, a negative or zero offset value results in the hatch path not being rendered.) A hatch path need not start with a "moveto" path instruction. If missing, the first path instruction uses for its current point a value of (*x*,*0*) where *x* is the *x* value of the last data point given in the path. If the first path command is not a "moveto" and the last not a "closepath", the last point of each repeating section is joined to the first point of the next repeating section with the current value of [stroke-linejoin](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeLinejoinProperty).

A hatch path can have any of the stroke style properties applied to it, however only solid color paint servers are allowed for the [stroke](https://www.w3.org/TR/2016/CR-SVG2-20160915/painting.html#StrokeProperty) property.

```
<hatch  hatchUnits="userSpaceOnUse" pitch="6" overflow="visible">
    <hatchpath stroke-width="1" d="C 0,4 8,6 8,10 8,14 0,16 0,20"/>
</hatch>
```

[image: A hatch example with squiggly lines filling a rectangle.]

A hatch fill with a continuous squiggly ‘[hatchpath](#HatchpathElement)’.

[View this example as SVG (SVG 2-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/hatch02.svg)

```
<hatch  hatchUnits="userSpaceOnUse" pitch="20">
    <hatchpath stroke="#a080ff" stroke-width="2" d="L 0,0 10,50"/>
</hatch>
```

[image: A hatch example with a zigzag line.]

A hatch fill with a zigzag ‘[hatchpath](#HatchpathElement)’. The ‘[d](#HatchpathElementDAttribute)’ path data describes two line segments, the first starting at (10, 0). The repeating sections are joined.

[View this example as SVG (SVG 2-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/hatch03.svg)

```
<hatch  hatchUnits="userSpaceOnUse" pitch="20">
    <hatchpath stroke="#a080ff" stroke-width="2" d="M 0,0 10,50"/>
</hatch>
```

[image: A hatch example with diagonal lines segments filling a rectangle.]

A hatch fill with diagonal line segments. The repeating sections are not joined.

[View this example as SVG (SVG 2-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/hatch04.svg)

```
<hatch  hatchUnits="userSpaceOnUse" pitch="20">
    <hatchpath stroke="#a080ff" stroke-width="2"/>
    <hatchpath stroke="#a080ff" stroke-width="2" offset="5" stroke-dasharray="10 4 2 4"/>
</hatch>
```

[image: A hatch example with two alternating lines, one dashed.]

A hatch fill with two ‘[hatchpath](#HatchpathElement)’s, one dashed.

[View this example as SVG (SVG 2-enabled browsers only)](https://www.w3.org/TR/2016/CR-SVG2-20160915/images/pservers/hatch05.svg)

## <a id="DOMInterfaces"></a>14.6. DOM interfaces

### <a id="InterfaceSVGSolidcolorElement"></a>14.6.1. Interface SVGSolidcolorElement

An [SVGSolidcolorElement](#InterfaceSVGSolidcolorElement) object represents an ‘[solidcolor](#SolidcolorElement)’ element in the DOM.

```
interface SVGSolidcolorElement : SVGElement {
};
```

### <a id="InterfaceSVGGradientElement"></a>14.6.2. Interface SVGGradientElement

The [SVGGradientElement](#InterfaceSVGGradientElement) interface is used as a base interface for gradient paint server element interfaces.

```
interface SVGGradientElement : SVGElement {

  // Spread Method Types
  const unsigned short SVG_SPREADMETHOD_UNKNOWN = 0;
  const unsigned short SVG_SPREADMETHOD_PAD = 1;
  const unsigned short SVG_SPREADMETHOD_REFLECT = 2;
  const unsigned short SVG_SPREADMETHOD_REPEAT = 3;

  [SameObject] readonly attribute SVGAnimatedEnumeration gradientUnits;
  [SameObject] readonly attribute SVGAnimatedTransformList gradientTransform;
  [SameObject] readonly attribute SVGAnimatedEnumeration spreadMethod;
};

SVGGradientElement implements SVGURIReference;
SVGGradientElement implements SVGUnitTypes;
```

The numeric spread method type constants defined on [SVGGradientElement](#InterfaceSVGGradientElement) are used to represent the keyword values that the ‘spreadMethod’ attribute can take. Their meanings are as follows:

| Constant | Meaning |
| --- | --- |
| **<a id="__svg__SVGGradientElement__SVG_SPREADMETHOD_PAD"></a>SVG_SPREADMETHOD_PAD** | The pad keyword. |
| **<a id="__svg__SVGGradientElement__SVG_SPREADMETHOD_REFLECT"></a>SVG_SPREADMETHOD_REFLECT** | The reflect keyword. |
| **<a id="__svg__SVGGradientElement__SVG_SPREADMETHOD_REPEAT"></a>SVG_SPREADMETHOD_REPEAT** | The repeat keyword. |
| **<a id="__svg__SVGGradientElement__SVG_SPREADMETHOD_UNKNOWN"></a>SVG_SPREADMETHOD_UNKNOWN** | Some other value. |

The **<a id="__svg__SVGGradientElement__gradientUnits"></a>gradientUnits** IDL attribute [reflects](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘gradientUnits’ content attribute. The [numeric type values](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermNumericTypeValue) for ‘gradientUnits’ attributes on gradient elements are as follows:

| Value | Numeric type value |
| --- | --- |
| userSpaceOnUse | [SVG_UNIT_TYPE_USERSPACEONUSE](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#__svg__SVGUnitTypes__SVG_UNIT_TYPE_USERSPACEONUSE) |
| objectBoundingBox | [SVG_UNIT_TYPE_OBJECTBOUNDINGBOX](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#__svg__SVGUnitTypes__SVG_UNIT_TYPE_OBJECTBOUNDINGBOX) |

The **<a id="__svg__SVGGradientElement__gradientTransform"></a>gradientTransform** IDL attribute [reflects](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the computed value of the [transform](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#TransformProperty) property and either the ‘transform’ presentation attribute, for ‘[meshgradient](#MeshGradientElement)’ elements, or the 'gradientTransform' presentation attribute for ‘[linearGradient](#LinearGradientElement)’ and ‘[radialGradient](#RadialGradientElement)’ elements.

The **<a id="__svg__SVGGradientElement__spreadMethod"></a>spreadMethod** IDL attribute [reflects](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘spreadMethod’ content attribute. The [numeric type values](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermNumericTypeValue) for ‘spreadMethod’ attributes on gradient elements are as described above in the numeric spread type constant table.

### <a id="InterfaceSVGLinearGradientElement"></a>14.6.3. Interface SVGLinearGradientElement

An [SVGLinearGradientElement](#InterfaceSVGLinearGradientElement) object represents an ‘[linearGradient](#LinearGradientElement)’ in the DOM.

```
interface SVGLinearGradientElement : SVGGradientElement {
  [SameObject] readonly attribute SVGAnimatedLength x1;
  [SameObject] readonly attribute SVGAnimatedLength y1;
  [SameObject] readonly attribute SVGAnimatedLength x2;
  [SameObject] readonly attribute SVGAnimatedLength y2;
};
```

The **<a id="__svg__SVGLinearGradientElement__x1"></a>x1**, **<a id="__svg__SVGLinearGradientElement__y1"></a>y1**, **<a id="__svg__SVGLinearGradientElement__x2"></a>x2** and **<a id="__svg__SVGLinearGradientElement__y2"></a>y2** IDL attributes [reflect](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘[x1](#LinearGradientElementX1Attribute)’, ‘[y1](#LinearGradientElementY1Attribute)’, ‘[x2](#LinearGradientElementX2Attribute)’ and ‘[y2](#LinearGradientElementY2Attribute)’ content attributes, respectively

### <a id="InterfaceSVGRadialGradientElement"></a>14.6.4. Interface SVGRadialGradientElement

An [SVGRadialGradientElement](#InterfaceSVGRadialGradientElement) object represents an ‘[radialGradient](#RadialGradientElement)’ in the DOM.

```
interface SVGRadialGradientElement : SVGGradientElement {
  [SameObject] readonly attribute SVGAnimatedLength cx;
  [SameObject] readonly attribute SVGAnimatedLength cy;
  [SameObject] readonly attribute SVGAnimatedLength r;
  [SameObject] readonly attribute SVGAnimatedLength fx;
  [SameObject] readonly attribute SVGAnimatedLength fy;
  [SameObject] readonly attribute SVGAnimatedLength fr;
};
```

The **<a id="__svg__SVGRadialGradientElement__cx"></a>cx**, **<a id="__svg__SVGRadialGradientElement__cy"></a>cy**, **<a id="__svg__SVGRadialGradientElement__r"></a>r**, **<a id="__svg__SVGRadialGradientElement__fx"></a>fx**, **<a id="__svg__SVGRadialGradientElement__fy"></a>fy** and **<a id="__svg__SVGRadialGradientElement__fr"></a>fr** IDL attributes [reflect](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘[cx](#RadialGradientElementCXAttribute)’, ‘[cy](#RadialGradientElementCYAttribute)’, ‘[r](#RadialGradientElementRAttribute)’, ‘[fx](#RadialGradientElementFXAttribute)’, ‘[fy](#RadialGradientElementFYAttribute)’ and ‘[fr](#RadialGradientElementFRAttribute)’ content attributes, respectively

### <a id="InterfaceSVGMeshGradientElement"></a>14.6.5. Interface SVGMeshGradientElement

The [SVGMeshGradientElement](#InterfaceSVGMeshGradientElement) interface corresponds to the ‘[mesh](https://www.w3.org/TR/2016/CR-SVG2-20160915/shapes.html#MeshElement)’ element.

```
interface SVGMeshGradientElement : SVGGradientElement {
};
```

Note that the [SVGMeshGradientElement](#InterfaceSVGMeshGradientElement) does not have any [reflecting](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) IDL attributes for its ‘[x](#MeshGradientElementXAttribute)’, ‘[y](#MeshGradientElementYAttribute)’, ‘transform’, ‘[href](#MeshGradientElementHrefAttribute)’ and ‘[type](#MeshGradientElementTypeAttribute)’ attributes.

### <a id="InterfaceSVGMeshrowElement"></a>14.6.6. Interface SVGMeshrowElement

An [SVGMeshrowElement](#InterfaceSVGMeshrowElement) object represents a ‘[meshrow](#MeshrowElement)’ element in the DOM.

```
interface SVGMeshrowElement : SVGElement {
};
```

### <a id="InterfaceSVGMeshpatchElement"></a>14.6.7. Interface SVGMeshpatchElement

An [SVGMeshpatchElement](#InterfaceSVGMeshpatchElement) object represents a ‘[meshpatch](#MeshpatchElement)’ element in the DOM.

```
interface SVGMeshpatchElement : SVGElement {
};
```

### <a id="InterfaceSVGStopElement"></a>14.6.8. Interface SVGStopElement

An [SVGStopElement](#InterfaceSVGStopElement) object represents a ‘[stop](#StopElement)’ element in the DOM.

```
interface SVGStopElement : SVGElement {
  [SameObject] readonly attribute SVGAnimatedNumber offset;
};
```

The **<a id="__svg__SVGStopElement__offset"></a>offset** IDL attribute [reflects](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘[offset](#StopElementOffsetAttribute)’ content attribute.

Note that [SVGStopElement](#InterfaceSVGStopElement) does not have a [reflecting](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) IDL attribute for its ‘[path](#StopElementPathAttribute)’ attribute.

### <a id="InterfaceSVGPatternElement"></a>14.6.9. Interface SVGPatternElement

An [SVGPatternElement](#InterfaceSVGPatternElement) object represents a ‘[pattern](#PatternElement)’ element in the DOM.

```
interface SVGPatternElement : SVGElement {
  [SameObject] readonly attribute SVGAnimatedEnumeration patternUnits;
  [SameObject] readonly attribute SVGAnimatedEnumeration patternContentUnits;
  [SameObject] readonly attribute SVGAnimatedTransformList patternTransform;
  [SameObject] readonly attribute SVGAnimatedLength x;
  [SameObject] readonly attribute SVGAnimatedLength y;
  [SameObject] readonly attribute SVGAnimatedLength width;
  [SameObject] readonly attribute SVGAnimatedLength height;
};

SVGPatternElement implements SVGFitToViewBox;
SVGPatternElement implements SVGURIReference;
SVGPatternElement implements SVGUnitTypes;
```

The **<a id="__svg__SVGPatternElement__patternUnits"></a>patternUnits** and **<a id="__svg__SVGPatternElement__patternContentUnits"></a>patternContentUnits** IDL attributes [reflect](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘[patternUnits](#PatternElementPatternUnitsAttribute)’ and ‘[patternContentUnits](#PatternElementPatternContentUnitsAttribute)’ content attributes, respectively. The [numeric type values](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermNumericTypeValue) for ‘[patternUnits](#PatternElementPatternUnitsAttribute)’ and ‘[patternContentUnits](#PatternElementPatternContentUnitsAttribute)’ are as follows:

| Value | Numeric type value |
| --- | --- |
| userSpaceOnUse | [SVG_UNIT_TYPE_USERSPACEONUSE](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#__svg__SVGUnitTypes__SVG_UNIT_TYPE_USERSPACEONUSE) |
| objectBoundingBox | [SVG_UNIT_TYPE_OBJECTBOUNDINGBOX](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#__svg__SVGUnitTypes__SVG_UNIT_TYPE_OBJECTBOUNDINGBOX) |

The **<a id="__svg__SVGPatternElement__patternTransform"></a>patternTransform** IDL attribute [reflects](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the computed value of the [transform](https://www.w3.org/TR/2016/CR-SVG2-20160915/coords.html#TransformProperty) property and the ‘patternTransform’ presentation attribute.

The **<a id="__svg__SVGPatternElement__x"></a>x**, **<a id="__svg__SVGPatternElement__y"></a>y**, **<a id="__svg__SVGPatternElement__width"></a>width** and **<a id="__svg__SVGPatternElement__height"></a>height** IDL attributes [reflect](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) the ‘[x](#PatternElementXAttribute)’, ‘[y](#PatternElementYAttribute)’, ‘[width](#PatternElementWidthAttribute)’ and ‘[height](#PatternElementHeightAttribute)’ content attributes, respectively.

### <a id="InterfaceSVGHatchElement"></a>14.6.10. Interface SVGHatchElement

```
interface SVGHatchElement : SVGElement {
};
```

Note that [SVGHatchElement](#InterfaceSVGHatchElement) does not have any [reflecting](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) IDL attributes for its ‘[x](#HatchElementXAttribute)’, ‘[y](#HatchElementYAttribute)’, ‘[pitch](#HatchElementPitchAttribute)’, ‘[rotate](#HatchElementRotateAttribute)’, ‘[hatchUnits](#HatchElementHatchUnitsAttribute)’, ‘[hatchContentUnits](#HatchElementHatchContentUnitsAttribute)’, ‘transform’ or ‘[href](#HatchElementHrefAttribute)’ attributes.

### <a id="InterfaceSVGHatchpathElement"></a>14.6.11. Interface SVGHatchpathElement

```
interface SVGHatchpathElement : SVGElement {
};
```

Note that [SVGHatchpathElement](#InterfaceSVGHatchpathElement) does not have any [reflecting](https://www.w3.org/TR/2016/CR-SVG2-20160915/types.html#TermReflect) IDL attributes for its ‘[d](#HatchpathElementDAttribute)’ or ‘[offset](#HatchpathElementOffsetAttribute)’ attributes.
