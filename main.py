#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug: one 1024x1024 picture, drawn in code.

It writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png) with the standard library
only (zlib), since the grader's sandbox installs nothing: a tiny software rasteriser
fills ellipses and polygons on a supersampled canvas, which is then box-downsampled for
smooth edges. The scene: a ginger house cat sitting calmly, paws together, wide-eyed and
pointedly innocent, beside a tipped-over mug and its spreading coffee puddle.
"""
import math
import os
import struct
import zlib

SCALE = 2                     # supersampling factor
SIZE = 1024                   # the picture's side, in output pixels
W = H = SIZE * SCALE
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output", "entry.png")

# ---------------------------------------------------------------- canvas

def new_canvas(bg=(0, 0, 0)):
    return bytearray(bytes(bg) * (W * H))


def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def fill_span(buf, y, x0, x1, color):
    """Paint [x0, x1) of row y."""
    x0, x1 = _clip(x0, 0, W), _clip(x1, 0, W)
    if x1 <= x0 or y < 0 or y >= H:
        return
    start = (y * W + x0) * 3
    buf[start:start + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def ellipse(buf, cx, cy, rx, ry, color):
    """A filled ellipse, one span per row."""
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (y + 0.5 - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        fill_span(buf, y, int(cx - half + 0.5), int(cx + half + 0.5), color)


def polygon(buf, pts, color):
    """A filled polygon (even-odd), one span per row."""
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        yc = y + 0.5
        xs = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_span(buf, y, int(xs[i] + 0.5), int(xs[i + 1] + 0.5), color)


def gradient(buf, top, bottom, y0=0, y1=H):
    """A vertical gradient between two colours over rows [y0, y1)."""
    span = max(1, y1 - y0)
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / span
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        fill_span(buf, y, 0, W, color)


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


# ---------------------------------------------------------------- the scene

WALL_TOP, WALL_BOTTOM = (38, 31, 45), (92, 63, 72)      # dusk kitchen wall
TABLE = (122, 78, 48)                                   # warm wood
TABLE_LIGHT = (150, 99, 62)
TABLE_DARK = (92, 57, 35)
COFFEE = (58, 33, 20)
COFFEE_LIGHT = (110, 70, 40)
MUG = (245, 240, 232)
MUG_SHADE = (206, 198, 186)
GINGER = (224, 138, 60)
GINGER_DARK = (190, 104, 40)
CREAM = (250, 238, 218)
PINK = (232, 152, 152)
INK = (35, 24, 20)


def draw_background(buf):
    gradient(buf, WALL_TOP, WALL_BOTTOM)
    # A window on the back wall fills the empty upper field: night sky, a moon, a curtain.
    wx0, wy0, wx1, wy1 = int(W * 0.52), int(H * 0.04), int(W * 0.96), int(H * 0.24)
    polygon(buf, [(wx0 - 18, wy0 - 18), (wx1 + 18, wy0 - 18), (wx1 + 18, wy1 + 18), (wx0 - 18, wy1 + 18)], (58, 52, 66))
    polygon(buf, [(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)], (16, 22, 44))
    moon_x, moon_y = int(wx1 - (wx1 - wx0) * 0.25), int(wy0 + (wy1 - wy0) * 0.35)
    ellipse(buf, moon_x, moon_y, 46, 46, (238, 238, 208))
    ellipse(buf, moon_x + 16, moon_y - 10, 40, 40, (16, 22, 44))
    for i, (cx, cy, r) in enumerate([(wx0 + 60, wy0 + 40, 3), (wx0 + 150, wy0 + 90, 2), (wx0 + 230, wy0 + 30, 3),
                                    (wx0 + 320, wy0 + 70, 2), (wx0 + 90, wy0 + 140, 2), (wx0 + 280, wy0 + 130, 3)]):
        ellipse(buf, cx, cy, r, r, (225, 230, 240))
    # the window's frame: a cross bar
    polygon(buf, [(wx0 + (wx1 - wx0) // 2 - 8, wy0), (wx0 + (wx1 - wx0) // 2 + 8, wy0), (wx0 + (wx1 - wx0) // 2 + 8, wy1), (wx0 + (wx1 - wx0) // 2 - 8, wy1)], (58, 52, 66))
    polygon(buf, [(wx0, wy0 + (wy1 - wy0) // 2 - 8), (wx1, wy0 + (wy1 - wy0) // 2 - 8), (wx1, wy0 + (wy1 - wy0) // 2 + 8), (wx0, wy0 + (wy1 - wy0) // 2 + 8)], (58, 52, 66))
    # The table fills the lower part: its top surface is where the cat, the mug and the
    # puddle sit (their shadows land on it), its lit edge crosses the frame, and the
    # floor is only a thin strip at the bottom, so nothing floats.
    table_top = int(H * 0.30)
    polygon(buf, [(0, table_top + 30), (W, table_top - 10), (W, H), (0, H)], TABLE)
    polygon(buf, [(0, table_top + 30), (W, table_top - 10), (W, table_top + 90), (0, table_top + 130)], TABLE_LIGHT)
    polygon(buf, [(0, table_top + 130), (W, table_top + 90), (W, H), (0, H)], TABLE_DARK)
    for i in range(7):
        y = table_top + 170 + i * int(H * 0.06)
        ellipse(buf, W * (0.18 + 0.09 * i), y, W * 0.75, 5 + (i % 3) * 3, shade(TABLE, 0.86))


def draw_puddle(buf):
    """Coffee spilled from the mug: a pale-rimmed dark blob flowing out of the mouth."""
    blob = [(900, 860, 150, 34), (1000, 872, 80, 22), (840, 880, 90, 20)]
    for cx, cy, rx, ry in blob:
        ellipse(buf, cx, cy, rx, ry, (86, 54, 34))
    ellipse(buf, 920, 856, 70, 9, (86, 54, 34))
    # a thin stream from the mug's mouth into the puddle
    polygon(buf, [(800, 800), (820, 798), (860, 856), (840, 860)], (86, 54, 34))
    # a drip toward the table's edge
    ellipse(buf, 940, 884, 8, 14, (86, 54, 34))


def draw_mug(buf):
    """A white mug lying on its side on the table, mouth toward the puddle, handle up."""
    # shadow under the mug
    ellipse(buf, 720, 840, 150, 26, shade(TABLE, 0.6))
    # the handle, a clear ring on the visible end of the body
    ellipse(buf, 742, 712, 40, 36, MUG)
    ellipse(buf, 742, 712, 20, 17, shade(TABLE, 0.9))
    body = [(600, 736), (760, 728), (766, 820), (604, 828)]
    polygon(buf, body, MUG)
    polygon(buf, [(604, 828), (766, 820), (762, 800), (606, 806)], MUG_SHADE)
    # the rim: a bright ring around the dark coffee at the mouth
    ellipse(buf, 764, 776, 26, 48, (255, 253, 249))
    ellipse(buf, 764, 776, 18, 40, COFFEE)
    ellipse(buf, 758, 770, 8, 14, COFFEE_LIGHT)
    # a chip on the rim and a shine along the body
    polygon(buf, [(700, 732), (730, 730), (716, 742)], MUG_SHADE)
    ellipse(buf, 660, 758, 40, 9, (255, 252, 248))
    # coffee still falling from the mouth: the accident just happened, above the puddle
    for dx, dy, r in [(40, -30, 6), (72, -46, 5), (104, -58, 4)]:
        ellipse(buf, 790 + dx, 810 + dy, r, r + 4, (110, 70, 40))
        ellipse(buf, 790 + dx - 2, 810 + dy - 2, r // 2, r // 2 + 1, (170, 126, 88))


def draw_cat(buf):
    """The cat: sitting upright on the table, paws together, wide-eyed, facing the viewer."""
    cx = 430
    # shadow on the tabletop
    ellipse(buf, cx + 10, 900, 210, 34, shade(TABLE, 0.66))
    # tail curled on the table, behind
    for i in range(22):
        a = math.pi * (0.1 + 0.045 * i)
        ellipse(buf, cx + 220 + math.cos(a) * 40, 870 + math.sin(a) * 10, 26, 17, GINGER_DARK)
    # the body: a pear shape, with haunches on each side
    ellipse(buf, cx, 740, 185, 175, GINGER)
    for side in (-1, 1):
        ellipse(buf, cx + side * 120, 830, 80, 70, GINGER)
    ellipse(buf, cx, 780, 130, 120, CREAM)
    # the head
    hx, hy = cx, 480
    for side in (-1, 1):   # ears first, behind the head
        polygon(buf, [(hx + side * 40, hy - 110), (hx + side * 130, hy - 205), (hx + side * 150, hy - 70)], GINGER)
        polygon(buf, [(hx + side * 62, hy - 112), (hx + side * 122, hy - 172), (hx + side * 132, hy - 84)], PINK)
    ellipse(buf, hx, hy, 160, 140, GINGER)
    # forehead stripes
    for i in (-1, 0, 1):
        ellipse(buf, hx + i * 48, hy - 96, 12, 30, GINGER_DARK)
    # the muzzle
    ellipse(buf, hx, hy + 45, 92, 62, CREAM)
    # eyes: wide, whites showing, pupils small and glancing up and away from the mug
    for side in (-1, 1):
        ex, ey = hx + side * 62, hy - 20
        ellipse(buf, ex, ey, 46, 50, (252, 250, 245))
        ellipse(buf, ex + side * 6, ey - 10, 16, 21, INK)
        ellipse(buf, ex + side * 6 + 6, ey - 18, 6, 7, (255, 255, 255))
        # one raised eyebrow: the only tell of guilt
        polygon(buf, [(ex - 40, ey - 62), (ex + 34, ey - 70), (ex + 34, ey - 62), (ex - 40, ey - 54)], GINGER_DARK)
    # nose and the tiny innocent mouth
    polygon(buf, [(hx - 14, hy + 22), (hx + 14, hy + 22), (hx, hy + 40)], PINK)
    ellipse(buf, hx - 12, hy + 50, 12, 4, INK)
    ellipse(buf, hx + 12, hy + 50, 12, 4, INK)
    # whiskers
    for side in (-1, 1):
        for k in range(3):
            polygon(buf, [(hx + side * 40, hy + 34 + k * 12), (hx + side * 200, hy + 10 + k * 26),
                          (hx + side * 200, hy + 15 + k * 26), (hx + side * 40, hy + 38 + k * 12)], (250, 238, 218))
    # front paws, neatly together: the picture of innocence
    for side in (-1, 1):
        ellipse(buf, cx + side * 54, 880, 52, 30, CREAM)
        for k in (-1, 0, 1):
            ellipse(buf, cx + side * 54 + k * 16, 890, 6, 10, shade(CREAM, 0.85))
    # one drop of sweat beside the cheek: the only crack in the act
    ellipse(buf, cx - 196, 556, 13, 19, (150, 205, 240))
    ellipse(buf, cx - 198, 549, 5, 8, (220, 240, 252))


# ---------------------------------------------------------------- output

def downsample(buf):
    out = bytearray(W // SCALE * H // SCALE * 3)
    stride = W * 3
    o = 0
    n = SCALE * SCALE
    for y in range(0, H, SCALE):
        for x in range(0, W, SCALE):
            r = g = b = 0
            for dy in range(SCALE):
                base = (y + dy) * stride + x * 3
                for dx in range(SCALE):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
            o += 3
    return out


def write_png(path, rgb):
    side = SIZE
    raw = b"".join(b"\x00" + bytes(rgb[y * side * 3:(y + 1) * side * 3]) for y in range(side))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    buf = new_canvas()
    draw_background(buf)
    draw_puddle(buf)
    draw_mug(buf)
    draw_cat(buf)
    small = downsample(buf)
    size = write_png(OUT, small)
    print(f"wrote {OUT} ({size} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
