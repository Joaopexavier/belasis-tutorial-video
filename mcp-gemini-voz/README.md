# Conector "Gemini Voz" (MCP)

Conector para o Claude gerar narrações com o **Gemini TTS** (modelo `gemini-3.8-flash-tts`, voz **Fola**, estilo dos vídeos Belasis) sem abrir o AI Studio. Ele fica hospedado na Cloudflare, então funciona para o time todo, com qualquer computador desligado.

Ferramentas que o Claude passa a ter:

| Ferramenta | O que faz |
|---|---|
| `gerar_narracao` | Gera o WAV (24 kHz, mono) a partir do texto. Aceita `<long pause>` e `<short pause>`. Padrões: voz Fola, estilo Belasis e troca de "Belasis" por "Bela Sis" na fala (endereços como belasis.app ficam como estão). Devolve o áudio no resultado e um link de download válido por 24 h. |
| `listar_vozes` | Lista as vozes disponíveis na sua conta do Gemini, com filtro (ex.: `Fola`, `pt-BR`). |

## O que você precisa
- Uma conta na **Cloudflare** (grátis para criar). O plano **Workers Paid (US$ 5/mês)** é recomendado: cada narração mexe com ~2 MB de áudio, e o plano grátis limita o processamento a 10 ms por chamada, o que pode dar erro em narrações longas.
- Uma **chave da API do Gemini**: aistudio.google.com → Get API key. Narração usa a cota/faturamento dessa chave; defina um limite de gastos no Google Cloud.

## Publicar pelo painel da Cloudflare (sem instalar nada)
1. **Workers & Pages → Create → Worker** ("Start with Hello World"), nome `gemini-voz`, **Deploy**.
2. **Edit code**: apague o conteúdo, cole o `worker.js` inteiro e clique em **Deploy**.
3. **Settings → Variables and Secrets**, adicione como **Secret**:
   - `GEMINI_API_KEY`: a chave do Gemini.
   - `ACCESS_TOKENS`: um token longo e aleatório (ex.: gerado com `openssl rand -hex 24`). Pode ter vários separados por vírgula, um por time ou pessoa; para cortar o acesso de alguém, é só remover o token.
4. **Links de download (recomendado)**: em **R2**, crie o bucket `gemini-voz-audio`; no Worker, **Settings → Bindings → Add → R2 bucket**, nome da variável `AUDIO`, bucket `gemini-voz-audio`. Em **Settings → Triggers → Cron**, adicione `17 6 * * *` para apagar os áudios com mais de 24 h.
5. Abra `https://gemini-voz.<sua-conta>.workers.dev/`: deve aparecer "servidor MCP no ar".

Opcionais (Variables, texto simples): `DEFAULT_VOICE` (padrão `Fola`), `DEFAULT_MODEL`, `DEFAULT_STYLE`, `PRONUNCIATIONS` (JSON, ex.: `{"Belasis":"Bela Sis","PIX":"pix"}`).

### Ou pelo terminal
```bash
cd mcp-gemini-voz
npx wrangler login
npx wrangler r2 bucket create gemini-voz-audio
npx wrangler secret put GEMINI_API_KEY
npx wrangler secret put ACCESS_TOKENS
npx wrangler deploy
```

## Conectar no Claude
Endereço do conector: `https://gemini-voz.<sua-conta>.workers.dev/mcp/<TOKEN>`

- **Plano Team/Enterprise:** quem administra a organização adiciona uma vez, em **Configurações da organização → Conectores → Adicionar conector personalizado**, e o time todo passa a ver o conector; cada pessoa só ativa nas próprias configurações.
- **Plano individual:** **Configurações → Conectores → Adicionar conector personalizado**, com o mesmo endereço.

Teste pedindo ao Claude: "use o Gemini Voz para listar as vozes com filtro Fola" e depois "gere uma narração curta de teste".

## Segurança
- O token no endereço é a senha do conector: quem tiver o endereço gera áudio na sua conta do Gemini. Não publique o endereço; para trocar, mude `ACCESS_TOKENS` e atualize o conector.
- A chave do Gemini fica só nos segredos da Cloudflare; o Claude nunca a vê.
- Os links de áudio são aleatórios e expiram em 24 h.
