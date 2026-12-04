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

O `SKILL.md` já traz o código do kit embutido, então a skill funciona sozinha. A pasta `kit/` tem os mesmos arquivos separados, e `exemplo/` tem as configurações completas de dois vídeos: "Busca de cliente na agenda" (novidade) e "Como cadastrar um novo profissional" (dúvida).

## Custo
Zero além do plano do Claude. A voz sai do Gemini AI Studio de cada pessoa, pelo Chrome, no plano grátis (cerca de 10 gerações por dia por conta Google; cada vídeo usa uma). Não há servidor nem chave de API para manter.

## Do que precisa
- Claude in Chrome com o belasis.app logado numa conta de demonstração.
- Gemini AI Studio logado no mesmo Chrome (voz grátis).
- App desktop do Claude com a pasta Downloads conectada (ou anexar o áudio no chat).
- No ambiente do Claude: python3 com numpy, opencv e Pillow, e ffmpeg.
