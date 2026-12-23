#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug — a make.fun entry.

The denial is immaculate: front paws pressed primly together, chin up,
eyes slid innocently away from the scene. The evidence is less so —
a glossy coffee spill, wet pawprints walking out of it, one brown
paw, and a tail whose tip is still looped through the handle of the
toppled mug. No caption; the tail is the confession.

Pure standard library. A small scanline rasteriser draws bold flat
shapes at 2x supersampling, box-downsamples to exactly 1024x1024,
and writes a PNG with a hand-rolled encoder (zlib + struct).
Deterministic: same bytes every run, no network, no inputs.
"""
import math, os, struct, zlib

SIZE, SS = 1024, 2
W = H = SIZE * SS
fb = bytearray(W * H * 3)

def blend(dst, src, a):
    return tuple(int(d + (s - d) * a) for d, s in zip(dst, src))

def span(y, x0, x1, col, alpha=1.0):
    if y < 0 or y >= H: return
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    if x1 < x0: return
    i = (y * W + x0) * 3
    if alpha >= 1.0:
        fb[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            j = (y * W + x) * 3
            fb[j:j+3] = bytes(blend(fb[j:j+3], col, alpha))

def rect(x, y, w, h, col, alpha=1.0):
    for yy in range(int(y*SS), int((y+h)*SS)):
        span(yy, x*SS, (x+w)*SS - 1, col, alpha)

def ellipse(cx, cy, rx, ry, col, alpha=1.0, rot=0.0):
    # axis-aligned fast path; rotated via polygon approximation
    if rot:
        pts = []
        for k in range(72):
            t = 2*math.pi*k/72
            ex, ey = rx*math.cos(t), ry*math.sin(t)
            pts.append((cx + ex*math.cos(rot) - ey*math.sin(rot),
                        cy + ex*math.sin(rot) + ey*math.cos(rot)))
        poly(pts, col, alpha); return
    for yy in range(int((cy-ry)*SS), int((cy+ry)*SS)+1):
        dy = (yy/SS - cy) / ry
        if abs(dy) > 1: continue
        dx = rx * math.sqrt(1 - dy*dy)
        span(yy, (cx-dx)*SS, (cx+dx)*SS, col, alpha)

def poly(pts, col, alpha=1.0):
    pts = [(x*SS, y*SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys))+1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            span(yy, a, b, col, alpha)

def thick_line(pts, width, col, alpha=1.0):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(2, int(math.hypot(x1-x0, y1-y0) * 2))
        for s in range(steps+1):
            t = s/steps
            ellipse(x0+(x1-x0)*t, y0+(y1-y0)*t, width/2, width/2, col, alpha)

def bezier(p0, p1, p2, p3, width, col, alpha=1.0):
    pts = []
    for s in range(61):
        t = s/60; u = 1-t
        pts.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    thick_line(pts, width, col, alpha)

def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=1.0):
    pts = [(cx+rx*math.cos(a0+(a1-a0)*s/60), cy+ry*math.sin(a0+(a1-a0)*s/60))
           for s in range(61)]
    thick_line(pts, width, col, alpha)

# palette — warm kitchen, teal accent against ginger cat
CREAM=(252,238,214); WALL=(247,222,182); TILE=(238,205,160)
FLOOR=(168,106,62); FLOOR_D=(146,88,50); RUG=(178,74,58); RUG_D=(150,56,46)
CAT=(244,150,44); CAT_D=(214,112,22); CAT_L=(252,182,92); CREAMF=(255,242,220)
PINK=(244,140,160); INK=(62,38,24); WHITE=(255,255,255)
TEAL=(24,128,138); TEAL_D=(16,96,108); TEAL_L=(84,178,184)
COFFEE=(74,38,18); COFFEE_L=(122,72,36); GOLD=(250,196,80)
GREEN=(62,150,92); LEAF=(74,140,84)

def draw():
    # wall gradient + floor
    for yy in range(H):
        t = yy / H
        col = blend(CREAM, WALL, min(1, t*1.6)) if t < 0.68 else FLOOR
        span(yy, 0, W-1, col)
    # subtle wall tiles
    for x in range(0, 1024, 128): rect(x, 0, 3, 690, TILE, 0.55)
    for y in range(0, 690, 128): rect(0, y, 1024, 3, TILE, 0.55)
    rect(0, 682, 1024, 14, (255,248,232))          # baseboard
    for y in (760, 850, 945): rect(0, y, 1024, 5, FLOOR_D, 0.7)
    for x in range(-200, 1200, 260):
        thick_line([(x, 696), (x-90, 1024)], 4, FLOOR_D, 0.45)
    # window light, upper left
    poly([(70,60),(360,60),(300,430),(70,430)], (255,252,238), 0.85)
    rect(70, 60, 290, 370, WHITE, 0)  # noop keep coords honest
    for x in (70, 208, 348): rect(x, 60, 12, 370, (196,150,104))
    rect(70, 60, 290, 12, (196,150,104)); rect(70, 418, 290, 12, (196,150,104))
    rect(70, 238, 290, 10, (196,150,104))
    ellipse(150, 150, 42, 42, GOLD, 0.9)            # sun
    poly([(360,80),(760,696),(430,696),(300,430)], (255,240,190), 0.20)  # sunbeam
    # crooked picture frame, upper right — collateral damage
    poly([(700,96),(934,140),(910,330),(676,286)], (120,74,44))
    poly([(722,122),(908,158),(890,304),(700,268)], (214,232,224))
    ellipse(805, 205, 52, 34, TEAL_L, 0.8, rot=0.18)   # abstract fish in frame
    poly([(852,190),(892,168),(888,226)], TEAL, 0.8)
    ellipse(782, 196, 6, 6, INK)
    # hanging plant
    thick_line([(952,0),(952,120)], 5, (120,90,60))
    ellipse(952, 150, 52, 34, (190,96,62))
    for dx, dy, r in [(-48,120,30),(-20,96,34),(18,92,36),(50,122,30),(0,128,38)]:
        ellipse(952+dx, dy, r, r*0.72, LEAF, 0.92, rot=dx/90)
    # rug
    ellipse(512, 872, 470, 128, RUG)
    ellipse(512, 872, 420, 106, RUG_D)
    ellipse(512, 872, 372, 88, RUG)
    ellipse(430, 900, 300, 52, (60,30,20), 0.20)    # soft shadows
    ellipse(760, 902, 210, 40, (60,30,20), 0.22)

    # ---------- coffee spill (under mug, reaching toward cat) ----------
    spill = [(520,900),(590,848),(720,828),(875,842),(955,892),(920,955),
             (790,982),(625,972),(530,945)]
    poly(spill, COFFEE)
    for cx, cy, rx, ry in [(560,920,62,30),(700,955,110,28),(880,925,80,34),(790,855,120,26)]:
        ellipse(cx, cy, rx, ry, COFFEE)
    poly([(600,888),(730,852),(875,862),(915,905),(815,945),(660,940),(585,918)], COFFEE_L, 0.75)
    ellipse(735, 872, 95, 20, (190,130,80), 0.55, rot=-0.08)   # gloss
    ellipse(850, 910, 46, 11, (210,160,105), 0.5, rot=0.15)
    for cx, cy, r in [(545,900,13),(560,940,9),(950,850,11),(972,900,8),(640,972,10)]:
        ellipse(cx, cy, r, r*0.62, COFFEE)
    # wet pawprints walking out of the spill toward the cat
    for cx, cy, s, rot in [(642,928,1.0,-0.5),(582,952,0.92,-0.4),(528,968,0.85,-0.3)]:
        ellipse(cx, cy, 17*s, 13*s, COFFEE, 0.9, rot=rot)
        for dx, dy in [(-18,-13),(-6,-19),(7,-19),(18,-12)]:
            ellipse(cx+dx*s, cy+dy*s, 6.5*s, 8*s, COFFEE, 0.9, rot=rot)

    # ---------- tail: behind body, tip looped through mug handle ----------
    bezier((520,830),(680,884),(760,760),(848,720), 44, CAT)
    for t in (0.55, 0.72, 0.88):  # tail stripes
        x = 540 + 280*t; y = 858 - 120*t*t
        thick_line([(x-8,y-20),(x+10,y+18)], 13, CAT_D, 0.85)

    # ---------- cat body, sitting primly ----------
    ellipse(392, 690, 205, 235, CAT)                       # torso
    ellipse(238, 812, 105, 118, CAT, rot=0.35)             # haunches
    ellipse(548, 812, 105, 118, CAT, rot=-0.35)
    ellipse(392, 724, 128, 178, CREAMF)                    # belly
    # front legs pressed together, paws side by side
    ellipse(352, 792, 42, 128, CAT_L)
    ellipse(434, 792, 42, 128, CAT_L)
    thick_line([(393,700),(393,880)], 6, CAT_D, 0.8)
    ellipse(350, 916, 56, 30, CREAMF)                      # paws
    ellipse(438, 916, 56, 30, CREAMF)
    ellipse(438, 916, 56, 30, COFFEE, 0.22)                # ...one is coffee-wet
    for x in (332, 356, 420, 444):
        thick_line([(x,900),(x,926)], 5, CAT_D, 0.7)
    ellipse(205, 922, 72, 30, CAT_L, rot=0.12)             # hind feet
    ellipse(582, 922, 72, 30, CAT_L, rot=-0.12)
    # chest stripes
    for y, wdt in [(600,64),(640,78)]:
        arc(392, y-30, wdt, 42, 0.35, math.pi-0.35, 12, CAT_D, 0.75)

    # ---------- head ----------
    poly([(252,300),(282,128),(398,238)], CAT)             # ears
    poly([(532,300),(502,128),(386,238)], CAT)
    poly([(282,272),(298,176),(362,238)], PINK)
    poly([(502,272),(486,176),(422,238)], PINK)
    ellipse(392, 392, 218, 192, CAT)
    ellipse(392, 392, 218, 192, CAT_L, 0.25)
    # forehead stripes
    for dx in (-72, -26, 26, 72):
        thick_line([(392+dx,214),(392+dx*0.82,282)], 15, CAT_D, 0.85)
    ellipse(392, 492, 128, 82, CREAMF)                     # muzzle
    ellipse(238, 452, 52, 30, PINK, 0.45, rot=0.2)         # blush
    ellipse(546, 452, 52, 30, PINK, 0.45, rot=-0.2)
    # huge eyes, slid hard away from the mug (to the left)
    for cx in (308, 476):
        ellipse(cx, 392, 62, 74, WHITE)
        ellipse(cx-34, 384, 32, 44, GREEN)                 # iris parked left
        ellipse(cx-38, 384, 16, 30, INK)
        ellipse(cx-48, 362, 10, 13, WHITE)
        ellipse(cx-14, 404, 5, 7, WHITE, 0.9)
        arc(cx, 392, 62, 74, math.pi*1.08, math.pi*1.92, 9, INK)  # upper lid line
    # raised innocent brows
    arc(308, 322, 52, 30, math.pi*1.15, math.pi*1.85, 10, CAT_D)
    arc(476, 322, 52, 30, math.pi*1.15, math.pi*1.85, 10, CAT_D)
    poly([(372,468),(412,468),(392,492)], PINK)            # nose
    thick_line([(362,512),(414,506)], 7, INK)              # flat deadpan mouth
    ellipse(432, 503, 8, 10, INK, 0.85)                    # the "o" of a whistle
    for sgn in (-1, 1):                                    # whiskers
        for dy, tilt in [(-16,-26),(2,-4),(20,20)]:
            thick_line([(392+sgn*92, 478+dy),(392+sgn*228, 478+dy+tilt)], 5, WHITE, 0.95)
    ellipse(560, 540, 8, 12, COFFEE, 0.85)                 # one stray droplet

    # ---------- toppled mug, foreground right ----------
    # handle first (tail tip threads through it)
    arc(884, 782, 58, 66, -1.45, 1.45, 32, TEAL_D)
    arc(884, 782, 58, 66, -1.45, 1.45, 19, TEAL)
    # body on its side, mouth facing viewer-left
    poly([(668,716),(884,688),(902,852),(690,884)], TEAL)
    poly([(668,716),(884,688),(890,742),(676,772)], TEAL_L, 0.75)
    ellipse(680, 800, 44, 86, TEAL_D, rot=0.06)            # rim
    ellipse(678, 800, 33, 72, COFFEE, rot=0.06)            # coffee inside
    ellipse(670, 762, 12, 26, COFFEE_L, 0.9, rot=0.1)
    # fish emblem on the mug
    ellipse(782, 812, 44, 25, GOLD, rot=-0.06)
    poly([(820,800),(852,782),(850,834)], GOLD)
    ellipse(758, 804, 6, 6, INK)
    for cx, cy in [(724,724),(856,716),(742,852)]:
        ellipse(cx, cy, 9, 9, WHITE, 0.65)
    # tail tip re-drawn over handle so the loop reads clearly
    bezier((828,722),(878,696),(928,724),(918,782), 36, CAT)
    thick_line([(892,706),(906,742)], 11, CAT_D, 0.9)
    ellipse(916, 788, 22, 19, CREAMF, rot=0.5)
    # rocking motion arcs + steam
    arc(800, 800, 150, 118, -0.7, 0.35, 8, WHITE, 0.55)
    arc(800, 800, 182, 142, -0.62, 0.28, 7, WHITE, 0.35)
    bezier((716,700),(680,636),(742,596),(706,528), 13, WHITE, 0.75)
    bezier((796,684),(766,622),(824,584),(792,516), 11, WHITE, 0.6)
    # foreground pawprints on the rug, walking away from the spill
    for cx, cy, sc in [(612,962,1.0),(548,978,0.9)]:
        ellipse(cx, cy, 16*sc, 12*sc, COFFEE, 0.92, rot=-0.35)
        for dx, dy in [(-17,-12),(-6,-18),(7,-18),(17,-11)]:
            ellipse(cx+dx*sc, cy+dy*sc, 6*sc, 7.5*sc, COFFEE, 0.92, rot=-0.35)

def png_bytes():
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y*SS+dy)*W + x*SS)*3
                for dx in range(SS):
                    i = base + dx*3
                    r += fb[i]; g += fb[i+1]; b += fb[i+2]
            n = SS*SS
            raw += bytes((r//n, g//n, b//n))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

def main():
    draw()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as f:
        f.write(png_bytes())

if __name__ == "__main__":
    main()
