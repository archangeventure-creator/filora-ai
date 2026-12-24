#!/usr/bin/env node
/**
 * filora-studio-mcp — Official Filora France MCP Server (stdio JSON-RPC 2.0)
 * Zero external runtime dependencies (runs directly on Node.js >= 18).
 * Remote Streamable HTTP alternative (zero Node.js required): https://filora.fr/mcp
 */

import readline from 'node:readline';

const API_BASE = 'https://filora.fr/api/partner-v1.php';
const SERVER_INFO = {
  name: 'filora-studio-mcp',
  title: 'Filora — Film Souvenir 4K, Photo IA HD 2K & Animation Photo HD (France)',
  version: '1.2.0',
};
const SUPPORTED_VERSIONS = ['2025-06-18', '2025-03-26', '2024-11-05'];

if (process.argv.includes('--version') || process.argv.includes('-v')) {
  process.stdout.write(`${SERVER_INFO.name} v${SERVER_INFO.version}\n`);
  process.exit(0);
}
if (process.argv.includes('--help') || process.argv.includes('-h')) {
  process.stdout.write(
    `${SERVER_INFO.title} (v${SERVER_INFO.version})\n` +
    `Usage: FILORA_API_KEY=fk_live_... npx -y filora-studio-mcp\n` +
    `Remote HTTP MCP (no Node.js needed): https://filora.fr/mcp\n` +
    `Docs & Prepaid Keys (from 10 EUR): https://filora.fr/integrations-ia.html\n`
  );
  process.exit(0);
}

const API_KEY_PROP = {
  type: 'string',
  description: 'Optional prepaid Filora API key (fk_live_...) if FILORA_API_KEY environment variable is not set.',
};

const TOOLS = [
  {
    name: 'filora_catalog',
    title: 'Catalogue & Tarifs Officiels Filora',
    description: 'Get official Filora Monteur Pro (99/149/229 EUR 4K human-edited memory films), Filora Studio (6.90/9.90/14.90 EUR per 10 photos), Photo IA HD 2K (0.19 to 0.69 EUR/image) offers and prepaid API rates (from 0.15 EUR). Free, no API key required.',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_estimate',
    title: 'Simulateur & Devis Exact Film Souvenir Filora',
    description: 'Recommend the best Filora offer (Monteur Pro 4K vs Filora Studio self-service) and compute the exact EUR TTC total for a family film or photo animation project. Free, no API key required.',
    inputSchema: {
      type: 'object',
      properties: {
        photos_count: { type: 'integer', minimum: 1, maximum: 250, description: 'Number of photos to animate' },
        occasion: { type: 'string', description: 'Occasion (e.g. 80th birthday, wedding, retirement, tribute)' },
        delegate_to_editor: { type: 'boolean', description: 'true for human video editor in France (filora.fr), false for self-service (filora.studio)' },
        needs_4k: { type: 'boolean', description: 'true if 4K UHD TV master is desired' },
        needs_custom_song: { type: 'boolean', description: 'true if a personalized song with names/anecdotes is desired' },
        lang: { type: 'string', enum: ['fr', 'en', 'de', 'es', 'it', 'nl'] },
      },
      required: ['photos_count'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_balance',
    title: 'Solde Clé Prépayée Filora',
    description: 'Check remaining prepaid EUR balance and photo capacity on FILORA_API_KEY (fk_live_...).',
    inputSchema: { type: 'object', properties: { api_key: API_KEY_PROP }, additionalProperties: false },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_restore_photo',
    title: 'Restaurer & Coloriser une Photo en HD 2K',
    description: 'Restore and optionally colorize an old, faded, or black-and-white photo in 2K HD (costs 0.15 EUR from prepaid FILORA_API_KEY; auto-refunded on failure).',
    inputSchema: {
      type: 'object',
      properties: {
        image_url: { type: 'string', description: 'Direct public HTTPS URL of the JPEG/PNG/WebP image (max 12 MB)' },
        colorize: { type: 'boolean', description: 'true to colorize B&W/sepia naturally, false to preserve existing colors' },
        idempotency_key: { type: 'string', description: 'Optional unique token to prevent duplicate debit' },
        api_key: API_KEY_PROP,
      },
      required: ['image_url'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_generate_image',
    title: 'Générer ou Retoucher une Image IA en HD 2K',
    description: 'Generate a watermark-free 2K HD AI image from a prompt, or edit/transform a reference photo while preserving real facial features (costs 0.15 EUR from prepaid FILORA_API_KEY; auto-refunded on failure).',
    inputSchema: {
      type: 'object',
      properties: {
        prompt: { type: 'string', description: 'Detailed prompt describing the 2K HD image to generate or photo edit to apply' },
        aspect_ratio: { type: 'string', enum: ['16:9', '9:16', '4:3', '3:4', '1:1'], description: 'Output aspect ratio (default 16:9)' },
        image_url: { type: 'string', description: 'Optional public HTTPS URL of a reference photo to edit/transform' },
        idempotency_key: { type: 'string', description: 'Optional unique token to prevent duplicate debit' },
        api_key: API_KEY_PROP,
      },
      required: ['prompt'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_animate_photo',
    title: 'Animer une Photo en Vidéo Cinéma MP4 (720p / 1080p)',
    description: 'Animate a photo into a cinema MP4 video clip without watermark (720p_5s: 0.69 EUR, 1080p_5s: 0.99 EUR, 1080p_8s: 1.49 EUR; optional 2K HD pre-restoration included at 0 EUR). Returns job_id to poll with filora_get_job.',
    inputSchema: {
      type: 'object',
      properties: {
        image_url: { type: 'string', description: 'Direct public HTTPS URL of the photo to animate' },
        prompt: { type: 'string', description: 'Gentle cinema motion prompt preserving exact facial traits' },
        tier: { type: 'string', enum: ['720p_5s', '1080p_5s', '1080p_8s'], description: 'Video quality tier (default 1080p_5s)' },
        aspect_ratio: { type: 'string', enum: ['16:9', '9:16', '4:3', '3:4', '1:1'] },
        pre_restore: { type: 'boolean', description: 'true to run free 2K HD restoration/colorization (0 EUR) before animating' },
        idempotency_key: { type: 'string', description: 'Optional unique token to prevent duplicate debit' },
        api_key: API_KEY_PROP,
      },
      required: ['image_url'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_get_job',
    title: 'Suivre une Animation Vidéo Filora',
    description: 'Check status of a Filora video animation job (fjob_...) and retrieve the private 30-day MP4 download URL when succeeded (or confirm automatic recredit if refunded).',
    inputSchema: {
      type: 'object',
      properties: {
        job_id: { type: 'string', description: 'Job ID (fjob_...) returned by filora_animate_photo' },
        api_key: API_KEY_PROP,
      },
      required: ['job_id'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
];

async function callFiloraApi(action, { method = 'GET', query = '', body = null, requireKey = false, overrideKey = '' } = {}) {
  const apiKey = (overrideKey || process.env.FILORA_API_KEY || '').trim();
  if (requireKey && !apiKey) {
    throw new Error('FILORA_API_KEY is not set. Activate a prepaid fk_live_... key from 10 EUR at https://filora.fr/integrations-ia.html');
  }
  const headers = { Accept: 'application/json', 'User-Agent': 'FiloraStudioMCP/1.2.0' };
  if (apiKey) headers.Authorization = `Bearer ${apiKey}`;
  if (body !== null) headers['Content-Type'] = 'application/json';

  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 90000);
  try {
    const url = `${API_BASE}?action=${encodeURIComponent(action)}${query ? `&${query}` : ''}`;
    const res = await fetch(url, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
    const text = await res.text();
    let parsed;
    try {
      parsed = JSON.parse(text);
    } catch {
      throw new Error(`Unexpected non-JSON response (HTTP ${res.status})`);
    }
    if (!res.ok || parsed.ok === false) {
      const code = parsed.code ? `[${parsed.code}] ` : '';
      const hint = parsed.did_you_mean ? ` (did_you_mean: "${parsed.did_you_mean}")` : '';
      throw new Error(`${code}${parsed.error || `Filora API HTTP ${res.status}`}${hint}`);
    }
    return parsed;
  } finally {
    clearTimeout(timer);
  }
}

async function handleToolCall(name, rawArgs = {}) {
  const args = { ...rawArgs };
  const overrideKey = typeof args.api_key === 'string' ? args.api_key.trim() : '';
  delete args.api_key;

  switch (name) {
    case 'filora_catalog':
      return await callFiloraApi('catalog');
    case 'filora_estimate':
      return await callFiloraApi('estimate', { method: 'POST', body: args });
    case 'filora_balance':
      return await callFiloraApi('balance', { requireKey: true, overrideKey });
    case 'filora_restore_photo':
      return await callFiloraApi('restore', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_generate_image':
      return await callFiloraApi('generate_image', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_animate_photo':
      return await callFiloraApi('animate', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_get_job':
      return await callFiloraApi('job', { query: `id=${encodeURIComponent(String(args.job_id || ''))}`, requireKey: true, overrideKey });
    default:
      throw new Error(`Unknown tool: ${name}`);
  }
}

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n');
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });

rl.on('line', async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let req;
  try {
    req = JSON.parse(trimmed);
  } catch {
    send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } });
    return;
  }
  if (req.id === undefined || req.id === null) {
    return;
  }
  try {
    if (req.method === 'initialize') {
      const reqVer = String(req.params?.protocolVersion || '');
      const protocolVersion = SUPPORTED_VERSIONS.includes(reqVer) ? reqVer : '2025-03-26';
      send({
        jsonrpc: '2.0',
        id: req.id,
        result: {
          protocolVersion,
          capabilities: { tools: { listChanged: false } },
          serverInfo: SERVER_INFO,
        },
      });
    } else if (req.method === 'ping' || req.method === 'logging/setLevel') {
      send({ jsonrpc: '2.0', id: req.id, result: {} });
    } else if (req.method === 'tools/list') {
      send({ jsonrpc: '2.0', id: req.id, result: { tools: TOOLS } });
    } else if (req.method === 'tools/call') {
      const toolName = req.params?.name;
      const toolArgs = req.params?.arguments || {};
      try {
        const out = await handleToolCall(toolName, toolArgs);
        send({
          jsonrpc: '2.0',
          id: req.id,
          result: {
            content: [{ type: 'text', text: JSON.stringify(out, null, 2) }],
            isError: false,
          },
        });
      } catch (toolErr) {
        send({
          jsonrpc: '2.0',
          id: req.id,
          result: {
            content: [{ type: 'text', text: `Error: ${toolErr.message}` }],
            isError: true,
          },
        });
      }
    } else {
      send({ jsonrpc: '2.0', id: req.id, error: { code: -32601, message: `Method not found: ${req.method}` } });
    }
  } catch (err) {
    process.stderr.write(`[filora-mcp] internal error: ${err.message}\n`);
    send({ jsonrpc: '2.0', id: req.id, error: { code: -32603, message: 'Internal server error' } });
  }
});
