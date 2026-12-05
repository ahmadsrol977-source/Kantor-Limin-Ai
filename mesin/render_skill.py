#!/usr/bin/env python3
"""ANK STUDIO - renderer skill Stickman dan Elegan.
Pakai: python3 render_skill.py <stickman|elegan> plan.json --audio suara.wav --out video.mp4 [--preview]
plan.json dibuat oleh produksi.mjs (naskah + waktu kata dari audio)."""
import argparse, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
_ac = Image.Image.alpha_composite
def _safe_ac(self, im, dest=(0, 0), source=(0, 0)):
    x, y = int(dest[0]), int(dest[1])
    if x < 0 or y < 0:
        dx, dy = max(0, -x), max(0, -y)
        if dx >= im.width or dy >= im.height:
            return
        im = im.crop((source[0] + dx, source[1] + dy, im.width, im.height))
        return _ac(self, im, (max(0, x), max(0, y)))
    return _ac(self, im, dest, source)
Image.Image.alpha_composite = _safe_ac

FPS = 30
LW, LH = 1080, 1920
YEL, WHITE = (255, 214, 10), (255, 255, 255)          # Elegan: hanya putih dan kuning
G_YEL, G_GREEN, G_GOLD = (245, 201, 69), (61, 220, 132), (214, 181, 109)  # Stickman: aksen hijau dan kuning
FONT_DIRS = [os.environ.get("FONT_DIR", ""), os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"),
             "/usr/share/fonts/truetype/google-fonts", "/usr/share/fonts/truetype/dejavu"]
_fc = {}


def font(name, size):
    k = (name, size)
    if k in _fc:
        return _fc[k]
    for d in FONT_DIRS:
        p = os.path.join(d, name) if d else ""
        if p and os.path.exists(p):
            try:
                _fc[k] = ImageFont.truetype(p, size)
                return _fc[k]
            except OSError:
                continue
    _fc[k] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    return _fc[k]


def ease(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def pop(t):  # membesar sedikit lalu mengendap
    t = min(1.0, max(0.0, t))
    return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def tl(d, s, f):
    return d.textlength(s, font=f)


# ---------------------------------------------------------------- gambar antialias
def ss(w, h, fn, k=2):
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), k)
    return im.resize((w, h), Image.LANCZOS)


def line(d, pts, w, col):
    d.line(pts, fill=col, width=int(w), joint="curve")
    r = w / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)


# ---------------------------------------------------------------- ikon garis tebal membulat
def make_icon(name, size, t, col, col2, sw):
    def fn(d, k):
        S = size * k
        u = S * 0.42
        cx = cy = S / 2
        w = sw * k
        P = lambda x, y: (cx + x * u, cy + y * u)
        L = lambda pts, c=col, ww=w: line(d, [P(*p) for p in pts], ww, c)

        def circ(x, y, r, c=col, fill=None, ww=w):
            a, b = P(x - r, y - r), P(x + r, y + r)
            d.ellipse((*a, *b), outline=c, width=int(ww), fill=fill)

        def poly(pts, c=col, fill=None, ww=w):
            q = [P(*p) for p in pts]
            if fill:
                d.polygon(q, fill=fill)
            line(d, q + [q[0]], ww, c)

        if name == "pancing":
            sw_ = math.sin(t * 3) * 0.1
            L([(-0.9, 0.9), (0.55, -0.8)])
            L([(0.55, -0.8), (0.75 + sw_, 0.05)], col2, w * 0.6)
            circ(0.75 + sw_, 0.18, 0.12, col2)
        elif name == "rumah":
            poly([(-0.8, -0.05), (0, -0.85), (0.8, -0.05)])
            L([(-0.6, -0.05), (-0.6, 0.8), (0.6, 0.8), (0.6, -0.05)])
            L([(-0.14, 0.8), (-0.14, 0.3), (0.2, 0.3), (0.2, 0.8)], col2)
        elif name == "hati":
            s = 1 + 0.07 * math.sin(t * 6)
            pts = []
            for i in range(41):
                a = i / 40 * 2 * math.pi
                x = 16 * math.sin(a) ** 3
                y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
                pts.append((x / 19 * s, y / 19 * s - 0.05))
            poly(pts, col2, fill=None)
        elif name == "buku":
            poly([(-0.85, -0.6), (0, -0.4), (0.85, -0.6), (0.85, 0.65), (0, 0.85), (-0.85, 0.65)])
            L([(0, -0.4), (0, 0.85)], col2)
            L([(-0.5, -0.15), (-0.2, -0.08)], col2, w * 0.6)
            L([(0.5, -0.15), (0.2, -0.08)], col2, w * 0.6)
        elif name == "jam":
            circ(0, 0, 0.8)
            a = t * 2
            L([(0, 0), (0.45 * math.sin(a), -0.45 * math.cos(a))], col2)
            L([(0, 0), (0.28 * math.sin(a / 12), -0.28 * math.cos(a / 12))], col2)
            L([(-0.2, -0.95), (0.2, -0.95)])
        elif name == "uang":
            circ(0, 0, 0.8, col)
            circ(0, 0, 0.55, col2, ww=w * 0.5)
            L([(0, -0.3), (0, 0.3)], col2, w * 0.7)
            L([(-0.18, -0.15), (0.18, -0.15)], col2, w * 0.5)
        elif name == "centang":
            circ(0, 0, 0.85, col2)
            L([(-0.4, 0.02), (-0.1, 0.32), (0.45, -0.3)], col, w * 1.15)
        elif name == "silang":
            circ(0, 0, 0.85, col2)
            L([(-0.35, -0.35), (0.35, 0.35)], col, w * 1.1)
            L([(0.35, -0.35), (-0.35, 0.35)], col, w * 1.1)
        elif name == "lampu":
            g = 0.5 + 0.5 * math.sin(t * 4)
            circ(0, -0.2, 0.55, col)
            L([(-0.22, 0.4), (-0.22, 0.65), (0.22, 0.65), (0.22, 0.4)], col2)
            L([(-0.15, 0.85), (0.15, 0.85)], col2)
            for a in (-60, -30, 0, 30, 60):
                r1, r2 = 0.8, 0.8 + 0.12 + 0.1 * g
                s_, c_ = math.sin(math.radians(a)), -math.cos(math.radians(a))
                L([(s_ * r1, -0.2 + c_ * r1), (s_ * r2, -0.2 + c_ * r2)], col2, w * 0.6)
        elif name == "matahari":
            circ(0, 0, 0.38, col)
            for i in range(8):
                a = i / 8 * 2 * math.pi + t * 0.8
                L([(0.58 * math.cos(a), 0.58 * math.sin(a)), (0.88 * math.cos(a), 0.88 * math.sin(a))], col2, w * 0.8)
        elif name == "bulan":
            pts = []
            for i in range(0, 41):
                a = math.radians(-60 + i * 6.5)
                pts.append((0.7 * math.cos(a) + 0.05, 0.7 * math.sin(a)))
            L(pts)
            pts2 = [(0.38 * math.cos(math.radians(-70 + i * 7)) + 0.3, 0.55 * math.sin(math.radians(-70 + i * 7))) for i in range(0, 21)]
            L(pts2, col)
            circ(0.55, -0.55, 0.05, col2, fill=col2, ww=w * 0.3)
        elif name == "hp":
            poly([(-0.45, -0.85), (0.45, -0.85), (0.45, 0.85), (-0.45, 0.85)])
            L([(-0.12, 0.68), (0.12, 0.68)], col2)
            L([(-0.25, -0.35), (0.25, -0.35)], col2, w * 0.6)
            L([(-0.25, -0.05), (0.15, -0.05)], col2, w * 0.6)
        elif name == "panah":
            m = 0.06 * math.sin(t * 5)
            L([(-0.85, 0 + m), (0.8, 0 + m)])
            L([(0.35, -0.45 + m), (0.85, 0 + m), (0.35, 0.45 + m)])
        elif name == "bintang":
            pts = []
            for i in range(10):
                r = 0.85 if i % 2 == 0 else 0.36
                a = -math.pi / 2 + i * math.pi / 5 + t * 0.4
                pts.append((r * math.cos(a), r * math.sin(a)))
            poly(pts, col, fill=None)
        elif name == "tanya":
            pts = [(0.45 * math.cos(math.radians(a)), -0.35 + 0.45 * math.sin(math.radians(a))) for a in range(180, 406, 15)]
            pts += [(0.0, 0.2), (0.0, 0.42)]
            L(pts)
            circ(0, 0.78, 0.06, col2, fill=col2)
        elif name == "timbangan":
            tilt = 0.12 * math.sin(t * 2)
            L([(0, -0.8), (0, 0.8)])
            L([(-0.9, -0.5 + tilt), (0.9, -0.5 - tilt)])
            for sx, yy in ((-0.9, -0.5 + tilt), (0.9, -0.5 - tilt)):
                L([(sx, yy), (sx - 0.3, yy + 0.55)], col2, w * 0.5)
                L([(sx, yy), (sx + 0.3, yy + 0.55)], col2, w * 0.5)
                L([(sx - 0.34, yy + 0.58), (sx + 0.34, yy + 0.58)], col2)
            L([(-0.4, 0.85), (0.4, 0.85)])
        elif name == "tetes":
            pts = [(0, -0.85), (0.5, 0.0)] + [(0.55 * math.cos(math.radians(a)), 0.3 + 0.55 * math.sin(math.radians(a))) for a in range(0, 181, 15)] + [(-0.5, 0.0), (0, -0.85)]
            L(pts, col2)
        elif name == "kunci":
            circ(-0.45, -0.1, 0.38, col)
            L([(-0.07, -0.1), (0.85, -0.1)], col2)
            L([(0.55, -0.1), (0.55, 0.25)], col2)
            L([(0.8, -0.1), (0.8, 0.2)], col2)
        elif name == "api":
            pts = [(0, -0.9), (0.45, -0.3), (0.6, 0.25), (0.35, 0.75), (-0.35, 0.75), (-0.6, 0.25), (-0.4, -0.2), (-0.15, -0.35), (0, -0.9)]
            L(pts, col2)
            L([(0, 0.15), (0.22, 0.45), (0, 0.7), (-0.22, 0.45), (0, 0.15)], col, w * 0.6)
        elif name == "segitiga":
            poly([(0, -0.85), (0.9, 0.7), (-0.9, 0.7)])
            L([(0, -0.25), (0, 0.3)], col2, w * 1.1)
            circ(0, 0.52, 0.04, col2, fill=col2, ww=w * 0.3)
        elif name == "ulang":
            for sgn in (1, -1):
                pts = [(0.6 * math.cos(math.radians(a)) * sgn, 0.6 * math.sin(math.radians(a)) * sgn) for a in range(-20, 140, 12)]
                L(pts, col)
                e = pts[-1]
                L([(e[0], e[1]), (e[0] + sgn * 0.0, e[1] - sgn * 0.3)], col, w)
        elif name == "dadu":
            poly([(-0.75, -0.75), (0.75, -0.75), (0.75, 0.75), (-0.75, 0.75)])
            for px, py in ((-0.35, -0.35), (0.35, -0.35), (0, 0), (-0.35, 0.35), (0.35, 0.35)):
                circ(px, py, 0.07, col2, fill=col2, ww=w * 0.3)
        elif name == "perisai":
            poly([(-0.7, -0.75), (0.7, -0.75), (0.7, 0.1), (0, 0.9), (-0.7, 0.1)])
            L([(-0.1, -0.5), (0.15, -0.15), (-0.1, 0.2), (0.1, 0.55)], col2, w * 0.6)
        elif name == "centang_kotak":
            poly([(-0.9, -0.6), (0.9, -0.6), (0.9, 0.6), (-0.9, 0.6)])
            L([(-0.4, 0.0), (-0.1, 0.3), (0.45, -0.3)], col2, w * 1.2)
        elif name == "grafik_naik":
            L([(-0.85, -0.8), (-0.85, 0.8), (0.85, 0.8)])
            L([(-0.6, 0.5), (-0.15, 0.1), (0.15, 0.3), (0.75, -0.5)], col2)
            L([(0.45, -0.5), (0.75, -0.5), (0.75, -0.2)], col2)
        elif name == "grafik_turun":
            L([(-0.85, -0.8), (-0.85, 0.8), (0.85, 0.8)])
            L([(-0.6, -0.5), (-0.15, -0.1), (0.15, -0.3), (0.75, 0.5)], col2)
            L([(0.45, 0.5), (0.75, 0.5), (0.75, 0.2)], col2)
        elif name == "gembok":
            poly([(-0.55, -0.05), (0.55, -0.05), (0.55, 0.8), (-0.55, 0.8)])
            arc = [(0.35 * math.cos(math.radians(a)), -0.4 - 0.35 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
            L([(0.35, -0.05)] + arc + [(-0.35, -0.05)], col2)
            circ(0, 0.3, 0.09, col2, fill=col2, ww=w * 0.3)
        elif name == "kalender":
            poly([(-0.8, -0.6), (0.8, -0.6), (0.8, 0.8), (-0.8, 0.8)])
            L([(-0.8, -0.2), (0.8, -0.2)])
            L([(-0.4, -0.85), (-0.4, -0.45)], col2)
            L([(0.4, -0.85), (0.4, -0.45)], col2)
            for px_, py_ in ((-0.4, 0.15), (0.0, 0.15), (0.4, 0.15), (-0.4, 0.5), (0.0, 0.5)):
                circ(px_, py_, 0.06, col2, fill=col2, ww=w * 0.3)
        elif name == "kopi":
            poly([(-0.6, -0.1), (0.5, -0.1), (0.4, 0.75), (-0.5, 0.75)])
            L([(0.5, 0.05), (0.8, 0.1), (0.8, 0.4), (0.45, 0.45)], col2)
            for k_ in (-0.25, 0.1):
                m_ = 0.08 * math.sin(t * 3 + k_ * 5)
                L([(k_, -0.3), (k_ + 0.08 + m_, -0.5), (k_ - 0.04, -0.7)], col2, w * 0.6)
        elif name == "roket":
            poly([(0, -0.9), (0.3, -0.3), (0.3, 0.4), (-0.3, 0.4), (-0.3, -0.3)])
            L([(0.3, 0.05), (0.62, 0.5), (0.3, 0.4)], col2)
            L([(-0.3, 0.05), (-0.62, 0.5), (-0.3, 0.4)], col2)
            circ(0, -0.25, 0.12, col2)
            fl = 0.9 + 0.12 * math.sin(t * 14)
            L([(-0.15, 0.5), (0, fl), (0.15, 0.5)], col2, w * 0.7)
        elif name == "pohon":
            L([(0, 0.85), (0, 0.15)])
            circ(0, -0.3, 0.55)
            L([(0, 0.5), (0.3, 0.28)], col2, w * 0.7)
            L([(0, 0.35), (-0.28, 0.15)], col2, w * 0.7)
        elif name == "petir":
            poly([(0.2, -0.9), (-0.4, 0.1), (0.0, 0.1), (-0.2, 0.9), (0.5, -0.2), (0.05, -0.2)], col2)
        elif name == "jempol":
            poly([(-0.8, -0.1), (-0.45, -0.1), (-0.45, 0.75), (-0.8, 0.75)])
            poly([(-0.45, -0.05), (-0.1, -0.35), (0.0, -0.85), (0.25, -0.85), (0.25, -0.3), (0.78, -0.3), (0.7, 0.55), (-0.45, 0.75)], col2)
        elif name == "bendera":
            L([(-0.5, 0.9), (-0.5, -0.85)])
            poly([(-0.5, -0.85), (0.7, -0.5 + 0.06 * math.sin(t * 5)), (-0.5, -0.1)], col2)
        elif name == "chat":
            poly([(-0.8, -0.6), (0.8, -0.6), (0.8, 0.3), (-0.1, 0.3), (-0.5, 0.75), (-0.45, 0.3), (-0.8, 0.3)])
            for px_ in (-0.35, 0, 0.35):
                circ(px_, -0.15, 0.06, col2, fill=col2, ww=w * 0.3)
        elif name == "mata":
            xs_ = [i / 12 * 1.7 - 0.85 for i in range(13)]
            L([(x_, -0.5 * (1 - (x_ / 0.85) ** 2)) for x_ in xs_] + [(x_, 0.5 * (1 - (x_ / 0.85) ** 2)) for x_ in reversed(xs_)], col)
            circ(0, 0, 0.26, col2)
            circ(0 + 0.05 * math.sin(t * 2), 0, 0.09, col2, fill=col2, ww=w * 0.3)
        elif name == "mobil":
            poly([(-0.9, 0.3), (-0.9, -0.05), (-0.5, -0.1), (-0.3, -0.5), (0.35, -0.5), (0.6, -0.1), (0.9, 0.0), (0.9, 0.3)])
            circ(-0.5, 0.35, 0.2, col2)
            circ(0.5, 0.35, 0.2, col2)
        elif name == "mic":
            poly([(-0.28, -0.8), (0.28, -0.8), (0.28, 0.0), (-0.28, 0.0)])
            arc = [(0.5 * math.cos(math.radians(a)), -0.05 + 0.5 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
            L(arc, col2)
            L([(0, 0.45), (0, 0.85)], col2)
            L([(-0.3, 0.85), (0.3, 0.85)], col2)
        elif name == "orang":
            circ(0, -0.4, 0.3)
            L([(-0.75, 0.85), (-0.7, 0.45)] + [(0.7 * math.cos(math.radians(a)), 0.45 - 0.5 * math.sin(math.radians(a))) for a in range(180, -1, -15)] + [(0.75, 0.85)], col2)
        elif name == "hati_patah":
            L([(0, -0.35), (-0.45, -0.75), (-0.85, -0.3), (0, 0.8), (0.85, -0.3), (0.45, -0.75), (0, -0.35)])
            L([(0.0, -0.35), (-0.15, 0.0), (0.12, 0.2), (-0.05, 0.55)], col2, w * 0.7)
        else:  # "tanya" cadangan: lingkaran
            circ(0, 0, 0.8)
    return ss(size, size, fn)


ICONS = ["grafik_naik", "grafik_turun", "gembok", "kalender", "kopi", "roket", "pohon", "petir", "jempol", "bendera", "chat", "mata", "mobil", "mic", "orang", "hati_patah", "segitiga", "ulang", "dadu", "perisai", "centang_kotak", "pancing", "rumah", "hati", "buku", "jam", "uang", "centang", "silang", "lampu", "matahari", "bulan", "hp", "panah", "bintang", "tanya", "timbangan", "tetes", "kunci", "api"]

# ---------------------------------------------------------------- stickman
POSES = {  # sudut segmen (derajat dari bawah, positif = keluar badan): (lengan atas, lengan bawah)
    "diam": dict(la=(14, 8), ra=(14, 8), mouth="smile"),
    "tunjuk": dict(la=(14, 8), ra=(100, 98), mouth="smile"),
    "angkat": dict(la=(150, 172), ra=(150, 172), mouth="open"),
    "senang": dict(la=(125, 150), ra=(125, 150), mouth="open"),
    "kaget": dict(la=(95, 60), ra=(95, 60), mouth="o"),
    "pikir": dict(la=(14, 8), ra=(40, -150), mouth="flat"),
    "sedih": dict(la=(8, 4), ra=(8, 4), mouth="frown", down=True),
    "lari": dict(la=(60, 30), ra=(-40, -10), mouth="open", run=True),
    "jelaskan": dict(la=(14, 8), ra=(70, 120), mouth="open"),
    "jalan": dict(la=(28, 14), ra=(-28, -14), mouth="smile", run=True, amp=0.55),
    "lompat": dict(la=(140, 165), ra=(140, 165), mouth="open", jump=True),
}


def stickman(size, t, pose, col, sw, face_col=None, acc=None, flip=False):
    p = POSES.get(pose, POSES["diam"])
    acc = acc or []
    amp = p.get("amp", 1.0)

    def fn(d, k):
        S = size * k
        u = S / 2.9
        cx, cy = S / 2, S * 0.5
        w = sw * k
        # Gerak idle yang terlihat: napas, perpindahan berat badan, dan gestur tangan.
        # Ini menjaga tokoh tetap hidup meski sedang berpikir atau berbicara.
        bob = 0.038 * math.sin(t * 3.0)
        run = p.get("run")
        sway = math.sin(t * (9 if amp >= 1 else 6.5)) if run else math.sin(t * 2.2) * 0.65
        if p.get('jump'):
            bob = -0.22 * abs(math.sin(t * 4))
        hx, hy = (0.06 if p.get("down") else 0), (-1.08 + bob + (0.05 if p.get("down") else 0))
        P = lambda x, y: (cx + x * u, cy + y * u)
        sh, hip = (0, -0.7 + bob), (0, 0.18)
        line(d, [P(*sh), P(*hip)], w, col)
        r = 0.34
        a_, b_ = P(hx - r, hy - r), P(hx + r, hy + r)
        d.ellipse((*a_, *b_), outline=col, width=int(w), fill=None)
        ec = face_col or col
        for ex in (-0.12, 0.12):
            er = 0.045 if p["mouth"] != "o" else 0.06
            e1, e2 = P(hx + ex - er, hy - 0.06 - er), P(hx + ex + er, hy - 0.06 + er)
            d.ellipse((*e1, *e2), fill=ec)
        m = p["mouth"]
        if m in ("smile", "open"):
            pts = [P(hx + 0.15 * math.cos(math.radians(a)), hy + 0.06 + 0.12 * math.sin(math.radians(a))) for a in range(20, 161, 10)]
            line(d, pts, w * 0.55, ec)
        elif m == "frown":
            pts = [P(hx + 0.14 * math.cos(math.radians(a)), hy + 0.2 - 0.1 * math.sin(math.radians(a))) for a in range(200, 341, 10)]
            line(d, pts, w * 0.55, ec)
        elif m == "o":
            q1, q2 = P(hx - 0.05, hy + 0.08), P(hx + 0.05, hy + 0.2)
            d.ellipse((*q1, *q2), outline=ec, width=int(w * 0.5))
        else:
            line(d, [P(hx - 0.1, hy + 0.14), P(hx + 0.1, hy + 0.14)], w * 0.55, ec)

        # aksesori (tokoh jadi lebih beragam)
        if "topi" in acc:
            pts = [P(hx + 0.38 * math.cos(math.radians(a)), hy - 0.24 - 0.30 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
            d.polygon(pts, fill=col)
            line(d, [P(hx - 0.5, hy - 0.24), P(hx + 0.5, hy - 0.24)], w * 0.9, col)
        if "rambut" in acc:
            for ox in (-0.18, 0.0, 0.18):
                line(d, [P(hx + ox, hy - 0.34), P(hx + ox * 1.6, hy - 0.52)], w * 0.7, col)
        if "kacamata" in acc:
            for ex in (-0.12, 0.12):
                c1, c2 = P(hx + ex - 0.1, hy - 0.06 - 0.1), P(hx + ex + 0.1, hy - 0.06 + 0.1)
                d.ellipse((*c1, *c2), outline=col, width=int(w * 0.45))
            line(d, [P(hx - 0.02, hy - 0.06), P(hx + 0.02, hy - 0.06)], w * 0.4, col)
        if "dasi" in acc:
            d.polygon([P(0, sh[1] + 0.02), P(0.07, sh[1] + 0.14), P(0, sh[1] + 0.5), P(-0.07, sh[1] + 0.14)], fill=ec)
        if "tas" in acc:
            q1, q2 = P(0.1, sh[1] + 0.1), P(0.36, sh[1] + 0.62)
            d.rounded_rectangle((*q1, *q2), int(0.06 * u), outline=col, width=int(w * 0.8))

        def limb(root, ang, ln, side):
            dx = math.sin(math.radians(ang)) * side
            dy = math.cos(math.radians(ang))
            return (root[0] + dx * ln, root[1] + dy * ln)

        for side, key in ((-1, "la"), (1, "ra")):
            a1, a2 = p[key]
            if run:
                a1 += sway * 35 * side * -1 * amp
                a2 += sway * 20 * side * -1 * amp
            else:
                # Gestur kecil berulang agar pose diam tidak terasa seperti gambar beku.
                a1 += sway * 15 * side
                a2 += math.sin(t * 2.0 + side * 1.4) * 10
            sp = (side * 0.0, sh[1] + 0.06)
            el = limb(sp, a1, 0.42, side)
            ha = limb(el, a2, 0.42, side)
            line(d, [P(*sp), P(*el), P(*ha)], w, col)
        # Siklus langkah yang lebih terbaca: lutut bergantian menekuk,
        # kaki mengayun berlawanan dengan tangan, dan badan naik-turun.
        for side in (-1, 1):
            phase = t * (10.5 if pose == "lari" else 7.0) + (0 if side == -1 else math.pi)
            stride = math.sin(phase) if run else 0.0
            lift = max(0.0, math.cos(phase)) * (0.18 if pose == "lari" else 0.11) if run else 0.0
            a1 = 8 + (stride * 38 * side * amp if run else math.sin(t * 1.7 + (0 if side == -1 else math.pi)) * 4)
            kn = limb(hip, a1, 0.5, side)
            ft = limb(kn, a1 * 0.42 + 3, 0.5, side)
            ft = (ft[0] + stride * 0.13, ft[1] - lift)
            line(d, [P(*hip), P(*kn), P(*ft)], w, col)

    im = ss(size, size, fn)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


# ---------------------------------------------------------------- umum
_fv = {}
_card = {}
GOLD_N, GOLD_C = (227, 192, 113), (183, 115, 46)


def card_img(w, h, r=30):
    k = (w, h, r)
    if k in _card:
        return _card[k]
    from PIL import ImageFilter
    pad = 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 14, pad + w, pad + h + 14), r, fill=(40, 30, 20, 75))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=(255, 252, 244, 255))
    _card[k] = im
    return im


def fontv(file, size, var):
    k = (file, size, var)
    if k in _fv:
        return _fv[k]
    for d in FONT_DIRS:
        p = os.path.join(d, file) if d else ""
        if p and os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
            except OSError:
                continue
            try:
                f.set_variation_by_name(var)
            except Exception:
                pass
            _fv[k] = f
            return f
    for fb in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"):
        if os.path.exists(fb):
            _fv[k] = ImageFont.truetype(fb, size)
            return _fv[k]
    _fv[k] = font("x", size)
    return _fv[k]


SERIF = lambda s, v="Regular": fontv("Lora-Variable.ttf", s, v)
SERIF_I = lambda s, v="Bold Italic": fontv("Lora-Italic-Variable.ttf", s, v)
POP = lambda s: font("Poppins-Bold.ttf", s)
D0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))


def clean(w):
    return w.strip(".,!?;:\"'()").lower()


def fade(im, a):
    if a >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, a))))
    return im


def spaced(d, text, cx, cy, f, fill, gap=6):
    wd = sum(tl(d, c, f) + gap for c in text) - gap
    x = cx - wd / 2
    for c in text:
        d.text((x, cy), c, font=f, fill=fill, anchor="lm")
        x += tl(d, c, f) + gap


def wrapl(items, fn_of, maxw, sp):
    lines, cur, cw = [], [], 0
    for it in items:
        wd = it["wd"]
        nw = cw + (sp if cur else 0) + wd
        if nw > maxw and cur:
            lines.append((cur, cw))
            cur, cw = [it], wd
        else:
            cur.append(it)
            cw = nw
    if cur:
        lines.append((cur, cw))
    return lines


# ---------------------------------------------------------------- subtitle (dipakai kedua skill)
def subtitle(frame, K, t, st):
    cur = None
    for i, k in enumerate(K):
        if k["start"] - 0.05 <= t:
            cur = i
    if cur is None:
        return
    k = K[cur]
    if t > k["end"] + 0.45:
        return
    words = k.get("kata") or []
    if not words:
        return
    icmap = {clean(a["kata"]): a["ikon"] for a in k.get("ikon", [])} if st["stick"] else {}
    kunci = {clean(x) for x in k.get("kunci", [])}
    items = [dict(w=w["w"], c=clean(w["w"]), ic=icmap.get(clean(w["w"])), em=clean(w["w"]) in kunci, st=w["start"]) for w in words]
    ai = max([i for i, w in enumerate(words) if w["start"] <= t] or [0])
    ch, c = [], []
    for i, it in enumerate(items):
        c.append(i)
        if len(c) >= st["maxw"] or it["w"][-1:] in ".,!?;:":
            ch.append(c)
            c = []
    if c:
        ch.append(c)
    matched = [g for g in ch if ai in g]
    idxs = matched[0] if matched else ch[-1]
    fs = st["fs"]
    fn, fe = st["font"](fs), st["emph"](fs)
    sp = tl(D0, " ", fn)
    sel = [items[i] for i in idxs]
    for it in sel:
        it["wd"] = fs * 1.2 if it["ic"] else tl(D0, it["w"], fe if (it["em"] and st["emph_font"]) else fn)
    lines = wrapl(sel, None, LW * 0.84, sp)
    lh = fs * 1.3
    H = int(len(lines) * lh + 60)
    lay = Image.new("RGBA", (LW, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y0 = H / 2 - (len(lines) - 1) * lh / 2
    for li, (row, rw) in enumerate(lines):
        x = LW / 2 - rw / 2
        y = y0 + li * lh
        for it in row:
            if st["stick"]:
                a = min(1.0, max(0.0, (t - it["st"]) / 0.18)) if t >= it["st"] else 0.0
            else:
                a = 0.35 + 0.65 * ease((t - it["st"] + 0.05) / 0.2)
            if a > 0:
                col = st["em_col"] if it["em"] else st["col"]
                fill = (*col, int(255 * a))
                if it["ic"]:
                    s2 = int(fs * 1.2)
                    ic = fade(make_icon(it["ic"], s2, t, st["em_col"], st["col"], 6), a)
                    lay.alpha_composite(ic, (int(x), int(y - s2 / 2)))
                else:
                    d.text((x, y), it["w"], font=fe if (it["em"] and st["emph_font"]) else fn, fill=fill, anchor="lm")
                    if it["em"] and st["underline"]:
                        d.line((x, y + fs * 0.62, x + it["wd"], y + fs * 0.62), fill=(*st["em_col"], int(255 * a)), width=5)
            x += it["wd"] + sp
    frame.alpha_composite(lay, (0, int(st["cy"] - H / 2)))


# ---------------------------------------------------------------- latar
STICK_BG = {
    "hijau": ((11, 42, 32), (19, 78, 58), False),
    "hitam": ((14, 20, 32), (26, 36, 56), False),
    "ungu": ((55, 38, 100), (62, 44, 110), False),
    "merah": ((74, 31, 26), (104, 46, 38), False),
    "krem": ((244, 241, 232), (230, 223, 204), True),
    "biru": ((18, 32, 70), (52, 40, 110), False),
}
_bg = {}


def grad(top, bot, w=LW, h=LH, glow=None):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a, b = np.array(top, np.float32)[None, None, :], np.array(bot, np.float32)[None, None, :]
    img = np.repeat(a + (b - a) * y, w, axis=1)
    if glow:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w * 0.5) / (w * 0.85)) ** 2 + ((yy - h * 0.4) / (h * 0.5)) ** 2)
        g = np.clip(1 - r, 0, 1)[:, :, None] ** 2 * glow[1]
        img = img + (np.array(glow[0], np.float32) - img) * g
    return np.clip(img, 0, 255).astype(np.uint8)


def bg_get(kind):
    if kind in _bg:
        return _bg[kind]
    rng = np.random.RandomState(7)
    if kind in STICK_BG:
        a, b, light = STICK_BG[kind]
        im = Image.fromarray(grad(a, b, glow=((255, 255, 255), 0.0 if light else 0.10)), "RGB").convert("RGBA")
    elif kind == "malam":
        im = Image.fromarray(grad((14, 24, 50), (28, 42, 80), glow=((60, 80, 130), 0.35)), "RGB").convert("RGBA")
        d = ImageDraw.Draw(im)
        for _ in range(110):
            x, y, r = rng.randint(0, LW), rng.randint(0, LH), rng.choice([1, 1, 2, 2, 3])
            c = int(rng.randint(140, 235))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, min(255, c + 15), 255))
    elif kind == "krem":
        im = Image.fromarray(grad((240, 234, 221), (226, 217, 198), glow=((250, 246, 236), 0.5)), "RGB").convert("RGBA")
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(16):
            x, y, r = rng.randint(0, LW), rng.randint(0, LH), rng.randint(60, 170)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 190, 130, 34))
        from PIL import ImageFilter
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))
    else:  # senja
        im = Image.fromarray(grad((236, 168, 112), (248, 214, 160)), "RGB").convert("RGBA")
        d = ImageDraw.Draw(im)
        d.ellipse((LW * 0.5 - 90, LH * 0.58 - 90, LW * 0.5 + 90, LH * 0.58 + 90), fill=(255, 228, 165, 255))
        d.polygon([(0, LH), (0, LH * 0.66), (LW * 0.22, LH * 0.62), (LW * 0.5, LH * 0.68), (LW * 0.8, LH * 0.61), (LW, LH * 0.65), (LW, LH)], fill=(82, 64, 98, 255))
        d.polygon([(LW * 0.44, LH * 0.675), (LW * 0.56, LH * 0.675), (LW * 0.9, LH), (LW * 0.1, LH)], fill=(228, 150, 100, 255))
        d.rectangle((0, LH * 0.80, LW, LH), fill=(60, 46, 76, 255))
    _bg[kind] = im
    return im


def rays(w, t, col, alpha=0.08):
    im = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, n = w / 2, 18
    for i in range(n):
        a0 = (i / n) * 2 * math.pi + t * 0.25
        a1 = a0 + math.pi / n
        d.polygon([(c, c), (c + c * math.cos(a0), c + c * math.sin(a0)), (c + c * math.cos(a1), c + c * math.sin(a1))], fill=(*col, int(255 * alpha)))
    return im


# ---------------------------------------------------------------- STICKMAN
PILL = {"DULU": ("putih", -3), "SEKARANG": ("kuning", 3), "NANTI": ("koral", 2)}
PILL_COL = {"putih": ((255, 255, 255), (16, 20, 35)), "kuning": ((245, 201, 69), (16, 20, 35)), "koral": ((232, 90, 70), (255, 255, 255)),
            "hijau": ((19, 78, 58), (245, 201, 69))}


def pill(frame, text, cx, cy, u, light, idx=0):
    sty, ang = PILL.get(text.upper(), (["hijau", "putih", "koral", "kuning"][(sum(map(ord, text)) + idx) % 4], [-4, 3, 4, -3][idx % 4]))
    if light and sty == "putih":
        sty = "hijau"
    bgc, fgc = PILL_COL[sty]
    f = POP(46)
    w = int(tl(D0, text.upper(), f)) + 70
    im = Image.new("RGBA", (w + 30, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((15, 25, w + 15, 105), 24, fill=(*bgc, 255))
    d.text(((w + 30) / 2, 65), text.upper(), font=f, fill=(*fgc, 255), anchor="mm")
    sc = pop(u / 0.3)
    im = im.resize((max(4, int(im.width * sc)), max(4, int(im.height * sc))), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC)
    frame.alpha_composite(fade(im, ease(u / 0.15)), (int(cx - im.width / 2), int(cy - im.height / 2)))


def forbidden(size, col=(232, 90, 70), sw=14):
    def fn(d, k):
        S = size * k
        w = sw * k
        d.ellipse((w, w, S - w, S - w), outline=col, width=int(w))
        line(d, [(S * 0.22, S * 0.22), (S * 0.78, S * 0.78)], w, col)
    return ss(size, size, fn)


# ---------------------------------------------------------------- STICKMAN v2: adegan bervariasi
FEET = 0.907  # posisi telapak kaki di kanvas stickman (pecahan tinggi)
_glow = None


def pal(light):
    return ((19, 78, 58), (184, 134, 11), (19, 78, 58)) if light else (WHITE, G_YEL, G_GREEN)


def add_glow(frame, t, light):
    """satu cahaya lembut yang bergeser pelan (latar tetap bersih, tapi hidup)."""
    global _glow
    if light:
        return
    if _glow is None:
        n = 900
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        r = np.sqrt(((xx - n / 2) / (n / 2)) ** 2 + ((yy - n / 2) / (n / 2)) ** 2)
        arr = np.zeros((n, n, 4), np.uint8)
        arr[..., :3] = 255
        arr[..., 3] = (np.clip(1 - r, 0, 1) ** 2 * 62).astype(np.uint8)
        _glow = Image.fromarray(arr, "RGBA")
    gx, gy = LW * (0.5 + 0.28 * math.sin(t * 0.35)), LH * (0.38 + 0.08 * math.cos(t * 0.27))
    frame.alpha_composite(_glow, (int(gx - 450), int(gy - 450)))


_cinema_overlay = None

def cinematic_finish(frame):
    """Finishing ringan: vignette lembut dan tekstur film yang tidak mengganggu teks."""
    global _cinema_overlay
    if _cinema_overlay is None:
        yy, xx = np.mgrid[0:LH, 0:LW].astype(np.float32)
        nx = (xx - LW / 2) / (LW / 2)
        ny = (yy - LH / 0.48) / (LH / 0.58)
        radius = np.sqrt(nx * nx + ny * ny)
        vignette = np.clip((radius - 0.28) / 0.92, 0, 1) ** 1.7
        # Alpha rendah agar tidak membuat visual terlalu gelap.
        alpha = (vignette * 48).astype(np.uint8)
        grain = np.random.RandomState(23).randint(0, 7, (LH, LW), dtype=np.uint8)
        alpha = np.clip(alpha + grain, 0, 54).astype(np.uint8)
        rgba = np.zeros((LH, LW, 4), dtype=np.uint8)
        rgba[..., 0] = 8
        rgba[..., 1] = 10
        rgba[..., 2] = 18
        rgba[..., 3] = alpha
        _cinema_overlay = Image.fromarray(rgba, "RGBA")
    frame.alpha_composite(_cinema_overlay)
    return frame


def cam(frame, z, cx=None, cy=None):
    if z <= 1.002:
        return frame
    w, h = int(LW / z), int(LH / z)
    cx = LW / 2 if cx is None else cx
    cy = LH * 0.46 if cy is None else cy
    x, y = int(min(max(cx - w / 2, 0), LW - w)), int(min(max(cy - h / 2, 0), LH - h))
    return frame.crop((x, y, x + w, y + h)).resize((LW, LH), Image.BILINEAR)


def wipe(im, p, soft=70):
    """efek 'menggambar sendiri': ikon tersingkap dari kiri atas ke kanan bawah."""
    if p >= 1:
        return im
    a = np.array(im)
    h, w = a.shape[:2]
    xs = np.arange(w, dtype=np.float32)[None, :] + np.arange(h, dtype=np.float32)[:, None] * 0.35
    m = np.clip((max(p, 0) * (w + h * 0.35 + soft) - xs) / soft, 0, 1)
    a[..., 3] = (a[..., 3] * m).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def emote(frame, kind, x, y, t, u, col):
    p = pop((u - 0.35) / 0.3)
    if p <= 0:
        return
    s = max(8, int(140 * p))
    if kind == "!":
        def fn(d, k):
            S = s * k
            line(d, [(S * 0.5, S * 0.1), (S * 0.5, S * 0.58)], 16 * k, col)
            d.ellipse((S * 0.5 - 9 * k, S * 0.76 - 9 * k, S * 0.5 + 9 * k, S * 0.76 + 9 * k), fill=col)
        im = ss(s, s, fn)
    else:
        name = {"?": "tanya", "bintang": "bintang", "tetes": "tetes", "hati": "hati"}.get(kind, "bintang")
        im = make_icon(name, s, t, col, col, 9)
    frame.alpha_composite(im, (int(x - s / 2), int(y - s / 2 + 8 * math.sin(t * 5))))


EMO_POSE = {"kaget": "!", "pikir": "?", "senang": "bintang", "sedih": "tetes", "angkat": "bintang"}


def sc_tokoh(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    toko = s.get("tokoh") or []
    n = len(toko)
    sd = max(1.0, sd)
    icon_main = s.get("ikon")
    size = 640 if n <= 2 else (520 if n <= 4 else 330)
    if n <= 3:
        xs = {1: [0.34 if icon_main else 0.5], 2: [0.28, 0.72], 3: [0.2, 0.5, 0.8]}.get(n, [0.5])
    else:
        xs = [0.14 + 0.72 * i / max(1, n - 1) for i in range(n)]
    for i, tk in enumerate(toko):
        col = (240, 120, 100) if tk.get("warna") == "koral" else ink
        pose = tk.get("pose", "diam")
        fig = stickman(size, t + i * 0.7, pose, col, 15 if size > 400 else 11, acc=tk.get("aksesori"), flip=(i == n - 1 and n > 1 and pose in ("tunjuk", "jelaskan")))
        p = ease((u - i * 0.12) / 0.5)
        dx = int((1 - p) * (-220 if i % 2 == 0 else 220))
        px = int(LW * xs[i] - size / 2) + dx
        # Tokoh yang berjalan/berlari benar-benar melintasi ruang adegan,
        # bukan hanya mengayunkan anggota badan di titik yang sama.
        if pose in ("jalan", "lari"):
            travel = ease(min(1.0, max(0.0, u / max(1.0, sd))))
            start_x = 0.10 if i % 2 == 0 else 0.78
            end_x = 0.78 if i % 2 == 0 else 0.10
            px = int(LW * (start_x + (end_x - start_x) * travel) - size / 2)
        py = int(LH * 0.45 - size / 2)
        frame.alpha_composite(fade(fig, ease((u - i * 0.12) / 0.3)), (px, py))
        if EMO_POSE.get(pose) and n <= 3:
            emote(frame, EMO_POSE[pose], LW * xs[i] + size * 0.28, py + size * 0.13, t, u, Y)
        if tk.get("label") and n <= 3:
            pill(frame, tk["label"], LW * xs[i] - (30 if i == 0 and n == 2 else 0), LH * 0.215, u - 0.1 - i * 0.15, light, i)
    if s.get("pembatas") and n >= 2:
        d = ImageDraw.Draw(frame)
        for yy in range(int(LH * 0.25), int(LH * 0.62), 38):
            d.line((LW / 2, yy, LW / 2, yy + 20), fill=(232, 90, 70, 255), width=5)
    labels = s.get("label") or []
    for i, lb in enumerate(labels[:3]):
        pill(frame, lb, LW / 2 if not n else LW * (0.5 + (i - (len(labels) - 1) / 2) * 0.3), LH * (0.16 if not n else 0.14), u - 0.05 - i * 0.15, light, i)
    if icon_main:
        pp = pop(u / 0.45)
        big = 380
        sz = max(8, int(big * pp))
        ic = wipe(make_icon(icon_main, sz, t, Y, G if light else WHITE, 17), (u - 0.1) / 0.9)
        ix, iy = LW * 0.72, LH * 0.40
        frame.alpha_composite(ic, (int(ix - sz / 2), int(iy - sz / 2)))
        if s.get("dilarang"):
            frame.alpha_composite(forbidden(int(sz * 1.15)), (int(ix - sz * 0.575), int(iy - sz * 0.575)))
    if s.get("ikon2"):
        sz = max(8, int(220 * pop((u - 0.4) / 0.4)))
        frame.alpha_composite(make_icon(s["ikon2"], sz, t, G if not light else Y, Y if not light else G, 13), (int(LW * 0.82 - sz / 2), int(LH * 0.24 - sz / 2)))


def sc_ikon(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    sz = max(8, int(560 * pop(u / 0.5)))
    ic = wipe(make_icon(s.get("ikon") or "bintang", sz, t, Y, G if light else WHITE, 18), (u - 0.1) / 1.0)
    ix, iy = LW * 0.5, LH * 0.40
    frame.alpha_composite(ic, (int(ix - sz / 2), int(iy - sz / 2)))
    if s.get("dilarang"):
        frame.alpha_composite(forbidden(int(sz * 1.15)), (int(ix - sz * 0.575), int(iy - sz * 0.575)))
    if s.get("ikon2"):
        z = max(8, int(260 * pop((u - 0.5) / 0.4)))
        frame.alpha_composite(make_icon(s["ikon2"], z, t, G if not light else Y, Y if not light else G, 14), (int(LW * 0.80 - z / 2), int(LH * 0.20 - z / 2)))
    for i, lb in enumerate((s.get("label") or [])[:2]):
        pill(frame, lb, LW / 2, LH * (0.16 + i * 0.08), u - 0.2 - i * 0.2, light, i)


def sc_kartu(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    kartu = s.get("kartu") or []
    n = len(kartu)
    cw, chh = 450, 170
    for i, c in enumerate(kartu[:6]):
        row, col = divmod(i, 2)
        alone = (i == n - 1 and n % 2 == 1)
        x = LW / 2 if alone else LW * (0.27 if col == 0 else 0.73)
        y = LH * 0.14 + row * 230
        p = pop((u - 0.2 - i * 0.25) / 0.35)
        if p <= 0:
            continue
        cd = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
        d = ImageDraw.Draw(cd)
        d.rounded_rectangle((0, 0, cw - 1, chh - 1), 38, fill=(19, 78, 58, 120) if light else (255, 255, 255, 24))
        ic = wipe(make_icon(c.get("ikon", "bintang"), 110, t, Y, G if light else WHITE, 9), (u - 0.3 - i * 0.25) / 0.6)
        cd.alpha_composite(ic, (22, (chh - 110) // 2))
        if c.get("dilarang"):
            cd.alpha_composite(fade(forbidden(124), ease((u - 0.9 - i * 0.25) / 0.25)), (15, (chh - 124) // 2))
        d.text((150, chh / 2), c.get("teks", ""), font=POP(40), fill=(*ink, 255), anchor="lm")
        cd = cd.resize((max(4, int(cw * p)), max(4, int(chh * p))), Image.LANCZOS)
        frame.alpha_composite(fade(cd, ease((u - 0.2 - i * 0.25) / 0.2)), (int(x - cd.width / 2), int(y - cd.height / 2)))
    if s.get("tokoh"):
        tk = s["tokoh"][0]
        fig = stickman(520, t, tk.get("pose", "diam"), ink, 13, acc=tk.get("aksesori"))
        frame.alpha_composite(fade(fig, ease((u - 0.6) / 0.4)), (int(LW / 2 - 260), int(LH * 0.62 - 260)))


def sc_angka(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    a = s.get("angka") or {"teks": "", "isi": 0.5}
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(wipe(make_icon(s.get("ikon") or "ulang", 220, t, ink, ink, 14), u / 0.8), (LW // 2 - 110, int(LH * 0.28)))
    d.text((LW / 2, LH * 0.50), a.get("teks", ""), font=POP(int(130 * pop(u / 0.5)) + 1), fill=(*ink, 255), anchor="mm")
    bw = LW * 0.7
    d.rounded_rectangle((LW * 0.15, LH * 0.60, LW * 0.15 + bw, LH * 0.60 + 40), 20, fill=(200, 196, 180, 255) if light else (255, 255, 255, 40))
    d.rounded_rectangle((LW * 0.15, LH * 0.60, LW * 0.15 + max(40, bw * float(a.get("isi", 0.5)) * ease(u / 1.0)), LH * 0.60 + 40), 20, fill=(*(G if light else Y), 255))
    frame.alpha_composite(lay)
    for i, lb in enumerate((s.get("label") or [])[:2]):
        pill(frame, lb, LW / 2, LH * 0.18, u - 0.2, light, i)


def sc_kata(frame, s, u, t, light, sd):
    """satu kata raksasa: huruf-hurufnya berkumpul dari sekeliling."""
    ink, Y, G = pal(light)
    text = (s.get("kata") or s.get("judul") or "").strip().upper()
    words = text.split()
    for size in range(250, 60, -10):
        f = POP(size)
        lines, cur = [], ""
        for w in words:
            nt = (cur + " " + w).strip()
            if tl(D0, nt, f) > LW * 0.86 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = nt
        if cur:
            lines.append(cur)
        if len(lines) <= 3 and all(tl(D0, ln, f) <= LW * 0.88 for ln in lines):
            break
    lh = size * 1.12
    y0 = LH * 0.38 - (len(lines) - 1) * lh / 2
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    k = 0
    for li, ln in enumerate(lines):
        x = LW / 2 - tl(D0, ln, f) / 2
        for ch in ln:
            wd = tl(D0, ch, f)
            p = ease((u - k * 0.045) / 0.55)
            ang = k * 2.399
            ox, oy = math.cos(ang) * (1 - p) * 220, math.sin(ang) * (1 - p) * 220
            d.text((x + wd / 2 + ox, y0 + li * lh + oy), ch, font=f, fill=(*(Y if li == len(lines) - 1 and s.get("kuning", True) else ink), int(255 * p)), anchor="mm")
            x += wd
            k += 1
    ul = ease((u - 0.5) / 0.5)
    last_w = tl(D0, lines[-1], f) if lines else 0
    yy = y0 + (len(lines) - 1) * lh + size * 0.58
    d.rounded_rectangle((LW / 2 - last_w / 2, yy, LW / 2 - last_w / 2 + last_w * ul, yy + 12), 6, fill=(*(G if not light else Y), 255))
    frame.alpha_composite(lay)
    for i, lb in enumerate((s.get("label") or [])[:2]):
        pill(frame, lb, LW / 2, LH * 0.15, u - 0.3 - i * 0.2, light, i)


def ui_layer(pw, ph, it, u, light):
    lay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    tp, txt = it.get("tipe", "baris"), it.get("teks", "")
    cols = {"merah": (214, 70, 60), "hijau": (19, 120, 80), "kuning": (245, 201, 69), "putih": (255, 255, 255)}
    col = cols.get(it.get("warna", "putih"), (255, 255, 255))
    if tp == "banner":
        h = 150
        d.rounded_rectangle((50, 0, pw - 50, h), 30, fill=(*col, 255))
        d.text((pw / 2, h / 2), txt.upper(), font=POP(34), fill=(16, 20, 35, 255) if it.get("warna") == "kuning" else (255, 255, 255, 255), anchor="mm")
        return lay.crop((0, 0, pw, h + 10)), h + 30
    if tp == "spinner":
        h = 190
        d.rounded_rectangle((50, 0, pw - 50, h), 30, fill=(255, 255, 255, 255), outline=(220, 220, 215, 255), width=3)
        cx, cy = 130, h / 2
        for k in range(10):
            a = u * 7 + k * 0.6
            r0, r1 = 34, 50
            al = int(255 * (k + 1) / 10)
            d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)), fill=(19, 78, 58, al), width=9)
        d.text((190, cy), txt, font=POP(32), fill=(40, 45, 55, 255), anchor="lm")
        return lay.crop((0, 0, pw, h + 10)), h + 30
    if tp == "peta":
        h = 340
        d.rounded_rectangle((50, 0, pw - 50, h), 30, fill=(226, 231, 218, 255))
        for k in range(4):
            d.line((50, 40 + k * 80, pw - 50, 20 + k * 90), fill=(255, 255, 255, 255), width=14)
        d.line((120, h - 50, 260, 160, pw - 110, 70), fill=(60, 120, 230, 255), width=12, joint="curve")
        by = 60 - 10 * abs(math.sin(u * 4))
        d.ellipse((pw - 150, by, pw - 100, by + 50), fill=(214, 70, 60, 255))
        d.ellipse((pw - 134, by + 16, pw - 116, by + 34), fill=(255, 255, 255, 255))
        if txt:
            d.rounded_rectangle((70, h - 70, 70 + int(tl(D0, txt, POP(28))) + 40, h - 20), 20, fill=(16, 20, 35, 230))
            d.text((90, h - 45), txt, font=POP(28), fill=(255, 255, 255, 255), anchor="lm")
        return lay.crop((0, 0, pw, h + 10)), h + 30
    h = 130  # notif / baris
    d.rounded_rectangle((50, 0, pw - 50, h), 28, fill=(255, 255, 255, 255), outline=(220, 220, 215, 255), width=3)
    off = 40
    if tp == "notif":
        d.ellipse((72, 28, 128, 84), fill=(*(col if it.get("warna") not in (None, "putih") else (19, 78, 58)), 255))
        off = 160
    d.text((off, h / 2), txt, font=POP(32), fill=(30, 36, 48, 255), anchor="lm")
    return lay.crop((0, 0, pw, h + 10)), h + 26


def sc_hp(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    pw, ph = 560, 1040
    px, py = LW // 2 - pw // 2, int(LH * 0.42 - ph / 2) + int((1 - ease(u / 0.6)) * 120)
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 72, fill=(18, 22, 32, 255), outline=(*ink, 255), width=6)
    d.rounded_rectangle((22, 22, pw - 23, ph - 23), 54, fill=(244, 241, 232, 255))
    d.rounded_rectangle((pw / 2 - 70, 34, pw / 2 + 70, 62), 14, fill=(18, 22, 32, 255))
    y = 110
    for i, it in enumerate((s.get("layar") or [])[:5]):
        p = ease((u - 0.5 - i * 0.7) / 0.45)
        if p <= 0:
            continue
        lay, h = ui_layer(pw, ph, it, u, light)
        sc = 0.94 + 0.06 * p
        if sc < 1:
            lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
        im.alpha_composite(fade(lay, p), (int(pw / 2 - lay.width / 2), int(y + (1 - p) * 40)))
        y += h
    frame.alpha_composite(fade(im, ease(u / 0.4)), (px, py))
    for i, lb in enumerate((s.get("label") or [])[:2]):
        pill(frame, lb, LW * (0.22 + 0.56 * i), LH * 0.10, u - 0.3 - i * 0.3, light, i)


def sc_banding(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    for i, (o, col) in enumerate(((s.get("a") or {}, Y), (s.get("b") or {}, (232, 90, 70)))):
        top = LH * (0.15 + i * 0.27)
        p = ease((u - 0.3 - i * 0.6) / 0.9)
        pa = ease((u - 0.2 - i * 0.6) / 0.3)
        lay = Image.new("RGBA", (LW, 420), (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        dd.rounded_rectangle((LW * 0.07, 10, LW * 0.93, 380), 44, fill=(19, 78, 58, 110) if light else (255, 255, 255, 22))
        dd.text((LW * 0.12, 80), o.get("label", ""), font=POP(46), fill=(*ink, 255), anchor="lm")
        val = max(0, min(100, float(o.get("nilai", 50))))
        dd.text((LW * 0.88, 90), f"{int(val * p)}%", font=POP(110), fill=(*col, 255), anchor="rm")
        bx0, bx1 = LW * 0.12, LW * 0.88
        dd.rounded_rectangle((bx0, 250, bx1, 310), 30, fill=(200, 196, 180, 255) if light else (255, 255, 255, 40))
        dd.rounded_rectangle((bx0, 250, bx0 + max(60, (bx1 - bx0) * val / 100 * p), 310), 30, fill=(*col, 255))
        frame.alpha_composite(fade(lay, pa), (0, int(top) + int((1 - pa) * 40)))
    pill(frame, "VS", LW / 2, LH * 0.425, u - 0.8, light, 3)
    for i, lb in enumerate((s.get("label") or [])[:1]):
        pill(frame, lb, LW / 2, LH * 0.09, u - 0.1, light, i)


def sc_centang(frame, s, u, t, light, sd):
    items = s.get("daftar") or [k.get("teks", "") for k in (s.get("kartu") or [])]
    n = len(items)
    cw = int(LW * 0.78)
    chh = 150 + n * 130
    ci = card_img(cw, chh, 40).copy()
    d = ImageDraw.Draw(ci)
    ox, oy = 40, 40
    if s.get("judul"):
        d.text((ox + cw / 2, oy + 70), s["judul"].upper(), font=POP(30), fill=(150, 150, 160, 255), anchor="mm")
    for i, it in enumerate(items[:6]):
        yy = oy + 150 + i * 130 + 30
        p = ease((u - 0.6 - i * 0.8) / 0.4)
        d.ellipse((ox + 50, yy - 36, ox + 122, yy + 36), outline=(190, 190, 185, 255), width=5)
        if p > 0:
            d.ellipse((ox + 50, yy - 36, ox + 122, yy + 36), fill=(118, 150, 104, 255))
            line(d, [(ox + 68, yy), (ox + 83, yy + 15), (ox + 108, yy - 14)], 8, WHITE)
        d.text((ox + 150, yy), it, font=POP(40), fill=(27, 35, 64, 255) if p > 0 else (140, 140, 150, 255), anchor="lm")
    p0 = ease(u / 0.5)
    frame.alpha_composite(fade(ci, p0), (int(LW / 2 - ci.width / 2), int(LH * 0.40 - ci.height / 2 + (1 - p0) * 60)))


def sc_jalan(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    gy = int(LH * 0.52)
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line((LW * 0.06, gy, LW * 0.94, gy), fill=(*ink, 255), width=8)
    p = ease(min(1.0, u / max(2.2, sd * 0.85)))
    x = LW * (0.14 + 0.50 * p)
    for k in range(1, 7):
        fx = x - 120 * k
        if fx > LW * 0.08:
            d.ellipse((fx - 8, gy + 22, fx + 8, gy + 38), fill=(*Y, int(200 / (1 + k * 0.5))))
    fx, fy = LW * 0.84, gy
    if p > 0.95:
        g = 0.5 + 0.5 * math.sin(t * 5)
        d.ellipse((fx - 120 - 20 * g, fy - 420 - 20 * g, fx + 200 + 20 * g, fy - 200 + 20 * g), fill=(*Y, 46))
    d.line((fx, fy, fx, fy - 380), fill=(*ink, 255), width=10)
    d.polygon([(fx, fy - 380), (fx + 150, fy - 330), (fx, fy - 270)], fill=(*Y, 255))
    frame.alpha_composite(lay)
    fig = stickman(560, t, "jalan", ink, 14, acc=(s.get("tokoh") or [{}])[0].get("aksesori"))
    frame.alpha_composite(fade(fig, ease(u / 0.3)), (int(x - 280), int(gy - FEET * 560)))
    for i, lb in enumerate((s.get("label") or [])[:2]):
        pill(frame, lb, LW * (0.3 + 0.4 * i), LH * 0.16, u - 0.2 - i * 0.2, light, i)


def sc_timbangan(frame, s, u, t, light, sd):
    ink, Y, G = pal(light)
    sz = max(8, int(620 * pop(u / 0.5)))
    frame.alpha_composite(wipe(make_icon("timbangan", sz, t, ink, Y, 18), u / 0.9), (int(LW / 2 - sz / 2), int(LH * 0.38 - sz / 2)))
    labs = s.get("label") or []
    for i, lb in enumerate(labs[:2]):
        pill(frame, lb, LW * (0.25 + 0.5 * i), LH * 0.14, u - 0.5 - i * 0.3, light, i)


SC = {"tokoh": sc_tokoh, "ikon": sc_ikon, "kartu": sc_kartu, "angka": sc_angka, "kata": sc_kata, "hp": sc_hp,
      "banding": sc_banding, "centang": sc_centang, "jalan": sc_jalan, "timbangan": sc_timbangan}


def infer_tipe(s):
    t = s.get("tipe")
    if t in SC:
        return t
    if s.get("kartu"):
        return "kartu"
    if s.get("tokoh"):
        return "tokoh"
    if s.get("angka"):
        return "angka"
    if s.get("kata"):
        return "kata"
    return "ikon"


def fx_layer(frame, e, u, t, light, sd):
    if not e:
        return
    if e == "kilat":
        a = max(0.0, 1 - u / 0.4)
        if a > 0:
            frame.alpha_composite(Image.new("RGBA", (LW, LH), (255, 255, 255, int(170 * a))))
        return
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if e == "konfeti":
        cols = [(245, 201, 69), (61, 220, 132), (232, 90, 70), (255, 255, 255), (120, 160, 255)]
        for i in range(46):
            x = ((i * 137) % 1000) / 1000 * LW + 40 * math.sin(u * 3 + i)
            y = ((u * (320 + (i * 53) % 260) + i * 97) % (LH + 240)) - 120
            c = cols[i % 5]
            r = 11 + i % 7
            ang = u * 6 + i
            pts = [(x + r * math.cos(ang + k * 1.57), y + r * 0.6 * math.sin(ang + k * 1.57)) for k in range(4)]
            d.polygon(pts, fill=(*c, 235))
    elif e == "hujan":
        for i in range(70):
            x = ((i * 181) % 1000) / 1000 * LW
            y = ((u * 1100 + i * 311) % (LH + 200)) - 100
            d.line((x, y, x - 14, y + 60), fill=(190, 210, 255, 90), width=4)
    elif e == "percik":
        for i in range(9):
            a = i / 9 * 6.283 + u * 0.6
            r = 360 + 40 * math.sin(u * 2 + i)
            x, y = LW / 2 + r * math.cos(a), LH * 0.40 + r * 0.8 * math.sin(a)
            sz = 18 + 10 * (0.5 + 0.5 * math.sin(u * 5 + i * 2))
            al = int(255 * ease(u / 0.4) * (0.5 + 0.5 * math.sin(u * 4 + i)))
            d.polygon([(x, y - sz), (x + sz * 0.3, y - sz * 0.3), (x + sz, y), (x + sz * 0.3, y + sz * 0.3), (x, y + sz), (x - sz * 0.3, y + sz * 0.3), (x - sz, y), (x - sz * 0.3, y - sz * 0.3)], fill=(255, 226, 120, al))
    frame.alpha_composite(lay)


def stick_sub(plan, si, t, frame):
    s = plan["adegan"][si]
    kind = s.get("latar", "hijau")
    light = STICK_BG.get(kind, STICK_BG["hijau"])[2]
    _, Y, _ = pal(light)
    st = dict(stick=True, fs=50, font=POP, emph=POP, emph_font=True, col=((120, 132, 125) if light else WHITE), em_col=Y,
              underline=True, maxw=4, cy=LH * 0.79)
    subtitle(frame, plan["kalimat"], t, st)


def draw_visual_environment(frame, visual, t, light):
    """Layer lingkungan 2.5D sederhana: foreground, midground, background."""
    if not isinstance(visual, dict):
        return
    d = ImageDraw.Draw(frame, "RGBA")
    loc = visual.get("lokasi", "jalan_kota")
    weather = visual.get("cuaca", "cerah")
    warm = visual.get("waktu") in ("sore", "malam")
    wall = (25, 39, 55, 150) if not light else (70, 76, 76, 65)
    edge = (225, 198, 137, 170) if warm else (170, 205, 220, 150)
    floor_y = int(LH * 0.68)
    d.rectangle((0, floor_y, LW, LH), fill=(10, 18, 26, 55) if not light else (60, 55, 42, 25))
    d.line((0, floor_y, LW, floor_y), fill=(225, 220, 205, 95), width=5)
    drift = int(18 * math.sin(t * 0.18))
    if loc in ("jalan_kota", "halte", "pasar"):
        heights = [0.27, 0.36, 0.22, 0.43, 0.31, 0.39, 0.25]
        for i, h in enumerate(heights):
            x = i * 175 - 25 + drift // 2
            top = int(LH * (0.64 - h))
            d.rectangle((x, top, x + 145, floor_y), fill=(13 + i * 2, 25 + i * 2, 39 + i * 3, 150))
            for wx in range(x + 18, x + 130, 34):
                for wy in range(top + 24, floor_y - 24, 48):
                    a = 95 if (wx + wy + i) % 3 else 165
                    d.rectangle((wx, wy, wx + 12, wy + 20), fill=(242, 205, 132, a))
        d.polygon([(0, floor_y), (LW, floor_y), (LW, LH), (0, LH)], fill=(22, 30, 39, 170))
        d.line((0, int(LH * .77), LW, int(LH * .77)), fill=(235, 225, 198, 80), width=4)
        for x in range(-100, LW + 100, 250):
            xx = x + int((t * 34) % 250)
            d.line((xx, int(LH * .84), xx + 100, int(LH * .84)), fill=(245, 235, 210, 105), width=7)
        if loc == "halte":
            d.rectangle((120, int(LH*.36), 930, int(LH*.40)), fill=(30, 40, 48, 210))
            d.rectangle((150, int(LH*.40), 180, floor_y), fill=(185, 190, 184, 170))
            d.rectangle((870, int(LH*.40), 900, floor_y), fill=(185, 190, 184, 170))
            d.rectangle((180, int(LH*.43), 870, int(LH*.47)), fill=(115, 160, 170, 65))
        if loc == "pasar":
            for x in (80, 430, 780):
                d.polygon([(x, int(LH*.38)), (x+145, int(LH*.38)), (x+125, int(LH*.45)), (x+18, int(LH*.45))], fill=(174, 92, 65, 175))
    elif loc in ("taman", "lapangan"):
        d.polygon([(0, int(LH*.63)), (int(LW*.25), int(LH*.48)), (int(LW*.52), int(LH*.62)), (int(LW*.78), int(LH*.47)), (LW, int(LH*.60)), (LW, LH), (0, LH)], fill=(34, 91, 69, 155))
        for x, y, scale in ((120, .50, .8), (890, .48, 1.0), (720, .56, .62)):
            xx, yy = x + drift, int(LH*y)
            d.rectangle((int(xx-12*scale), yy, int(xx+12*scale), floor_y), fill=(75, 56, 39, 190))
            d.ellipse((int(xx-85*scale), int(yy-180*scale), int(xx+85*scale), int(yy+15*scale)), fill=(34, 91, 65, 190))
            d.ellipse((int(xx-55*scale), int(yy-220*scale), int(xx+65*scale), int(yy-75*scale)), fill=(48, 116, 78, 150))
        if loc == "lapangan":
            d.line((80, int(LH*.63), 1000, int(LH*.63)), fill=(230, 230, 215, 125), width=5)
            d.arc((350, int(LH*.52), 730, int(LH*.83)), 180, 360, fill=(230, 230, 215, 100), width=4)
    elif loc == "halaman_masjid":
        d.rectangle((0, int(LH*.27), LW, floor_y), fill=(18, 48, 54, 65))
        d.rectangle((110, int(LH*.36), 970, floor_y), outline=(218, 194, 139, 175), width=8)
        d.arc((350, int(LH*.16), 730, int(LH*.58)), 180, 360, fill=(224, 198, 144, 205), width=18)
        d.ellipse((445, int(LH*.20), 635, int(LH*.39)), outline=(224, 198, 144, 170), width=10)
        d.line((0, floor_y, LW, floor_y), fill=(220, 205, 165, 150), width=8)
    else:
        d.rectangle((0, int(LH*.20), LW, floor_y), fill=wall)
        d.polygon([(0, floor_y), (LW, floor_y), (LW, LH), (0, LH)], fill=(55, 48, 43, 105))
        d.line((0, floor_y, LW, floor_y), fill=(226, 211, 178, 130), width=6)
        if loc in ("kelas", "perpustakaan", "kantor"):
            d.rectangle((90, int(LH*.28), 390, int(LH*.48)), fill=(120, 175, 195, 65), outline=edge, width=9)
            d.line((240, int(LH*.28), 240, int(LH*.48)), fill=edge, width=5)
            d.line((90, int(LH*.38), 390, int(LH*.38)), fill=edge, width=5)
        if loc == "perpustakaan":
            d.rectangle((760, int(LH*.28), 960, floor_y-10), fill=(73, 48, 38, 175))
            for y in (int(LH*.36), int(LH*.47), int(LH*.58)):
                d.rectangle((760, y, 960, y+12), fill=(190, 151, 100, 180))
                for x in range(775, 950, 28):
                    d.rectangle((x, y-38, x+18, y), fill=(110+(x%70), 82, 58, 200))
        elif loc in ("kelas", "kantor", "warung", "rumah"):
            d.rectangle((650, int(LH*.53), 970, int(LH*.57)), fill=(95, 68, 49, 190))
            d.rectangle((690, int(LH*.57), 715, floor_y), fill=(74, 54, 43, 190))
            d.rectangle((905, int(LH*.57), 930, floor_y), fill=(74, 54, 43, 190))
        if loc == "warung":
            d.rectangle((0, int(LH*.25), LW, int(LH*.30)), fill=(168, 86, 56, 150))
    if weather == "gerimis":
        for i in range(22):
            x = (i * 59 + int(t * 85)) % LW
            y = (i * 97 + int(t * 145)) % int(LH * .67)
            d.line((x, y, x - 16, y + 42), fill=(190, 220, 240, 85), width=3)
    elif weather == "kabut":
        frame.alpha_composite(Image.new("RGBA", (LW, LH), (205, 215, 220, 20)))


def stick_scene(plan, si, t, sub=True):
    scenes = plan["adegan"]
    s = scenes[si]
    kind = s.get("latar", "hijau")
    kind = kind if kind in STICK_BG else "hijau"
    light = STICK_BG[kind][2]
    frame = bg_get(kind).copy()
    visual = s.get("visual") or {}
    draw_visual_environment(frame, visual, t, light)
    u = max(0.0, t - s["start"])
    nxt = scenes[si + 1]["start"] if si + 1 < len(scenes) else plan["durasi"]
    sd = max(1.0, nxt - s["start"])
    add_glow(frame, t, light)
    if s.get("puncak"):
        frame.alpha_composite(rays(1500, t, (255, 230, 140) if not light else (200, 150, 20)), (LW // 2 - 750, int(LH * 0.40) - 750))
    # Mode STICKMAN: karakter menjadi pusat setiap adegan.
    # Hindari video berubah menjadi rangkaian ikon/kartu statis saat AI memilih tipe lain.
    actor_scene = dict(s)
    visual_action = str(visual.get("gerak") or visual.get("aksi") or visual.get("action") or "").lower()
    action_pose = {
        "walk": "jalan", "walking": "jalan", "run": "lari", "running": "lari",
        "talk": "jelaskan", "speak": "jelaskan", "point": "tunjuk",
        "react": "kaget", "surprised": "kaget", "look": "pikir",
        "think": "pikir", "gesture": "jelaskan", "jump": "lompat"
    }.get(visual_action)
    actors = actor_scene.get("tokoh") or []
    if not actors:
        # Variasi pose lokal saat arahan aksi AI tidak tersedia.
        pose_cycle = ("jalan", "jelaskan", "pikir", "tunjuk", "jalan", "senang", "lari", "kaget")
        actors = [{"pose": action_pose or pose_cycle[si % len(pose_cycle)],
                   "warna": "putih", "aksesori": ["rambut"]}]
    elif action_pose:
        actors = [dict(actors[0], pose=action_pose)] + actors[1:]
    actor_scene["tokoh"] = actors[:3]
    actor_scene.pop("ikon", None)
    actor_scene.pop("ikon2", None)
    actor_scene.pop("kartu", None)
    actor_scene.pop("angka", None)
    actor_scene.pop("kata", None)
    sc_tokoh(frame, actor_scene, u, t, light, sd)
    fx_layer(frame, s.get("efek"), u, t, light, sd)
    prog = ease(min(1.0, u / sd))
    # Blocking kamera mengikuti arahan Visual Director, dengan gerak halus.
    camera = visual.get("kamera", "push")
    shot = visual.get("shot", "medium")
    base_zoom = {"close": 1.13, "medium": 1.065, "wide": 1.025, "low": 1.08, "over_shoulder": 1.09}.get(shot, 1.065)
    if camera == "pull":
        z = base_zoom + 0.045 * (1.0 - prog)
    elif camera == "static":
        z = base_zoom
    else:
        z = base_zoom + 0.045 * prog
    pan = 34 * prog
    cx = LW / 2 + 8 * math.sin(t * 0.32 + si * 0.7)
    cy = LH * 0.46 + 10 * math.sin(t * 0.24 + si * 0.4)
    if camera == "pan_left":
        cx += pan
    elif camera == "pan_right":
        cx -= pan
    elif camera == "tilt":
        cy -= 34 * prog
    elif camera == "handheld":
        cx += 5 * math.sin(t * 5.2)
        cy += 7 * math.cos(t * 4.7)
    if s.get("efek") == "getar" and u < 0.6:
        k = 1 - u / 0.6
        z = max(z, 1.05)
        cx, cy = LW / 2 + 22 * k * math.sin(u * 75), LH * 0.46 + 16 * k * math.cos(u * 63)
    frame = cam(frame, z, cx, cy)
    frame = cinematic_finish(frame)
    if sub:
        stick_sub(plan, si, t, frame)
    return frame


def _wrap_lines(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nt = (cur + " " + w).strip()
        if tl(D0, nt, f) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nt
    if cur:
        lines.append(cur)
    return lines


def italic(frame, text, cx, cy, size, col, maxw=LW * 0.84):
    f = SERIF_I(size)
    lines = _wrap_lines(text, f, maxw)
    lh = int(size * 1.35)
    y0 = cy - (len(lines) - 1) * lh / 2
    d = ImageDraw.Draw(frame)
    for i, ln in enumerate(lines):
        d.text((cx, y0 + i * lh), ln, font=f, fill=col, anchor="mm")
    return len(lines) * lh


def stick_close(plan, t, tt):
    frame = bg_get("hijau").copy()
    layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    penutup = plan.get("penutup", "")
    size = 74
    lines = _wrap_lines(penutup, SERIF_I(size), LW * 0.84) if penutup else []
    while len(lines) > 3 and size > 46:
        size -= 4
        lines = _wrap_lines(penutup, SERIF_I(size), LW * 0.84)
    lh = int(size * 1.35)
    quote_h = len(lines) * lh
    quote_cy = LH * 0.36
    if penutup:
        italic(layer, penutup, LW / 2, quote_cy, size, (244, 241, 232, 255))
    div_y = max(LH * 0.50, quote_cy + quote_h / 2 + 48)
    ank_y = min(LH * 0.72, div_y + 110)
    tag_y = min(LH * 0.77, ank_y + 72)
    d = ImageDraw.Draw(layer)
    d.line((LW * 0.38, div_y, LW * 0.62, div_y), fill=(*G_GOLD, 255), width=4)
    d.text((LW / 2, ank_y), "ANK", font=POP(70), fill=(*G_GOLD, 255), anchor="mm")
    spaced(d, "DESIGN GRAPHIC", LW / 2, tag_y, POP(26), (*G_GOLD, 255), 8)
    frame.alpha_composite(fade(layer, ease(tt / 0.6)))
    return frame


# ---------------------------------------------------------------- ELEGAN (malam navy / krem, serif)
def rich(d_or_im, segs, cx, cy, size, col, em_col, bold="Bold"):
    """segs: teks dengan *kata* untuk huruf miring emas. Tanda baca yang menempel ikut satu kata."""
    words, cur, em = [], [], False
    buf = ""
    for ch in segs:
        if ch == "*":
            if buf:
                cur.append((buf, em))
            buf, em = "", not em
        elif ch == " ":
            if buf:
                cur.append((buf, em))
            buf = ""
            if cur:
                words.append(cur)
            cur = []
        else:
            buf += ch
    if buf:
        cur.append((buf, em))
    if cur:
        words.append(cur)
    fn, fe = SERIF(size, bold), SERIF_I(size)
    sp = tl(D0, " ", fn)
    wl = [(w, sum(tl(D0, t_, fe if e_ else fn) for t_, e_ in w)) for w in words]
    lines, cur_l, cw = [], [], 0
    for w, wd in wl:
        if cw + (sp if cur_l else 0) + wd > LW * 0.82 and cur_l:
            lines.append((cur_l, cw))
            cur_l, cw = [], 0
        cur_l.append((w, wd))
        cw += (sp if len(cur_l) > 1 else 0) + wd
    if cur_l:
        lines.append((cur_l, cw))
    lh = size * 1.3
    y0 = cy - (len(lines) - 1) * lh / 2
    for li, (row, rw) in enumerate(lines):
        x = cx - rw / 2
        for w, wd in row:
            for t_, e_ in w:
                d_or_im.text((x, y0 + li * lh), t_, font=fe if e_ else fn, fill=(*(em_col if e_ else col), 255), anchor="lm")
                x += tl(D0, t_, fe if e_ else fn)
            x += sp
    return len(lines) * lh


def status_dot(d, x, y, kind):
    c = (214, 86, 72) if kind == "tidak" else (118, 150, 104)
    d.ellipse((x - 21, y - 21, x + 21, y + 21), fill=(*c, 255))
    if kind == "tidak":
        line(d, [(x - 8, y - 8), (x + 8, y + 8)], 5, WHITE)
        line(d, [(x + 8, y - 8), (x - 8, y + 8)], 5, WHITE)
    else:
        line(d, [(x - 10, y), (x - 3, y + 8), (x + 10, y - 8)], 5, WHITE)


def eleg_scene(plan, si, t, sub=True):
    scenes = plan["adegan"]
    s = scenes[si]
    kind = s.get("latar", "malam")
    kind = kind if kind in ("malam", "krem", "senja") else "malam"
    dark = kind == "malam"
    frame = bg_get(kind).copy()
    u = t - s["start"]
    ink = (27, 35, 64) if not dark else (245, 243, 235)
    em = GOLD_N if dark else GOLD_C
    d = ImageDraw.Draw(frame)
    if dark:  # bintang berkelip
        rng = np.random.RandomState(3)
        for i in range(14):
            x, y = rng.randint(0, LW), rng.randint(0, int(LH * 0.7))
            a = 0.5 + 0.5 * math.sin(t * 1.5 + i)
            r = 3
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(120 + 135 * a)))
    if s.get("header"):
        spaced(d, s["header"].upper(), LW / 2, LH * 0.075, POP(24), (150, 158, 182, 255) if dark else (150, 150, 160, 255), 5)
    tipe = s.get("tipe", "judul")
    judul = s.get("judul")
    tbottom = LH * 0.25
    if judul:
        a_ = ease(u / 0.5)
        lay = Image.new("RGBA", (LW, 420), (0, 0, 0, 0))
        hh = rich(ImageDraw.Draw(lay), judul, LW / 2, 210, 68, ink, em)
        frame.alpha_composite(fade(lay, a_), (0, int(LH * 0.2 - 210 + (1 - a_) * 20)))
        tbottom = LH * 0.2 + hh / 2
    if tipe == "kata":
        txt = (s.get("kata") or "").replace("*", "")
        size = 170
        fk = SERIF(size, "Bold")
        while tl(D0, txt, fk) > LW * 0.86 and size > 70:
            size -= 8
            fk = SERIF(size, "Bold")
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        x = LW / 2 - tl(D0, txt, fk) / 2
        for k_, ch in enumerate(txt):
            wd = tl(D0, ch, fk)
            p = ease((u - k_ * 0.05) / 0.6)
            dd.text((x + wd / 2, LH * 0.40 + (1 - p) * 40), ch, font=fk, fill=(*em, int(255 * p)), anchor="mm")
            x += wd
        frame.alpha_composite(lay)
    kartu = s.get("kartu") or []
    if tipe in ("kartu", "pesan") and kartu:
        cw, chh, gap = int(LW * 0.7), 120, 48
        total_h = len(kartu) * chh + (len(kartu) - 1) * gap
        y0 = max(tbottom + 80, LH * 0.40 - total_h / 2)
        for i, c in enumerate(kartu[:4]):
            p = ease((u - 0.3 - i * 0.45) / 0.5)
            if p <= 0:
                continue
            ci = card_img(cw, chh)
            lay = ci.copy()
            d2 = ImageDraw.Draw(lay)
            ox, oy = 40, 40
            stt = c.get("status", "netral")
            if c.get("label"):
                d2.text((ox + 40, oy + 22), c["label"].upper(), font=POP(16), fill=(160, 160, 170, 255), anchor="lm")
            if stt in ("tidak", "ya"):
                status_dot(d2, ox + 52, oy + chh / 2, stt)
            txt = c.get("teks", "")
            tcol = (140, 140, 150) if c.get("coret") else (27, 35, 64)
            f = SERIF_I(42) if c.get("italic") else SERIF(42, "SemiBold")
            if c.get("italic"):
                tcol = GOLD_C
            cx_ = ox + cw / 2 + (24 if stt in ("tidak", "ya") else 0)
            if c.get("label") and stt == "netral":
                f = POP(34)
                tcol = (27, 35, 64)
            d2.text((cx_, oy + chh / 2 + (8 if c.get("label") else 0)), txt, font=f, fill=(*tcol, 255), anchor="mm")
            if c.get("coret"):
                wd = tl(D0, txt, f)
                d2.line((cx_ - wd / 2, oy + chh / 2 + 4, cx_ + wd / 2, oy + chh / 2 + 4), fill=(214, 86, 72, 255), width=4)
            yy = y0 + i * (chh + gap) - 40 + (1 - p) * 30
            frame.alpha_composite(fade(lay, p), (int(LW / 2 - lay.width / 2), int(yy)))
            if s.get("panah") and i < len(kartu) - 1 and p > 0.9:
                line(d, [(LW / 2, yy + chh + 50), (LW / 2 + 10, yy + chh + 90)], 6, (*GOLD_N, 255))
    if tipe == "alur":
        al = s.get("alur") or []
        cw, chh, gap = int(LW * 0.62), 170, 70
        total_h = len(al) * chh + (len(al) - 1) * gap
        y0 = LH * 0.42 - total_h / 2
        for i, c in enumerate(al[:4]):
            p = ease((u - 0.3 - i * 0.5) / 0.5)
            if p <= 0:
                continue
            lay = card_img(cw, chh).copy()
            d2 = ImageDraw.Draw(lay)
            barc = {"abu": (130, 140, 160), "emas": (225, 190, 110), "merah": (214, 86, 72)}.get(c.get("warna", "abu"), (130, 140, 160))
            d2.rounded_rectangle((40 + 36, 40 + 40, 40 + 44, 40 + chh - 40), 4, fill=(*barc, 255))
            d2.text((40 + cw / 2 + 20, 40 + chh * 0.40), c.get("judul", ""), font=SERIF(48, "Bold"), fill=(27, 35, 64, 255), anchor="mm")
            d2.text((40 + cw / 2 + 20, 40 + chh * 0.72), c.get("sub", ""), font=POP(24), fill=(140, 140, 150, 255), anchor="mm")
            yy = y0 + i * (chh + gap) - 40 + (1 - p) * 30
            frame.alpha_composite(fade(lay, p), (int(LW / 2 - lay.width / 2), int(yy)))
            if i < len(al) - 1 and p > 0.9:
                ay = yy + 40 + chh + 14
                d.polygon([(LW / 2 - 14, ay + 6), (LW / 2 + 14, ay + 6), (LW / 2, ay + 30)], fill=(*GOLD_C, 255))
    if tipe == "arch":
        items = s.get("arch") or []
        ax0, ax1, ay0, ay1 = LW * 0.12, LW * 0.88, LH * 0.20, LH * 0.69
        r = (ax1 - ax0) / 2
        pts = [(ax0, ay1), (ax0, ay0 + r)] + [(ax0 + r + r * math.cos(math.radians(a)), ay0 + r - r * math.sin(math.radians(a))) for a in range(180, -1, -6)] + [(ax1, ay1)]
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        ImageDraw.Draw(lay).line(pts, fill=(*GOLD_N, 255), width=5)
        frame.alpha_composite(fade(lay, ease(u / 0.8)))
        for i, c in enumerate(items[:4]):
            p = ease((u - 0.5 - i * 0.4) / 0.4)
            if p <= 0:
                continue
            row, col = divmod(i, 2)
            n_row = min(2, len(items) - row * 2)
            cx_ = LW / 2 + ((col - (n_row - 1) / 2) * 330)
            cy_ = LH * 0.38 + row * 270
            lay = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
            d3 = ImageDraw.Draw(lay)
            d3.ellipse((20, 5, 240, 225), fill=(16, 26, 52, 255), outline=(*GOLD_N, 255), width=5)
            ic = make_icon(c.get("ikon", "bintang"), 110, t, GOLD_N, (235, 225, 200), 8)
            lay.alpha_composite(ic, (75, 60))
            d3.text((130, 245), c.get("label", ""), font=POP(26), fill=(235, 235, 240, 255), anchor="mm")
            frame.alpha_composite(fade(lay, p), (int(cx_ - 130), int(cy_ - 125)))
    if tipe == "tanya":
        p = pop(u / 0.6)
        r = int(120 * p)
        d.ellipse((LW / 2 - r, LH * 0.46 - r, LW / 2 + r, LH * 0.46 + r), outline=(*GOLD_N, 255), width=5)
        d.text((LW / 2, LH * 0.46), "?", font=SERIF(int(150 * p) + 1, "Bold"), fill=(*GOLD_N, 255), anchor="mm")
    if sub:
        eleg_sub(plan, si, t, frame)
    return frame


def eleg_sub(plan, si, t, frame):
    s = plan["adegan"][si]
    kind = s.get("latar", "malam")
    kind = kind if kind in ("malam", "krem", "senja") else "malam"
    dark = kind == "malam"
    st = dict(stick=False, fs=56, font=lambda s_: SERIF(s_, "Regular"), emph=lambda s_: SERIF_I(s_), emph_font=True,
              col=(245, 243, 235) if dark else (27, 35, 64), em_col=GOLD_N if dark else GOLD_C, underline=False, maxw=6, cy=LH * 0.79)
    if kind == "senja":
        st["col"] = (255, 255, 255)
        st["em_col"] = (255, 232, 160)
    subtitle(frame, plan["kalimat"], t, st)


_SG = None


def transition(prev, cur, p, kind):
    p = min(1.0, max(0.0, p))
    e = ease(p)
    if kind == "geser":
        out = Image.new("RGBA", (LW, LH))
        off = int(e * LW)
        out.paste(prev, (-off, 0))
        out.paste(cur, (LW - off, 0))
        return out
    if kind == "zoom":
        z = 1.25 - 0.25 * e
        w, h = int(LW / z), int(LH / z)
        c = cur.crop(((LW - w) // 2, (LH - h) // 2, (LW - w) // 2 + w, (LH - h) // 2 + h)).resize((LW, LH), Image.BILINEAR)
        return Image.blend(prev, c, e)
    if kind == "sapu":
        global _SG
        if _SG is None:
            yy, xx = np.mgrid[0:LH, 0:LW].astype(np.float32)
            _SG = (xx * 0.6 + yy * 0.4) / (LW * 0.6 + LH * 0.4)
        thr = e * 1.25 - 0.12
        m = np.clip((thr - _SG) / 0.06, 0, 1)[..., None]
        edge = np.clip(1 - np.abs(thr - _SG) / 0.035, 0, 1)[..., None] * 90
        a = np.array(prev.convert("RGB"), np.float32) * (1 - m) + np.array(cur.convert("RGB"), np.float32) * m + edge
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return Image.blend(prev, cur, e)


# ---------------------------------------------------------------- pemutar
def start_encoder(args, total):
    W = args.width or (540 if args.preview else LW)
    H = int(LH * W / LW)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LW}x{LH}", "-r", str(FPS), "-i", "-", "-i", args.audio,
           "-vf", f"scale={W}:{H}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-t", f"{total:.2f}", "-movflags", "+faststart", args.out]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)


def _close_encoder(enc):
    if not enc:
        return
    if enc.stdin and not enc.stdin.closed:
        try:
            enc.stdin.close()
        except OSError:
            pass
    err = ""
    if enc.stderr:
        try:
            err = enc.stderr.read().decode("utf-8", errors="replace").strip()
            enc.stderr.close()
        except OSError:
            pass
    rc = enc.wait()
    if rc != 0:
        sys.exit(f"ffmpeg gagal menyusun video{': ' + err if err else ''}")


def validate_plan(plan):
    if not isinstance(plan, dict):
        sys.exit("plan.json harus berupa objek JSON")
    scenes = plan.get("adegan")
    if not isinstance(scenes, list) or not scenes:
        sys.exit("plan.json tidak memiliki adegan yang valid")
    dur = plan.get("durasi")
    if not isinstance(dur, (int, float)) or dur <= 0:
        sys.exit("plan.json memiliki durasi tidak valid")
    if not isinstance(plan.get("kalimat"), list):
        sys.exit("plan.json tidak memiliki daftar kalimat yang valid")


def run(plan, args, skill):
    validate_plan(plan)
    scenes = plan["adegan"]
    dur = float(plan["durasi"])
    tail = 3.0 if skill == "stickman" else 1.2
    total = dur + tail
    N = int(total * FPS)
    pick = stick_scene if skill == "stickman" else eleg_scene
    stills = args.still
    enc = None if stills else start_encoder(args, total)
    try:
        for fi in range(N):
            t = fi / FPS
            if stills and fi not in stills:
                continue
            if skill == "stickman" and t > dur + 0.3:
                frame = stick_close(plan, t, t - dur - 0.3)
            else:
                si = 0
                for i, s in enumerate(scenes):
                    if t >= s["start"]:
                        si = i
                tt_ = min(t, dur + 0.3)
                u = t - scenes[si]["start"]
                if si > 0 and u < 0.5:
                    prev = pick(plan, si - 1, t, sub=False)
                    cur_ = pick(plan, si, tt_, sub=False)
                    frame = transition(prev, cur_, u / 0.5, scenes[si].get("transisi") or ["sapu", "geser", "zoom", "fade"][si % 4])
                    (stick_sub if skill == "stickman" else eleg_sub)(plan, si, tt_, frame)
                else:
                    frame = pick(plan, si, tt_)
            d = ImageDraw.Draw(frame)
            d.rectangle((0, LH - 10, int(LW * min(1, t / total)), LH), fill=(*(G_YEL if skill == "stickman" else GOLD_N), 255))
            if stills:
                frame.convert("RGB").save(os.path.join(stills_dir(args), f"f{fi:05d}.png"))
            else:
                try:
                    enc.stdin.write(frame.convert("RGB").tobytes())
                except (BrokenPipeError, OSError):
                    break
                if fi % 90 == 0:
                    print(f"frame {fi}/{N}", flush=True)
    finally:
        _close_encoder(enc)


def stills_dir(args):
    os.makedirs(args.stills_dir, exist_ok=True)
    return args.stills_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill", choices=["stickman", "elegan"])
    ap.add_argument("plan")
    ap.add_argument("--audio")
    ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--width", type=int)
    ap.add_argument("--still", type=lambda s: [int(x) for x in s.split(",")], help="nomor frame untuk dijadikan gambar saja (uji tampilan)")
    ap.add_argument("--stills-dir", default="stills")
    a = ap.parse_args()
    if not a.still and not a.audio:
        ap.error("--audio wajib")
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    run(plan, a, a.skill)
    print("Selesai:", a.out if not a.still else a.stills_dir)


if __name__ == "__main__":
    main()
