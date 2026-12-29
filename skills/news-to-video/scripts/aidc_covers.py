"""生成 AIDC 日更的两张独立封面及内部缩略图校样。正式交付由 aidc_cover_delivery 选择节目。"""

import argparse
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

EFFECTIVE_DATE = date(2026, 12, 30)
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "aidc-covers"
# 两张底图分别留出两行标题。坐标为画幅、标题最大宽度、国内与海外行中心。
LAYOUTS = {
    "16x9": ((1920, 1080), 1270, (320, 716)),
    "9x16": ((1080, 1920), 935, (782, 1154)),
}
RESAMPLE = Image.Resampling.LANCZOS
EM = 320
# 保持两端重、中间略收的手写节奏。末字用末档。
HEIGHTS = (1.05, 1.0, 0.94, 0.92, 1.02, 0.97, 1.0, 1.07)
ANGLES = (1, -3, 2, -3, 1, -1, 2, -2)
OFFSETS = (0, 8, -8, 4, -2, 0, -3, 2)


def validate_title(region, text):
    """不截断标题。字数或字符不合适时交回编辑，保留影响事实阶段的限定词。"""
    if not isinstance(text, str) or not 4 <= len(text) <= 8:
        raise ValueError(
            f"{region}封面标题须为 4～8 字，优先 4～6 字，请保留事实状态后改写"
        )
    if any(ch.isspace() or unicodedata.category(ch).startswith("C") for ch in text):
        raise ValueError(f"{region}封面标题须为单行短标题，请去掉空格和换行")


def glyph_image(font, char):
    # 小图中的“拟”需保留提手旁和右侧各笔之间的空隙。
    if char == "拟":
        with Image.open(ASSETS / "ni.png") as special:
            return special.copy()
    if bytes(font.getmask(char)) == bytes(font.getmask("\uffff")):
        raise ValueError(f"封面字体缺少字形 {char!r}，请核对用字并改写")
    glyph = Image.new("L", (510, 510))
    ImageDraw.Draw(glyph).text(
        (255, 238), char, font=font, anchor="mm", fill=255, stroke_width=4
    )
    if not glyph.getbbox():
        raise ValueError(f"封面字符 {char!r} 无可见笔画，请改写")
    return glyph.crop(glyph.getbbox())


def lettering(font, title):
    canvas = Image.new("L", (EM * (len(title) + 2), 520))
    cursor = 164
    for index, char in enumerate(title):
        glyph = glyph_image(font, char)
        slot = index if index < len(title) - 1 else -1
        width = int(min(301, max(250, glyph.width * 1.02)))
        height = int(EM * HEIGHTS[slot])
        advance = 312
        if char.isascii() or glyph.height < EM * 0.55 or glyph.width < 160:
            # 英数和“一”等扁窄字按原比例排，避免一横被拉成方块。
            scale = min(292 / glyph.width, height / glyph.height, 1.12)
            width = max(1, round(glyph.width * scale))
            height = max(1, round(glyph.height * scale))
            advance = width + 24
        if char == "目":
            width, height, advance = 202, int(EM * 0.82), 278
        elif char == "拟":
            width = 290
        elif char == "入":
            width = 270
        glyph = glyph.resize((width, height), RESAMPLE)
        glyph = glyph.rotate(ANGLES[slot], Image.Resampling.BICUBIC, expand=True)
        left = cursor + advance // 2 - glyph.width // 2 - (3 if char == "目" else 0)
        top = 250 + OFFSETS[slot] - glyph.height // 2
        box = (left, top, left + glyph.width, top + glyph.height)
        canvas.paste(ImageChops.lighter(canvas.crop(box), glyph), (left, top))
        cursor += advance
    canvas = canvas.transform(
        canvas.size,
        Image.Transform.AFFINE,
        (1, 0.188, -54, 0, 1, 0),
        Image.Resampling.BICUBIC,
    )
    canvas = canvas.rotate(1.85, Image.Resampling.BICUBIC, expand=True)
    return dry_brush(canvas.crop(canvas.getbbox()))


def dry_brush(mask):
    """沿两个行笔方向减淡少量笔画，纹理固定，便于同稿复验。"""
    width, height = mask.size
    grain = np.random.default_rng(53)
    yy, xx = np.mgrid[0:height, 0:width]
    ink = np.asarray(mask).astype(float)
    for rotation in (-0.17, -1.26):
        along = xx * np.cos(rotation) + yy * np.sin(rotation)
        across = yy * np.cos(rotation) - xx * np.sin(rotation) + 4 * np.sin(along / 65)
        grooves = grain.random((width + height + 10, 100))
        rows = (across.astype(int) + height) % (width + height)
        columns = ((along + width) // 57).astype(int)
        ink -= np.maximum(0, grooves[rows, columns] - 0.958) * 2950
    return Image.fromarray(ink.clip(0, 255).astype("uint8"))


def paint_line(image, mask, center, max_width, overseas):
    # 四至六字共用同一行高上限，短标题居中，长标题受画幅宽度限制。
    max_height = 211 if image.width == 1080 else 282
    width = min(max_width, round(mask.width * max_height / (mask.height * 0.975)))
    # 七至八字仍需在 114 像素宽下保留笔画，行高至少取上限的 85%。
    height = max(
        round(max_height * 0.85), int(width * mask.height / mask.width * 0.975)
    )
    mask = mask.resize((width, height), RESAMPLE)
    x = int((image.width - width) / 2)
    y = int(center - height / 2)
    pad = 85
    glow = ImageOps.expand(mask, pad).filter(ImageFilter.GaussianBlur(26))
    shadow = (144, 73, 13) if overseas else (5, 126, 189)
    image.paste(
        shadow,
        (x - pad, y - pad, x + width + pad, y + height + pad),
        glow.point(lambda value: int(value * 0.88)),
    )
    image.paste((1, 8, 19), (x + 1, y + 4, x + width + 1, y + height + 4), mask)
    top = (255, 254, 248) if overseas else (252, 255, 255)
    bottom = (255, 185, 65) if overseas else (61, 222, 255)
    yy, xx = np.mgrid[0:height, 0:width]
    fade = np.clip((yy / height + 0.13 * (xx / width - 0.5) - 0.33) * 1.84, 0, 1)
    pixels = np.array(top) + (np.array(bottom) - np.array(top)) * fade[:, :, None]
    pixels += np.random.default_rng(4).normal(0, 3, (height, width, 1))
    image.paste(Image.fromarray(pixels.clip(0, 255).astype("uint8")), (x, y), mask)


def compose(layout, masks):
    size, width, centers = LAYOUTS[layout]
    with Image.open(ASSETS / f"{layout}.png") as template:
        if template.size != size:
            raise ValueError(f"{layout} 封面底图尺寸与版式不符")
        image = template.convert("RGB")
    for index, center in enumerate(centers):
        paint_line(image, masks[index], center, width, bool(index))
    noise = np.random.default_rng(91).normal(0, 1.75, (image.height, image.width, 1))
    return Image.fromarray((np.asarray(image) + noise).clip(0, 255).astype("uint8"))


def thumbnail_proof(landscape, portrait):
    """只在校样模拟右下角时长占位，交付原图不带时间。"""
    tall = portrait.resize((114, 203), RESAMPLE)
    views = (
        tall,
        tall.crop((0, 22, 114, 180)),
        tall.crop((0, 44, 114, 158)),
        landscape.resize((192, 108), RESAMPLE),
        landscape.resize((160, 90), RESAMPLE),
    )
    proof = Image.new(
        "RGB", (sum(pic.width + 16 for pic in views) + 16, 265), "#eff2f6"
    )
    draw = ImageDraw.Draw(proof)
    label = ImageFont.load_default(size=14)
    x = 16
    for pic in views:
        w, h = pic.size
        badge = ImageDraw.Draw(pic, "RGBA")
        badge.rounded_rectangle((w - 41, h - 19, w - 3, h - 3), 3, fill=(0, 0, 0, 178))
        badge.text(
            (w - 22, h - 11),
            "00:00",
            anchor="mm",
            fill="white",
            font=ImageFont.load_default(size=11),
        )
        proof.paste(pic, (x, 118 - h // 2))
        draw.text(
            (x + w / 2, 238), f"{w} x {h}", font=label, anchor="mm", fill="#36485a"
        )
        x += w + 16
    return proof


def render_covers(
    program_date: date, domestic: str, overseas: str, output_dir: Path
) -> dict[str, Path]:
    """按北京时间的节目日期命名。先生成并解码全套图片，避免坏标题覆盖上次交付。"""
    if program_date < EFFECTIVE_DATE:
        raise ValueError("双标题封面适用于北京时间 2026-12-30 起的 AIDC 日更")
    validate_title("国内", domestic)
    validate_title("海外", overseas)
    font = ImageFont.truetype(str(ASSETS / "MaShanZheng-Regular.ttf"), EM)
    masks = (lettering(font, domestic), lettering(font, overseas))
    images = {key: compose(key, masks) for key in LAYOUTS}
    images["preview"] = thumbnail_proof(images["16x9"], images["9x16"])
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    destinations = {
        key: output_dir / f"AIDC-{program_date:%Y%m%d}-cover-{key}.png"
        for key in images
    }
    with TemporaryDirectory(dir=output_dir) as scratch:
        for key, image in images.items():
            path = Path(scratch) / destinations[key].name
            image.save(path)
            with Image.open(path) as check:
                check.load()
                if check.size != image.size:
                    raise ValueError(f"封面尺寸验证失败 {key}")
        for destination in destinations.values():
            (Path(scratch) / destination.name).replace(destination)
    return destinations


def main():
    parser = argparse.ArgumentParser(
        description="独立试排 AIDC 双标题封面，正式交付使用 aidc_cover_delivery.py"
    )
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--domestic", required=True)
    parser.add_argument("--overseas", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        files = render_covers(args.date, args.domestic, args.overseas, args.output_dir)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(files, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
