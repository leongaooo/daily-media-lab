"""Generic line-and-volume artwork for the IDC dual-region opening card."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def color(value):
    return tuple(bytes.fromhex(value.lstrip("#")))


def mix(start, end, factor):
    return tuple(round(x + (y - x) * factor) for x, y in zip(start, end))


def smooth(points, steps=12):
    """Smooth the illustration path while preserving its endpoints."""
    expanded = [points[0], *points, points[-1]]
    curve = []
    for index in range(len(points) - 1):
        a, b, c, d = (np.array(p) for p in expanded[index : index + 4])
        for t in np.linspace(0, 1, steps, endpoint=False):
            v = 0.5 * (
                (2 * b)
                + (-a + c) * t
                + (2 * a - 5 * b + 4 * c - d) * t * t
                + (-a + 3 * b - 3 * c + d) * t**3
            )
            curve.append(tuple(v))
    return [*curve, points[-1]]


class Art:
    """Draw a generic subject in isometric perspective within one headline row."""

    def __init__(self, size, center, accent, bright):
        self.layer = Image.new("RGBA", size)
        self.ink_draw = ImageDraw.Draw(self.layer)
        self.center = center
        self.accent = accent
        self.bright = bright
        self.deep = color("#101922")
        self.white = color("#e9faf8")
        self.ink = color("#111e28")

    def project(self, x, y, z):
        cx, cy = self.center
        return (cx + 0.92 * x - 0.85 * y, cy + 0.37 * x + 0.42 * y - z)

    def polygon(self, xyz, fill, edge=None, width=1):
        pts = [self.project(*p) for p in xyz]
        self.ink_draw.polygon(pts, fill=fill)
        if edge:
            self.ink_draw.line([*pts, pts[0]], fill=edge, width=width, joint="curve")

    def stroke(self, xyz, fill, width=1):
        self.ink_draw.line(
            [self.project(*p) for p in xyz], fill=fill, width=width, joint="curve"
        )

    def box(self, x, y, z, w, d, h, tones, edge):
        near_x, near_y, top = tones
        X, Y, Z = x + w, y + d, z + h
        self.polygon([(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], near_x, edge)
        self.polygon([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], near_y, edge)
        self.polygon([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], top, edge)

    def ground(self):
        glow = Image.new("RGBA", self.layer.size)
        gd = ImageDraw.Draw(glow)
        cx, cy = self.center
        gd.ellipse((cx - 190, cy - 21, cx + 226, cy + 151), fill=(*self.accent, 69))
        self.layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(36)))
        shade = (*self.accent, 70)
        for i in range(-160, 321, 40):
            self.stroke([(i, -100, 0), (i, 220, 0)], shade)
        for i in range(-100, 231, 33):
            self.stroke([(-155, i, 0), (320, i, 0)], shade)
        shell = [
            (-111, -48, 0),
            (257, -48, 0),
            (257, 191, 0),
            (-111, 191, 0),
            (-111, -48, 0),
        ]
        self.stroke(shell, (*self.accent, 129), 1)
        for marker in shell[:-1]:
            px, py = self.project(*marker)
            self.ink_draw.line(
                (px - 5, py, px + 5, py), fill=(*self.bright, 170), width=1
            )
            self.ink_draw.line(
                (px, py - 5, px, py + 5), fill=(*self.bright, 170), width=1
            )

    def plinth(self):
        edge = mix(self.ink, self.accent, 0.42)
        tones = (
            mix(self.deep, self.accent, 0.16),
            mix(self.ink, self.accent, 0.23),
            mix(self.deep, self.accent, 0.31),
        )
        self.box(-105, -35, 3, 350, 205, 10, tones, edge)
        self.box(-90, -22, 13, 318, 178, 9, tones, edge)
        self.stroke([(-83, 154, 21), (226, 154, 21)], (*self.bright, 183), 2)

    def grid(self):
        self.ground()
        return self.layer

    def cooling(self):
        self.ground()
        self.plinth()
        edge = mix(self.ink, self.accent, 0.60)
        top = mix(self.deep, self.accent, 0.47)
        side = mix(self.ink, self.accent, 0.33)
        for j in range(5):
            y = j * 27
            self.box(
                -45, y, 22, 118, 16, 64, (side, mix(side, self.accent, 0.24), top), edge
            )
            self.stroke([(-43, y + 12, 87), (70, y + 12, 87)], (*self.bright, 168), 2)
            for k in range(3):
                z = 31 + k * 13
                self.stroke([(-38, y + 16, z), (65, y + 16, z)], (*self.accent, 155))
        halo = Image.new("RGBA", self.layer.size)
        hd = ImageDraw.Draw(halo)
        paths = []
        for j in range(4):
            y = 8 + j * 32
            xyz = [
                (16, y, 87),
                (88, y, 87),
                (112, y, 103),
                (112, y, 134),
                (130, y, 147),
                (166, y, 147),
                (181, y, 134),
                (181, y, 55),
                (193, y, 44),
                (219, y, 44),
            ]
            pts = smooth([self.project(*p) for p in xyz])
            hd.line(pts, fill=(*self.accent, 175), width=12, joint="curve")
            paths.append(pts)
        self.layer.alpha_composite(halo.filter(ImageFilter.GaussianBlur(13)))
        for p in paths:
            self.ink_draw.line(p, fill=(*self.ink, 255), width=11, joint="curve")
            self.ink_draw.line(p, fill=self.accent, width=8, joint="curve")
            hi = [(x - 1.5, y - 1.7) for x, y in p]
            self.ink_draw.line(
                hi, fill=mix(self.bright, self.white, 0.25), width=2, joint="curve"
            )
        return self.layer

    def campus(self):
        self.ground()
        self.plinth()
        edge = mix(self.ink, self.accent, 0.60)
        for x, y, w, d, h in [
            (-61, -4, 72, 70, 67),
            (35, -7, 68, 71, 85),
            (127, -5, 65, 68, 62),
            (-58, 91, 158, 45, 38),
            (124, 89, 64, 44, 44),
        ]:
            bright = mix(self.deep, self.accent, 0.45)
            self.box(
                x,
                y,
                23,
                w,
                d,
                h,
                (
                    mix(self.deep, self.accent, 0.27),
                    mix(self.ink, self.accent, 0.36),
                    bright,
                ),
                edge,
            )
            self.box(
                x + 3,
                y + 4,
                23 + h,
                w - 6,
                d - 8,
                5,
                (
                    self.deep,
                    mix(bright, self.accent, 0.26),
                    mix(bright, self.white, 0.13),
                ),
                edge,
            )
            self.stroke(
                [(x + 4, y + d, 23 + h - 10), (x + w - 4, y + d, 23 + h - 10)],
                (*self.bright, 191),
                2,
            )
            for i in range(12, w - 7, 10):
                self.stroke(
                    [(x + i, y + d, 31), (x + i, y + d, 23 + h - 16)],
                    (*self.bright, 109),
                    2,
                )
            for i in range(9, d - 4, 9):
                self.stroke(
                    [(x + w, y + i, 35), (x + w, y + i, 23 + h - 14)],
                    (*self.accent, 166),
                )
        self.stroke(
            [(-81, 78, 24), (216, 78, 24), (216, 139, 24)], (*self.bright, 185), 2
        )
        return self.layer
