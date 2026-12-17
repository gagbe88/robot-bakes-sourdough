"""A tiny kitchen robot proudly presents a very lopsided sourdough loaf.

Everything here is drawn by hand with integer maths and the Python standard
library only. The image is rasterised into a flat RGB byte buffer and encoded
as a PNG with zlib and struct, so the script runs anywhere Python runs.
"""

import math
import os
import struct
import zlib

SIZE = 1024
OUTPUT_CANDIDATES = ("/output/entry.png", "output/entry.png")

# Palette: warm bakery walls, cool mint robot, golden crust.
BG_TOP = (250, 230, 202)
BG_BOTTOM = (236, 191, 148)
WALL_GLOW = (255, 249, 234)
COUNTER = (188, 116, 76)
COUNTER_RIM = (223, 160, 111)
COUNTER_EDGE = (150, 86, 52)
INK = (52, 66, 62)
BODY = (158, 203, 184)
HEAD = (186, 223, 205)
HAND = (201, 232, 216)
EYE = (39, 52, 60)
BLUSH = (238, 145, 127)
AMBER = (241, 165, 87)
CRUST = (213, 149, 81)
CRUST_DARK = (166, 98, 47)
CRUST_LIGHT = (234, 182, 118)
CRUST_LINE = (114, 62, 28)
SCORE = (248, 230, 186)
FLOUR = (255, 253, 248)


def new_canvas():
    canvas = bytearray(SIZE * SIZE * 3)
    span = SIZE * 3
    for y in range(SIZE):
        t = y / (SIZE - 1)
        row = bytes((
            int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t),
            int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t),
            int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t),
        ))
        canvas[y * span:(y + 1) * span] = row * SIZE
    return canvas


def fill_row(canvas, y, x0, x1, color, alpha=1.0):
    """Paint a horizontal run of pixels with one flat colour."""
    if y < 0 or y >= SIZE or alpha <= 0.0:
        return
    x0 = max(0, int(x0))
    x1 = min(SIZE, int(x1))
    if x1 <= x0:
        return
    base = y * SIZE * 3
    if alpha >= 1.0:
        canvas[base + x0 * 3:base + x1 * 3] = bytes(color) * (x1 - x0)
        return
    r, g, b = color
    for x in range(x0, x1):
        i = base + x * 3
        canvas[i] = int(canvas[i] + (r - canvas[i]) * alpha)
        canvas[i + 1] = int(canvas[i + 1] + (g - canvas[i + 1]) * alpha)
        canvas[i + 2] = int(canvas[i + 2] + (b - canvas[i + 2]) * alpha)


def blend(canvas, x, y, color, alpha):
    if alpha <= 0.0 or x < 0 or y < 0 or x >= SIZE or y >= SIZE:
        return
    i = (y * SIZE + x) * 3
    if alpha >= 1.0:
        canvas[i] = color[0]
        canvas[i + 1] = color[1]
        canvas[i + 2] = color[2]
        return
    canvas[i] = int(canvas[i] + (color[0] - canvas[i]) * alpha)
    canvas[i + 1] = int(canvas[i + 1] + (color[1] - canvas[i + 1]) * alpha)
    canvas[i + 2] = int(canvas[i + 2] + (color[2] - canvas[i + 2]) * alpha)


def glow(canvas, cx, cy, radius, color, strength=1.0):
    """Soft radial light with a quadratic falloff, blended additively."""
    for y in range(max(0, int(cy - radius)), min(SIZE, int(cy + radius) + 1)):
        dy = (y + 0.5 - cy) / radius
        dy2 = dy * dy
        if dy2 >= 1.0:
            continue
        half = radius * math.sqrt(1.0 - dy2)
        for x in range(max(0, int(cx - half)), min(SIZE, int(cx + half) + 1)):
            dx = (x + 0.5 - cx) / radius
            d2 = dx * dx + dy2
            if d2 >= 1.0:
                continue
            a = strength * (1.0 - d2) * (1.0 - d2)
            if a <= 0.002:
                continue
            i = (y * SIZE + x) * 3
            canvas[i] = int(canvas[i] + (color[0] - canvas[i]) * a)
            canvas[i + 1] = int(canvas[i + 1] + (color[1] - canvas[i + 1]) * a)
            canvas[i + 2] = int(canvas[i + 2] + (color[2] - canvas[i + 2]) * a)


def ellipse(canvas, cx, cy, rx, ry, color, alpha=1.0, angle=0.0):
    """Filled ellipse with one pixel of analytic edge softening."""
    if rx <= 0 or ry <= 0:
        return
    ca, sa = math.cos(angle), math.sin(angle)
    reach = int(math.hypot(rx, ry)) + 2
    edge = min(rx, ry)
    r, g, b = color
    for y in range(max(0, int(cy - reach)), min(SIZE, int(cy + reach) + 1)):
        dy = y + 0.5 - cy
        for x in range(max(0, int(cx - reach)), min(SIZE, int(cx + reach) + 1)):
            dx = x + 0.5 - cx
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca
            d = math.hypot(lx / rx, ly / ry)
            cov = (1.0 - d) * edge + 0.5
            if cov <= 0.0:
                continue
            if cov > 1.0:
                cov = 1.0
            a = cov * alpha
            i = (y * SIZE + x) * 3
            canvas[i] = int(canvas[i] + (r - canvas[i]) * a)
            canvas[i + 1] = int(canvas[i + 1] + (g - canvas[i + 1]) * a)
            canvas[i + 2] = int(canvas[i + 2] + (b - canvas[i + 2]) * a)


def rounded_rect(canvas, x0, y0, x1, y1, radius, color, alpha=1.0):
    """Filled rounded rectangle using a signed distance field."""
    r, g, b = color
    half_w = (x1 - x0) * 0.5
    half_h = (y1 - y0) * 0.5
    cx = x0 + half_w
    cy = y0 + half_h
    radius = min(radius, half_w, half_h)
    ix = half_w - radius
    iy = half_h - radius
    for y in range(max(0, int(y0) - 1), min(SIZE, int(y1) + 2)):
        dy = abs(y + 0.5 - cy) - iy
        for x in range(max(0, int(x0) - 1), min(SIZE, int(x1) + 2)):
            dx = abs(x + 0.5 - cx) - ix
            qx = dx if dx > 0 else 0.0
            qy = dy if dy > 0 else 0.0
            dist = math.hypot(qx, qy) + min(max(dx, dy), 0.0) - radius
            cov = 0.5 - dist
            if cov <= 0.0:
                continue
            if cov > 1.0:
                cov = 1.0
            a = cov * alpha
            i = (y * SIZE + x) * 3
            canvas[i] = int(canvas[i] + (r - canvas[i]) * a)
            canvas[i + 1] = int(canvas[i + 1] + (g - canvas[i + 1]) * a)
            canvas[i + 2] = int(canvas[i + 2] + (b - canvas[i + 2]) * a)


def capsule(canvas, x0, y0, x1, y1, radius, color, alpha=1.0):
    """Thick round ended line, handy for arms, antennae and score marks."""
    r, g, b = color
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy
    for y in range(max(0, int(min(y0, y1) - radius) - 1), min(SIZE, int(max(y0, y1) + radius) + 2)):
        for x in range(max(0, int(min(x0, x1) - radius) - 1), min(SIZE, int(max(x0, x1) + radius) + 2)):
            px = x + 0.5 - x0
            py = y + 0.5 - y0
            t = 0.0 if length2 == 0 else (px * dx + py * dy) / length2
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            dist = math.hypot(px - dx * t, py - dy * t)
            cov = radius - dist + 0.5
            if cov <= 0.0:
                continue
            if cov > 1.0:
                cov = 1.0
            a = cov * alpha
            i = (y * SIZE + x) * 3
            canvas[i] = int(canvas[i] + (r - canvas[i]) * a)
            canvas[i + 1] = int(canvas[i + 1] + (g - canvas[i + 1]) * a)
            canvas[i + 2] = int(canvas[i + 2] + (b - canvas[i + 2]) * a)


def polygon(canvas, points, color, alpha=1.0):
    """Even odd polygon fill, supersampled three by three for clean edges."""
    r, g, b = color
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x_lo = max(0, int(min(xs)) - 1)
    x_hi = min(SIZE, int(max(xs)) + 2)
    y_lo = max(0, int(min(ys)) - 1)
    y_hi = min(SIZE, int(max(ys)) + 2)
    steps = (0.17, 0.5, 0.83)
    count = len(points)
    for y in range(y_lo, y_hi):
        for x in range(x_lo, x_hi):
            hits = 0
            for sy in steps:
                py = y + sy
                for sx in steps:
                    px = x + sx
                    inside = False
                    j = count - 1
                    for k in range(count):
                        ax, ay = points[k]
                        bx, by = points[j]
                        if (ay > py) != (by > py):
                            if px < (bx - ax) * (py - ay) / (by - ay) + ax:
                                inside = not inside
                        j = k
                    if inside:
                        hits += 1
            if hits == 0:
                continue
            a = alpha * hits / 9.0
            i = (y * SIZE + x) * 3
            canvas[i] = int(canvas[i] + (r - canvas[i]) * a)
            canvas[i + 1] = int(canvas[i + 1] + (g - canvas[i + 1]) * a)
            canvas[i + 2] = int(canvas[i + 2] + (b - canvas[i + 2]) * a)


def sparkle(canvas, cx, cy, size, color, alpha=0.95):
    """Four point twinkle made from two tapered slivers."""
    thin = size * 0.18
    for angle in (0.0, math.pi / 2.0):
        ca, sa = math.cos(angle), math.sin(angle)
        pts = []
        for ax, ay in ((size, 0.0), (0.0, thin), (-size, 0.0), (0.0, -thin)):
            pts.append((cx + ax * ca - ay * sa, cy + ax * sa + ay * ca))
        polygon(canvas, pts, color, alpha)


def flour_dust(canvas, cx, cy, radius, alpha=0.55):
    """A soft pale smudge of flour, used all over the robot."""
    glow(canvas, cx, cy, radius, FLOUR, alpha)
    glow(canvas, cx, cy, radius * 0.55, FLOUR, alpha * 0.5)


def stroke_curve(canvas, points, radius, color, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(canvas, points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], radius, color, alpha)


def bezier(p0, p1, p2, steps=18):
    pts = []
    for step in range(steps + 1):
        t = step / steps
        u = 1.0 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def draw_background(canvas):
    glow(canvas, 512, 440, 430, WALL_GLOW, 0.85)
    glow(canvas, 512, 270, 300, (255, 252, 240), 0.45)
    rounded_rect(canvas, 168, 88, 856, 796, 190, (255, 248, 235), 0.28)

    span = SIZE * 3
    for y in range(792, SIZE):
        t = (y - 792) / (SIZE - 792)
        row = bytes((
            int(COUNTER[0] - 14 * t),
            int(COUNTER[1] - 10 * t),
            int(COUNTER[2] - 8 * t),
        ))
        canvas[y * span:(y + 1) * span] = row * SIZE
    fill_row(canvas, 788, 0, SIZE, COUNTER_EDGE, 1.0)
    for y in range(790, 806):
        fill_row(canvas, y, 0, SIZE, COUNTER_RIM, 1.0 - (y - 790) / 16.0 * 0.6)

    for gy, ga in ((842, 0.1), (884, 0.08), (930, 0.06)):
        capsule(canvas, 40, gy, 984, gy - 6, 3, (128, 74, 48), ga)

    # Low key props so the counter reads as a kitchen, not a shelf.
    ellipse(canvas, 156, 790, 62, 14, (128, 74, 48), 0.28)
    rounded_rect(canvas, 108, 660, 206, 788, 24, (150, 96, 62), 0.35)
    rounded_rect(canvas, 111, 663, 203, 789, 23, (150, 96, 62), 0.5)
    rounded_rect(canvas, 116, 668, 198, 786, 20, (248, 242, 229), 0.95)
    rounded_rect(canvas, 116, 668, 198, 700, 14, (228, 217, 198), 0.85)
    capsule(canvas, 130, 700, 184, 700, 3, (216, 204, 186), 0.8)
    rounded_rect(canvas, 102, 636, 212, 672, 12, (206, 148, 96), 0.65)
    rounded_rect(canvas, 108, 640, 206, 666, 9, (226, 176, 124), 0.9)
    glow(canvas, 136, 724, 30, (255, 255, 255), 0.35)

    ellipse(canvas, 868, 790, 104, 14, (128, 74, 48), 0.28)
    capsule(canvas, 790, 772, 946, 766, 23, (168, 112, 70), 0.5)
    capsule(canvas, 786, 769, 950, 763, 24, (150, 96, 62), 0.45)
    capsule(canvas, 790, 768, 946, 762, 21, (204, 152, 100))
    capsule(canvas, 790, 768, 946, 762, 14, (226, 182, 132))
    capsule(canvas, 764, 770, 792, 769, 8, (188, 134, 88))
    capsule(canvas, 944, 762, 972, 761, 8, (188, 134, 88))


def draw_robot(canvas):
    # Ground shadow keeps the robot sitting on the counter.
    ellipse(canvas, 512, 806, 208, 28, (126, 72, 46), 0.32)

    # Legs and feet.
    for side in (-1, 1):
        capsule(canvas, 512 + side * 56, 668, 512 + side * 60, 748, 21, INK)
        capsule(canvas, 512 + side * 56, 668, 512 + side * 60, 748, 13, BODY)
        ellipse(canvas, 512 + side * 62, 766, 46, 24, INK)
        ellipse(canvas, 512 + side * 62, 762, 38, 16, HAND)

    # Body, drawn as an ink silhouette first so the outline is even everywhere.
    rounded_rect(canvas, 392, 414, 632, 692, 74, INK)
    rounded_rect(canvas, 402, 424, 622, 682, 66, BODY)
    glow(canvas, 458, 470, 84, (255, 255, 255), 0.18)

    # Arms reaching out and around the loaf.
    for side in (-1, 1):
        sx = 512 + side * 112
        elbow = (sx + side * 54, 540)
        capsule(canvas, sx, 452, elbow[0], elbow[1], 27, INK)
        capsule(canvas, sx, 452, elbow[0], elbow[1], 18, BODY)
        capsule(canvas, elbow[0], elbow[1], 512 + side * 172, 614, 25, INK)
        capsule(canvas, elbow[0], elbow[1], 512 + side * 172, 614, 16, BODY)

    # Head.
    rounded_rect(canvas, 350, 194, 674, 440, 92, INK)
    rounded_rect(canvas, 360, 204, 664, 430, 84, HEAD)
    glow(canvas, 430, 262, 88, (255, 255, 255), 0.15)

    # Baker hat: puffed crown, pleats, and a band that sits on the head.
    for cx, cy, rx, ry in ((470, 78, 42, 32), (512, 62, 48, 36), (554, 78, 42, 32)):
        ellipse(canvas, cx, cy, rx + 7, ry + 7, INK)
    rounded_rect(canvas, 436, 74, 588, 158, 34, INK)
    for cx, cy, rx, ry in ((470, 78, 42, 32), (512, 62, 48, 36), (554, 78, 42, 32)):
        ellipse(canvas, cx, cy, rx, ry, (250, 247, 240))
    rounded_rect(canvas, 443, 81, 581, 152, 28, (250, 247, 240))
    ellipse(canvas, 484, 96, 34, 22, (255, 255, 252), 0.5)
    for px in (476, 512, 550):
        capsule(canvas, px, 92, px - 4, 148, 3, (223, 214, 198), 0.85)
    rounded_rect(canvas, 424, 142, 600, 198, 18, INK)
    rounded_rect(canvas, 432, 150, 592, 190, 13, (246, 241, 232))
    capsule(canvas, 442, 180, 582, 180, 3, (214, 204, 188), 0.75)

    # Ear caps.
    for side in (-1, 1):
        cx = 512 + side * 162
        ellipse(canvas, cx, 316, 28, 30, INK)
        ellipse(canvas, cx, 316, 20, 22, AMBER)
        ellipse(canvas, cx - side * 5, 309, 7, 8, (255, 228, 190), 0.8)

    # Eyes, proud brows, blush and a satisfied grin.
    for side in (-1, 1):
        ex = 512 + side * 60
        ellipse(canvas, ex, 312, 31, 35, EYE)
        ellipse(canvas, ex + 10, 300, 10, 11, (255, 255, 255), 0.95)
        ellipse(canvas, ex - 11, 326, 5, 5, (255, 255, 255), 0.45)
        brow = bezier((ex - side * 34, 264), (ex, 244), (ex + side * 32, 258), 10)
        stroke_curve(canvas, brow, 8, INK)
        ellipse(canvas, 512 + side * 116, 358, 29, 17, BLUSH, 0.45)

    # A wide open grin, so the pride reads even at thumbnail size.
    ellipse(canvas, 512, 386, 56, 38, EYE)
    ellipse(canvas, 512, 366, 62, 26, HEAD)
    ellipse(canvas, 512, 408, 24, 11, (228, 126, 116), 0.9)

    # Flour dusted over the head, hat and shoulders.
    for cx, cy, r, a in ((390, 252, 34, 0.6), (436, 228, 24, 0.55), (630, 296, 30, 0.6),
                         (566, 96, 26, 0.7), (470, 132, 22, 0.6), (352, 372, 20, 0.55)):
        flour_dust(canvas, cx, cy, r, a)
    for cx, cy, r in ((376, 240, 6), (408, 222, 4), (600, 312, 5), (648, 284, 4),
                      (548, 112, 5), (452, 148, 4), (344, 388, 5)):
        ellipse(canvas, cx, cy, r, r, FLOUR, 0.85)


def loaf_shape():
    """Four overlapping blobs give a loaf that is comically uneven."""
    return (
        (506.0, 594.0, 150.0, 82.0, -0.24),
        (644.0, 546.0, 94.0, 86.0, -0.4),
        (380.0, 636.0, 86.0, 58.0, 0.3),
        (332.0, 656.0, 44.0, 32.0, 0.5),
    )


def draw_loaf(canvas):
    blobs = loaf_shape()
    for cx, cy, rx, ry, ang in blobs:
        ellipse(canvas, cx, cy + 10, rx + 12, ry + 12, CRUST_LINE)
    for cx, cy, rx, ry, ang in blobs:
        ellipse(canvas, cx, cy, rx, ry, CRUST, angle=ang)

    # Crust shading: darker underneath, warm highlight across the top.
    ellipse(canvas, 508, 654, 128, 32, CRUST_DARK, 0.5, angle=-0.16)
    ellipse(canvas, 644, 592, 76, 34, CRUST_DARK, 0.35, angle=-0.4)
    ellipse(canvas, 484, 552, 100, 28, CRUST_LIGHT, 0.55, angle=-0.2)
    ellipse(canvas, 646, 512, 62, 24, CRUST_LIGHT, 0.5, angle=-0.4)

    # Three score marks cut across the top: pale opening, dark slash line.
    for x0, y0, x1, y1 in ((406, 562, 464, 540), (492, 544, 550, 524), (578, 522, 634, 506)):
        capsule(canvas, x0, y0, x1, y1, 17, CRUST_LIGHT)
        capsule(canvas, x0, y0, x1, y1, 12, SCORE)
        capsule(canvas, x0 + 4, y0 - 2, x1 - 4, y1 + 2, 3, CRUST_LINE, 0.7)
    ellipse(canvas, 452, 566, 58, 16, CRUST_DARK, 0.22, angle=-0.24)
    capsule(canvas, 392, 588, 432, 576, 4, CRUST_LINE, 0.45)
    capsule(canvas, 596, 548, 640, 536, 4, CRUST_LINE, 0.4)

    # Flour dusted over the crust.
    for cx, cy, r, a in ((432, 524, 40, 0.8), (520, 502, 42, 0.75), (606, 492, 32, 0.7),
                         (664, 520, 24, 0.55), (356, 592, 26, 0.5), (700, 566, 20, 0.45)):
        flour_dust(canvas, cx, cy, r, a)
    for cx, cy, r in ((462, 510, 5), (548, 496, 4), (604, 484, 4), (420, 552, 4)):
        ellipse(canvas, cx, cy, r, r, FLOUR, 0.9)


def draw_hands(canvas):
    for side in (-1, 1):
        hx = 512 + side * 178
        hy = 630 - (10 if side > 0 else 0)
        ellipse(canvas, hx, hy, 44, 40, INK)
        ellipse(canvas, hx, hy, 36, 32, HAND)
        glow(canvas, hx - 8, hy - 12, 26, (255, 255, 255), 0.2)
        for finger in (-1, 0, 1):
            fx = hx - side * 4 + finger * 15
            capsule(canvas, fx, hy - 30, fx + side * 5, hy - 2, 9, INK)
            capsule(canvas, fx, hy - 30, fx + side * 5, hy - 2, 6, HAND)


def draw_flour_cloud(canvas):
    # A puff kicked up beside the loaf, plus specks drifting in the air.
    for cx, cy, r, a in ((288, 546, 48, 0.34), (248, 588, 38, 0.28), (322, 594, 30, 0.24)):
        glow(canvas, cx, cy, r, FLOUR, a)
    specks = ((318, 208, 9, 0.55), (348, 178, 6, 0.5), (706, 194, 8, 0.5), (740, 228, 5, 0.45),
              (676, 248, 6, 0.4), (748, 424, 7, 0.4), (292, 400, 6, 0.35), (782, 496, 6, 0.35),
              (250, 316, 5, 0.3), (700, 372, 5, 0.3))
    for cx, cy, r, a in specks:
        glow(canvas, cx, cy, r, FLOUR, a)
        ellipse(canvas, cx, cy, r * 0.34, r * 0.34, FLOUR, a * 0.9)

    # Two crumbs tumbling off the high end of the loaf.
    for cx, cy, r in ((742, 566, 11), (776, 624, 8)):
        ellipse(canvas, cx, cy, r, r * 0.86, CRUST_LINE, angle=0.4)
        ellipse(canvas, cx, cy, r - 3, r * 0.8, CRUST_LIGHT, angle=0.4)
    capsule(canvas, 726, 542, 712, 524, 3, CRUST_DARK, 0.5)
    capsule(canvas, 766, 652, 762, 674, 3, CRUST_DARK, 0.4)


def draw_pride(canvas):
    sparkle(canvas, 718, 236, 30, (255, 253, 240), 0.9)
    sparkle(canvas, 300, 240, 20, (255, 250, 232), 0.85)
    sparkle(canvas, 748, 448, 16, (255, 248, 228), 0.7)


def build():
    canvas = new_canvas()
    draw_background(canvas)
    draw_robot(canvas)
    draw_loaf(canvas)
    draw_hands(canvas)
    draw_flour_cloud(canvas)
    draw_pride(canvas)
    return canvas


def encode_png(canvas):
    stride = SIZE * 3
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        raw += canvas[y * stride:(y + 1) * stride]

    def chunk(tag, payload):
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = encode_png(build())
    for path in OUTPUT_CANDIDATES:
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
        except OSError:
            continue
        print("wrote {} ({} bytes)".format(path, len(data)))
        return
    raise SystemExit("could not write entry.png")


if __name__ == "__main__":
    main()
