# video-belasis

Skill do Claude que cria vídeos tutoriais narrados da Belasis (YouTube, 1920x1080), tanto de **novidades** (release notes, PR) quanto de **dúvidas** ("como cadastrar um novo profissional").

O Claude escreve o roteiro (para você aprovar), tira prints em alta resolução do belasis.app (inclusive o layout de celular), gera a narração com a voz Fola do Gemini, sincroniza cada frase com a tela e os destaques, e renderiza o vídeo no estilo da marca.

## Como usar
Digite no Claude `/video-belasis` e o que o vídeo deve ensinar:

```
/video-belasis como cadastrar um novo profissional
/video-belasis novidade: busca de cliente direto na agenda (Principal > Agenda > Buscar)
/video-belasis <cole aqui as release notes ou a descrição do PR>
```

O Claude mostra o roteiro para aprovação antes de gerar a voz e o vídeo. Se o tutorial termina num formulário (cadastrar, salvar), ele pergunta antes se pode criar um registro de teste na conta de demonstração ou se o vídeo para antes de salvar.

## Como instalar
- **claude.ai / app do Claude:** baixe `video-belasis.zip` (ou compacte a pasta `video-belasis/`) e envie em **Configurações → Capabilities → Skills**. Num plano Team/Enterprise, quem administra pode disponibilizar para a organização toda.
- **Claude Code:** copie a pasta `video-belasis/` para `~/.claude/skills/` (só para você) ou para `.claude/skills/` de um repositório (para todo mundo que usar o repositório).

O `SKILL.md` já traz o código do kit embutido, então a skill funciona sozinha. A pasta `kit/` tem os mesmos arquivos separados, e `exemplo/video.json` é a configuração completa do vídeo "Busca de cliente na agenda" (versão 5.9.27).

## Conector de voz para o time
A pasta `mcp-gemini-voz/` tem um conector MCP que gera a narração pela API do Gemini (voz Fola), sem abrir o AI Studio. É publicado uma vez na Vercel e serve para o time todo; não guarda nada, só gera e devolve o áudio. Passo a passo em `mcp-gemini-voz/README.md`.

## Do que precisa
- Claude in Chrome com o belasis.app logado numa conta de demonstração.
- Para a voz: o conector Gemini Voz ou, sem ele, o Gemini AI Studio logado no mesmo Chrome.
- No ambiente do Claude: python3 com numpy, opencv e Pillow, e ffmpeg.
