"""Render the approved 16:9 dark opening with one news headline per region."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from idc_opening_illustrations import Art, color

SIZE = (1920, 1080)
ART_STYLES = ("grid", "cooling", "campus")
STORY_ROWS = (
    ("国内", "#36c9d9", "#97f1f4", "#0b2129", "#111f2a"),
    ("国外", "#d69959", "#f8c481", "#291d13", "#171f25"),
)
TITLE_X = 342
TITLE_END_X = 1374
ART_X = 1398
ROW_LEFT = 96
ROW_RIGHT = 1824
ROW_TOP = 186
ROW_HEIGHT = 300
ROW_STEP = 325


def _background():
    width, height = SIZE
    y, x = np.ogrid[:height, :width]
    start = np.array(color("#101e29"), dtype=np.float32)
    end = np.array(color("#04080e"), dtype=np.float32)
    ramp = np.clip(x / width * 0.45 + y / height * 0.75, 0, 1)[..., None]
    halo = np.exp(-((x - 1480) ** 2 / 670**2 + (y - 350) ** 2 / 460**2))[..., None]
    grain = (
        np.random.default_rng(840)
        .normal(0, 0.47, (height, width, 1))
        .astype(np.float32)
    )
    rgb = start + (end - start) * ramp + halo * np.array([3, 10, 15]) + grain
    return Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).convert("RGBA")


def _paint_art(canvas, y0, style, accent, bright):
    artist = Art((715, 312), (319, 151), accent, bright)
    artwork = {"grid": artist.grid, "cooling": artist.cooling, "campus": artist.campus}[
        style
    ]()
    artwork = artwork.crop(artwork.getbbox())
    artwork.thumbnail((408, 266), Image.Resampling.LANCZOS)
    # Fade the leading edge inside the art area so long headlines keep clear space.
    alpha = np.asarray(artwork.getchannel("A"), dtype=np.float32)
    fade = np.clip(np.linspace(0.12, 2.9, artwork.width), 0, 1)[None, :]
    artwork.putalpha(Image.fromarray(np.uint8(alpha * fade)))
    left = ART_X + (408 - artwork.width) // 2
    top = y0 + (ROW_HEIGHT - artwork.height) // 2
    canvas.alpha_composite(artwork, (left, top))


def _panel_wash(canvas, y0, accent):
    width = ROW_RIGHT - ROW_LEFT - 2
    height = ROW_HEIGHT - 2
    y, x = np.ogrid[:height, :width]
    glow = np.exp(-((x - 1440) ** 2 / 440**2 + (y - 145) ** 2 / 180**2))
    pixels = np.zeros((height, width, 4), dtype=np.uint8)
    pixels[:, :, :3] = accent
    pixels[:, :, 3] = np.uint8(glow * 35)
    layer = Image.fromarray(pixels)
    mask = Image.new("L", layer.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), 23, fill=255)
    layer.putalpha(
        Image.fromarray(np.uint8(pixels[:, :, 3] * np.asarray(mask, dtype=float) / 255))
    )
    canvas.alpha_composite(layer, (ROW_LEFT + 1, y0 + 1))


def _paint_row(canvas, index, headline, style, headline_face, badge_face):
    label, accent_color, bright_color, badge_ink, panel_fill = STORY_ROWS[index]
    accent, bright = color(accent_color), color(bright_color)
    y0 = ROW_TOP + ROW_STEP * index
    y1 = y0 + ROW_HEIGHT
    overlay = Image.new("RGBA", SIZE)
    ImageDraw.Draw(overlay).rounded_rectangle(
        (ROW_LEFT, y0, ROW_RIGHT, y1),
        radius=24,
        fill=panel_fill,
        outline=(*accent, 118),
    )
    canvas.alpha_composite(overlay)
    _panel_wash(canvas, y0, accent)
    _paint_art(canvas, y0, style, accent, bright)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((130, y0 + 100, 289, y0 + 199), radius=13, fill=bright)
    draw.line((120, y0 + 1, 264, y0 + 1), fill=bright, width=3)
    draw.line((1687, y1 - 1, 1800, y1 - 1), fill=(*accent, 160), width=2)
    draw.line((316, y0 + 84, 316, y0 + 218), fill=(*accent, 128), width=2)
    draw.text((209.5, y0 + 149), label, font=badge_face, fill=badge_ink, anchor="mm")
    draw.text(
        (TITLE_X, y0 + 147), headline, font=headline_face, fill="#f8fbff", anchor="lm"
    )


def render(
    domestic,
    international,
    font_path,
    bold_font_path,
    *,
    brand="AIDC",
    domestic_art="grid",
    international_art="grid",
):
    headline_face = ImageFont.truetype(bold_font_path, 86)
    badge_face = ImageFont.truetype(bold_font_path, 60)
    headlines = (domestic, international)
    styles = (domestic_art, international_art)
    for index, (headline, style) in enumerate(zip(headlines, styles)):
        region = STORY_ROWS[index][0]
        if not headline.strip() or not headline.isprintable():
            raise ValueError(f"{region}标题须为一行非空文字")
        if headline_face.getbbox(headline)[2] > TITLE_END_X - TITLE_X:
            raise ValueError(f"{region}标题超出单行宽度，请精简对象与变化：{headline}")
        if style not in ART_STYLES:
            raise ValueError(f"{region}示意图类型无效：{style}")
    canvas = _background()
    draw = ImageDraw.Draw(canvas)
    draw.line((96, 146, 1824, 146), fill="#314955", width=1)
    draw.rounded_rectangle((96, 69, 228, 119), radius=3, fill="#e6f3fa")
    draw.text(
        (162, 94),
        brand,
        fill="#0c212d",
        font=ImageFont.truetype(font_path, 35),
        anchor="mm",
    )
    draw.text(
        (257, 93),
        "数据中心日报",
        fill="#e8f4fb",
        font=ImageFont.truetype(bold_font_path, 34),
        anchor="lm",
    )
    for index, (headline, style) in enumerate(zip(headlines, styles)):
        _paint_row(canvas, index, headline, style, headline_face, badge_face)
    draw = ImageDraw.Draw(canvas)
    # All headlines and art end above the caption protection boundary at y=904.
    draw.line((96, 858, 1824, 858), fill="#314955", width=1)
    draw.line((96, 858, 258, 858), fill=STORY_ROWS[0][1], width=3)
    draw.line((1662, 858, 1824, 858), fill=STORY_ROWS[1][1], width=3)
    return canvas.convert("RGB")
