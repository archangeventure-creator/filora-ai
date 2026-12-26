#!/usr/bin/env node
/**
 * filora-studio-mcp (v1.5.0) — Official Filora France & filou.dev MCP Server (stdio JSON-RPC 2.0)
 * Zero external runtime dependencies (runs directly on Node.js >= 18).
 * Remote Streamable HTTP alternative (zero Node.js required): https://filou.dev/mcp (mirror: https://filora.fr/mcp)
 */

import crypto from 'node:crypto';
import readline from 'node:readline';

const PRIMARY_API_BASE = 'https://filou.dev/api/partner-v1.php';
const FALLBACK_API_BASE = 'https://filora.fr/api/partner-v1.php';
const SANDBOX_KEY = 'fk_test_filora_sandbox_000000000000000000000000';

const SERVER_INFO = {
  name: 'filora-studio-mcp',
  title: 'Filora AI & filou.dev — 35 Photo, SVG & 4K Video Models + 2K Photo Restoration',
  version: '1.5.0',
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
    `Free €0 Sandbox Key: ${SANDBOX_KEY}\n` +
    `Remote HTTP MCP (no Node.js needed): https://filou.dev/mcp\n` +
    `Docs, 35-Model /v1 Gateway & Prepaid Keys (from 10 EUR): https://filou.dev/\n`
  );
  process.exit(0);
}

const API_KEY_PROP = {
  type: 'string',
  description: `Optional prepaid Filora API key (fk_live_... or free €0 sandbox key ${SANDBOX_KEY}) if FILORA_API_KEY environment variable is not set.`,
};
const SANDBOX_PROP = {
  type: 'boolean',
  description: 'Optional: set true to run a free 0 EUR developer sandbox dry-run returning realistic sample URLs without debiting credits.',
};

const TOOLS = [
  {
    name: 'filora_catalog',
    title: 'Catalogue Officiel Filora (Monteur Pro 4K, Studio & API)',
    description: 'Get official Filora Monteur Pro (99/149/229 EUR 4K human-edited memory films), Filora Studio (6.90/9.90/14.90 EUR per 10 photos), and filou.dev API overview. Free, no API key required.',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_list_models',
    title: 'Liste Temps Réel des 35 Modèles Photo/SVG & Vidéo (/v1)',
    description: 'List all 35 available Photo, Vector SVG, and Video models on filou.dev (17 Photo/SVG 1K-8K from 0.01 EUR: Nano Banana 3 8K, GPT Image 2.6 Sunburst 4K, Seedream 5.5, Kling Image 4.0, Recraft V4.1 SVG; 18 Video engines 480p-4K from 0.15 EUR: Kling 4.5, Seedance 2.6, Gemini Omni 1.2, PixVerse V7, Wan 4, Grok Video 1.5, Muse Video 2) with live EUR pricing. Free, no API key required.',
    inputSchema: {
      type: 'object',
      properties: {
        category: { type: 'string', enum: ['image', 'video'], description: 'Optional filter: image (17 models) or video (18 models)' },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_estimate',
    title: 'Simulateur & Devis Exact Film Souvenir Filora',
    description: 'Recommend the best Filora offer (Monteur Pro 4K human editor vs Filora Studio self-service) and compute the exact EUR TTC total for a family film project. Free, no API key required.',
    inputSchema: {
      type: 'object',
      properties: {
        photos_count: { type: 'integer', minimum: 1, maximum: 250, description: 'Number of photos to animate (1 to 250)' },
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
    title: 'Solde & Recharge Auto Clé Prépayée Filora',
    description: 'Check remaining prepaid EUR balance, 3DS auto-recharge status, model capacity, and recent ledger entries on FILORA_API_KEY (fk_live_...).',
    inputSchema: { type: 'object', properties: { api_key: API_KEY_PROP }, additionalProperties: false },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  {
    name: 'filora_restore_photo',
    title: 'Restaurer & Coloriser une Photo Ancienne en HD 2K (0,15 €)',
    description: 'Enriched Filora archival pipeline: restore and optionally colorize an old, faded, or black-and-white photograph in 2K HD while strictly preserving real facial features (0.15 EUR TTC, auto-refunded on failure).',
    inputSchema: {
      type: 'object',
      properties: {
        image_url: { type: 'string', description: 'Direct public HTTPS URL of the JPEG/PNG/WebP image (max 12 MB)' },
        colorize: { type: 'boolean', description: 'true to colorize B&W/sepia naturally, false to preserve existing colors' },
        sandbox: SANDBOX_PROP,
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
    title: 'Générer ou Éditer une Image / SVG sur 17 Modèles IA (1K → 8K, dès 0,01 €)',
    description: 'Generate a new image (or editable .SVG vector) from text, or edit up to 14 reference images across all 17 Photo models: muse-image-2 (0.01 EUR), seedream-5.0-flash (0.02 EUR), seedream-5.5 (0.03 EUR), gpt-image-2.6-sunburst (0.04 EUR 2K / 0.07 EUR 4K), nano-banana-3 (0.04 EUR 2K / 0.08 EUR 4K / 0.15 EUR 8K), nano-banana-pro, kling-image-4.0, recraft-v4.1-vector (.svg), etc.',
    inputSchema: {
      type: 'object',
      properties: {
        prompt: { type: 'string', description: 'Prompt describing the image, illustration, logo, or photo edit' },
        model: { type: 'string', description: 'Model ID (default: nano-banana-3). Call filora_list_models for all 17 image models.' },
        resolution: { type: 'string', enum: ['1k', '2k', '4k', '8k', 'vector'], description: 'Output resolution (default: 2k, or vector for recraft-v4.1-vector)' },
        aspect_ratio: { type: 'string', description: 'Aspect ratio (default: 16:9; supports 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9)' },
        image_url: { type: 'string', description: 'Optional single HTTPS reference image URL to edit' },
        image_urls: { type: 'array', items: { type: 'string' }, description: 'Optional array of HTTPS reference image URLs for multi-image fusion/editing' },
        sandbox: SANDBOX_PROP,
        idempotency_key: { type: 'string' },
        api_key: API_KEY_PROP,
      },
      required: ['prompt'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_animate_photo',
    title: 'Animer une Photo Souvenir avec Restauration 2K Offerte (Offre Enrichie Filora)',
    description: 'Enriched Filora family memory animation: restores/colorizes the photo in 2K HD at 0 EUR (pre_restore: true), frames portraits safely, and animates into MP4 (0.69 EUR 720p_5s, 0.99 EUR 1080p_5s, 1.49 EUR 1080p_8s). Poll with filora_get_job.',
    inputSchema: {
      type: 'object',
      properties: {
        image_url: { type: 'string', description: 'Direct public HTTPS URL of the photo to animate' },
        prompt: { type: 'string', description: 'Gentle cinema motion prompt preserving exact facial traits' },
        tier: { type: 'string', enum: ['720p_5s', '1080p_5s', '1080p_8s'], description: 'Video quality tier (default 1080p_5s)' },
        engine: { type: 'string', description: 'auto (default smart failover) or any of the 18 video engines (e.g. kling-4.5, seedance-2.6, pixverse-v7, gemini-omni-1.2-flash)' },
        allow_fallback: { type: 'boolean' },
        aspect_ratio: { type: 'string', enum: ['16:9', '9:16', '4:3', '3:4', '1:1'] },
        pre_restore: { type: 'boolean', description: 'true to run free 2K HD restoration/colorization (0 EUR) before animating' },
        sandbox: SANDBOX_PROP,
        idempotency_key: { type: 'string' },
        api_key: API_KEY_PROP,
      },
      required: ['image_url'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_generate_video',
    title: 'Générer une Vidéo IA sur 18 Moteurs (Text-to-Video & Image-to-Video, 480p → 4K)',
    description: 'Direct unfiltered access to all 18 Video engines (Text-to-Video, Image-to-Video, First+Last Frame, Native Audio, 3-30s, 480p-4K) from 0.15 EUR/clip: muse-video-2, gemini-omni-1.2-flash, omni-fast, grok-imagine-video-1.5, magi-2, kling-4.0-flash, kling-4.0, kling-4.5, kling-4.5-multi, seedance-2.6-flash, seedance-2.6, pixverse-v7, happywan, happywan-prime, wan-3.0, wan-3.0-prime, minimax-h3, minimax-h3-max. Poll with filora_get_job.',
    inputSchema: {
      type: 'object',
      properties: {
        model: { type: 'string', description: 'Video model ID (default: gemini-omni-1.2-flash). Call filora_list_models for all 18 video models.' },
        prompt: { type: 'string', description: 'Cinematic video & audio direction prompt' },
        resolution: { type: 'string', enum: ['480p', '720p', '768p', '1080p', '2k', '4k'], description: 'Resolution tier supported by the chosen model' },
        duration: { type: 'integer', minimum: 2, maximum: 30, description: 'Duration in seconds (default: 5)' },
        aspect_ratio: { type: 'string', description: 'Aspect ratio (default: 16:9; e.g. 16:9, 9:16, 4:3, 3:4, 1:1, 21:9)' },
        generate_audio: { type: 'boolean', description: 'Generate synchronized native audio/dialogue/SFX when supported (default: true)' },
        image_url: { type: 'string', description: 'Optional starting keyframe HTTPS URL (omit for pure Text-to-Video)' },
        end_image_url: { type: 'string', description: 'Optional ending keyframe HTTPS URL for First & Last Frame interpolation' },
        image_urls: { type: 'array', items: { type: 'string' }, description: 'Optional multi-reference character/object image URLs (up to 10)' },
        sandbox: SANDBOX_PROP,
        idempotency_key: { type: 'string' },
        api_key: API_KEY_PROP,
      },
      required: ['prompt'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
  },
  {
    name: 'filora_get_job',
    title: 'Suivre une Génération Vidéo ou Image Async Filora',
    description: 'Check status of a Filora video or async image job (fjob_...) and retrieve the private 30-day download URL when succeeded (or confirm automatic recredit if refunded).',
    inputSchema: {
      type: 'object',
      properties: {
        job_id: { type: 'string', description: 'Job ID (fjob_...) returned by filora_animate_photo or filora_generate_video' },
        api_key: API_KEY_PROP,
      },
      required: ['job_id'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
];

async function callFiloraApi(action, { method = 'GET', query = '', body = null, requireKey = false, overrideKey = '' } = {}) {
  const isSandbox = Boolean(body && body.sandbox === true);
  let apiKey = (overrideKey || process.env.FILORA_API_KEY || '').trim();
  if (!apiKey && isSandbox) {
    apiKey = SANDBOX_KEY;
  }
  if (requireKey && !apiKey) {
    throw new Error(`FILORA_API_KEY is not set. Get an instant fk_live_... key from 10 EUR at https://filou.dev/ (or pass sandbox: true / ${SANDBOX_KEY} to test for 0 EUR).`);
  }
  const headers = {
    Accept: 'application/json',
    'User-Agent': 'Mozilla/5.0 (compatible; FiloraStudioMCP/1.5.0; +https://filou.dev)',
  };
  if (apiKey) headers.Authorization = `Bearer ${apiKey}`;
  let reqBody = body;
  if (reqBody !== null) {
    headers['Content-Type'] = 'application/json';
    // Shared SQLite idempotency across filou.dev & filora.fr ensures zero double-debit on failover
    if (method === 'POST' && requireKey && !reqBody.idempotency_key) {
      reqBody = { ...reqBody, idempotency_key: `mcp_${crypto.randomUUID()}` };
    }
    if (reqBody.idempotency_key) {
      headers['Idempotency-Key'] = String(reqBody.idempotency_key);
    }
  }

  for (const base of [PRIMARY_API_BASE, FALLBACK_API_BASE]) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 90000);
    try {
      const url = `${base}?action=${encodeURIComponent(action)}${query ? `&${query}` : ''}`;
      const res = await fetch(url, {
        method,
        headers,
        body: reqBody !== null ? JSON.stringify(reqBody) : undefined,
        signal: ctrl.signal,
      });
      const text = await res.text();
      let parsed;
      try {
        parsed = JSON.parse(text);
      } catch {
        if (base === PRIMARY_API_BASE) continue;
        throw new Error(`Unexpected non-JSON response (HTTP ${res.status})`);
      }
      if (!res.ok || parsed.ok === false) {
        const code = parsed.code ? `[${parsed.code}] ` : '';
        throw new Error(`${code}${parsed.error || `Filora API HTTP ${res.status}`}`);
      }
      return parsed;
    } catch (err) {
      if (base === PRIMARY_API_BASE && (err.name === 'AbortError' || /fetch|network|ENOTFOUND/i.test(String(err.message)))) {
        continue;
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }
  }
}

async function handleToolCall(name, rawArgs = {}) {
  const args = { ...rawArgs };
  const overrideKey = typeof args.api_key === 'string' ? args.api_key.trim() : '';
  delete args.api_key;

  switch (name) {
    case 'filora_catalog':
      return await callFiloraApi('catalog');
    case 'filora_list_models': {
      const cat = typeof args.category === 'string' ? args.category.trim() : '';
      return await callFiloraApi('v1_models', { query: cat ? `category=${encodeURIComponent(cat)}` : '' });
    }
    case 'filora_estimate':
      return await callFiloraApi('estimate', { method: 'POST', body: args });
    case 'filora_balance':
      return await callFiloraApi('balance', { requireKey: true, overrideKey });
    case 'filora_restore_photo':
      return await callFiloraApi('restore', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_generate_image':
      return await callFiloraApi('v1_images_generations', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_animate_photo':
      return await callFiloraApi('animate', { method: 'POST', body: args, requireKey: true, overrideKey });
    case 'filora_generate_video':
      return await callFiloraApi('v1_videos_generations', { method: 'POST', body: args, requireKey: true, overrideKey });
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
    send({ jsonrpc: '2.0', id: req.id, error: { code: -32603, message: err.message || 'Internal error' } });
  }
});
