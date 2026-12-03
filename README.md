# belasis-tutorial-video

Skill do Claude que cria vídeos tutoriais narrados da Belasis (YouTube, 1920x1080) a partir de uma descrição de novidade, release notes ou PR.

O Claude escreve o roteiro (para você aprovar), tira prints em alta resolução do belasis.app (inclusive o layout de celular), gera a narração no Gemini AI Studio com a voz Fola, sincroniza cada frase com a tela e os destaques, e renderiza o vídeo no estilo da marca.

## Como instalar
- **claude.ai / app do Claude:** Configurações → Capabilities → Skills → enviar a pasta `belasis-tutorial-video/` (compactada em .zip).
- **Claude Code:** copie a pasta `belasis-tutorial-video/` para `~/.claude/skills/`.

O `SKILL.md` já traz o código do kit embutido, então a skill funciona sozinha. A pasta `kit/` tem os mesmos arquivos separados, para quem quiser rodar ou editar à parte, e `exemplo/video.json` é a configuração completa do vídeo "Busca de cliente na agenda" (versão 5.9.27).

## Conector de voz para o time
A pasta `mcp-gemini-voz/` tem um conector MCP que gera a narração pela API do Gemini (voz Fola), sem abrir o AI Studio. Veja o passo a passo em `mcp-gemini-voz/README.md`.

## Do que precisa
- Claude in Chrome com o belasis.app logado numa conta de demonstração.
- Para a voz: o conector **Gemini Voz** (pasta `mcp-gemini-voz/`, publicado uma vez na Cloudflare para o time todo) ou o Gemini AI Studio logado no mesmo Chrome.
- No ambiente do Claude: python3 com numpy, opencv e Pillow, e ffmpeg.

## Uso
Peça ao Claude, por exemplo: "Faz um vídeo tutorial da novidade: agora dá para buscar o cliente direto na agenda (Principal > Agenda > Buscar)".
