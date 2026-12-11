#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- pure-stdlib PNG illustration.

Writes a deterministic 1024x1024 PNG to /output/entry.png
(override with argv[1] or $ENTRY_OUTPUT; falls back to ./entry.png
next to this file if /output is not writable).
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
PX = bytearray(W * H * 3)
INK = (16, 22, 38)


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hspan(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(W - 1, int(round(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    PX[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y), int(y + h)):
        hspan(yy, x, x + w - 1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hspan(yy, cx - dx, cx + dx, col)


def rrect(x, y, w, h, r, col):
    for yy in range(int(y), int(y + h)):
        dy = min(yy - y, y + h - 1 - yy)
        inset = 0
        if dy < r:
            inset = r - math.sqrt(max(0, r * r - (r - dy) ** 2))
        hspan(yy, x + inset, x + w - 1 - inset, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if min(y1, y2) <= yy < max(y1, y2):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(yy, xs[i], xs[i + 1], col)


def line(x1, y1, x2, y2, w, col):
    d = max(1.0, math.hypot(x2 - x1, y2 - y1))
    steps = int(d / 2) + 1
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2, w / 2, col)


def ell_o(cx, cy, rx, ry, col, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)


def rrect_o(x, y, w, h, r, col, ow=7):
    rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    rrect(x, y, w, h, r, col)


def poly_o(pts, col, ow=7):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        d = max(1.0, math.hypot(x - cx, y - cy))
        big.append((x + (x - cx) / d * ow, y + (y - cy) / d * ow))
    poly(big, INK)
    poly(pts, col)


def glow(cx, cy, r, warm, base, steps=26):
    for i in range(steps, 0, -1):
        t = i / steps
        ellipse(cx, cy, r * t, r * 0.78 * t, mix(warm, base, t ** 0.55))


def eye(cx, cy, r, dx=0, dy=0):
    ellipse(cx, cy, r + 3, r * 1.18 + 3, INK)
    ellipse(cx, cy, r, r * 1.18, (250, 252, 255))
    ellipse(cx + dx, cy + dy, r * 0.45, r * 0.52, INK)
    ellipse(cx + dx + r * 0.16, cy + dy - r * 0.2, r * 0.15, r * 0.15,
            (255, 255, 255))


def eyes(cx, cy, gap, r, dx=0, dy=0):
    eye(cx - gap, cy, r, dx, dy)
    eye(cx + gap, cy, r, dx, dy)


def brow(x1, y1, x2, y2, w=9):
    line(x1, y1, x2, y2, w, INK)


def smile(cx, cy, rx, ry, w=8):
    arc(cx, cy, rx, ry, math.radians(25), math.radians(155), w, INK)


def frown(cx, cy, rx, ry, w=8):
    arc(cx, cy, rx, ry, math.radians(205), math.radians(335), w, INK)


def blush(cx, cy):
    ellipse(cx - 58, cy, 20, 12, (244, 150, 150))
    ellipse(cx + 58, cy, 20, 12, (244, 150, 150))


def arm(x1, y1, x2, y2, col, w=20):
    line(x1, y1, x2, y2, w + 9, INK)
    line(x1, y1, x2, y2, w, col)
    ellipse(x2, y2, w * 0.62 + 4, w * 0.62 + 4, INK)
    ellipse(x2, y2, w * 0.62, w * 0.62, col)


def shadow(cx, cy, rx, ry=20):
    ellipse(cx, cy, rx, ry, (7, 17, 34))


def clock3(cx, cy, r=52):
    ell_o(cx, cy, r, r, (238, 244, 250), 6)
    for k in range(12):
        a = k * math.pi / 6
        ellipse(cx + (r - 13) * math.sin(a), cy - (r - 13) * math.cos(a),
                4, 4, (90, 110, 140))
    line(cx, cy, cx, cy - r + 18, 9, INK)          # minute hand: 12
    line(cx, cy, cx + r - 24, cy, 11, INK)          # hour hand: 3
    ellipse(cx, cy, 8, 8, (214, 64, 64))


def fridge(glow_cx=512, glow_cy=210, glow_r=470, shelf_y=300, show_bulb=True):
    rect(0, 0, W, H, C("050b1c"))
    rrect(24, 24, 976, 976, 42, C("1d3552"))
    rrect(52, 52, 920, 920, 32, C("0c1e38"))
    # interior gradient
    top, bot = C("17345a"), C("081426")
    for yy in range(60, 964):
        hspan(yy, 60, 963, mix(top, bot, (yy - 60) / 904))
    # side walls (perspective)
    poly([(60, 60), (148, 148), (148, 876), (60, 964)], C("0a1a30"))
    poly([(964, 60), (876, 148), (876, 876), (964, 964)], C("0a1a30"))
    poly([(60, 60), (964, 60), (876, 148), (148, 148)], C("122a4a"))
    # warm bulb glow pool
    glow(glow_cx, glow_cy, glow_r, C("8a6a34"), C("122a4a"))
    # back shelf + dim sleeping jars
    rect(148, shelf_y, 728, 14, C("33567e"))
    rect(148, shelf_y + 14, 728, 7, C("0a1a30"))
    for jx, jc in ((196, "3d5a74"), (812, "4a4a68")):
        rrect(jx - 42, shelf_y - 108, 84, 108, 16, C(jc))
        rect(jx - 46, shelf_y - 126, 92, 22, C("22384f"))
        arc(jx - 18, shelf_y - 62, 11, 8, math.radians(15),
            math.radians(165), 5, C("9fc0dd"))
        arc(jx + 18, shelf_y - 62, 11, 8, math.radians(15),
            math.radians(165), 5, C("9fc0dd"))
    # bulb
    if show_bulb:
        rect(glow_cx - 20, 60, 40, 30, C("5a6b80"))
        ell_o(glow_cx, 128, 42, 46, C("ffe9a8"), 5)
        ellipse(glow_cx - 13, 112, 12, 18, (255, 252, 230))
    # floor shelf + cold mist
    rect(148, 884, 728, 14, C("33567e"))
    rect(148, 898, 728, 66, C("0a1a30"))
    for mx, mr in ((250, 150), (540, 200), (800, 140)):
        ellipse(mx, 946, mr, 26, C("16304e"))


def frame():
    # redraw crisp door frame border on top of scene edges
    for yy in range(24, 1000):
        if yy < 58 or yy > 965:
            hspan(yy, 24, 999, C("24466e"))
        else:
            hspan(yy, 24, 57, C("24466e"))
            hspan(yy, 966, 999, C("24466e"))
    rect(24, 24, 976, 8, C("4a739e"))


def save():
    raw = b"".join(b"\x00" + bytes(PX[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    out = os.environ.get("ENTRY_OUTPUT") or (
        sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "wb") as f:
            f.write(png)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "entry.png")
        with open(out, "wb") as f:
            f.write(png)
    return out


# ---- Variant B: the pickles' poker game -----------------------------------
def pickle(cx, cy, rx, ry, col="58b04c", dark="3f8a36"):
    ell_o(cx, cy, rx, ry, C(col), 8)
    ellipse(cx - rx * 0.38, cy - ry * 0.1, rx * 0.3, ry * 0.72, C("74c763"))
    for bx, by in ((-0.45, -0.62), (0.4, -0.45), (-0.2, 0.05), (0.5, 0.28),
                   (-0.5, 0.55), (0.15, 0.72)):
        ellipse(cx + bx * rx, cy + by * ry, 9, 12, C(dark))
    arc(cx, cy - ry + 6, rx * 0.55, 22, math.radians(200),
        math.radians(340), 13, C(dark))


def cards(cx, cy, ang=-10, suit="d63a3a"):
    for k, da in enumerate((-16, 0, 16)):
        a = math.radians(ang + da)
        ox, oy = (k - 1) * 34, abs(k - 1) * 8
        pts = []
        for dx, dy in ((-30, -44), (30, -44), (30, 44), (-30, 44)):
            pts.append((cx + ox + dx * math.cos(a) - dy * math.sin(a),
                        cy + oy + dx * math.sin(a) + dy * math.cos(a)))
        poly_o(pts, (250, 250, 246), 4)
        ellipse(cx + ox, cy + oy, 10, 12, C(suit))
        ellipse(cx + ox, cy + oy - 13, 7, 8, C(suit))


def chip_stack(cx, cy, col, n=5):
    for i in range(n):
        yy = cy - i * 13
        ellipse(cx, yy, 34, 13, INK)
        ellipse(cx, yy - 3, 34, 13, C(col))
        for dx in (-22, 0, 22):
            ellipse(cx + dx, yy - 3, 6, 5, (250, 250, 246))


def scene():
    fridge(glow_cx=512, glow_cy=330, glow_r=520, shelf_y=284, show_bulb=False)
    clock3(840, 200, 50)

    # hanging poker lamp + light cone
    line(512, 60, 512, 196, 10, INK)
    poly([(512, 640), (170, 780), (854, 780)], C("57502e"))
    poly([(512, 640), (300, 780), (724, 780)], C("6e6238"))
    poly_o([(408, 300), (616, 300), (560, 196), (464, 196)], C("1f6e4a"), 7)
    ellipse(512, 300, 104, 20, C("ffe9a8"))
    ell_o(512, 316, 30, 26, C("fff3c4"), 4)

    # back pickles (behind table)
    pickle(262, 500, 66, 158)                       # grinner, cards up
    eyes(262, 440, 30, 17, dx=6, dy=4)
    arc(262, 478, 30, 24, math.radians(15), math.radians(165), 9, INK)
    rect(240, 494, 44, 15, (250, 250, 246))         # toothy grin
    line(240, 501, 284, 501, 4, INK)
    arm(316, 540, 392, 486, C("58b04c"), 20)
    cards(424, 452, -8)

    pickle(762, 500, 66, 158)                       # cool one: visor+shades
    poly_o([(688, 420), (836, 420), (812, 376), (712, 376)], C("22406e"), 6)
    ellipse(762, 424, 86, 16, C("16283f"))
    rrect_o(700, 438, 56, 40, 14, INK, 4)
    rrect_o(768, 438, 56, 40, 14, INK, 4)
    line(756, 452, 768, 452, 10, INK)
    line(706, 448, 736, 470, 7, C("7fb0d8"))
    line(762, 512, 792, 506, 8, INK)                # smirk
    arm(706, 556, 640, 606, C("58b04c"), 20)
    cards(612, 624, 14, suit="22406e")

    # poker table
    shadow(512, 888, 392, 36)
    ellipse(512, 716, 392, 178, INK)
    ellipse(512, 704, 392, 178, C("6e4525"))
    ellipse(512, 694, 356, 152, C("1f7a4d"))
    ellipse(512, 694, 300, 118, C("23915c"))

    # community cards + pot
    for i, cx in enumerate((424, 512, 600)):
        rrect_o(cx - 38, 632, 76, 106, 10, (250, 250, 246), 5)
        if i == 1:
            ellipse(cx, 672, 15, 18, C("d63a3a"))
            ellipse(cx - 13, 656, 11, 11, C("d63a3a"))
            ellipse(cx + 13, 656, 11, 11, C("d63a3a"))
            poly([(cx - 20, 668), (cx + 20, 668), (cx, 700)], C("d63a3a"))
        elif i == 0:
            poly([(cx, 646), (cx + 20, 676), (cx, 706), (cx - 20, 676)],
                 C("22406e"))
        else:
            ellipse(cx, 660, 13, 13, INK)
            ellipse(cx - 15, 682, 13, 13, INK)
            ellipse(cx + 15, 682, 13, 13, INK)
            poly([(cx - 6, 690), (cx + 6, 690), (cx, 712)], INK)
    chip_stack(512, 800, "d63a3a", 6)
    chip_stack(448, 812, "3a7bd5", 4)
    chip_stack(578, 812, "f6c945", 5)
    for gx, gy in ((486, 838), (540, 844), (512, 856)):
        ell_o(gx, gy, 20, 15, C("f6c945"), 4)
    chip_stack(300, 724, "3a7bd5", 7)
    chip_stack(726, 724, "d63a3a", 3)
    chip_stack(660, 788, "7a4fd0", 6)
    chip_stack(366, 792, "f6c945", 2)

    # front-left pickle: sweating, terrible hand
    pickle(196, 764, 72, 172)
    eyes(196, 692, 32, 18, dx=7, dy=5)
    brow(146, 648, 182, 664)
    brow(246, 648, 210, 664)
    arc(196, 756, 24, 18, math.radians(200), math.radians(340), 8, INK)
    for sx, sy in ((118, 648), (282, 664), (104, 716)):
        poly_o([(sx, sy - 26), (sx + 15, sy + 8), (sx - 15, sy + 8)],
               C("7fd0f2"), 4)
        ellipse(sx, sy + 6, 14, 13, C("7fd0f2"))
    arm(258, 800, 336, 742, C("58b04c"), 20)
    cards(368, 712, 10, suit="22406e")

    # front-right pickle: all-in, shoving chips
    pickle(828, 764, 72, 172)
    eye(796, 692, 18, dx=-7, dy=4)
    arc(862, 692, 17, 13, math.radians(15), math.radians(165), 8, INK)
    brow(766, 650, 812, 640)
    arc(828, 730, 32, 26, math.radians(10), math.radians(170), 9, INK)
    rect(804, 742, 48, 15, (250, 250, 246))
    arm(762, 806, 672, 768, C("58b04c"), 21)
    arm(892, 812, 946, 724, C("58b04c"), 20)        # fist pump
    cards(700, 700, -18)

    # open pickle jar they escaped from, back-left on the shelf
    rrect_o(120, 150, 104, 134, 18, C("9fc6d8"), 6)
    rrect(132, 210, 80, 62, 12, C("4a7a5e"))
    pickle(172, 196, 30, 62)
    eyes(172, 172, 15, 9, dx=4, dy=3)
    ellipse(172, 198, 8, 10, INK)
    poly_o([(104, 148), (196, 118), (214, 146), (122, 176)], C("d63a3a"), 5)

    frame()


if __name__ == "__main__":
    scene()
    save()
