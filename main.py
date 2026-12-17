#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Pure-stdlib deterministic renderer. Draws a caption-free cartoon scene
(a tiny exhausted alarm clock failing to wake a giant sleeping cat)
at 2x supersampling, box-downsamples, and writes a 1024x1024 PNG.
No text, letters or numbers appear anywhere in the image; the clock
face uses tick marks only.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS
H = SIZE * SS

OUT = (43, 32, 48)          # dark outline
WALL_TOP = (255, 219, 170)
WALL_BOT = (255, 186, 143)
FLOOR = (176, 113, 82)
FLOOR_DARK = (150, 92, 66)
SKY = (168, 220, 235)
SUN = (255, 205, 66)
WHITE = (255, 252, 245)
TEAL = (38, 166, 154)
TEAL_LIGHT = (92, 201, 185)
TEAL_DARK = (27, 128, 119)
CAT = (244, 141, 52)
CAT_DARK = (203, 92, 30)
CAT_LIGHT = (252, 171, 92)
CREAM = (255, 233, 199)
PINK = (244, 130, 150)
PINK_SOFT = (252, 183, 170)
RED = (228, 55, 55)
RED_DARK = (183, 36, 42)
FACE = (255, 243, 214)
GOLD = (250, 190, 60)
GOLD_DARK = (222, 152, 36)
BLUE = (74, 144, 217)
BLUE_DARK = (46, 105, 175)
DROOL = (140, 205, 240)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def fill_all(self, color):
        self.px[:] = bytes(color) * (W * H)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, x0 * SS, x1 * SS, color)

    def gradient_wall(self, y_end):
        for y in range(int(y_end * SS)):
            t = y / max(1, int(y_end * SS) - 1)
            c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
            self._span(y, 0, W - 1, c)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ellipse_o(self, cx, cy, rx, ry, color, outline=OUT, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, color)

    def circle_o(self, cx, cy, r, color, outline=OUT, ow=7):
        self.ellipse_o(cx, cy, r, r, color, outline, ow)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1e = pts[i]
                x2, y2e = pts[(i + 1) % n]
                if (y1e <= y < y2e) or (y2e <= y < y1e):
                    xs.append(x1 + (y - y1e) * (x2 - x1) / (y2e - y1e))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, xs[i], xs[i + 1], color)

    def rot_ellipse_pts(self, cx, cy, rx, ry, deg, steps=56):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        return pts

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        self.polygon(self.rot_ellipse_pts(cx, cy, rx, ry, deg), color)

    def rot_ellipse_o(self, cx, cy, rx, ry, deg, color, outline=OUT, ow=7):
        self.rot_ellipse(cx, cy, rx + ow, ry + ow, deg, outline)
        self.rot_ellipse(cx, cy, rx, ry, deg, color)

    def capsule(self, x1, y1, x2, y2, width, color):
        r = width / 2.0
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        px_, py_ = -uy, ux
        pts = []
        for i in range(13):
            t = math.pi * i / 12
            pts.append((x2 + r * (px_ * math.cos(t) + ux * math.sin(t)),
                        y2 + r * (py_ * math.cos(t) + uy * math.sin(t))))
        for i in range(13):
            t = math.pi * i / 12
            pts.append((x1 + r * (-px_ * math.cos(t) - ux * math.sin(t)),
                        y1 + r * (-py_ * math.cos(t) - uy * math.sin(t))))
        self.polygon(pts, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0],
                         pts[i + 1][1], width, color)
        for x, y in pts:
            self.circle(x, y, width / 2.0, color)

    def stroke_poly(self, pts, width, color):
        self.polyline(pts + [pts[0]], width, color)

    def arc(self, cx, cy, r, a0, a1, width, color, steps=28):
        pts = []
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.polyline(pts, width, color)

    def teardrop(self, cx, cy, r, color):
        self.polygon([(cx - r * 0.85, cy + r * 0.2),
                      (cx, cy - r * 1.7),
                      (cx + r * 0.85, cy + r * 0.2)], color)
        self.circle(cx, cy + r * 0.25, r * 0.9, color)


def draw_fish(cv, cx, cy, scale, body=BLUE, dark=BLUE_DARK, flip=1):
    s = scale
    # tail
    tail = [(cx - flip * 52 * s, cy), (cx - flip * 96 * s, cy - 40 * s),
            (cx - flip * 88 * s, cy), (cx - flip * 96 * s, cy + 40 * s)]
    cv.polygon(tail, dark)
    cv.stroke_poly(tail, 6 * s + 2, OUT)
    # body
    cv.rot_ellipse_o(cx, cy, 62 * s, 38 * s, 0, body, ow=6 * s + 2)
    # fin
    cv.rot_ellipse(cx - flip * 2 * s, cy + 8 * s, 22 * s, 13 * s,
                   flip * 35, dark)
    # eye + smile
    cv.circle(cx + flip * 36 * s, cy - 10 * s, 6 * s + 1, OUT)
    cv.arc(cx + flip * 44 * s, cy + 6 * s, 11 * s,
           20 if flip > 0 else 160, 110 if flip > 0 else 250, 5, OUT)
    # gill curve
    cv.arc(cx + flip * 18 * s, cy, 26 * s,
           -60 if flip > 0 else 120, 60 if flip > 0 else 240, 5, dark)


def draw_scene(cv):
    # ---- background: warm wall, floor band, round window with sun ----
    cv.gradient_wall(824)
    cv.rect(0, 824, SIZE, SIZE, FLOOR)
    cv.rect(0, 824, SIZE, 838, FLOOR_DARK)
    for x in (90, 330, 580, 830):
        cv.capsule(x, 900, x + 130, 900, 7, FLOOR_DARK)
    # window
    cv.circle_o(168, 162, 116, SKY, outline=WHITE, ow=14)
    cv.arc(168, 162, 123, 0, 360, 7, OUT)
    cv.circle(208, 128, 40, SUN)
    cv.arc(208, 128, 40, 0, 360, 6, GOLD_DARK)
    cv.ellipse(118, 196, 52, 22, WHITE)
    cv.ellipse(152, 182, 40, 26, WHITE)
    cv.capsule(168, 52, 168, 272, 10, WHITE)
    cv.capsule(58, 162, 278, 162, 10, WHITE)
    cv.rect(38, 272, 298, 292, WHITE)
    cv.stroke_poly([(38, 272), (298, 272), (298, 292), (38, 292)], 6, OUT)

    # soft shadows
    cv.ellipse(215, 852, 165, 34, FLOOR_DARK)
    cv.ellipse(700, 878, 345, 52, FLOOR_DARK)

    # ---- dream bubble with a fish (no text) ----
    cv.circle_o(706, 404, 14, WHITE, ow=5)
    cv.circle_o(732, 362, 22, WHITE, ow=6)
    for (bx, by, br) in [(760, 238, 74), (845, 205, 92), (925, 242, 68),
                         (800, 272, 70), (890, 268, 66)]:
        cv.circle(bx, by, br + 7, OUT)
    for (bx, by, br) in [(760, 238, 74), (845, 205, 92), (925, 242, 68),
                         (800, 272, 70), (890, 268, 66)]:
        cv.circle(bx, by, br, WHITE)
    draw_fish(cv, 848, 232, 1.05)
    cv.circle(760, 300, 9, DROOL)
    cv.circle(940, 168, 11, DROOL)

    # ---- cushion / rug under the cat ----
    cv.ellipse_o(705, 828, 348, 104, TEAL, ow=8)
    cv.ellipse(705, 818, 308, 82, TEAL_LIGHT)
    # cushion seam following the ellipse, not a circle
    seam = [(705 + 268 * math.cos(math.radians(a)),
             822 + 66 * math.sin(math.radians(a)))
            for a in range(12, 169, 6)]
    cv.polyline(seam, 7, TEAL_DARK)

    # ---- giant sleeping cat ----
    # body, belly partly up
    cv.rot_ellipse_o(722, 652, 302, 198, -7, CAT, ow=9)
    cv.rot_ellipse(738, 696, 196, 122, -9, CREAM)
    # body stripes
    for (sx, sy, ang) in [(640, 520, 70), (740, 492, 82), (845, 512, 96),
                          (925, 575, 112)]:
        a = math.radians(ang)
        cv.capsule(sx - 34 * math.cos(a), sy - 34 * math.sin(a),
                   sx + 34 * math.cos(a), sy + 34 * math.sin(a),
                   17, CAT_DARK)
    # curled striped tail draped in front of the body's right edge
    tail_pts = []
    for i in range(25):
        t = math.radians(-128 + 248 * i / 24)
        tail_pts.append((930 + 72 * math.cos(t), 632 + 128 * math.sin(t)))
    cv.polyline(tail_pts, 64, OUT)
    cv.polyline(tail_pts, 48, CAT)
    for i in (3, 8, 13, 18, 22):
        x, y = tail_pts[i]
        cv.capsule(x - 15, y - 17, x + 15, y + 17, 15, CAT_DARK)
    cv.circle(tail_pts[-1][0], tail_pts[-1][1], 24, CAT_LIGHT)
    # hind foot with toe beans
    cv.rot_ellipse_o(905, 812, 98, 50, -12, CAT, ow=8)
    for (tx, ty) in [(862, 800), (900, 788), (938, 800)]:
        cv.ellipse(tx, ty, 15, 11, PINK)
    cv.ellipse(900, 828, 24, 15, PINK)

    # ears (left ear will be plugged by a paw)
    ear_l = [(468, 428), (492, 302), (562, 382)]
    ear_r = [(612, 378), (688, 292), (700, 408)]
    for ear in (ear_l, ear_r):
        cv.polygon(ear, CAT)
        cv.stroke_poly(ear, 9, OUT)
    cv.polygon([(492, 398), (503, 336), (540, 382)], PINK_SOFT)
    cv.polygon([(632, 372), (676, 322), (682, 392)], PINK_SOFT)

    # head
    cv.circle_o(590, 492, 143, CAT, ow=9)
    cv.ellipse(590, 548, 96, 74, CAT_LIGHT)
    # forehead stripes
    for sx in (548, 590, 632):
        cv.capsule(sx, 366, sx, 404, 14, CAT_DARK)
    # blissful closed eyes (happy arcs)
    cv.arc(522, 500, 30, 195, 345, 11, OUT)
    cv.arc(658, 500, 30, 195, 345, 11, OUT)
    # blush, nose, open smiling mouth, drool
    cv.ellipse(478, 552, 30, 17, PINK_SOFT)
    cv.ellipse(702, 552, 30, 17, PINK_SOFT)
    nose = [(574, 528), (606, 528), (590, 548)]
    cv.polygon(nose, PINK)
    cv.stroke_poly(nose, 5, OUT)
    cv.ellipse_o(590, 582, 27, 21, (122, 52, 58), ow=6)
    cv.ellipse(590, 594, 17, 10, PINK)
    cv.capsule(614, 592, 622, 622, 8, DROOL)
    cv.teardrop(624, 640, 13, DROOL)
    cv.circle(620, 642, 4, WHITE)
    # whiskers
    for (x1, y1, x2, y2) in [(492, 540, 414, 522), (494, 562, 420, 566),
                             (688, 540, 766, 522), (686, 562, 760, 566)]:
        cv.capsule(x1, y1, x2, y2, 6, OUT)

    # fish plush hugged against the belly + paw over its tail end
    draw_fish(cv, 788, 758, 0.85, body=(96, 178, 220), dark=BLUE)
    cv.rot_ellipse_o(662, 720, 68, 38, 30, CAT, ow=8)
    for i in range(3):
        cv.capsule(630 + i * 26, 744 - i * 8, 640 + i * 26, 764 - i * 8,
                   6, CAT_DARK)
    # front paw draped over / plugging the near ear
    cv.rot_ellipse_o(484, 412, 68, 46, -34, CAT, ow=8)
    for i in range(3):
        cv.capsule(438 + i * 26, 392 + i * 18, 456 + i * 26, 414 + i * 18,
                   7, CAT_DARK)

    # ---- tiny exhausted alarm clock ----
    # legs braced, leaning into the effort
    cv.capsule(168, 688, 118, 812, 26, OUT)
    cv.capsule(168, 688, 118, 812, 15, RED_DARK)
    cv.capsule(268, 692, 330, 806, 26, OUT)
    cv.capsule(268, 692, 330, 806, 15, RED_DARK)
    cv.rot_ellipse_o(104, 826, 52, 22, -6, OUT, ow=0)
    cv.rot_ellipse_o(348, 820, 54, 22, 8, OUT, ow=0)

    # three thin arms: cymbal (up), megaphone (right), feather (down-right)
    cv.capsule(128, 528, 76, 398, 24, OUT)
    cv.capsule(128, 528, 76, 398, 13, RED_DARK)
    cv.capsule(300, 552, 372, 502, 24, OUT)
    cv.capsule(300, 552, 372, 502, 13, RED_DARK)
    cv.capsule(298, 656, 424, 716, 24, OUT)
    cv.capsule(298, 656, 424, 716, 13, RED_DARK)

    # silver cymbal crashing clear of the left bell
    cv.rot_ellipse_o(68, 366, 60, 23, -30, (205, 224, 233), ow=7)
    cv.rot_ellipse(68, 366, 38, 13, -30, (160, 190, 205))
    cv.circle_o(68, 366, 13, GOLD_DARK, ow=5)
    cv.circle_o(80, 402, 17, FACE, ow=6)  # hand

    # pointed feather tickling toward the cat's belly
    feather = [(428, 714), (492, 694), (572, 722), (606, 750),
               (540, 764), (466, 748)]
    cv.polygon(feather, WHITE)
    cv.stroke_poly(feather, 7, OUT)
    cv.capsule(434, 716, 598, 748, 7, GOLD_DARK)
    for i in range(5):
        fx = 470 + i * 26
        cv.capsule(fx, 724 + i * 5, fx + 22, 704 + i * 6, 6, PINK_SOFT)
        cv.capsule(fx, 728 + i * 5, fx + 20, 748 + i * 3, 6, PINK_SOFT)
    cv.circle_o(430, 718, 17, FACE, ow=6)  # hand

    # (megaphone is drawn later, in the foreground over the clock body)
    # bells drooping / tilted, stems, hammer
    cv.capsule(150, 512, 118, 452, 20, OUT)
    cv.capsule(150, 512, 118, 452, 11, GOLD_DARK)
    cv.capsule(272, 512, 312, 456, 20, OUT)
    cv.capsule(272, 512, 312, 456, 11, GOLD_DARK)
    cv.rot_ellipse_o(104, 428, 66, 40, -34, GOLD, ow=8)
    cv.rot_ellipse_o(328, 434, 66, 40, 38, GOLD, ow=8)
    cv.capsule(76, 446, 128, 402, 12, GOLD_DARK)
    cv.capsule(300, 404, 354, 452, 12, GOLD_DARK)
    cv.capsule(212, 492, 212, 446, 14, OUT)
    cv.circle_o(212, 438, 17, RED, ow=6)

    # clock body and face (tick marks only, no numerals)
    cv.circle_o(212, 600, 122, RED, ow=9)
    cv.circle_o(212, 600, 97, FACE, ow=7)
    for i in range(12):
        a = math.radians(i * 30)
        r1, r2 = 74, 90
        wdt = 11 if i % 3 == 0 else 7
        cv.capsule(212 + r1 * math.sin(a), 600 - r1 * math.cos(a),
                   212 + r2 * math.sin(a), 600 - r2 * math.cos(a),
                   wdt, OUT)
    # hands up in the top half of the face
    cv.capsule(212, 566, 212, 516, 11, OUT)
    cv.capsule(212, 566, 252, 540, 11, OUT)
    cv.circle(212, 566, 10, RED_DARK)
    # squeezed-shut eyes and screaming mouth
    cv.polyline([(146, 606), (172, 620), (146, 634)], 10, OUT)
    cv.polyline([(278, 606), (252, 620), (278, 634)], 10, OUT)
    cv.ellipse_o(212, 664, 30, 34, (122, 52, 58), ow=6)
    cv.ellipse(212, 684, 19, 12, PINK)
    cv.ellipse(150, 656, 20, 12, PINK_SOFT)
    cv.ellipse(274, 656, 20, 12, PINK_SOFT)

    # megaphone in the foreground, aimed up at the cat's plugged ear
    cone = [(340, 478), (340, 530), (458, 552), (458, 416)]
    cv.polygon(cone, GOLD)
    cv.stroke_poly(cone, 8, OUT)
    cv.capsule(378, 456, 378, 542, 18, RED)
    cv.capsule(416, 434, 416, 550, 14, WHITE)
    cv.rot_ellipse_o(461, 484, 25, 68, 0, RED, ow=7)
    cv.rot_ellipse(461, 484, 13, 50, 0, RED_DARK)
    cv.circle_o(346, 504, 17, FACE, ow=6)  # hand

    # sweat drops flying off the clock
    for (sx, sy, sr) in [(150, 322, 12), (296, 326, 14),
                         (398, 384, 12), (36, 528, 13)]:
        cv.teardrop(sx, sy, sr, DROOL)
        cv.circle(sx - sr * 0.3, sy + sr * 0.2, 3.5, WHITE)

    # motion arcs around the bells, kept clear of the face
    cv.arc(104, 428, 88, 165, 278, 8, RED_DARK)
    cv.arc(328, 434, 88, 262, 12, 8, RED_DARK)

    # sound arcs from the megaphone bouncing off the paw-over-ear
    cv.arc(472, 452, 40, -58, 30, 10, RED_DARK)
    cv.arc(472, 452, 68, -50, 22, 10, RED_DARK)
    for (x1, y1, x2, y2) in [(512, 352, 540, 322), (548, 386, 584, 372),
                             (438, 338, 424, 304)]:
        cv.capsule(x1, y1, x2, y2, 10, GOLD_DARK)


def downsample(cv):
    """Box-downsample the supersampled canvas to SIZE x SIZE RGB bytes."""
    src = cv.px
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        base0 = (2 * y) * row
        base1 = base0 + row
        obase = y * SIZE * 3
        for x in range(SIZE):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            o = obase + 3 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw_scene(cv)
    data = png_bytes(downsample(cv))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    candidates = []
    if out_dir:
        candidates.append(os.path.join(out_dir, "entry.png"))
    else:
        candidates.append(os.path.join("/output", "entry.png"))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(here, "entry.png"))
    candidates.append(os.path.join(os.getcwd(), "entry.png"))

    last_err = None
    for path in candidates:
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            return
        except OSError as err:
            last_err = err
    raise last_err


if __name__ == "__main__":
    main()
