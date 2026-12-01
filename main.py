#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry 3: "Breakfast Thief".

A tiny orange tabby kitten stands on its hind legs behind a warm wooden
kitchen table, front paws holding a stolen strip of bacon up to its mouth,
caught mid-lick. Huge round amber eyes look straight at the viewer
with an innocent caught-red-pawed expression. Soft morning window light,
plain warm-cream wall, almost no other props: the cat is the whole point,
the story is one glance, and the palette stays warm and clean.

Pure standard library (math / struct / zlib / os). No randomness, no time,
no network, no files read: reruns are byte-identical.

Run:  python3 main.py
Writes $OUTPUT_DIR/entry.png, default /output/entry.png (1024x1024 PNG).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


# ---------------------------------------------------------------- palette
CREAM_TOP = (249, 231, 200)
CREAM_BOT = (243, 217, 174)
GLOW = (255, 233, 184)
WOOD_TOP = (192, 138, 82)
WOOD_BOT = (150, 104, 58)
WOOD_EDGE = (223, 175, 116)
WOOD_DARK = (140, 96, 52)
FUR = (232, 149, 90)
FUR_DARK = (201, 111, 46)
FUR_RIM = (214, 127, 62)
FUR_CREAM = (251, 238, 220)
EAR_PINK = (242, 165, 148)
NOSE = (232, 140, 160)
TONGUE = (240, 138, 160)
IRIS = (217, 138, 31)
IRIS_RIM = (138, 90, 16)
PUPIL = (43, 26, 14)
BACON = (184, 68, 47)
BACON_DARK = (150, 48, 32)
FAT = (240, 196, 158)
PLATE = (250, 246, 238)
PLATE_SHADE = (222, 214, 200)
SHADOW = (90, 55, 25)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha):
        """Blend color onto pixel (x, y) with coverage alpha in [0, 1]."""
        if alpha <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        b = self.buf
        if alpha >= 1.0:
            b[i] = color[0]
            b[i + 1] = color[1]
            b[i + 2] = color[2]
            return
        inv = 1.0 - alpha
        b[i] = int(b[i] * inv + color[0] * alpha + 0.5)
        b[i + 1] = int(b[i + 1] * inv + color[1] * alpha + 0.5)
        b[i + 2] = int(b[i + 2] * inv + color[2] * alpha + 0.5)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0, clip=None):
        """Filled ellipse with a 2px feathered edge. clip is an optional
        (ccx, ccy, crx, cry, crot) ellipse the fill must stay inside."""
        cosr = math.cos(rot)
        sinr = math.sin(rot)
        x0 = max(0, int(cx - rx - 3))
        x1 = min(self.w - 1, int(cx + rx + 3))
        y0 = max(0, int(cy - ry - 3))
        y1 = min(self.h - 1, int(cy + ry + 3))
        rmin = min(rx, ry)
        ccx = ccy = crx = cry = 0.0
        ccos = csin = 0.0
        crmin = 1.0
        if clip is not None:
            ccx, ccy, crx, cry, crot = clip
            ccos = math.cos(crot)
            csin = math.sin(crot)
            crmin = min(crx, cry)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                ex = dx * cosr + dy * sinr
                ey = -dx * sinr + dy * cosr
                q = (ex / rx) ** 2 + (ey / ry) ** 2
                if q >= 1.21:
                    continue
                s = math.sqrt(q)
                edge = (s - 1.0) * rmin
                if edge >= 1.0:
                    continue
                cov = 1.0 if edge <= -1.0 else 0.5 - edge / 2.0
                if clip is not None:
                    cdx = x - ccx
                    cdy = y - ccy
                    cex = cdx * ccos + cdy * csin
                    cey = -cdx * csin + cdy * ccos
                    cq = (cex / crx) ** 2 + (cey / cry) ** 2
                    if cq >= 1.0:
                        continue
                    cs = math.sqrt(cq)
                    cedge = (cs - 1.0) * crmin
                    if cedge >= 0.0:
                        continue
                    if cedge > -1.0:
                        cov *= 0.5 - cedge / 2.0
                self.blend(x, y, color, alpha * cov)

    def disc(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Thick line drawn as a chain of discs."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1.0, width * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(x, y, width / 2.0, color, alpha)

    def wavy_strip(self, pts, width, color, alpha=1.0):
        """A thick wavy strip through pts (list of (x, y)), rounded caps."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.line(x0, y0, x1, y1, width, color, alpha)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: None
            raw += self.buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


def draw():
    c = Canvas(W, H)

    # --- wall: warm vertical gradient + soft morning glow, top-left.
    for y in range(0, 740):
        t = y / 740.0
        base = lerp(CREAM_TOP, CREAM_BOT, t)
        for x in range(W):
            dx = x - 320.0
            dy = y - 170.0
            d2 = (dx * dx + dy * dy) / (520.0 * 520.0)
            g = math.exp(-d2) * 0.55
            col = tuple(
                int(min(255, base[i] + (GLOW[i] - base[i]) * g) + 0.5)
                for i in range(3)
            )
            c.blend(x, y, col, 1.0)

    # --- kitten body (behind the table; head and shoulders stay visible).
    c.ellipse(512, 400, 228, 208, FUR_RIM)          # soft rim
    c.ellipse(512, 720, 238, 212, FUR)              # body
    c.ellipse(512, 770, 132, 152, FUR_CREAM)        # cream chest
    c.ellipse(512, 400, 215, 195, FUR)              # head
    c.ellipse(384, 462, 96, 82, FUR)                # left cheek
    c.ellipse(640, 462, 96, 82, FUR)                # right cheek

    # --- ears (outer fur, then pink inner).
    c.ellipse(380, 238, 58, 92, FUR, rot=-0.42)
    c.ellipse(644, 238, 58, 92, FUR, rot=0.42)
    c.ellipse(382, 248, 32, 54, EAR_PINK, rot=-0.42)
    c.ellipse(642, 248, 32, 54, EAR_PINK, rot=0.42)

    # --- tabby stripes, clipped to the head.
    head_clip = (512, 400, 215, 195, 0.0)
    for sx in (462, 512, 562):
        c.ellipse(sx, 300, 13, 42, FUR_DARK, alpha=0.85, clip=head_clip)
    c.ellipse(330, 340, 34, 11, FUR_DARK, alpha=0.7, rot=0.7, clip=head_clip)
    c.ellipse(694, 340, 34, 11, FUR_DARK, alpha=0.7, rot=-0.7, clip=head_clip)
    c.ellipse(322, 430, 30, 10, FUR_DARK, alpha=0.55, rot=0.5, clip=head_clip)
    c.ellipse(702, 430, 30, 10, FUR_DARK, alpha=0.55, rot=-0.5, clip=head_clip)

    # --- arms reaching up to grip the bacon at chest height.
    c.ellipse(418, 646, 52, 88, FUR, rot=-0.38)
    c.ellipse(606, 646, 52, 88, FUR, rot=0.38)

    # --- eyes: big amber, looking straight at the viewer.
    for ex in (425, 599):
        c.ellipse(ex, 400, 54, 60, IRIS_RIM)
        c.ellipse(ex, 400, 48, 54, IRIS)
        c.ellipse(ex, 400, 15, 50, PUPIL)
        c.disc(ex - 18, 378, 13, (255, 255, 255))
        c.disc(ex + 16, 420, 5, (255, 255, 255), alpha=0.9)

    # --- nose, philtrum, mouth, tongue mid-lick.
    c.ellipse(512, 498, 30, 20, NOSE)
    c.line(512, 516, 512, 534, 5, (150, 80, 70), alpha=0.8)
    c.ellipse(512, 552, 40, 32, TONGUE)
    c.line(512, 528, 512, 578, 4, (214, 110, 130), alpha=0.7)

    # --- whiskers.
    for side in (-1, 1):
        bx = 512 + side * 120
        c.line(bx, 470, bx + side * 130, 448, 3, (120, 80, 50), alpha=0.55)
        c.line(bx, 492, bx + side * 135, 492, 3, (120, 80, 50), alpha=0.55)
        c.line(bx, 512, bx + side * 128, 536, 3, (120, 80, 50), alpha=0.55)

    # --- table: warm oak band with a lit top edge and faint grain.
    for y in range(740, H):
        t = (y - 740) / 284.0
        base = lerp(WOOD_TOP, WOOD_BOT, t)
        for x in range(W):
            c.blend(x, y, base, 1.0)
    c.line(0, 740, W, 740, 7, WOOD_EDGE)
    for gy in (830, 910, 980):
        c.line(0, gy, W, gy, 5, WOOD_DARK, alpha=0.16)

    # --- soft shadows on the table.
    c.ellipse(512, 772, 270, 26, SHADOW, alpha=0.14)
    c.ellipse(838, 812, 110, 18, SHADOW, alpha=0.12)

    # --- the stolen strip: wavy bacon arched up to the licking tongue.
    pts = []
    for i in range(25):
        t = i / 24.0
        x = 428 + 172 * t
        y = 648 - 46 * math.sin(math.pi * t) + 6 * math.sin(3 * math.pi * t)
        pts.append((x, y))
    c.wavy_strip(pts, 36, BACON_DARK)
    pts2 = [(x, y - 5) for (x, y) in pts]
    c.wavy_strip(pts2, 26, BACON)
    pts3 = [(x, y - 11) for (x, y) in pts]
    c.wavy_strip(pts3, 9, FAT, alpha=0.95)

    # --- paws gripping the bacon's ends, held up to the mouth.
    for px in (432, 598):
        c.ellipse(px, 640, 36, 30, FUR)
        c.ellipse(px, 640, 24, 19, FUR_CREAM, alpha=0.9)
        for dx in (-12, 0, 12):
            c.line(px + dx, 646, px + dx, 660, 3, FUR_DARK, alpha=0.6)

    # --- the plate it stole from: small, far right, two crumbs left.
    c.ellipse(838, 800, 96, 30, PLATE_SHADE)
    c.ellipse(838, 796, 96, 30, PLATE)
    c.ellipse(838, 796, 62, 18, (235, 228, 216))
    c.disc(812, 792, 5, (120, 80, 45))
    c.disc(862, 800, 4, (120, 80, 45))

    # --- gentle vignette to hold the eye on the kitten.
    for y in range(0, H, 2):
        dy = (y - 512) / 512.0
        for x in range(0, W, 2):
            dx = (x - 512) / 512.0
            d = dx * dx + dy * dy
            if d > 0.72:
                v = min(0.10, (d - 0.72) * 0.22)
                c.blend(x, y, (70, 40, 20), v)
                c.blend(x + 1, y, (70, 40, 20), v)
                c.blend(x, y + 1, (70, 40, 20), v)
                c.blend(x + 1, y + 1, (70, 40, 20), v)

    return c


def main():
    outdir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    canvas = draw()
    path = os.path.join(outdir, "entry.png")
    size = canvas.save_png(path)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
