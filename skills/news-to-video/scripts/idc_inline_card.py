"""Draw a full-frame IDC closing card within the production caption safe area."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = (1920, 1080)
MINT = (147, 230, 208)
WHITE = (244, 249, 246)
MUTED = (184, 208, 207)
GOLD = (248, 207, 132)


@lru_cache(maxsize=24)
def font(path, size):
    return ImageFont.truetype(path, size)


def text(draw, xy, value, path, size, color=WHITE, anchor="mm", max_width=1400):
    """Check the rendered glyph extents, including project-specific content."""
    face = font(path, size)
    bounds = draw.textbbox(xy, value, font=face, anchor=anchor)
    if bounds[2] - bounds[0] > max_width or bounds[3] >= 904:
        raise ValueError(f"IDC closing card text exceeds its available area: {value}")
    draw.text(xy, value, font=face, fill=color, anchor=anchor)


def ease(frame, start, end):
    fraction = min(1, max(0, (frame - start) / (end - start)))
    return fraction * fraction * (3 - 2 * fraction)


def background():
    x, y = np.meshgrid(np.linspace(-1, 1, SIZE[0]), np.linspace(0, 1, SIZE[1]))
    glow = np.exp(-((x / 0.68) ** 2 + ((y - 0.25) / 0.42) ** 2))
    grain = np.random.default_rng(20).uniform(-0.88, 0.88, (*glow.shape, 1))
    pixels = np.array([6, 19, 24]) + glow[..., None] * np.array([10, 35, 32]) + grain
    base = Image.fromarray(pixels.astype("uint8"))
    draw = ImageDraw.Draw(base)
    for radius in (540, 680, 820):
        draw.ellipse(
            (960 - radius, 65 - radius, 960 + radius, 65 + radius),
            outline=(26, 61, 60),
        )
    for left, right in ((176, 272), (1648, 1744)):
        draw.line((left, 148, right, 148), fill=(50, 93, 88), width=2)
    return base


def layers(closing, regular, bold):
    headline = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(headline)
    draw.rounded_rectangle(
        (858, 122, 1062, 175),
        radius=27,
        fill=(21, 54, 54),
        outline=(72, 118, 108),
        width=2,
    )
    text(draw, (960, 147), "算力资讯", bold, 30, MINT)
    text(draw, (960, 295), "本期到这里", bold, 150)

    interaction = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(interaction)
    draw.rounded_rectangle(
        (244, 479, 1676, 705),
        radius=30,
        fill=(19, 45, 49),
        outline=(53, 96, 93),
        width=2,
    )
    draw.line((709, 524, 709, 660), fill=(61, 102, 98), width=2)
    text(draw, (476, 587), "点赞 · 关注", bold, 57, MINT)
    text(draw, (780, 559), "下期想看什么算力主题？", bold, 62, anchor="lm")
    text(draw, (782, 637), "在评论区告诉我们", regular, 43, MUTED, anchor="lm")
    text(draw, (960, 785), f"{closing['subject']} · 本期进展追踪", bold, 36, GOLD)
    text(draw, (960, 852), "   /   ".join(closing["tracking"]), bold, 46)
    return headline, interaction


def place(base, layer, opacity, travel):
    if opacity <= 0:
        return
    if opacity < 1:
        layer = layer.copy()
        alpha = layer.getchannel("A").point(lambda value: round(value * opacity))
        layer.putalpha(alpha)
    base.paste(layer, (0, round(travel * (1 - opacity))), layer)


def frames(last_news, closing, regular, bold, count):
    """Remove the outgoing subtitle and reveal the centered message in two steps."""
    headline, interaction = layers(closing, regular, bold)
    backdrop = background()
    last = last_news.convert("RGB")
    ImageDraw.Draw(last).rectangle((0, 904, 1919, 1079), fill=last.getpixel((100, 925)))
    for frame in range(37):
        card = Image.blend(last, backdrop, ease(frame, -2, 13))
        place(card, headline, ease(frame, 12, 21), 15)
        completion = ease(frame, 14, 32)
        if completion:
            draw = ImageDraw.Draw(card)
            draw.rounded_rectangle((789, 416, 1131, 422), radius=3, fill=(40, 78, 76))
            tip = 789 + round(342 * completion)
            draw.rounded_rectangle((789, 416, max(795, tip), 422), radius=3, fill=MINT)
            draw.ellipse((tip - 6, 413, tip + 6, 425), fill=GOLD)
        place(card, interaction, ease(frame, 19, 36), 12)
        pixels = card.tobytes()
        yield pixels
    for _ in range(count - 37):
        yield pixels
