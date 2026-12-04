"""Kit de video tutorial Belasis.
uso:
  python3 build.py video.json --tts      -> imprime o texto para colar no gerador de voz
  python3 build.py video.json --split    -> corta narracao.wav em frases (salva <name>_frases.json) e mostra os tempos
  python3 build.py video.json --still 8 20 35 -> quadros de teste (<name>_still_T.jpg)
  python3 build.py video.json            -> video final
Coordenadas (focus, rings) sao em pixels CSS do print (largura do print / css_scale)."""
import sys, os, json, re, subprocess, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
P = sys.argv[1]; V = json.load(open(P)); BASE = os.path.dirname(os.path.abspath(P))
name = V["name"]; W_ = os.path.join(BASE, f"_{name}"); os.makedirs(W_, exist_ok=True)
S = V.get("script"); SR = 48000
def pth(p): return p if os.path.isabs(p) else os.path.join(BASE, p)

if "--tts" in sys.argv:
    out, last = [], None
    for s in S:
        if last is not None and s["step"] != last: out.append("<long pause> <long pause>")
        out.append(s.get("say", s["text"])); last = s["step"]
    print(" ".join(out)); sys.exit()

# ---------- 1. narracao -> frases ----------
def split():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", pth(V["audio"]), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32); n = len(a) // 160
    db = 20 * np.log10(np.sqrt((a[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9); sil = db < -42
    runs, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]: j += 1
            runs.append((i / 100, j / 100)); i = j
        else: i += 1
    sp = np.where(~sil)[0]; st, en = sp[0] / 100, sp[-1] / 100
    cand = [r for r in runs if r[0] > st and r[1] < en and r[1] - r[0] >= 0.15]
    N = len(S); step = [s["step"] for s in S]
    if N == 1: return [[st, en]]
    w = np.array([len(s.get("say", s["text"])) for s in S], float); exp = w / w.sum() * (en - st - 0.5 * (N - 1))
    M = len(cand); INF = 1e18
    assert M >= N - 1, "poucas pausas no audio: gere de novo com pausas entre as frases"
    sc = lambda x, y, i: ((y - x - exp[i]) / max(exp[i], 1.5)) ** 2
    bonus = lambda c, i: (2.5 if step[i] != step[i + 1] else 1.2) * min(c[1] - c[0], 1.0)
    dp = np.full((M, N - 1), INF); bk = -np.ones((M, N - 1), int)
    for j in range(M): dp[j, 0] = sc(st, cand[j][0], 0) - bonus(cand[j], 0)
    for m in range(1, N - 1):
        for j in range(m, M):
            best, bp = INF, -1
            for p in range(m - 1, j):
                if dp[p, m - 1] < INF:
                    v = dp[p, m - 1] + sc(cand[p][1], cand[j][0], m)
                    if v < best: best, bp = v, p
            if bp >= 0: dp[j, m] = best - bonus(cand[j], m); bk[j, m] = bp
    best, bj = INF, -1
    for j in range(M):
        v = dp[j, N - 2] + sc(cand[j][1], en, N - 1)
        if v < best: best, bj = v, j
    cuts, j = [], bj
    for m in range(N - 2, -1, -1): cuts.append(cand[j]); j = bk[j, m]
    cuts = cuts[::-1]; rng, prev = [], st
    for c in cuts: rng.append([round(prev, 2), round(c[0], 2)]); prev = c[1]
    rng.append([round(prev, 2), round(en, 2)])
    return rng
FR = os.path.join(W_, "frases.json")
if "--split" in sys.argv or not os.path.exists(FR) or os.path.getmtime(FR) < os.path.getmtime(pth(V["audio"])):
    rng = split(); json.dump(rng, open(FR, "w"))
    for s, (a, b) in zip(S, rng):
        print(f"{a:6.2f}-{b:6.2f}  ({b - a:4.1f}s)  {s['text']}")
    if "--split" in sys.argv: sys.exit()
rng = json.load(open(FR))

# ---------- 2. fonte de video: um print por frase, 10 s cada, 2560x1440 ----------
HOLD = 10; SS = 2; FW, FH, BAND, TOP = 1280, 720, 616, 52
cs = V.get("css_scale", 2)          # pixels do print por pixel CSS (Retina = 2)
shots = V["shots"]; geo = {}
for k, p in shots.items():
    im = Image.open(pth(p)); cw, ch = im.width / cs, im.height / cs
    kk = min(FW / cw, BAND / ch); geo[k] = (kk, (FW - cw * kk) / 2, TOP, im)
def T(k, r):
    kk, ox, oy, _ = geo[k]; return [r[0] * kk + ox, r[1] * kk + oy, r[2] * kk + ox, r[3] * kk + oy]
def camfor(s):
    if not s.get("focus"): return [640, 360, 990]
    x0, y0, x1, y1 = T(s["shot"], s["focus"])
    w = min(max((x1 - x0) * 1.2, (y1 - y0) * 1.2 / 0.618, 380), 990)
    return [(x0 + x1) / 2, (y0 + y1) / 2, w]
src = os.path.join(W_, "fonte.mp4"); sig = json.dumps([[s["shot"], os.path.getmtime(pth(shots[s["shot"]]))] for s in S])
need = not (os.path.exists(src) and os.path.exists(src + ".sig") and open(src + ".sig").read() == sig)
if need:
    frames = {}
    for k in {s["shot"] for s in S}:
        kk, ox, oy, im = geo[k]; im = im.convert("RGB")
        im = im.resize((round(im.width / cs * kk * SS), round(im.height / cs * kk * SS)), Image.LANCZOS)
        c = Image.new("RGB", (FW * SS, FH * SS), im.getpixel((im.width // 2, im.height - 3))); x0 = round(ox * SS); c.paste(im, (x0, TOP * SS))
        if x0 > 0:  # margens laterais: estica a borda do proprio print (sem faixa de outra cor)
            c.paste(im.crop((0, 0, 1, im.height)).resize((x0, im.height)), (0, TOP * SS))
            c.paste(im.crop((im.width - 1, 0, im.width, im.height)).resize((FW * SS - x0 - im.width, im.height)), (x0 + im.width, TOP * SS))
        q = os.path.join(W_, f"f_{k}.png"); c.save(q); frames[k] = q
    lst = "".join(f"file '{frames[s['shot']]}'\nduration {HOLD}\n" for s in S) + f"file '{frames[S[-1]['shot']]}'\n"
    open(os.path.join(W_, "src.txt"), "w").write(lst)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(W_, "src.txt"), "-vf", "fps=30,format=yuv444p",
                    "-c:v", "libx264", "-crf", "12", "-tune", "stillimage", "-preset", "veryfast", src], check=True)
    open(src + ".sig", "w").write(sig)

# ---------- 3. audio montado + config do renderizador ----------
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", pth(V["audio"]), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
au = np.frombuffer(raw, np.float32).reshape(-1, 2)
f8 = int(0.008 * SR); ramp = np.linspace(0, 1, f8, dtype=np.float32)[:, None]
parts = [np.zeros((3 * SR, 2), np.float32)]; sent = []; cam = []; prev = None
for i, (s, (a, b)) in enumerate(zip(S, rng)):
    seg = au[int(max(0, a - 0.03) * SR):int((b + 0.08) * SR)].copy(); seg[:f8] *= ramp; seg[-f8:] *= ramp[::-1]
    nxt = S[i + 1]["step"] if i + 1 < len(S) else -1
    pause = 0.65 if nxt != s["step"] else 0.28; lead = 0.2 if i == 0 else 0.0
    blk = np.zeros((int(round((lead + len(seg) / SR + pause) * SR)), 2), np.float32)
    blk[int(lead * SR):int(lead * SR) + len(seg)] = seg; parts.append(blk)
    c = camfor(s); t0 = i * HOLD
    cam += [[t0, *(prev or c)], [t0 + 1.6, *c], [t0 + HOLD - 0.05, *c]]; prev = c
    rings = [[r[0], r[1], [round(v) for v in T(s["shot"], r[2])]] for r in s.get("rings", [])]
    sent.append({"d": len(blk) / SR, "a": t0 + 0.02, "b": t0 + HOLD - 0.05, "step": s["step"], "rings": rings})
parts.append(np.zeros((4 * SR, 2), np.float32))
cfg = {"name": os.path.join(W_, name), "src": src, "src_scale": SS, "bounds": [52, 668, 668, 0], "title": V["title"],
       "intro": V.get("intro", V["title"]), "steps": V["steps"], "cam": cam, "keep": [[0, 1]], "sent": sent}
cfgp = os.path.join(W_, "cfg.json"); json.dump(cfg, open(cfgp, "w"), ensure_ascii=False)
af = os.path.join(W_, "audio.f32"); np.concatenate(parts).tofile(af)
R = os.path.join(HERE, "render.py")
T_OUTRO, T_END = map(float, subprocess.run(["python3", R, cfgp, "info"], capture_output=True, text=True, check=True).stdout.split()[:2])
print(name, "duracao", round(T_END, 1), "s")
if "--still" in sys.argv:
    ts = sys.argv[sys.argv.index("--still") + 1:]
    subprocess.run(["python3", R, cfgp, "still"] + ts, check=True)
    for t in ts: print(os.path.join(W_, f"{name}_still_{t}.jpg"))
    sys.exit()
mid = round((3 + T_OUTRO) / 2, 2); segs = [(0, 3), (3, mid), (mid, T_OUTRO), (T_OUTRO, T_END)]
pp = [os.path.join(W_, f"p{i}.mp4") for i in range(4)]
procs = [subprocess.Popen(["python3", R, cfgp, pp[i], str(a), str(b)]) for i, (a, b) in enumerate(segs)]
assert all(p.wait() == 0 for p in procs), "falha no render"
open(os.path.join(W_, "parts.txt"), "w").write("".join(f"file '{p}'\n" for p in pp))
vv = os.path.join(W_, "v.mp4"); out = pth(V.get("out", f"{name}.mp4"))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(W_, "parts.txt"), "-c", "copy", vv], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vv, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", af, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-af", "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
print("pronto:", out)
