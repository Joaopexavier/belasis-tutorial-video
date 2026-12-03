---
name: video-belasis
description: Cria vídeos tutoriais narrados da Belasis (YouTube 1920x1080), de novidades (release notes, PR) ou de dúvidas ("como cadastrar um novo profissional"), com prints HD do belasis.app e voz do Gemini. Use quando o usuário digitar /video-belasis ou pedir um vídeo tutorial da Belasis.
---

# /video-belasis

Cria um vídeo tutorial horizontal (1920x1080, 30 fps, ~40 a 60 s) no estilo da marca Belasis: abertura com título que entra palavra por palavra, transição diagonal roxa, tela do sistema num cartão com zoom e anéis roxos destacando o que a narração fala, título e lista de passos na lateral, cartela final "Vem conhecer a Belasis". A narração é uma voz feminina do Gemini, sincronizada frase a frase com a imagem.

## Como usar
O usuário digita `/video-belasis` seguido do que quer no vídeo, por exemplo:
- `/video-belasis como cadastrar um novo profissional`
- `/video-belasis novidade: busca de cliente direto na agenda (Principal > Agenda > Buscar)`
- `/video-belasis` + release notes ou descrição de PR colada (gera um vídeo por novidade visível para o cliente)

Se vier só `/video-belasis`, sem nada depois, pergunte em uma frase o que o vídeo deve ensinar (uma novidade, uma dúvida ou um texto de release notes) e siga a partir da resposta.

**Dois tipos de vídeo** (descubra pelo pedido; na dúvida, pergunte):
- **Novidade** (release notes, PR, "agora dá para..."): mostra o que mudou. A abertura começa com "Novidade na Bela Sis:".
- **Dúvida / como fazer** ("como cadastrar...", "como configurar..."): ensina uma tarefa do começo ao fim. A abertura apresenta a tarefa, ex.: "Quer cadastrar um novo profissional na Bela Sis? É rapidinho, vem comigo." O vídeo vai do menu até o botão final.

## Do que precisa
- **Claude in Chrome** conectado num Chrome com o **belasis.app logado** numa conta de demonstração (pergunte qual salão usar; nunca use dados de clientes reais sem o usuário confirmar).
- Para a voz: o conector **Gemini Voz** (MCP do time na Vercel, veja `mcp-gemini-voz/` no repositório da skill) ou, sem ele, o **Gemini AI Studio** (aistudio.google.com) logado no mesmo Chrome.
- No workspace: python3 com numpy, opencv (`cv2`), Pillow, e ffmpeg. Verifique com `python3 -c "import numpy, cv2, PIL"` e `ffmpeg -version`; instale o que faltar (`pip install numpy opencv-python-headless pillow --break-system-packages`). Fonte Inter (`fonts-inter`) deixa o visual fiel; sem ela o kit usa DejaVu.
- O kit (3 arquivos no fim desta skill). Na primeira vez da conversa, grave-os numa pasta `belasis-kit/` do workspace exatamente como estão.

## Regras de segurança no sistema
- Só navegar e abrir telas. Não salvar, enviar, excluir ou criar dados sem o usuário confirmar no chat. Se uma tela exige dados (ex.: comanda nova), pergunte antes ou mostre só até onde não grava nada.
- Nunca digitar senha. Se cair na tela de login, peça para o usuário entrar.
- Antes de usar um print, procure telefone, CPF, e-mail e valores de clientes reais; borre com Pillow (`GaussianBlur(9)` na região).

## Fluxo

### 1. Entender o pedido
- **Novidade:** leia a descrição e separe só o que o cliente do salão vê. Um vídeo por novidade.
- **Dúvida:** descubra o caminho completo navegando no belasis.app (menu → tela → formulário → botão final) antes de escrever.
- Se o tutorial termina num formulário que grava dados (cadastrar, salvar, enviar), pergunte já nesta etapa, junto com a aprovação do roteiro: pode criar um registro de teste na conta de demonstração (ex.: profissional "Teste Vídeo"), ou o vídeo para no formulário preenchido, sem salvar? Siga a resposta e, se criar algo de teste, ofereça apagar no fim.

### 2. Roteiro (aprovação obrigatória)
Escreva e mostre ao usuário antes de gerar voz:
- **Abertura** (passo 0): 1 a 2 frases. Novidade: começa com "Novidade na Bela Sis:". Dúvida: apresenta a tarefa ("Quer cadastrar um novo profissional na Bela Sis? É rapidinho.").
- **3 a 5 passos**, cada um com 1 a 3 frases curtas, em tom de conversa com uma dona de salão.
- Para cada frase, diga qual tela aparece e o que fica destacado. O que a voz fala precisa ser o que está na tela naquele momento.
- Título de cada passo: 2 linhas curtas (ex.: "Clique em" / "Buscar."), nome curto do passo para a lista lateral.

### 3. Capturar as telas em alta resolução
O print comum do Chrome sai reduzido e fica borrado no zoom do vídeo. Use a ação `zoom` (que devolve pixels reais de tela Retina):
1. Tire um `screenshot` normal e anote o "coordinate frame" (largura W x altura H do viewport em pixels CSS). Se o `zoom` reclamar "Region exceeds viewport boundaries (WxH)", use esses números.
2. Mova o mouse para um canto vazio (`hover`), senão o cursor sai no print.
3. Faça 4 `zoom` com `save_to_disk: true` e **sem o parâmetro `scale`** (ele reduz o arquivo salvo): `[0,0,W/2,H/2]`, `[W/2,0,W,H/2]`, `[0,H/2,W/2,H]`, `[W/2,H/2,W,H]` (W/2 e H/2 arredondados para baixo).
4. `python3 belasis-kit/stitch.py tela.png W H tl.png tr.png bl.png br.png` junta numa imagem ~2x. Se só metade da tela mudou entre dois estados, reaproveite as capturas da metade igual.
5. A ação `zoom` tira o foco da página (fecha campos de busca abertos): depois de capturar, clique de novo antes de digitar.
6. Anote, em pixels CSS do screenshot normal, os retângulos `[x0,y0,x1,y1]` que vão ganhar anel e a área de foco de cada frase.

**Telas de celular.** Quando a novidade for do app no celular, mostre o layout mobile de verdade. O modo dispositivo do DevTools não abre pela extensão; use o `javascript_tool` na aba do belasis.app (troque `/calendar` pela página):
```js
document.open(); document.write('<html><body style="margin:0;background:#e9e9ef;display:flex;justify-content:center;align-items:flex-start;padding-top:12px;overflow:hidden"><iframe src="/calendar" style="width:390px;height:calc(100vh - 24px);border:0;border-radius:24px;background:#fff;box-shadow:0 8px 30px rgba(0,0,0,.15)"></iframe></body></html>'); document.close()
```
Espere ~7 s, navegue clicando dentro do aparelho e capture a tela inteira com os mesmos 4 `zoom`. Feche a aba no fim (ela volta ao normal ao recarregar).

### 4. Montar o `video.json`
Uma pasta por vídeo com os prints, a narração e o `video.json`:
- `title`: cartela de abertura; `intro`: título lateral da abertura. Cada linha é uma lista de trechos `["texto","i"]` (tinta escura) ou `["texto","p"]` (roxo).
- `steps`: um por passo (passo 1 em diante), com `name` (lista lateral), `lines` (título) e `fs` opcional (tamanho, padrão 72; use 62 a 64 para linhas longas).
- `shots`: nome → arquivo do print. `css_scale`: 2 para prints feitos com o `stitch.py`.
- `script`: uma entrada por frase, na ordem da fala: `step` (0 = abertura), `text` (o que aparece no roteiro), `say` opcional (texto falado, se diferente), `shot`, `focus` opcional (área em CSS para a câmera aproximar; sem ele mostra a tela toda), `rings` opcional `[[início, fim, [x0,y0,x1,y1]], ...]` com início e fim em fração da frase (0 a 1).
- `audio`: arquivo da narração; `out`: nome do vídeo final.

Exemplo (vídeo "Busca de cliente na agenda", parte do roteiro):
```json
{
 "name": "busca",
 "out": "Belasis_Busca_de_cliente_na_agenda.mp4",
 "audio": "narracao.wav",
 "css_scale": 2,
 "title": [
  [
   [
    "Nova busca de",
    "i"
   ]
  ],
  [
   [
    "cliente",
    "p"
   ]
  ],
  [
   [
    "na agenda.",
    "i"
   ]
  ]
 ],
 "intro": [
  [
   [
    "Busca de",
    "i"
   ]
  ],
  [
   [
    "cliente",
    "p"
   ]
  ],
  [
   [
    "na agenda.",
    "i"
   ]
  ]
 ],
 "steps": [
  {
   "name": "Buscar",
   "lines": [
    [
     [
      "Clique em",
      "i"
     ]
    ],
    [
     [
      "Buscar.",
      "p"
     ]
    ]
   ]
  },
  {
   "name": "Digitar o cliente",
   "lines": [
    [
     [
      "Digite nome,",
      "i"
     ]
    ],
    [
     [
      "apelido ou telefone.",
      "p"
     ]
    ]
   ],
   "fs": 64
  },
  {
   "name": "Ver os horários",
   "lines": [
    [
     [
      "Veja só os",
      "i"
     ]
    ],
    [
     [
      "horários dele.",
      "p"
     ]
    ]
   ]
  },
  {
   "name": "Status no filtro",
   "lines": [
    [
     [
      "Confira os status",
      "i"
     ]
    ],
    [
     [
      "no filtro.",
      "p"
     ]
    ]
   ]
  }
 ],
 "shots": {
  "agenda": "s0_agenda.png",
  "campo": "s1_campo.png",
  "resultado": "s2_resultado.png",
  "filtro": "s3_filtro.png",
  "cel_agenda": "mob0_agenda.png",
  "cel_filtros": "mob1_filtros.png"
 },
 "script": [
  {
   "step": 0,
   "shot": "agenda",
   "text": "Novidade na Bela Sis: agora você encontra os horários de um cliente direto na agenda, sem precisar procurar coluna por coluna."
  },
  {
   "step": 1,
   "shot": "agenda",
   "text": "No topo da agenda, clique em Buscar.",
   "focus": [
    700,
    0,
    1200,
    180
   ],
   "rings": [
    [
     0.15,
     1,
     [
      840,
      10,
      936,
      40
     ]
    ]
   ]
  },
  {
   "step": 2,
   "shot": "campo",
   "text": "Digite o nome, o apelido ou o telefone do cliente.",
   "focus": [
    700,
    0,
    1200,
    180
   ],
   "rings": [
    [
     0,
     1,
     [
      718,
      9,
      938,
      41
     ]
    ]
   ]
  },
  {
   "step": 4,
   "shot": "filtro",
   "text": "Se o cliente não aparecer, clique em Filtrar e confira os status marcados.",
   "focus": [
    880,
    0,
    1250,
    490
   ],
   "rings": [
    [
     0,
     0.4,
     [
      1093,
      10,
      1182,
      40
     ]
    ],
    [
     0.4,
     1,
     [
      924,
      262,
      1180,
      476
     ]
    ]
   ]
  },
  {
   "step": 4,
   "shot": "cel_filtros",
   "text": "No celular, o campo Buscar cliente fica dentro de Filtros.",
   "rings": [
    [
     0.1,
     1,
     [
      540,
      72,
      885,
      113
     ]
    ]
   ]
  }
 ]
}
```

### 5. Gerar a narração
1. `python3 belasis-kit/build.py video.json --tts` imprime o texto pronto, já com `<long pause> <long pause>` entre os passos.
2. Regras do texto falado: números e horários por extenso ("às duas da tarde"); e-mails como são falados. Gere o vídeo inteiro numa única narração, para a voz ficar igual do começo ao fim.

**Com o conector Gemini Voz (preferido).** Se a conversa tem a ferramenta `gerar_narracao` (conector MCP "Gemini Voz", do time), chame-a com `texto` = o texto do passo 1 e `nome_arquivo` = o `name` do vídeo. Os padrões já são a voz **Fola**, o modelo Gemini 3.8 Flash TTS, o estilo abaixo e a troca de "Belasis" por "Bela Sis" na fala; não precisa repetir. O conector não guarda nada: o WAV vem só no resultado da ferramenta. Procure o arquivo de áudio que o resultado gerou (ex.: o mais recente em `/tmp/claude-tool-results/`) e copie-o para a pasta do vídeo. Se o áudio não aparecer como arquivo, use o caminho sem o conector abaixo. Narrações com mais de ~65 s: gere em duas chamadas (cortando entre passos) e junte os WAVs com ffmpeg.
Se `gerar_narracao` disser que a voz não existe, rode `listar_vozes` com filtro `Fola` ou `pt-BR` e escolha uma voz feminina brasileira parecida, avisando o usuário.

**Sem o conector (AI Studio no navegador).**
1. Escreva **"Bela Sis"** no lugar de "Belasis" no texto (pronúncia com S, de "sistema").
2. Abra aistudio.google.com → Generate speech (Gerar fala). Modelo Gemini Flash TTS (o mais recente), modo de um falante, voz **Fola**. No campo de estilo/instruções, cole:
   > Português do Brasil, sotaque neutro. Fale como uma pessoa de verdade conversando com uma amiga dona de salão, não como quem lê um texto: tom caloroso e descontraído, com sorriso na voz, entonação variada, pequenas respirações naturais e ritmo de conversa, ágil mas sem pressa. Nada robótico ou publicitário.
3. Cole o texto, gere, ouça o começo e baixe o WAV (download precisa de permissão do usuário).
4. Traga o arquivo para o workspace: se a conversa tem a pasta Downloads do computador conectada, use as ferramentas do dispositivo (`device_stage_files`); senão peça para o usuário anexar o WAV no chat.

Salve o áudio como o `audio` do `video.json`.

### 6. Sincronizar, conferir e renderizar
1. `python3 belasis-kit/build.py video.json --split` mostra o tempo de cada frase. Se alguma frase ficar com duração absurda (ex.: 0,2 s), a voz pulou pausas: gere a voz de novo ou junte as frases no `script`.
2. `python3 belasis-kit/build.py video.json --still 6 15 25 ...` gera quadros de teste. Olhe os momentos mais cheios (cada passo e o fim): título cabendo, anel em cima do elemento certo, zoom mostrando o que a voz fala, nada sensível visível. Corrija o `video.json` e repita.
3. `python3 belasis-kit/build.py video.json` renderiza (~1 a 2 min). Confira a duração com ffprobe.

### 7. Entregar
Envie o vídeo no chat. Nome do arquivo: `Belasis_<Tema>.mp4` para dúvidas e `Belasis_<versão>_<Tema>.mp4` para novidades. Se o usuário pediu uma pasta no computador e ela está conectada, grave lá também, junto com o roteiro em `.md`.

## Arquivos do kit
Grave cada bloco abaixo como arquivo em `belasis-kit/`, sem alterar nada.

### belasis-kit/build.py
```python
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
        c = Image.new("RGB", (FW * SS, FH * SS), im.getpixel((2, 2))); c.paste(im, (round(ox * SS), TOP * SS))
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
```

### belasis-kit/stitch.py
```python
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
```

### belasis-kit/render.py
```python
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
```
