"""Render a reusable 16:9 IDC/AIDC title for frame zero of the first news shot."""

import argparse
from math import exp
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


SIZE = (1920, 1080)
CAPTION_TOP = 904
PANEL = (128, 112, 1792, 842)
TEXT_LEFT = 214
TEXT_WIDTH = 1110


def background():
    # Evaluate the soft wash at reduced resolution; keep type and geometry at 1080p.
    width, height = 320, 180
    wash = Image.new("RGB", (width, height))
    pixels = wash.load()
    cool_x = [exp(-(((x / width - 0.68) / 0.43) ** 2)) for x in range(width)]
    teal_x = [exp(-(((x / width - 0.11) / 0.40) ** 2)) for x in range(width)]
    for y in range(height):
        cool_y = exp(-(((y / height - 0.44) / 0.57) ** 2))
        teal_y = exp(-(((y / height - 0.09) / 0.44) ** 2))
        for x in range(width):
            cool_light = cool_x[x] * cool_y
            teal_light = teal_x[x] * teal_y
            pixels[x, y] = (
                round(5 + 4 * cool_light + teal_light),
                round(11 + 15 * cool_light + 13 * teal_light),
                round(23 + 32 * cool_light + 16 * teal_light),
            )
    return wash.resize(SIZE, Image.Resampling.BICUBIC)


def draw_panel(image):
    """Keep the framing and circuit texture quieter than the edition's copy."""
    left, top, right, bottom = PANEL
    ink = ImageDraw.Draw(image)
    ink.line(
        (
            (left, top),
            (right - 36, top),
            (right, top + 36),
            (right, bottom),
            (left + 36, bottom),
            (left, bottom - 36),
            (left, top),
        ),
        fill=(32, 63, 84),
        width=2,
    )
    glow = Image.new("RGB", SIZE)
    glow_ink = ImageDraw.Draw(glow)
    glow_ink.line((left + 2, top, left + 502, top), fill=(28, 137, 171), width=7)
    image.paste(Image.blend(image, glow.filter(ImageFilter.GaussianBlur(14)), 0.22))
    ink = ImageDraw.Draw(image)
    for offset in range(500):
        fade = 1 - offset / 500
        ink.line(
            (left + offset, top - 1, left + offset, top + 2),
            fill=(
                round(20 + 85 * fade),
                round(50 + 185 * fade),
                round(70 + 178 * fade),
            ),
        )

    traces = (
        ((1598, 177), (1728, 177), (1757, 206)),
        ((1535, 217), (1688, 217), (1723, 252), (1761, 252)),
        ((1324, 258), (1418, 258), (1460, 300), (1626, 300), (1689, 363), (1760, 363)),
        ((1264, 617), (1347, 617), (1383, 581), (1575, 581), (1638, 518), (1759, 518)),
        ((1267, 663), (1395, 663), (1435, 703), (1560, 703), (1593, 670), (1761, 670)),
        ((1349, 771), (1548, 771), (1576, 744), (1728, 744)),
        ((155, 748), (214, 748), (248, 782), (378, 782)),
        ((176, 798), (213, 798), (232, 817), (316, 817)),
    )
    for index, trace in enumerate(traces):
        color = (29, 66, 91) if index in (2, 3, 4) else (23, 49, 69)
        ink.line(trace, fill=color, width=2, joint="curve")
        for node_x, node_y in (trace[0], trace[-1]):
            ink.ellipse(
                (node_x - 4, node_y - 4, node_x + 4, node_y + 4), outline=color, width=2
            )

    # Unlabelled decorative lines must not read as a real network diagram.
    circuit = Image.new("RGBA", SIZE)
    circuit_ink = ImageDraw.Draw(circuit)
    for offset, extent in ((0, 74), (31, 57), (62, 42)):
        origin = 1438 + offset
        circuit_ink.line(
            ((origin, 533), (origin, 473), (origin + extent, 399), (1696, 399)),
            fill=(80, 212, 231, 74 - offset // 2),
            width=3,
        )
    circuit_ink.ellipse((1617, 394, 1627, 404), fill=(124, 224, 242, 138))
    image.paste(circuit, (0, 0), circuit)


def one_line(value):
    value = value.strip()
    if not value or not value.isprintable():
        raise argparse.ArgumentTypeError("Provide one nonempty, printable line")
    return value


def fitted_font(value, path, largest, smallest, width):
    """Fail on overset so that a long title can be edited before picture lock."""
    for size in range(largest, smallest - 1, -2):
        face = ImageFont.truetype(path, size)
        left, _, right, _ = face.getbbox(value, stroke_width=2)
        if right - left <= width:
            return face
    raise ValueError(f"Opening copy is too wide at the minimum readable size: {value}")


def draw_headline(image, value, font_path):
    face = fitted_font(value, font_path, 162, 108, TEXT_WIDTH - 48)
    x_min, y_min, x_max, y_max = face.getbbox(value, stroke_width=2)
    width = x_max - x_min + 8
    height = y_max - y_min + 8
    letter_mask = Image.new("L", (width, height))
    ImageDraw.Draw(letter_mask).text(
        (4 - x_min, 4 - y_min),
        value,
        font=face,
        fill=255,
        stroke_width=2,
    )
    # A small lean brings some of the reference's energy to the horizontal layout.
    lean = 0.18
    letter_mask = letter_mask.transform(
        (width + round(height * lean), height),
        Image.Transform.AFFINE,
        (1, lean, -height * lean, 0, 1, 0),
        Image.Resampling.BICUBIC,
    )
    top = 383 - height // 2
    image.paste((8, 55, 75), (TEXT_LEFT + 5, top + 11), letter_mask)
    image.paste(
        (11, 98, 119),
        (TEXT_LEFT + 2, top + 4),
        letter_mask.filter(ImageFilter.GaussianBlur(6)),
    )
    top_color, mid_color, bottom_color = (
        (246, 254, 255),
        (175, 247, 255),
        (51, 199, 236),
    )
    gradient = Image.new("RGB", letter_mask.size)
    gradient_ink = ImageDraw.Draw(gradient)
    for y in range(height):
        position = y / (height - 1) * 2
        if position < 1:
            start_color, end_color, fraction = top_color, mid_color, position
        else:
            start_color, end_color, fraction = mid_color, bottom_color, position - 1
        color = tuple(
            round(start + (end - start) * fraction)
            for start, end in zip(start_color, end_color)
        )
        gradient_ink.line((0, y, gradient.width - 1, y), fill=color)
    image.paste(gradient, (TEXT_LEFT, top), letter_mask)


def render(title, subtitle, label, font_path, bold_font_path):
    image = background()
    draw_panel(image)
    draw = ImageDraw.Draw(image)
    badge_font = fitted_font(label, bold_font_path, 34, 30, 256)
    badge_right = 282 + round(badge_font.getlength(label))
    draw.rounded_rectangle(
        (TEXT_LEFT, 188, badge_right, 246),
        radius=13,
        fill=(13, 34, 53),
        outline=(43, 101, 127),
        width=2,
    )
    draw.line(
        ((234, 224), (243, 215), (250, 217), (259, 207)),
        fill=(107, 229, 244),
        width=3,
    )
    draw.ellipse((256, 204, 262, 210), fill=(159, 245, 255))
    draw.text((269, 217), label, font=badge_font, fill=(219, 244, 249), anchor="lm")

    draw_headline(image, title, bold_font_path)
    draw.line((TEXT_LEFT + 3, 527, TEXT_LEFT + 98, 527), fill=(101, 227, 247), width=4)
    draw.line((TEXT_LEFT + 109, 527, TEXT_LEFT + 302, 527), fill=(33, 75, 96), width=2)
    draw.text(
        (TEXT_LEFT + 1, 586),
        subtitle,
        font=fitted_font(subtitle, font_path, 59, 43, TEXT_WIDTH),
        fill=(227, 246, 253),
        anchor="lm",
    )

    # Reserve the project's subtitle lane for the first spoken cue.
    draw.line((128, CAPTION_TOP, 1792, CAPTION_TOP), fill=(20, 34, 51), width=1)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True, type=one_line)
    parser.add_argument("--subtitle", required=True, type=one_line)
    parser.add_argument("--label", default="IDC 资讯", type=one_line)
    parser.add_argument("--font", required=True, help="Installed Chinese font path")
    parser.add_argument(
        "--bold-font", required=True, help="Installed bold Chinese font path"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        image = render(args.title, args.subtitle, args.label, args.font, args.bold_font)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output, format="PNG")


if __name__ == "__main__":
    main()
