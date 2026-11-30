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
            pts = [(0.45 * math.cos(math.radians(a)) , -0.35 + 0.45 * math.sin(math.radians(a))) for a in range(180, 406, 15)]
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
        else:  # "tanya" cadangan: lingkaran
            circ(0, 0, 0.8)
    return ss(size, size, fn)


ICONS = ["segitiga", "ulang", "dadu", "perisai", "centang_kotak", "pancing", "rumah", "hati", "buku", "jam", "uang", "centang", "silang", "lampu", "matahari", "bulan", "hp", "panah", "bintang", "tanya", "timbangan", "tetes", "kunci", "api"]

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
}


def stickman(size, t, pose, col, sw, face_col=None):
    p = POSES.get(pose, POSES["diam"])

    def fn(d, k):
        S = size * k
        u = S / 2.9
        cx, cy = S / 2, S * 0.5
        w = sw * k
        bob = 0.025 * math.sin(t * 2.4)
        run = p.get("run")
        sway = math.sin(t * 9) if run else math.sin(t * 2.0) * 0.25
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

        def limb(root, ang, ln, side):
            dx = math.sin(math.radians(ang)) * side
            dy = math.cos(math.radians(ang))
            return (root[0] + dx * ln, root[1] + dy * ln)

        for side, key in ((-1, "la"), (1, "ra")):
            a1, a2 = p[key]
            if run:
                a1 += sway * 35 * side * -1
                a2 += sway * 20 * side * -1
            else:
                a1 += sway * 6 * side
            sp = (side * 0.0, sh[1] + 0.06)
            el = limb(sp, a1, 0.42, side)
            ha = limb(el, a2, 0.42, side)
            line(d, [P(*sp), P(*el), P(*ha)], w, col)
        for side in (-1, 1):
            a1 = 8 + (sway * 30 * side if run else 0)
            kn = limb(hip, a1, 0.5, side)
            ft = limb(kn, a1 * 0.4 + 3, 0.5, side)
            line(d, [P(*hip), P(*kn), P(*ft)], w, col)

    return ss(size, size, fn)


# ---------------------------------------------------------------- umum
_fv = {}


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
    words = k["kata"]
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
    idxs = [g for g in ch if ai in g][0]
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


def stick_scene(plan, si, t):
    scenes, K = plan["adegan"], plan["kalimat"]
    s = scenes[si]
    kind = s.get("latar", "hijau")
    kind = kind if kind in STICK_BG else "hijau"
    light = STICK_BG[kind][2]
    frame = bg_get(kind).copy()
    u = t - s["start"]
    ink = (19, 78, 58) if light else WHITE
    Y, G = ((184, 134, 11), (19, 78, 58)) if light else (G_YEL, G_GREEN)
    if s.get("puncak"):
        frame.alpha_composite(rays(1500, t, (255, 230, 140) if not light else (200, 150, 20)), (LW // 2 - 750, int(LH * 0.40) - 750))
    kartu = s.get("kartu") or []
    toko = s.get("tokoh") or []
    labels = s.get("label") or []
    if kartu:
        n = len(kartu)
        cw, chh = 450, 170
        for i, c in enumerate(kartu[:6]):
            row, col = divmod(i, 2)
            alone = (i == n - 1 and n % 2 == 1)
            x = LW / 2 if alone else LW * (0.27 if col == 0 else 0.73)
            y = LH * 0.12 + row * 215
            p = pop((u - 0.2 - i * 0.25) / 0.35)
            if p <= 0:
                continue
            cd = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
            d = ImageDraw.Draw(cd)
            d.rounded_rectangle((0, 0, cw - 1, chh - 1), 38, fill=(19, 78, 58, 120) if light else (255, 255, 255, 24))
            ic = make_icon(c.get("ikon", "bintang"), 110, t, Y, G if light else WHITE, 9)
            cd.alpha_composite(ic, (22, (chh - 110) // 2))
            if c.get("dilarang"):
                cd.alpha_composite(forbidden(124), (15, (chh - 124) // 2))
            d.text((150, chh / 2), c.get("teks", ""), font=POP(40), fill=(*ink, 255), anchor="lm")
            cd = cd.resize((max(4, int(cw * p)), max(4, int(chh * p))), Image.LANCZOS)
            frame.alpha_composite(fade(cd, ease((u - 0.2 - i * 0.25) / 0.2)), (int(x - cd.width / 2), int(y - cd.height / 2)))
    else:
        n = len(toko)
        icon_main = s.get("ikon")
        if n:
            size = 640 if n <= 2 else (520 if n <= 4 else 330)
            if n <= 3:
                xs = {1: [0.34 if icon_main else 0.5], 2: [0.28, 0.72], 3: [0.2, 0.5, 0.8]}[n]
            else:
                xs = [0.14 + 0.72 * i / max(1, n - 1) for i in range(n)]
            for i, tk in enumerate(toko):
                col = (240, 120, 100) if tk.get("warna") == "koral" else ink
                fig = stickman(size, t + i * 0.7, tk.get("pose", "diam"), col, 15 if size > 400 else 11)
                dy = int((1 - ease((u - i * 0.12) / 0.5)) * 70)
                px = int(LW * xs[i] - size / 2)
                py = int(LH * 0.45 - size / 2) + dy
                frame.alpha_composite(fade(fig, ease((u - i * 0.12) / 0.3)), (px, py))
                if tk.get("label") and n <= 3:
                    pill(frame, tk["label"], LW * xs[i] - (30 if i == 0 and n == 2 else 0), LH * 0.215, u - 0.1 - i * 0.15, light, i)
            if s.get("pembatas") and n >= 2:
                for yy in range(int(LH * 0.25), int(LH * 0.62), 38):
                    ImageDraw.Draw(frame).line((LW / 2, yy, LW / 2, yy + 20), fill=(232, 90, 70, 255), width=5)
        for i, lb in enumerate(labels[:3]):
            pill(frame, lb, LW / 2 if not n else LW * (0.5 + (i - (len(labels) - 1) / 2) * 0.3), LH * (0.16 if not n else 0.14), u - 0.05 - i * 0.15, light, i)
        if icon_main:
            pp = pop(u / 0.45)
            big = 520 if not n else 380
            size = max(8, int(big * pp))
            ic = make_icon(icon_main, size, t, Y, G if light else WHITE, 17)
            ix, iy = (LW * 0.5, LH * 0.40) if not n else (LW * 0.72, LH * 0.40)
            frame.alpha_composite(ic, (int(ix - size / 2), int(iy - size / 2)))
            if s.get("dilarang"):
                frame.alpha_composite(forbidden(int(size * 1.15)), (int(ix - size * 0.575), int(iy - size * 0.575)))
        if s.get("ikon2"):
            size = max(8, int(220 * pop((u - 0.4) / 0.4)))
            ic = make_icon(s["ikon2"], size, t, G if not light else Y, Y if not light else G, 13)
            frame.alpha_composite(ic, (int(LW * 0.82 - size / 2), int(LH * 0.24 - size / 2)))
        if s.get("angka"):
            a = s["angka"]
            d = ImageDraw.Draw(frame)
            ic = make_icon("ulang", 220, t, ink, ink, 14)
            frame.alpha_composite(ic, (LW // 2 - 110, int(LH * 0.30)))
            d.text((LW / 2, LH * 0.52), a.get("teks", ""), font=POP(130), fill=(*ink, 255), anchor="mm")
            bw = LW * 0.7
            d.rounded_rectangle((LW * 0.15, LH * 0.60, LW * 0.15 + bw, LH * 0.60 + 40), 20, fill=(200, 196, 180, 255) if light else (255, 255, 255, 40))
            d.rounded_rectangle((LW * 0.15, LH * 0.60, LW * 0.15 + bw * float(a.get("isi", 0.5)) * ease(u / 1.0), LH * 0.60 + 40), 20, fill=(*(G if light else Y), 255))
    st = dict(stick=True, fs=50, font=POP, emph=POP, emph_font=True, col=((120, 132, 125) if light else WHITE), em_col=Y,
              underline=True, maxw=4, cy=LH * 0.79)
    subtitle(frame, K, t, st)
    return frame


def stick_close(plan, t, tt):
    frame = bg_get("hijau").copy()
    layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    italic(layer, plan.get("penutup", ""), LW / 2, LH * 0.42, 74, (244, 241, 232, 255))
    d = ImageDraw.Draw(layer)
    d.line((LW * 0.38, LH * 0.52, LW * 0.62, LH * 0.52), fill=(*G_GOLD, 255), width=4)
    d.text((LW / 2, LH * 0.58), "ANK", font=POP(70), fill=(*G_GOLD, 255), anchor="mm")
    spaced(d, "DESIGN GRAPHIC", LW / 2, LH * 0.62, POP(26), (*G_GOLD, 255), 8)
    frame.alpha_composite(fade(layer, ease(tt / 0.6)))
    return frame


def italic(frame, text, cx, cy, size, col, maxw=LW * 0.84):
    f = SERIF_I(size)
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
    lh = int(size * 1.35)
    y0 = cy - (len(lines) - 1) * lh / 2
    d = ImageDraw.Draw(frame)
    for i, ln in enumerate(lines):
        d.text((cx, y0 + i * lh), ln, font=f, fill=col, anchor="mm")


# ---------------------------------------------------------------- ELEGAN (malam navy / krem, serif)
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


def eleg_scene(plan, si, t):
    scenes, K = plan["adegan"], plan["kalimat"]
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
    st = dict(stick=False, fs=56, font=lambda s_: SERIF(s_, "Regular"), emph=lambda s_: SERIF_I(s_), emph_font=True,
              col=ink, em_col=em, underline=False, maxw=6, cy=LH * 0.79)
    if kind == "senja":
        st["col"] = (255, 255, 255)
        st["em_col"] = (255, 232, 160)
    subtitle(frame, K, t, st)
    return frame


# ---------------------------------------------------------------- pemutar
def start_encoder(args, total):
    W = args.width or (540 if args.preview else LW)
    H = int(LH * W / LW)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LW}x{LH}", "-r", str(FPS), "-i", "-", "-i", args.audio,
           "-vf", f"scale={W}:{H}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-t", f"{total:.2f}", "-movflags", "+faststart", args.out]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def run(plan, args, skill):
    scenes = plan["adegan"]
    dur = plan["durasi"]
    tail = 3.0 if skill == "stickman" else 1.2
    total = dur + tail
    N = int(total * FPS)
    pick = stick_scene if skill == "stickman" else eleg_scene
    stills = args.still
    enc = None if stills else start_encoder(args, total)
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
            frame = pick(plan, si, min(t, dur + 0.3))
            u = t - scenes[si]["start"]
            if si > 0 and u < 0.4:
                prev = pick(plan, si - 1, t)
                frame = Image.blend(prev, frame, ease(u / 0.4))
        d = ImageDraw.Draw(frame)
        d.rectangle((0, LH - 10, int(LW * min(1, t / total)), LH), fill=(*(G_YEL if skill == "stickman" else GOLD_N), 255))
        if stills:
            frame.convert("RGB").save(os.path.join(stills_dir(args), f"f{fi:05d}.png"))
        else:
            enc.stdin.write(frame.convert("RGB").tobytes())
            if fi % 90 == 0:
                print(f"frame {fi}/{N}", flush=True)
    if enc:
        enc.stdin.close()
        if enc.wait() != 0:
            sys.exit("ffmpeg gagal menyusun video")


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
    plan = json.load(open(a.plan, encoding="utf-8"))
    run(plan, a, a.skill)
    print("Selesai:", a.out if not a.still else a.stills_dir)


if __name__ == "__main__":
    main()
