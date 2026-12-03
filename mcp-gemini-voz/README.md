# Conector "Gemini Voz" (MCP na Vercel)

Conector para o Claude gerar narrações com o **Gemini TTS** (modelo `gemini-3.8-flash-tts`, voz **Fola**, estilo dos vídeos Belasis) sem abrir o AI Studio. Fica hospedado na Vercel, então serve para o time todo. **Não guarda nada:** gera o áudio, devolve na resposta e pronto.

| Ferramenta | O que faz |
|---|---|
| `gerar_narracao` | Gera o WAV (24 kHz, mono) a partir do texto. Aceita `<long pause>` e `<short pause>`. Padrões: voz Fola, estilo Belasis e "Belasis" falado como "Bela Sis" (endereços como belasis.app ficam como estão). Até ~65 s de fala por chamada. |
| `listar_vozes` | Lista as vozes disponíveis na sua conta do Gemini, com filtro (ex.: `Fola`, `pt-BR`). |

## O que você precisa
- Uma conta na **Vercel**. Para uso da empresa, o plano **Pro** (o Hobby é só para uso pessoal, pelas regras da Vercel).
- Uma **chave da API do Gemini**: aistudio.google.com → Get API key. Defina um limite de gastos no Google Cloud.

## Publicar (pelo painel, sem instalar nada)
1. Na Vercel: **Add New → Project → Import Git Repository** e escolha `belasis-tutorial-video`.
2. Em **Root Directory**, escolha `mcp-gemini-voz`. Framework: **Other**.
3. Em **Environment Variables**, adicione:
   - `GEMINI_API_KEY`: a chave do Gemini.
   - `ACCESS_TOKENS`: um token longo e aleatório (ex.: gerado com `openssl rand -hex 24`). Pode ter vários separados por vírgula, um por time ou pessoa; para cortar o acesso de alguém, remova o token e faça um novo deploy.
4. **Deploy.** Abra `https://<seu-projeto>.vercel.app/`: deve aparecer "servidor MCP no ar".

Opcionais: `DEFAULT_VOICE` (padrão `Fola`), `DEFAULT_MODEL`, `DEFAULT_STYLE`, `PRONUNCIATIONS` (JSON, ex.: `{"Belasis":"Bela Sis","PIX":"pix"}`).

Pelo terminal, o mesmo: `cd mcp-gemini-voz && npx vercel` e depois `npx vercel env add GEMINI_API_KEY` / `ACCESS_TOKENS` e `npx vercel --prod`.

## Conectar no Claude
Endereço do conector: `https://<seu-projeto>.vercel.app/mcp/<TOKEN>`

- **Plano Team/Enterprise:** quem administra a organização adiciona uma vez, em **Configurações da organização → Conectores → Adicionar conector personalizado**; o time todo passa a ver o conector e cada pessoa ativa nas próprias configurações.
- **Plano individual:** **Configurações → Conectores → Adicionar conector personalizado**, com o mesmo endereço.

Teste pedindo ao Claude: "use o Gemini Voz para listar as vozes com filtro Fola" e depois "gere uma narração curta de teste".

## Segurança
- O token no endereço é a senha do conector: quem tiver o endereço gera áudio na conta do Gemini. Não publique o endereço.
- A chave do Gemini fica só nas variáveis de ambiente da Vercel; o Claude nunca a vê.
