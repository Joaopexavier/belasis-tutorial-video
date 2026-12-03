// MCP "Gemini Voz" — narração com a API de TTS do Gemini para o time Belasis.
// Cloudflare Worker em um arquivo só, sem dependências.
//
// Rotas
//   POST /mcp/<TOKEN>        endpoint MCP (Streamable HTTP, respostas JSON)
//   GET  /audio/<id>.wav     baixa um áudio gerado (fica 24 h no R2, se o bucket estiver ligado)
//   GET  /                   página de status
//
// Configuração (Settings → Variables and Secrets do Worker)
//   GEMINI_API_KEY   (secret)  chave da API do Gemini
//   ACCESS_TOKENS    (secret)  um ou mais tokens separados por vírgula; cada pessoa/time usa um
//   DEFAULT_VOICE    (opcional) voz padrão. Padrão: Fola
//   DEFAULT_MODEL    (opcional) modelo padrão. Padrão: gemini-3.8-flash-tts
//   DEFAULT_STYLE    (opcional) estilo padrão. Padrão: o estilo dos vídeos Belasis
//   PRONUNCIATIONS   (opcional) JSON {"Belasis":"Bela Sis"} de trocas aplicadas no texto antes de falar
//   AUDIO            (binding R2, opcional) bucket para os links de download

const SERVER = { name: "gemini-voz", version: "1.0.0" };
const PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"];
const GEMINI = "https://generativelanguage.googleapis.com/v1beta";
const STYLE_BELASIS =
  "Português do Brasil, sotaque neutro. Fale como uma pessoa de verdade conversando com uma amiga dona de salão, " +
  "não como quem lê um texto: tom caloroso e descontraído, com sorriso na voz, entonação variada, pequenas " +
  "respirações naturais e ritmo de conversa, ágil mas sem pressa. Nada robótico ou publicitário.";
const PRON_BELASIS = { "Belasis": "Bela Sis", "BELASIS": "Bela Sis", "belasis": "Bela Sis" };

const TOOLS = [
  {
    name: "gerar_narracao",
    title: "Gerar narração (Gemini TTS)",
    description:
      "Gera uma narração em áudio (WAV, 24 kHz, mono) com o Gemini TTS a partir de um texto. " +
      "Use <long pause> ou <short pause> no texto para pausas (ex.: entre passos de um tutorial). " +
      "Por padrão usa a voz Fola, o estilo dos vídeos Belasis e troca 'Belasis' por 'Bela Sis' para a pronúncia certa. " +
      "Devolve o áudio no resultado e, se configurado, um link de download válido por 24 h.",
    inputSchema: {
      type: "object",
      properties: {
        texto: { type: "string", description: "Texto exato a ser falado (até ~5.000 caracteres)." },
        estilo: { type: "string", description: "Direção de fala para o texto todo. Omita para usar o estilo padrão; envie \"\" para nenhum." },
        voz: { type: "string", description: "Nome da voz (ex.: Fola, Kore, Sulafat). Omita para a voz padrão." },
        modelo: { type: "string", description: "Modelo TTS. Omita para o padrão (gemini-3.8-flash-tts)." },
        nome_arquivo: { type: "string", description: "Nome sugerido para o arquivo, sem extensão (ex.: 08_busca)." },
        aplicar_pronuncias: { type: "boolean", description: "Aplica as trocas de pronúncia (padrão true)." },
        incluir_audio: { type: "boolean", description: "Inclui o áudio no próprio resultado (padrão true). Use false quando só o link basta." },
      },
      required: ["texto"],
    },
    annotations: { readOnlyHint: false, openWorldHint: true },
  },
  {
    name: "listar_vozes",
    title: "Listar vozes do Gemini",
    description: "Lista as vozes disponíveis para o Gemini TTS (prontas e da biblioteca estendida). Use 'filtro' para procurar por nome ou idioma (ex.: Fola, pt-BR).",
    inputSchema: {
      type: "object",
      properties: { filtro: { type: "string", description: "Trecho do nome, idioma ou descrição." } },
    },
    annotations: { readOnlyHint: true, openWorldHint: true },
  },
];

// ---------- utilidades ----------
const json = (obj, status = 200, extra = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", ...extra } });
const rpcResult = (id, result) => ({ jsonrpc: "2.0", id, result });
const rpcError = (id, code, message) => ({ jsonrpc: "2.0", id, error: { code, message } });
const toolText = (text, isError = false) => ({ content: [{ type: "text", text }], isError });

function tokensOk(env, token) {
  const list = String(env.ACCESS_TOKENS || "").split(",").map((s) => s.trim()).filter(Boolean);
  if (!list.length || !token) return false;
  return list.some((t) => t.length === token.length && timingSafeEqual(t, token));
}
function timingSafeEqual(a, b) {
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
function applyPronunciations(text, env) {
  let map = PRON_BELASIS;
  if (env.PRONUNCIATIONS) {
    try { map = JSON.parse(env.PRONUNCIATIONS); } catch (_) { /* mantém o padrão */ }
  }
  for (const [from, to] of Object.entries(map)) {
    const esc = from.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    text = text.replace(new RegExp(`(?<![\\p{L}\\d./@])${esc}(?![\\p{L}\\d]|\\.[\\p{L}\\d])`, "gu"), to);
  }
  return text;
}
function b64ToBytes(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function bytesToB64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
function wavFromPcm(pcm, rate = 24000) {
  const h = new DataView(new ArrayBuffer(44));
  const w = (o, s) => [...s].forEach((c, i) => h.setUint8(o + i, c.charCodeAt(0)));
  w(0, "RIFF"); h.setUint32(4, 36 + pcm.length, true); w(8, "WAVE"); w(12, "fmt ");
  h.setUint32(16, 16, true); h.setUint16(20, 1, true); h.setUint16(22, 1, true); h.setUint32(24, rate, true);
  h.setUint32(28, rate * 2, true); h.setUint16(32, 2, true); h.setUint16(34, 16, true); w(36, "data");
  h.setUint32(40, pcm.length, true);
  const out = new Uint8Array(44 + pcm.length); out.set(new Uint8Array(h.buffer), 0); out.set(pcm, 44);
  return out;
}
function wavInfo(bytes) {
  // procura o chunk "data" e lê taxa/canais/bits do "fmt "
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const tag = (o) => String.fromCharCode(bytes[o], bytes[o + 1], bytes[o + 2], bytes[o + 3]);
  if (bytes.length < 12 || tag(0) !== "RIFF") return null;
  let o = 12, rate = 24000, ch = 1, bits = 16, data = 0;
  while (o + 8 <= bytes.length) {
    const id = tag(o), size = dv.getUint32(o + 4, true);
    if (id === "fmt ") { ch = dv.getUint16(o + 10, true); rate = dv.getUint32(o + 12, true); bits = dv.getUint16(o + 22, true); }
    if (id === "data") { data = Math.min(size, bytes.length - o - 8); break; }
    o += 8 + size + (size % 2);
  }
  return { rate, ch, bits, seconds: data / (rate * ch * (bits / 8)) };
}
function safeName(s) {
  return (String(s || "narracao").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^\w.-]+/g, "_").slice(0, 60)) || "narracao";
}

// ---------- ferramentas ----------
async function gerarNarracao(args, env, origin) {
  const texto0 = String(args.texto || "").trim();
  if (!texto0) return toolText("Informe o 'texto' a ser falado.", true);
  if (texto0.length > 8000) return toolText("Texto longo demais (máx. ~8.000 caracteres). Divida em partes.", true);
  if (!env.GEMINI_API_KEY) return toolText("O servidor está sem GEMINI_API_KEY configurada.", true);

  const voz = args.voz || env.DEFAULT_VOICE || "Fola";
  const modelo = args.modelo || env.DEFAULT_MODEL || "gemini-3.8-flash-tts";
  const estilo = args.estilo === undefined ? (env.DEFAULT_STYLE || STYLE_BELASIS) : String(args.estilo);
  const texto = args.aplicar_pronuncias === false ? texto0 : applyPronunciations(texto0, env);

  const part = { text: texto };
  if (estilo) part.speech_metadata = { style: estilo };
  const body = {
    contents: [{ role: "user", parts: [part] }],
    generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { voice: voz } } },
  };
  const r = await fetch(`${GEMINI}/models/${encodeURIComponent(modelo)}:generateContent`, {
    method: "POST",
    headers: { "content-type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = await r.text();
    try { msg = JSON.parse(msg).error.message || msg; } catch (_) {}
    const hint = r.status === 404 || /voice/i.test(msg) ? " Confira o nome da voz com a ferramenta listar_vozes." : "";
    return toolText(`O Gemini recusou o pedido (HTTP ${r.status}): ${String(msg).slice(0, 500)}${hint}`, true);
  }
  const data = await r.json();
  const parts = data?.candidates?.[0]?.content?.parts || [];
  const inline = parts.find((p) => p.inlineData || p.inline_data);
  const audio = inline && (inline.inlineData || inline.inline_data);
  if (!audio?.data) {
    const why = data?.candidates?.[0]?.finishReason || data?.promptFeedback?.blockReason || "sem áudio na resposta";
    return toolText(`O Gemini não devolveu áudio (${why}).`, true);
  }
  let bytes = b64ToBytes(audio.data);
  const mime = String(audio.mimeType || audio.mime_type || "");
  if (!(bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46)) {
    const rate = Number((mime.match(/rate=(\d+)/) || [])[1] || 24000);
    bytes = wavFromPcm(bytes, rate); // PCM cru → WAV
  }
  const info = wavInfo(bytes) || { seconds: 0, rate: 24000 };
  const file = `${safeName(args.nome_arquivo)}.wav`;

  let url = null;
  if (env.AUDIO) {
    const id = `${crypto.randomUUID()}/${file}`;
    await env.AUDIO.put(id, bytes, {
      httpMetadata: { contentType: "audio/wav", contentDisposition: `attachment; filename="${file}"` },
      customMetadata: { created: String(Date.now()) },
    });
    url = `${origin}/audio/${id}`;
  }
  const resumo = {
    arquivo: file,
    duracao_s: Math.round(info.seconds * 100) / 100,
    bytes: bytes.length,
    taxa_hz: info.rate,
    voz, modelo,
    texto_falado: texto,
    link_24h: url,
  };
  const content = [{ type: "text", text: JSON.stringify(resumo, null, 1) }];
  if (args.incluir_audio !== false) content.push({ type: "audio", data: bytesToB64(bytes), mimeType: "audio/wav" });
  return { content, structuredContent: resumo, isError: false };
}

async function listarVozes(args, env) {
  if (!env.GEMINI_API_KEY) return toolText("O servidor está sem GEMINI_API_KEY configurada.", true);
  const f = String(args.filtro || "").toLowerCase();
  const voices = [];
  let page = "";
  for (let i = 0; i < 20; i++) {
    const r = await fetch(`${GEMINI}/voices?pageSize=200${page ? `&pageToken=${encodeURIComponent(page)}` : ""}`, {
      headers: { "x-goog-api-key": env.GEMINI_API_KEY },
    });
    if (!r.ok) return toolText(`Não consegui listar as vozes (HTTP ${r.status}): ${(await r.text()).slice(0, 300)}`, true);
    const d = await r.json();
    for (const v of d.voices || []) voices.push(v);
    if (!d.nextPageToken) break;
    page = d.nextPageToken;
  }
  const rows = voices
    .map((v) => ({
      id: String(v.name || "").replace(/^voices\//, ""),
      nome: v.displayName || v.display_name || "",
      tipo: v.voiceType || v.type || v.source || "",
      idiomas: v.languageCodes || v.language_codes || v.languages || [],
      descricao: v.description || "",
    }))
    .filter((v) => !f || JSON.stringify(v).toLowerCase().includes(f));
  return toolText(rows.length ? JSON.stringify(rows.slice(0, 200), null, 1) : `Nenhuma voz encontrada para "${args.filtro || ""}".`);
}

// ---------- MCP ----------
async function handleRpc(msg, env, origin) {
  const { id, method, params = {} } = msg || {};
  if (!method) return rpcError(id ?? null, -32600, "Requisição inválida");
  if (id === undefined || id === null) return null; // notificação: sem resposta
  switch (method) {
    case "initialize": {
      const v = PROTOCOLS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOLS[0];
      return rpcResult(id, {
        protocolVersion: v,
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER,
        instructions:
          "Gera narrações com o Gemini TTS (voz padrão Fola, estilo dos vídeos Belasis). " +
          "Para um tutorial, gere o texto inteiro numa única chamada, com <long pause> entre os passos, para a voz ficar consistente.",
      });
    }
    case "ping":
      return rpcResult(id, {});
    case "tools/list":
      return rpcResult(id, { tools: TOOLS });
    case "tools/call": {
      const name = params.name, args = params.arguments || {};
      try {
        if (name === "gerar_narracao") return rpcResult(id, await gerarNarracao(args, env, origin));
        if (name === "listar_vozes") return rpcResult(id, await listarVozes(args, env));
        return rpcError(id, -32602, `Ferramenta desconhecida: ${name}`);
      } catch (e) {
        return rpcResult(id, toolText(`Erro interno: ${e && e.message ? e.message : e}`, true));
      }
    }
    case "resources/list":
      return rpcResult(id, { resources: [] });
    case "prompts/list":
      return rpcResult(id, { prompts: [] });
    default:
      return rpcError(id, -32601, `Método não suportado: ${method}`);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = url.origin;
    const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "GET,POST,OPTIONS" };
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    // download de áudio
    if (url.pathname.startsWith("/audio/") && request.method === "GET") {
      if (!env.AUDIO) return new Response("Armazenamento de áudio não configurado", { status: 404 });
      const key = decodeURIComponent(url.pathname.slice(7));
      const obj = await env.AUDIO.get(key);
      if (!obj) return new Response("Áudio não encontrado ou expirado", { status: 404 });
      const age = Date.now() - Number(obj.customMetadata?.created || 0);
      if (age > 24 * 3600 * 1000) { await env.AUDIO.delete(key); return new Response("Áudio expirado", { status: 410 }); }
      const h = new Headers(cors); obj.writeHttpMetadata(h); h.set("etag", obj.httpEtag);
      return new Response(obj.body, { headers: h });
    }

    // endpoint MCP: /mcp/<token>  (ou /mcp com "Authorization: Bearer <token>")
    const m = url.pathname.match(/^\/mcp(?:\/([^/]+))?\/?$/);
    if (m) {
      const bearer = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
      const token = m[1] ? decodeURIComponent(m[1]) : bearer;
      if (!tokensOk(env, token)) return json({ error: "acesso negado" }, 401, cors);
      if (request.method === "GET") return new Response("Use POST", { status: 405, headers: { ...cors, allow: "POST" } });
      if (request.method === "DELETE") return new Response(null, { status: 204, headers: cors });
      if (request.method !== "POST") return new Response("Método não permitido", { status: 405, headers: cors });
      let msg;
      try { msg = await request.json(); } catch (_) { return json(rpcError(null, -32700, "JSON inválido"), 400, cors); }
      if (Array.isArray(msg)) {
        const out = (await Promise.all(msg.map((x) => handleRpc(x, env, origin)))).filter(Boolean);
        return out.length ? json(out, 200, cors) : new Response(null, { status: 202, headers: cors });
      }
      const res = await handleRpc(msg, env, origin);
      return res ? json(res, 200, cors) : new Response(null, { status: 202, headers: cors });
    }

    if (url.pathname === "/" || url.pathname === "") {
      return new Response(`gemini-voz ${SERVER.version}: servidor MCP no ar. Conecte em /mcp/<token>.`, { headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    return new Response("Não encontrado", { status: 404 });
  },

  // limpeza diária dos áudios com mais de 24 h (Cron Trigger opcional)
  async scheduled(_event, env) {
    if (!env.AUDIO) return;
    let cursor;
    do {
      const list = await env.AUDIO.list({ cursor, include: ["customMetadata"] });
      const old = list.objects.filter((o) => Date.now() - Number(o.customMetadata?.created || o.uploaded?.getTime?.() || 0) > 24 * 3600 * 1000);
      if (old.length) await env.AUDIO.delete(old.map((o) => o.key));
      cursor = list.truncated ? list.cursor : undefined;
    } while (cursor);
  },
};
