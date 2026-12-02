"""Junta 4 capturas 'zoom' (Retina 2x) numa tela em alta resolucao.
uso: python3 stitch.py saida.png W H tl.png tr.png bl.png br.png
W,H = viewport CSS (window.innerWidth, altura visivel). Capturas nas regioes:
  tl=[0,0,W//2,H//2]  tr=[W//2,0,W,H//2]  bl=[0,H//2,W//2,H]  br=[W//2,H//2,W,H]"""
import sys
from PIL import Image
o, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); a, b = W // 2, H // 2
q = [Image.open(p).convert("RGB") for p in sys.argv[4:8]]
s = q[0].width / a
c = Image.new("RGB", (round(W * s), round(H * s)), "white")
for im, (x, y) in zip(q, [(0, 0), (a, 0), (0, b), (a, b)]):
    c.paste(im, (round(x * s), round(y * s)))
c.save(o); print(o, c.size, "escala", round(s, 3))
