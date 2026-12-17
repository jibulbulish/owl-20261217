# SPDX-License-Identifier: MIT
"""Brewed to Perfection: sleepy owl barista latte art (1024x1024 PNG).

Pure stdlib rasterizer (no PIL in the grader): shapes are filled as
row spans on a 2x supersampled buffer, then box-downscaled for soft
edges and written as a PNG with zlib. Scene: a tiny sleepy owl
barista in a cafe apron, one eye half-shut, pouring steamed milk
into a mug to reveal a hilariously crooked heart in the coffee.
"""
import math
import os
import struct
import zlib
from pathlib import Path

S = 2            # supersample factor
W = H = 1024 * S


class Canvas:
    def __init__(self, top, bottom):
        self.px = bytearray(W * H * 3)
        for y in range(H):
            t = y / H
            c = bytes(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.px[y * W * 3:(y + 1) * W * 3] = c * W

    def span(self, y, x0, x1, c):
        if y < 0 or y >= H:
            return
        x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        cr, sr = math.cos(rot), math.sin(rot)
        ext = math.hypot(rx, ry)
        for y in range(int(cy - ext), int(cy + ext) + 1):
            dy = y - cy
            # solve rotated ellipse row span via sampling the quadratic
            # A x^2 + B x + C <= 1 in local coords
            a = (cr / rx) ** 2 + (sr / ry) ** 2
            b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
            cc = (sr * dy / rx) ** 2 + (cr * dy / ry) ** 2 - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self.span(y, cx + (-b - root) / (2 * a), cx + (-b + root) / (2 * a), c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def rect(self, x0, y0, x1, y1, c, r=0):
        x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
        for y in range(int(y0), int(y1) + 1):
            inset = 0
            if r:
                dy = min(y - y0, y1 - y)
                if dy < r:
                    inset = r - math.sqrt(max(0.0, r * r - (r - dy) ** 2))
            self.span(y, x0 + inset, x1 - inset, c)

    def poly(self, pts, c):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], c)

    def line(self, x0, y0, x1, y1, w, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)

    def arc(self, cx, cy, r, a0, a1, w, c):
        steps = max(8, int(abs(a1 - a0) * r * S / 3))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c)

    def save(self, path):
        out = bytearray()
        for y in range(1024):
            out.append(0)
            r0 = (2 * y) * W * 3
            r1 = (2 * y + 1) * W * 3
            for x in range(1024):
                i = x * 6
                for k in range(3):
                    out.append((self.px[r0 + i + k] + self.px[r0 + i + 3 + k]
                                + self.px[r1 + i + k] + self.px[r1 + i + 3 + k]) // 4)
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(out), 6))
               + chunk(b"IEND", b""))
        Path(path).write_bytes(png)



# palette
WALL = (238, 226, 205); WOOD = (150, 98, 60); WOOD_D = (116, 72, 42)
BROWN = (146, 104, 72); BROWN_D = (110, 76, 50); BROWN_X = (84, 56, 36)
CREAM = (250, 238, 214); WHITE = (255, 255, 255); DARK = (52, 40, 32)
APRON = (72, 140, 132); APRON_D = (54, 112, 106)
COFFEE = (122, 76, 44); COFFEE_D = (94, 56, 32); MILK = (255, 246, 228)
STEEL = (198, 210, 218); STEEL_D = (140, 156, 168); GOLD = (246, 190, 84)
RED = (216, 96, 84); PINK = (248, 178, 160)


def draw():
    cv = Canvas(WALL, (226, 204, 172))
    # morning cafe: window light, menu board, counter
    cv.ellipse(512, 420, 440, 390, (250, 240, 218))
    cv.rect(64, 110, 330, 380, WOOD, r=16)
    cv.rect(82, 128, 312, 362, (255, 246, 216), r=10)
    cv.circle(248, 190, 34, GOLD)
    cv.line(197, 128, 197, 362, 10, WOOD)
    cv.rect(712, 120, 960, 330, (70, 84, 78), r=12)
    cv.rect(712, 120, 960, 330, WOOD_D, r=12)
    cv.rect(728, 136, 944, 314, (70, 84, 78), r=8)
    for i in range(4):  # chalk menu lines + a chalk cup
        y = 176 + i * 36
        cv.line(752, y, 752 + 150 - (i % 2) * 44, y, 7, (232, 238, 230))
    cv.arc(896, 196, 22, 0, math.pi, 7, (232, 238, 230))
    cv.rect(0, 820, 1024, 1024, WOOD)
    cv.rect(0, 820, 1024, 856, (172, 118, 74))

    # --- sleepy owl, left of centre, leaning over the mug ---
    # tail + feet behind counter line
    cv.ellipse(400, 806, 120, 44, BROWN_D)
    # body
    cv.ellipse(408, 600, 196, 238, BROWN_D)
    cv.ellipse(408, 588, 188, 230, BROWN)
    cv.ellipse(408, 656, 128, 158, CREAM)          # belly
    for i in range(3):                               # belly scallops
        for j in range(3):
            cv.arc(348 + j * 60, 612 + i * 52, 24, 0.15, math.pi - 0.15, 6,
                   (232, 212, 182))
    # apron over the belly
    cv.poly([(316, 560), (500, 560), (536, 820), (280, 820)], APRON)
    cv.poly([(316, 560), (500, 560), (512, 640), (304, 640)], APRON_D)
    cv.rect(356, 700, 460, 776, APRON_D, r=14)       # pocket
    cv.line(356, 700, 460, 700, 8, GOLD)
    cv.circle(408, 738, 17, GOLD)                    # pocket coffee bean
    cv.arc(408, 738, 17, -1.2, 1.2, 5, APRON_D)
    # left wing hanging limp with sleepiness
    cv.ellipse(228, 630, 52, 140, BROWN_D, rot=0.24)
    cv.ellipse(234, 622, 42, 128, BROWN, rot=0.24)
    # head: big, ruffled, tilted
    cv.circle(408, 372, 178, BROWN_D)
    cv.circle(408, 362, 170, BROWN)
    # ear tufts, one flopped
    cv.poly([(282, 262), (252, 150), (356, 210)], BROWN_D)
    cv.poly([(534, 262), (600, 196), (470, 206)], BROWN_D)
    cv.poly([(292, 250), (272, 176), (340, 216)], BROWN)
    # face disc
    cv.ellipse(408, 392, 138, 122, CREAM)
    cv.ellipse(344, 372, 66, 62, (255, 248, 232))
    cv.ellipse(472, 372, 66, 62, (255, 248, 232))
    # left eye half-shut (sleepy), right eye barely open, both droopy
    cv.circle(344, 380, 30, WHITE)
    cv.circle(472, 380, 30, WHITE)
    cv.circle(352, 390, 14, DARK)                    # pupils drift to mug
    cv.circle(480, 390, 14, DARK)
    cv.circle(357, 384, 5, WHITE)
    cv.circle(485, 384, 5, WHITE)
    cv.ellipse(344, 362, 34, 20, BROWN)              # heavy lids
    cv.ellipse(472, 356, 34, 16, BROWN)
    cv.arc(344, 368, 30, 0.3, math.pi - 0.3, 7, BROWN_X)
    cv.arc(472, 364, 30, 0.3, math.pi - 0.3, 7, BROWN_X)
    # ruffled brow feathers sticking up
    for x, y, a in [(330, 238, -0.5), (408, 222, 0.0), (486, 238, 0.5)]:
        cv.line(x, y + 26, x + 34 * math.sin(a), y - 22, 13, BROWN_D)
    # tiny beak, slightly open in a yawn
    cv.poly([(384, 424), (432, 424), (408, 458)], GOLD)
    cv.ellipse(408, 446, 13, 9, (176, 96, 60))
    cv.ellipse(300, 440, 24, 14, PINK)               # blush
    cv.ellipse(516, 440, 24, 14, PINK)
    # Zzz drifting up
    for cx, cy, s in [(596, 250, 16), (648, 196, 22), (712, 130, 30)]:
        cv.line(cx - s, cy - s, cx + s, cy - s, 9, (140, 150, 170))
        cv.line(cx + s, cy - s, cx - s, cy + s, 9, (140, 150, 170))
        cv.line(cx - s, cy + s, cx + s, cy + s, 9, (140, 150, 170))

    # --- right wing pouring from a steel milk jug ---
    cv.ellipse(586, 560, 118, 44, BROWN_D, rot=-0.5)
    cv.ellipse(592, 552, 108, 38, BROWN, rot=-0.5)
    # jug, tipped toward the mug
    cv.poly([(648, 470), (756, 424), (796, 540), (692, 584)], STEEL_D)
    cv.poly([(656, 478), (748, 436), (784, 534), (696, 574)], STEEL)
    cv.ellipse(702, 452, 58, 20, MILK, rot=-0.42)    # milk surface
    cv.arc(770, 470, 40, -1.1, 1.5, 13, STEEL_D)     # handle
    cv.poly([(648, 470), (612, 496), (656, 512)], STEEL_D)  # spout
    # the pour: a wobbly stream (sleepy aim)
    pts = [(624, 502), (640, 560), (628, 618), (652, 676), (664, 724)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.line(x0, y0, x1, y1, 13, MILK)
    cv.circle(618, 586, 8, MILK)                     # stray droplets
    cv.circle(676, 640, 7, MILK)
    cv.circle(640, 700, 6, MILK)

    # --- the mug with the crooked heart ---
    cv.ellipse(700, 856, 168, 30, (210, 196, 172))  # saucer shadow
    cv.ellipse(700, 848, 160, 28, WHITE)
    cv.poly([(566, 716), (834, 716), (806, 848), (594, 848)], RED)
    cv.poly([(566, 716), (640, 716), (622, 848), (594, 848)], (228, 116, 104))
    cv.arc(848, 782, 52, -1.25, 1.25, 24, RED)       # handle
    cv.ellipse(700, 716, 134, 40, WHITE)             # rim
    cv.ellipse(700, 716, 122, 34, COFFEE_D)
    cv.ellipse(700, 714, 116, 31, COFFEE)
    # crooked heart in perspective: one lobe big, one small, tip bent
    cv.ellipse(664, 706, 34, 15, MILK, rot=-0.18)
    cv.ellipse(726, 702, 20, 10, MILK, rot=0.3)
    cv.poly([(632, 708), (744, 700), (714, 734)], MILK)
    cv.ellipse(700, 756, 134, 12, RED)               # mug front covers spill
    # steam: soft wavy verticals
    for x in (636, 712, 780):
        pts = [(x, 676), (x - 12, 644), (x + 10, 614), (x - 6, 584)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cv.line(x0, y0, x1, y1, 9, (255, 252, 244))
    # croissant on a plate, morning shift fuel
    cv.ellipse(178, 852, 96, 22, WHITE)
    cv.arc(178, 838, 62, math.pi * 1.08, math.pi * 1.92, 34, (222, 164, 92))
    cv.arc(178, 838, 62, math.pi * 1.08, math.pi * 1.92, 14, (238, 192, 120))
    return cv


def main():
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out.mkdir(parents=True, exist_ok=True)
    draw().save(out / "entry.png")


if __name__ == "__main__":
    main()
