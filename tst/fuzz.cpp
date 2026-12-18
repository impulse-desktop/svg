#include "../svg.h"

#include <stddef.h>
#include <stdint.h>

namespace {
    constexpr size_t maxInputSize = 1u << 20;
    constexpr uint32_t renderSize = 64;
    // A precise drawing takes as long as its input makes it, and an input
    // has two minutes here, under the sanitizers: past so many words of
    // work at its first precision it fails as unstable instead.
    constexpr uint64_t workLimit = 50000000;

    struct Failure {
        SvgError error;
    };

    [[noreturn]] void fail(SvgError error) {
        throw Failure{error};
    }

    // As a client does: float, then each next precision the renderer asks for.
    SvgImage* render(SvgDocument* document) {
        static const SvgPrecision fallible[] = {SVG_PRECISION_FLOAT, SVG_PRECISION_DOUBLE, SVG_PRECISION_LONG_DOUBLE};

        for (SvgPrecision precision : fallible) {
            try {
                return svg_document_render(document, renderSize, renderSize, precision);
            } catch (const Failure& failure) {
                if (failure.error != SVG_RENDER_PRECISION) {
                    throw;
                }
            }
        }

        return svg_document_render(document, renderSize, renderSize, SVG_PRECISION_PRECISE);
    }
}

extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
    if (size > maxInputSize) {
        return 0;
    }

    SvgLibrary* library = svg_library_create(nullptr, nullptr, fail, nullptr, workLimit);

    try {
        SvgDocument* document = svg_library_parse(library, data, size);

        try {
            svg_image_destroy(render(document));
        } catch (const Failure&) {
        }

        svg_document_destroy(document);
    } catch (const Failure&) {
    }

    svg_library_destroy(library);

    return 0;
}
