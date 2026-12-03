import sys, subprocess, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import json as _j
CFG = _j.load(open(sys.argv[1]))
SRC = CFG["src"]
SS = CFG.get("src_scale", 1)  # source frame = 1280*SS x 720*SS; all coords stay in 1280x720 space
SW, SH = 1280 * SS, 720 * SS
W, H, FPS = 1920, 1080, 30
import json
KEEP = CFG["keep"]
T_TITLE = 3.0
# SEG_OUT: (out_start, out_dur, src_a, src_b) ; src_b == src_a means freeze
SEG_OUT = []
_o = T_TITLE
SENT = CFG.get("sent")
RINGS_OUT = []
if SENT:
    for sn in SENT:
        SEG_OUT.append((_o, sn["d"], sn["a"], sn["b"]))
        for f0, f1, r in sn.get("rings", []):
            RINGS_OUT.append((_o + f0 * sn["d"], _o + f1 * sn["d"], tuple(r)))
        _o += sn["d"]
elif "map" in CFG:
    for dur, a, b in CFG["map"]:
        SEG_OUT.append((_o, dur, a, b)); _o += dur
else:
    for a, b in KEEP:
        SEG_OUT.append((_o, b - a, a, b)); _o += b - a
T_OUTRO = _o
T_END = T_OUTRO + 4.0
def src_of(t):
    for o, d, a, b in SEG_OUT:
        if t < o + d: return a + (b - a) * max(0.0, t - o) / d
    return SEG_OUT[-1][3]
def out_of(st):
    for o, d, a, b in SEG_OUT:
        if b > a and st < b: return o + d * max(0.0, st - a) / (b - a)
    return T_OUTRO

import glob as _g
_FD = [d for d in ("/usr/share/fonts/opentype/inter/", "/usr/share/fonts/truetype/inter/", os.path.expanduser("~/.fonts/"), os.path.dirname(os.path.abspath(__file__)) + "/fonts/") if os.path.isdir(d)]
def font(name, size):
    for d in _FD:
        if os.path.exists(d + name): return ImageFont.truetype(d + name, size)
    for alt in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try: return ImageFont.truetype(alt, size)
        except OSError: pass
    return ImageFont.load_default(size)

INK = (24, 22, 40)
PURPLE = (88, 72, 230)
BG = (244, 244, 248)

# ---------- background ----------
def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = np.zeros((H, W, 3), np.float32); bg[:] = BG
    cx, cy = W * 0.86, H * 0.12
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    glow = np.clip(1 - d / 620, 0, 1) ** 1.6
    rings = 0.5 + 0.5 * np.cos(d / 620 * math.pi * 3)
    a = glow * (0.75 + 0.25 * rings)
    tint = np.array([226, 220, 255], np.float32)
    bg = bg * (1 - a[..., None] * 0.9) + tint * (a[..., None] * 0.9)
    return np.clip(bg, 0, 255).astype(np.uint8)
BGIMG = make_bg()

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)
def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3

# ---------- text (word-by-word blur reveal) ----------
_cache = {}
def word_imgs(word, fnt, color):
    key = (word, fnt.path, fnt.size, color)
    if key in _cache: return _cache[key]
    l, t, r, b = fnt.getbbox(word)
    pad = 40
    im = Image.new("RGBA", (r - l + pad * 2, fnt.size + pad * 2 + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad), word, font=fnt, fill=color + (255,))
    levels = [im] + [im.filter(ImageFilter.GaussianBlur(s)) for s in (2, 4, 7, 11, 16)]
    _cache[key] = (levels, pad, r - l)
    return _cache[key]

def layout_line(segments, fnt):
    """segments: list of (text, color). returns list of (word, color, xoffset) and width"""
    words, x = [], 0
    space = fnt.getlength(" ") * 0.85
    for txt, col in segments:
        for w in txt.split(" "):
            if not w: continue
            words.append((w, col, x))
            x += fnt.getlength(w) + space
    return words, x - space

def draw_block(canvas, lines, t, t_in, t_out, x0, y0, align="left", stagger=0.07, dur=0.5, lead=1.08):
    """lines: list of (segments, font). t relative; reveal at t_in, hide at t_out"""
    if t < t_in or t > t_out + 0.35: return
    out_a = 1.0 - ease((t - t_out) / 0.35) if t > t_out else 1.0
    idx, y = 0, y0
    for segs, fnt in lines:
        words, lw = layout_line(segs, fnt)
        lx = x0 if align == "left" else x0 - lw / 2
        for w, col, xo in words:
            p = ease_out((t - t_in - idx * stagger) / dur)
            idx += 1
            if p <= 0: continue
            a = p * out_a
            blur = (1 - p) + (1 - out_a)
            lvl = min(5, int(round(blur * 5)))
            levels, pad, _ = word_imgs(w, fnt, col)
            im = levels[lvl]
            if a < 1:
                im = im.copy(); al = im.getchannel("A").point(lambda v: int(v * a)); im.putalpha(al)
            dy = int((1 - p) * 26)
            canvas.alpha_composite(im, (int(lx + xo - pad), int(y - pad + dy)))
        y += fnt.size * lead

def pill(canvas, text, cx, cy, t, t_in, t_out, filled=True, size=38, center=True):
    if t < t_in or t > t_out + 0.3: return
    p = ease_out((t - t_in) / 0.45)
    if t > t_out: p *= 1 - ease((t - t_out) / 0.3)
    fnt = font("Inter-SemiBold.otf", size)
    tw = fnt.getlength(text)
    pw, ph = int(tw + size * 1.4), int(size * 1.9)
    im = Image.new("RGBA", (pw + 4, ph + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if filled:
        d.rounded_rectangle((2, 2, pw, ph), ph // 2, fill=PURPLE + (255,))
        d.text((pw / 2 + 1, ph / 2 + 2), text, font=fnt, fill=(255, 255, 255, 255), anchor="mm")
    else:
        d.rounded_rectangle((2, 2, pw, ph), ph // 2, fill=(255, 255, 255, 255), outline=(225, 222, 240, 255), width=2)
        d.text((pw / 2 + 1, ph / 2 + 2), text, font=fnt, fill=INK + (255,), anchor="mm")
    s = 0.6 + 0.4 * p
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    al = im.getchannel("A").point(lambda v: int(v * p)); im.putalpha(al)
    x = cx - im.width // 2 if center else cx
    canvas.alpha_composite(im, (int(x), int(cy - im.height // 2)))

def logo(canvas, x, y, size=46, color=PURPLE, a=1.0):
    fnt = font("InterDisplay-Bold.otf", size)
    im = Image.new("RGBA", (int(fnt.getlength("belasis")) + 30, size + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((0, 0), "belasis", font=fnt, fill=color + (int(255 * a),))
    w = fnt.getlength("belasis")
    canvas.alpha_composite(im, (int(x), int(y)))

# ---------- screen card ----------
CARD_X, CARD_Y, CARD_W, CARD_H = 740, 200, 1100, 680
ASPECT = CARD_H / CARD_W
RAD = 40
mask = Image.new("L", (CARD_W, CARD_H), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), RAD, fill=255)
MASK = np.array(mask, np.float32)[..., None] / 255.0
sh = Image.new("L", (W, H), 0)
ImageDraw.Draw(sh).rounded_rectangle((CARD_X, CARD_Y + 24, CARD_X + CARD_W, CARD_Y + CARD_H + 24), RAD, fill=70)
SHADOW = np.array(sh.filter(ImageFilter.GaussianBlur(40)), np.float32)[..., None] / 255.0
SHADOW_COL = np.array([70, 50, 160], np.float32)

# camera keyframes: src_t, cx, cy, w (full-frame source coords)
CAM = [tuple(x) for x in CFG["cam"]]
def cam(st):
    if st <= CAM[0][0]: return CAM[0][1:]
    for a, b in zip(CAM, CAM[1:]):
        if a[0] <= st <= b[0]:
            p = ease((st - a[0]) / (b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * p for i in (1, 2, 3))
    return CAM[-1][1:]

def cam_rect(st):
    cx, cy, w = cam(st)
    h = w * ASPECT
    x0 = min(max(cx - w / 2, 0), 1280 - w)
    YT, YS, YF, XT = CFG.get("bounds", [56, 625, 668, 290])
    ymax = YF if x0 >= XT else YS
    y0 = min(max(cy - h / 2, YT), ymax - h)
    return x0, y0, w, h

RINGS = [(a, b, tuple(r)) for a, b, r in CFG.get("rings", [])]

def card_frame(src_bgr, st, t=None):
    x0, y0, w, h = cam_rect(st)
    sx = CARD_W / (w * SS); f = 1.0
    if sx < 0.95:  # downscale: area-resample first (no aliasing), then subpixel warp
        f = sx; src_bgr = cv2.resize(src_bgr, (round(SW * f), round(SH * f)), interpolation=cv2.INTER_AREA)
    k = sx / f; X0, Y0 = x0 * SS * f, y0 * SS * f
    M = np.array([[k, 0, -X0 * k], [0, k, -Y0 * k]], np.float32)
    img = cv2.warpAffine(src_bgr, M, (CARD_W, CARD_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    amt = 0.5 if SS == 1 else 0.25
    bl = cv2.GaussianBlur(img, (0, 0), 1.6 if SS == 1 else 1.0)
    img = cv2.addWeighted(img, 1 + amt, bl, -amt, 0)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(img).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for a, b, (rx0, ry0, rx1, ry1) in (RINGS_OUT if SENT else RINGS):
        tt = t if SENT else st
        if a <= tt <= b:
            st_ = st; st = tt
            p = ease_out((st - a) / 0.5) * (1 - ease((st - (b - 0.4)) / 0.4))
            pulse = 0.5 + 0.5 * math.sin((st - a) * 5.0)
            m = 8 + 10 * (1 - ease_out((st - a) / 0.5))
            rs = CARD_W / w
            X0, Y0 = (rx0 - x0) * rs - m, (ry0 - y0) * rs - m
            X1, Y1 = (rx1 - x0) * rs + m, (ry1 - y0) * rs + m
            r = min((Y1 - Y0) / 2, 26)
            g = 6 + 10 * pulse
            d.rounded_rectangle((X0 - g, Y0 - g, X1 + g, Y1 + g), r + g, outline=PURPLE + (int(70 * p),), width=int(g))
            d.rounded_rectangle((X0, Y0, X1, Y1), r, outline=PURPLE + (int(255 * p),), width=6)
            st = st_
    pil.alpha_composite(ov)
    return np.array(pil.convert("RGB"), np.float32)

# ---------- scripts ----------
FB = lambda s: font("InterDisplay-SemiBold.otf", s)
COLS = {"i": INK, "p": PURPLE}
def L(lines): return [[(t, COLS[c]) for t, c in ln] for ln in lines]
_st = CFG["steps"]
STEPS = []
if SENT:
    starts = {}
    for (o, d, a, b), sn in zip(SEG_OUT, SENT):
        starts.setdefault(sn["step"], o)
    INTRO_END = starts.get(1, T_OUTRO)
    for n, stp in enumerate(_st):
        a_ = starts[n + 1]; b_ = starts.get(n + 2, T_OUTRO)
        STEPS.append((a_, b_, f"Passo {n + 1}", L(stp["lines"]), stp.get("fs", 72)))
for n, stp in (enumerate(_st) if not SENT else []):
    end = out_of(_st[n + 1]["t"]) if n + 1 < len(_st) else T_OUTRO
    STEPS.append((out_of(stp["t"]), end, f"Passo {n + 1}", L(stp["lines"]), stp.get("fs", 72)))
STEP_NAMES = [stp["name"] for stp in _st]
def fit(lines, maxw, size):
    while size > 40:
        f = FB(size)
        if all(sum(f.getlength(t + " ") for t, c in ln) <= maxw for ln in lines): return size
        size -= 4
    return size
TITLE = L(CFG["title"]); INTRO = L(CFG.get("intro", CFG["title"]))
TS = fit(TITLE, 1700, 118); IS = fit(INTRO, 600, 84)


def wipe(canvas_np, t, tc):
    """diagonal purple band sweeping across, fully covering at tc"""
    d = 0.32
    if not (tc - d <= t <= tc + d): return canvas_np
    p = (t - (tc - d)) / (2 * d)       # 0..1
    p = ease(p)
    span = W + H * 0.6
    lead = -H * 0.6 + p * (span * 2)   # leading edge x at top
    band = span
    im = Image.new("L", (W, H), 0)
    sk = H * 0.55
    poly = [(lead, 0), (lead - band, 0), (lead - band - sk, H), (lead - sk, H)]
    ImageDraw.Draw(im).polygon(poly, fill=255)
    m = np.array(im, np.float32)[..., None] / 255.0
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    col = np.array([88, 72, 230], np.float32) * (1 - yy * 0.3) + np.array([130, 110, 255], np.float32) * (yy * 0.3)
    return canvas_np * (1 - m) + col * m

def frame(t, src_rgb_card):
    base = BGIMG.astype(np.float32)
    canvas = None
    if t < T_TITLE:
        c = Image.fromarray(BGIMG).convert("RGBA")
        logo(c, W / 2 - 100, 220, 58, a=ease_out(t / 0.6))
        draw_block(c, [(ln, FB(TS)) for ln in TITLE],
                   t, 0.25, 9, W / 2, 360, align="center", stagger=0.09)
        pill(c, "Passo a passo", W / 2, 860, t, 1.0, 9)
        out = np.array(c.convert("RGB"), np.float32)
        return wipe(out, t, T_TITLE)
    if t >= T_OUTRO:
        tt = t - T_OUTRO
        c = Image.fromarray(BGIMG).convert("RGBA")
        logo(c, W / 2 - 100, 300, 58, a=ease_out(tt / 0.6))
        draw_block(c, [([("Vem conhecer", INK)], FB(124)), ([("a Belasis.", PURPLE)], FB(124))], tt, 0.35, 99, W / 2, 430, align="center", stagger=0.1)
        pill(c, "Inscreva-se no canal", W / 2, 830, tt, 1.2, 99, size=40)
        out = np.array(c.convert("RGB"), np.float32)
        return wipe(out, t, T_OUTRO)
    # ---- screen section ----
    st = src_of(t)
    intro = ease_out((t - T_TITLE) / 0.7)
    out = base * (1 - SHADOW * intro) + SHADOW_COL * SHADOW * intro
    card = src_rgb_card
    region = out[CARD_Y:CARD_Y + CARD_H, CARD_X:CARD_X + CARD_W]
    out[CARD_Y:CARD_Y + CARD_H, CARD_X:CARD_X + CARD_W] = region * (1 - MASK) + card * MASK
    c = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    logo(c, 100, 90, 44)
    # intro headline
    draw_block(c, [(ln, FB(IS)) for ln in INTRO],
               t, T_TITLE + 0.3, STEPS[0][0] - 0.35, 100, 330, stagger=0.08)
    for i, (a, b, lab, ls, fs) in enumerate(STEPS):
        endt = b - 0.35 if b < T_OUTRO else 999
        pill(c, lab, 100, 290, t, a + 0.05, endt, size=32, center=False)
        draw_block(c, [(l, FB(fs)) for l in ls], t, a + 0.15, endt, 100, 360, stagger=0.08)
    # vertical step list
    if t >= STEPS[0][0]:
        cur = max(i for i, s_ in enumerate(STEPS) if t >= s_[0])
        pa = ease_out((t - STEPS[0][0]) / 0.5)
        fnt = font("Inter-SemiBold.otf", 28); fn2 = font("Inter-SemiBold.otf", 24)
        lay = Image.new("RGBA", (620, 440), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        SP = 62 if len(STEP_NAMES) <= 5 else 56
        for i, n in enumerate(STEP_NAMES):
            y = 10 + i * SP
            if i < len(STEP_NAMES) - 1: d.line((26, y + 46, 26, y + SP + 10), fill=(PURPLE if i < cur else (215, 211, 235)) + (255,), width=3)
            if i == cur:
                d.rounded_rectangle((60, y, 60 + fnt.getlength(n) + 40, y + 44), 22, fill=PURPLE + (255,))
                d.text((80, y + 22), n, font=fnt, fill=(255, 255, 255, 255), anchor="lm")
                d.ellipse((4, y, 48, y + 44), fill=PURPLE + (255,))
                d.text((26, y + 23), str(i + 1), font=fn2, fill=(255, 255, 255, 255), anchor="mm")
            else:
                done = i < cur
                d.ellipse((4, y, 48, y + 44), fill=(255, 255, 255, 255), outline=(PURPLE if done else (215, 211, 235)) + (255,), width=3)
                d.text((26, y + 23), "✓" if False else str(i + 1), font=fn2, fill=(PURPLE if done else (150, 146, 170)) + (255,), anchor="mm")
                d.text((80, y + 22), n, font=fnt, fill=((60, 56, 90) if done else (150, 146, 170)) + (255,), anchor="lm")
        al = lay.getchannel("A").point(lambda v: int(v * pa)); lay.putalpha(al)
        c.alpha_composite(lay, (100, 660 if len(STEP_NAMES) <= 5 else 630))
    out = np.array(c.convert("RGB"), np.float32)
    out = wipe(out, t, T_TITLE)
    out = wipe(out, t, T_OUTRO)
    return out

def render(t0, t1, path):
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    tmp = path.replace(".mp4", ".part.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    dec = None
    s0 = max(0.0, src_of(max(t0, T_TITLE)) - 0.5)
    if t1 > T_TITLE - 0.1 and t0 < T_OUTRO + 0.1:
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.4f}", "-i", SRC, "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                               stdout=subprocess.PIPE)
    fsz = SW * SH * 3
    last = None; k = -1
    def opendec(pos):
        return subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{pos:.4f}", "-i", SRC, "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    for n in range(n0, n1):
        t = n / FPS
        card = None
        if T_TITLE <= t < T_OUTRO:
            st = src_of(t)
            want = int(round((st - s0) * FPS))
            if dec is None or want < k - 1 or want > k + 150:
                if dec: dec.kill()
                s0 = max(0.0, st - 0.3); dec = opendec(s0); k = -1; want = int(round((st - s0) * FPS))
            while k < want:
                buf = dec.stdout.read(fsz)
                if len(buf) < fsz: break
                last = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3); k += 1
            card = card_frame(last, st, t)
        f = frame(t, card)
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); rc = enc.wait()
    if dec: dec.kill()
    if rc == 0: os.replace(tmp, path)
    return rc

if __name__ == "__main__":
    if sys.argv[2] == "info": print(T_OUTRO, T_END, [round(x[0],2) for x in STEPS]); sys.exit()
    if sys.argv[2] == "still":
        for ts in sys.argv[3:]:
            t = float(ts); card = None
            if T_TITLE <= t < T_OUTRO:
                st = src_of(t)
                cap = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{st:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
                card = card_frame(np.frombuffer(cap, np.uint8).reshape(SH, SW, 3), st, t)
            Image.fromarray(np.clip(frame(t, card), 0, 255).astype(np.uint8)).save(f"{CFG['name']}_still_{ts}.jpg", quality=90)
    else:
        sys.exit(render(float(sys.argv[3]), float(sys.argv[4]), sys.argv[2]))
