"""Render a reusable 16:9 IDC/AIDC title for frame zero of the first news shot."""

import argparse
from math import exp
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


SIZE = (1920, 1080)
CAPTION_TOP = 904
PANEL = (128, 112, 1792, 842)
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
        ((1488, 259), (1536, 259), (1580, 303), (1698, 303), (1757, 362)),
        ((1521, 608), (1550, 608), (1583, 575), (1671, 575), (1728, 518), (1759, 518)),
        ((250, 262), (331, 262), (366, 297), (420, 297)),
        ((1492, 666), (1539, 666), (1574, 701), (1675, 701), (1705, 671), (1761, 671)),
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
        origin = 1585 + offset
        circuit_ink.line(
            ((origin, 533), (origin, 473), (origin + extent, 399), (1754, 399)),
            fill=(80, 212, 231, 74 - offset // 2),
            width=3,
        )
    circuit_ink.ellipse((1728, 394, 1738, 404), fill=(124, 224, 242, 138))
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


def headline_art(value, font_path):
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
    letter_mask = letter_mask.crop(letter_mask.getbbox())
    height = letter_mask.height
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
    return letter_mask, gradient


def render(title, subtitle, label, font_path, bold_font_path):
    image = background()
    draw_panel(image)
    draw = ImageDraw.Draw(image)
    badge_font = fitted_font(label, bold_font_path, 34, 30, 256)
    subtitle_font = fitted_font(subtitle, font_path, 59, 43, TEXT_WIDTH)
    subtitle_left, subtitle_top, subtitle_right, subtitle_bottom = (
        subtitle_font.getbbox(subtitle)
    )
    subtitle_mask = Image.new(
        "L", (subtitle_right - subtitle_left, subtitle_bottom - subtitle_top)
    )
    ImageDraw.Draw(subtitle_mask).text(
        (-subtitle_left, -subtitle_top), subtitle, font=subtitle_font, fill=255
    )
    subtitle_mask = subtitle_mask.crop(subtitle_mask.getbbox())
    letter_mask, gradient = headline_art(title, bold_font_path)

    # Center the visible badge, title and subtitle as a group. Measure actual
    # glyph bounds so punctuation and different fonts cannot shift the balance.
    center_x, center_y = (dimension // 2 for dimension in SIZE)
    badge_height = 58
    badge_gap = 42
    headline_gap = 48
    divider_height = 4
    subtitle_gap = 32
    subtitle_height = subtitle_mask.height
    group_height = (
        badge_height
        + badge_gap
        + letter_mask.height
        + headline_gap
        + divider_height
        + subtitle_gap
        + subtitle_height
    )
    badge_top = center_y - group_height // 2
    badge_width = 68 + round(badge_font.getlength(label))
    badge_left = center_x - badge_width // 2
    draw.rounded_rectangle(
        (badge_left, badge_top, badge_left + badge_width, badge_top + badge_height),
        radius=13,
        fill=(13, 34, 53),
        outline=(43, 101, 127),
        width=2,
    )
    draw.line(
        tuple(
            (badge_left + x, badge_top + y)
            for x, y in ((20, 36), (29, 27), (36, 29), (45, 19))
        ),
        fill=(107, 229, 244),
        width=3,
    )
    draw.ellipse(
        (badge_left + 42, badge_top + 16, badge_left + 48, badge_top + 22),
        fill=(159, 245, 255),
    )
    draw.text(
        (badge_left + 55, badge_top + badge_height // 2),
        label,
        font=badge_font,
        fill=(219, 244, 249),
        anchor="lm",
    )

    headline_x = center_x - letter_mask.width // 2
    headline_y = badge_top + badge_height + badge_gap
    image.paste((8, 55, 75), (headline_x + 5, headline_y + 11), letter_mask)
    glow_padding = 16
    glow_mask = Image.new(
        "L",
        (letter_mask.width + 2 * glow_padding, letter_mask.height + 2 * glow_padding),
    )
    glow_mask.paste(letter_mask, (glow_padding, glow_padding))
    image.paste(
        (11, 98, 119),
        (headline_x + 2 - glow_padding, headline_y + 4 - glow_padding),
        glow_mask.filter(ImageFilter.GaussianBlur(6)),
    )
    image.paste(gradient, (headline_x, headline_y), letter_mask)

    divider_top = headline_y + letter_mask.height + headline_gap
    draw.line(
        (center_x - 118, divider_top + 1, center_x + 118, divider_top + 1),
        fill=(33, 75, 96),
        width=2,
    )
    draw.rectangle(
        (center_x - 44, divider_top, center_x + 44, divider_top + divider_height - 1),
        fill=(101, 227, 247),
    )
    image.paste(
        (227, 246, 253),
        (
            center_x - subtitle_mask.width // 2,
            divider_top + divider_height + subtitle_gap,
        ),
        subtitle_mask,
    )

    # Reserve the project's subtitle lane for the first spoken cue.
    draw.line((128, CAPTION_TOP, 1792, CAPTION_TOP), fill=(20, 34, 51), width=1)
    return image


def render_opening(args):
    dual_fields = (args.domestic_title, args.international_title)
    art_fields = (args.domestic_art, args.international_art)
    use_dual = False
    if args.episode:
        from daily_editorial import requires_idc_dual_region
        from production_contract import read_editorial

        editorial = read_editorial(args.episode)
        use_dual = (
            editorial.episode.get("acceptance_contract") == "daily-v1"
            and not editorial.episode.get("confirmed_script")
            and any(item["domain"] == "idc" for item in editorial.packages)
            and requires_idc_dual_region(editorial.plan)
        )
    if use_dual:
        from idc_dual_region_opening import render as render_dual_region

        if not all(dual_fields) or args.title or args.subtitle:
            raise ValueError("常规数据中心日更双行首帧需要国内与国外标题")
        brand = args.label or "AIDC"
        if brand not in {"AIDC", "IDC"}:
            raise ValueError("双行首帧的栏目角标须为 AIDC 或 IDC")
        return render_dual_region(
            *dual_fields,
            args.font,
            args.bold_font,
            brand=brand,
            domestic_art=args.domestic_art or "grid",
            international_art=args.international_art or "grid",
        )
    if any(dual_fields + art_fields):
        raise ValueError("双行首帧需要生效日及之后的常规 IDC／AIDC 节目清单")
    if not args.title or not args.subtitle:
        raise ValueError("单题首帧需要 --title 和 --subtitle")
    return render(
        args.title, args.subtitle, args.label or "IDC 资讯", args.font, args.bold_font
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--episode", type=Path, help="Registered episode and editorial plan"
    )
    parser.add_argument("--title", type=one_line)
    parser.add_argument("--subtitle", type=one_line)
    parser.add_argument("--label", type=one_line)
    parser.add_argument("--domestic-title", type=one_line)
    parser.add_argument("--international-title", type=one_line)
    parser.add_argument("--domestic-art", help="grid, cooling or campus")
    parser.add_argument("--international-art", help="grid, cooling or campus")
    parser.add_argument("--font", required=True, help="Installed Chinese font path")
    parser.add_argument(
        "--bold-font", required=True, help="Installed bold Chinese font path"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        image = render_opening(args)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output, format="PNG")


if __name__ == "__main__":
    main()
