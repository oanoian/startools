// Antigravity domain layer: one persistent CDP session, DOM driving, artifact capture.
import { writeFile, mkdir, readFile, readdir, stat } from "node:fs/promises";
import { dirname, resolve, extname, join } from "node:path";
import { discover, CdpClient, sleep } from "./cdp.mjs";

export const DEFAULT_MODEL = process.env.ANTIGRAVITY_EXPECT_MODEL || "Gemini 3.7 Flash High";

// Every DOM contract with the app lives here, so selector drift is a one-file fix.
const SEL = {
  input: '[aria-label="Message input"]',
  send: 'button[aria-label="Send message"]',
  model: 'button[aria-label^="Select model, current:"]',
  agentResponse: '[role="article"][aria-label="Agent response"]',
  stop: 'button[aria-label*="Stop" i]',
  newConversationText: "New Conversation",
};

const ARTIFACT_BUFFER_LIMIT = 300;

const log = (...args) => process.stderr.write(`[antigravity-mcp] ${args.join(" ")}\n`);

// ---------------------------------------------------------------- session ---

let session = null;
let connecting = null;

async function openSession() {
  const discovery = await discover();
  const client = await new CdpClient(discovery.page.webSocketDebuggerUrl).connect();

  const state = {
    client,
    discovery,
    artifacts: new Map(), // requestId -> { url, mime, seq }
    seq: 0,
    lastSend: null,
  };

  // Listener must be attached before Network.enable so nothing is missed.
  client.onEvent((message) => {
    if (message.method !== "Network.responseReceived") return;
    const { requestId, response } = message.params || {};
    const url = response?.url || "";
    const mime = response?.mimeType || "";
    if (!/\/static\/artifacts\//.test(url) && !/^image\//.test(mime)) return;
    state.artifacts.set(requestId, { url, mime, seq: ++state.seq });
    while (state.artifacts.size > ARTIFACT_BUFFER_LIMIT) {
      const oldest = state.artifacts.keys().next().value;
      state.artifacts.delete(oldest);
    }
  });

  await client.call("Network.enable", {
    maxResourceBufferSize: 30 * 1024 * 1024,
    maxTotalBufferSize: 200 * 1024 * 1024,
  });

  log(`connected to Antigravity on port ${discovery.port} (target ${discovery.page.id})`);
  return state;
}

/** Live session, reconnecting transparently if Antigravity restarted or the socket dropped. */
export async function getSession() {
  if (session?.client?.alive) return session;
  if (connecting) return connecting;
  connecting = (async () => {
    try {
      if (session?.client) session.client.close();
      session = await openSession();
      return session;
    } finally {
      connecting = null;
    }
  })();
  return connecting;
}

export function resetSession() {
  if (session?.client) session.client.close();
  session = null;
}

/** Run an operation, retrying once through a fresh connection if the socket died mid-flight. */
async function withSession(operation) {
  let live = await getSession();
  try {
    return await operation(live);
  } catch (error) {
    if (!/connection (closed|errored|is not open)|not open|timed out connecting/i.test(error.message)) throw error;
    log(`reconnecting after: ${error.message}`);
    resetSession();
    live = await getSession();
    return operation(live);
  }
}

// ------------------------------------------------------------ DOM reading ---

const READ_STATE = `(() => {
  const responses = [...document.querySelectorAll('${SEL.agentResponse}')];
  const last = responses.at(-1);
  const input = document.querySelector('${SEL.input}');
  const send = document.querySelector('${SEL.send}');
  const model = document.querySelector('${SEL.model}');
  return {
    url: location.href,
    title: document.title,
    hasInput: Boolean(input),
    hasSend: Boolean(send),
    sendDisabled: Boolean(send?.disabled),
    streaming: Boolean(document.querySelector('${SEL.stop}')),
    model: model?.innerText?.trim() || '',
    modelLabel: model?.getAttribute('aria-label') || '',
    hasNewConversation: Boolean([...document.querySelectorAll('button,a,[role="button"]')]
      .find((element) => element.innerText.trim() === '${SEL.newConversationText}')),
    responseCount: responses.length,
    lastResponse: (last?.innerText || '').trim(),
    composer: (input?.innerText || input?.value || '').trim(),
    imageCount: last ? last.querySelectorAll('img').length : 0,
  };
})()`;

export async function readState(live) {
  return live.client.evaluate(READ_STATE);
}

export async function status() {
  return withSession(async (live) => {
    const state = await readState(live);
    return {
      connected: true,
      devtoolsPort: live.discovery.port,
      targetId: live.discovery.page.id,
      expectedModel: DEFAULT_MODEL,
      modelMatches: state.model === DEFAULT_MODEL,
      artifactsBuffered: live.artifacts.size,
      pendingSend: live.lastSend
        ? { promptPreview: live.lastSend.prompt.slice(0, 120), baseline: live.lastSend.baseline }
        : null,
      ...state,
    };
  });
}

// ------------------------------------------------------------- DOM driving ---

async function clickNewConversation(live) {
  const previousUrl = await live.client.evaluate("location.href");
  const clicked = await live.client.evaluate(`(() => {
    const control = [...document.querySelectorAll('button,a,[role="button"]')]
      .find((element) => element.innerText.trim() === '${SEL.newConversationText}');
    if (!control) return false;
    control.click();
    return true;
  })()`);
  if (!clicked) throw new Error('Antigravity "New Conversation" button was not found');

  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    const state = await live.client.evaluate(`(() => ({
      url: location.href,
      hasInput: Boolean(document.querySelector('${SEL.input}')),
      responseCount: document.querySelectorAll('${SEL.agentResponse}').length,
    }))()`);
    if (state.hasInput && (state.url !== previousUrl || state.responseCount === 0)) return state;
    await sleep(150);
  }
  throw new Error("Antigravity did not open a new conversation in time");
}

export async function newConversation() {
  return withSession(async (live) => {
    const state = await clickNewConversation(live);
    live.lastSend = null;
    return { ok: true, ...state };
  });
}

export async function focusConversation(title) {
  const wanted = JSON.stringify(String(title || "").trim());
  if (wanted === '""') throw new Error("A conversation title is required");
  return withSession(async (live) => {
    const clicked = await live.client.evaluate(`(() => {
      const wanted = ${wanted};
      const label = [...document.querySelectorAll('*')]
        .find((element) => (element.innerText || '').trim() === wanted);
      let control = label?.querySelector('a[aria-label],button[aria-label]') || label;
      while (control && control !== document.body
             && getComputedStyle(control).cursor !== 'pointer'
             && !control.matches('button,a,[role="button"]')) control = control.parentElement;
      control = control || label;
      if (!control) return false;
      control.click();
      return true;
    })()`);
    if (!clicked) throw new Error(`Antigravity conversation not found: ${title}`);
    await sleep(1000);
    live.lastSend = null;
    return { ok: true, ...(await readState(live)) };
  });
}

/** Type the prompt into the composer and click Send. Does not wait for the answer. */
async function sendPrompt(live, prompt, { newChat, expectModel }) {
  if (!String(prompt || "").trim()) throw new Error("The prompt must not be empty");

  if (newChat) await clickNewConversation(live);

  const before = await readState(live);
  if (!before.hasInput) throw new Error("Antigravity message input is unavailable");
  if (expectModel && before.model !== expectModel) {
    throw new Error(
      `Antigravity model mismatch: expected "${expectModel}", found "${before.model || "unknown"}". `
      + `Switch the model in Antigravity, or pass expect_model:"" to skip this check.`
    );
  }
  if (before.streaming) {
    throw new Error("Antigravity is still streaming a previous response; wait for it or start a new conversation");
  }

  // Focus and clear the composer, then let insertText replace the selection.
  await live.client.evaluate(`(() => {
    const input = document.querySelector('${SEL.input}');
    if (!input) return false;
    input.focus();
    try { document.execCommand('selectAll', false, null); } catch (_) {}
    return true;
  })()`);
  await live.client.call("Input.insertText", { text: String(prompt) });
  await sleep(300);

  const composer = await live.client.evaluate(`(() => {
    const input = document.querySelector('${SEL.input}');
    const send = document.querySelector('${SEL.send}');
    return {
      text: (input?.innerText || input?.value || '').trim(),
      sendDisabled: Boolean(send?.disabled),
    };
  })()`);
  if (!composer.text) throw new Error("Antigravity did not accept the prompt text");
  if (composer.sendDisabled) throw new Error("Antigravity Send button stayed disabled after the prompt was typed");

  const sent = await live.client.evaluate(`(() => {
    const send = document.querySelector('${SEL.send}');
    if (!send || send.disabled) return false;
    send.click();
    return true;
  })()`);
  if (!sent) throw new Error("Antigravity would not send the prompt");

  live.lastSend = {
    baseline: before.responseCount,
    artifactSeq: live.seq,
    prompt: String(prompt),
    at: Date.now(),
  };
  return { baseline: before.responseCount, model: before.model, modelLabel: before.modelLabel, url: before.url };
}

/**
 * Wait until the agent response is finished: a new article exists, no Stop button,
 * and the text has stopped changing for `settleMs`.
 */
async function waitForResponse(live, { baseline, timeoutSeconds, settleMs = 1500, pollMs = 750 }) {
  const deadline = Date.now() + Math.max(10, Number(timeoutSeconds) || 1200) * 1000;
  let started = false;
  let lastText = null;
  let stableSince = Date.now();
  let latest = null;

  while (Date.now() < deadline) {
    latest = await readState(live);
    if (latest.responseCount > baseline) started = true;

    if (started) {
      if (latest.streaming || !latest.lastResponse) {
        lastText = latest.lastResponse;
        stableSince = Date.now();
      } else if (latest.lastResponse === lastText) {
        if (Date.now() - stableSince >= settleMs) {
          return { ...latest, timedOut: false };
        }
      } else {
        lastText = latest.lastResponse;
        stableSince = Date.now();
      }
    }
    await sleep(pollMs);
  }

  const partial = latest?.lastResponse ? " A partial response is present." : "";
  const error = new Error(`Antigravity response timed out after ${timeoutSeconds}s.${partial}`);
  error.partial = latest;
  throw error;
}

export async function ask(prompt, {
  newChat = true,
  timeoutSeconds = 1200,
  expectModel = DEFAULT_MODEL,
} = {}) {
  return withSession(async (live) => {
    const sent = await sendPrompt(live, prompt, { newChat, expectModel });
    const done = await waitForResponse(live, { baseline: sent.baseline, timeoutSeconds });
    live.lastSend = null;
    return {
      model: sent.model,
      modelLabel: sent.modelLabel,
      conversationUrl: done.url,
      responseCount: done.responseCount,
      imageCount: done.imageCount,
      response: done.lastResponse,
    };
  });
}

export async function send(prompt, { newChat = true, expectModel = DEFAULT_MODEL } = {}) {
  return withSession(async (live) => {
    const sent = await sendPrompt(live, prompt, { newChat, expectModel });
    return { ok: true, ...sent, note: "Use antigravity_poll to read the response when it finishes." };
  });
}

export async function poll({ waitSeconds = 0 } = {}) {
  return withSession(async (live) => {
    const baseline = live.lastSend?.baseline ?? -1;
    if (waitSeconds > 0 && live.lastSend) {
      try {
        const done = await waitForResponse(live, { baseline, timeoutSeconds: waitSeconds });
        live.lastSend = null;
        return { done: true, ...done, response: done.lastResponse };
      } catch (error) {
        if (!error.partial) throw error;
        return { done: false, ...error.partial, response: error.partial.lastResponse };
      }
    }
    const state = await readState(live);
    const done = Boolean(live.lastSend)
      && state.responseCount > baseline
      && !state.streaming
      && Boolean(state.lastResponse);
    if (done) live.lastSend = null;
    return { done, ...state, response: state.lastResponse };
  });
}

export async function snapshot() {
  return withSession(async (live) => {
    const state = await live.client.evaluate(`(() => ({
      title: document.title,
      url: location.href,
      controls: [...document.querySelectorAll('textarea,input,button,[contenteditable="true"],[role="textbox"]')]
        .slice(-80)
        .map((element, index) => ({
          index,
          tag: element.tagName,
          role: element.getAttribute('role'),
          ariaLabel: element.getAttribute('aria-label'),
          text: (element.innerText || element.value || '').trim().slice(0, 160),
          disabled: Boolean(element.disabled),
        })),
      articles: [...document.querySelectorAll('[role="article"]')].slice(-12).map((element) => ({
        label: element.getAttribute('aria-label'),
        images: [...element.querySelectorAll('img')].map((img) => (img.currentSrc || img.src || '').slice(0, 200)),
        text: (element.innerText || '').trim().slice(0, 2500),
      })),
      bodyTail: (document.body.innerText || '').slice(-4000),
    }))()`);
    return { devtoolsPort: live.discovery.port, ...state };
  });
}

// --------------------------------------------------------------- artifacts ---

const SIGNATURES = [
  { ext: ".png", test: (b) => b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47 },
  { ext: ".jpg", test: (b) => b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff },
  { ext: ".gif", test: (b) => b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46 },
  {
    ext: ".webp",
    test: (b) => b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46
      && b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50,
  },
];

function identify(buffer) {
  if (buffer.length < 16) return null;
  return SIGNATURES.find((signature) => signature.test(buffer))?.ext || null;
}

function withExtension(outPath, ext) {
  const current = extname(outPath).toLowerCase();
  if (current === ext || (current === ".jpeg" && ext === ".jpg")) return outPath;
  return outPath.slice(0, outPath.length - current.length) + ext;
}

async function writeImage(outPath, buffer, ext) {
  const target = resolve(withExtension(outPath, ext));
  await mkdir(dirname(target), { recursive: true });
  await writeFile(target, buffer);
  return target;
}

/** Pull artifact bytes off the network buffer, newest first. */
async function saveFromNetwork(live, outPath, sinceSeq) {
  const candidates = [...live.artifacts.entries()]
    .filter(([, info]) => info.seq > sinceSeq)
    .sort((a, b) => b[1].seq - a[1].seq);

  for (const [requestId, info] of candidates) {
    let body;
    try {
      body = await live.client.call("Network.getResponseBody", { requestId }, 60000);
    } catch {
      continue; // body evicted from the renderer's buffer
    }
    const buffer = Buffer.from(body.body, body.base64Encoded ? "base64" : "utf8");
    const ext = identify(buffer);
    if (!ext || buffer.length < 2000) continue;
    const saved = await writeImage(outPath, buffer, ext);
    return { path: saved, bytes: buffer.length, sourceUrl: info.url, via: "network" };
  }
  return null;
}

/**
 * Turn an <img> source into a local filesystem path when the agent wrote a real file.
 * In agent mode Antigravity renders paths like https://127.0.0.1:PORT/c:/Users/you/pic.png
 * (which 404s in the app) instead of serving an inline artifact.
 */
export function localPathFromSrc(src) {
  const raw = String(src || "");
  if (!raw) return null;
  if (/^[a-zA-Z]:[\\/]/.test(raw)) return raw;
  let candidate;
  try {
    const url = new URL(raw);
    if (!["file:", "http:", "https:"].includes(url.protocol)) return null;
    candidate = decodeURIComponent(url.pathname).replace(/^\/+/, "");
  } catch {
    return null;
  }
  return /^[a-zA-Z]:[\\/]/.test(candidate) ? candidate : null;
}

/** Read every image source in the newest agent response, raw attribute and resolved alike. */
async function lastResponseImageSources(live) {
  return live.client.evaluate(`(() => {
    const articles = [...document.querySelectorAll('${SEL.agentResponse}')];
    const last = articles.at(-1);
    if (!last) return [];
    const out = [];
    for (const img of last.querySelectorAll('img')) {
      for (const value of [img.getAttribute('src'), img.currentSrc, img.src]) {
        if (value && !out.includes(value)) out.push(value);
      }
    }
    return out;
  })()`);
}

/** Agent mode: copy the file the agent wrote into the requested destination. */
async function saveFromWorkspaceFile(live, outPath) {
  const sources = await lastResponseImageSources(live);
  for (const src of [...sources].reverse()) {
    const localPath = localPathFromSrc(src);
    if (!localPath) continue;
    let buffer;
    try {
      buffer = await readFile(localPath);
    } catch {
      continue;
    }
    const ext = identify(buffer);
    if (!ext) continue;
    const saved = await writeImage(outPath, buffer, ext);
    return { path: saved, bytes: buffer.length, sourceUrl: src, sourcePath: localPath, via: "workspace-file" };
  }
  return null;
}

/**
 * Does the agent's reply mention this filename? Tested against real directory entries rather
 * than by parsing names out of prose, so filenames containing spaces work without a fragile regex.
 */
export function replyMentionsFile(replyText, fileName) {
  const name = String(fileName || "").toLowerCase();
  if (!name) return false;
  return String(replyText || "").toLowerCase().includes(name);
}

/**
 * Agent mode without a usable link: find the file under `dir`. Files the reply named win;
 * otherwise the most recently written image since the prompt was sent.
 */
async function saveFromWatchDir(dir, sinceMs, outPath, { replyText = "", depth = 2 } = {}) {
  const found = [];
  const walk = async (current, level) => {
    let entries;
    try {
      entries = await readdir(current, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      const full = join(current, entry.name);
      if (entry.isDirectory()) {
        if (level > 0 && !/^(node_modules|\.git|\.svn|Library|Temp|dist|build|out)$/i.test(entry.name)) {
          await walk(full, level - 1);
        }
        continue;
      }
      if (!/\.(png|jpe?g|gif|webp)$/i.test(entry.name)) continue;
      try {
        const info = await stat(full);
        const named = replyMentionsFile(replyText, entry.name);
        // Without a real start time, only files the reply named are safe to claim -
        // "newest image in the folder" would happily return something unrelated.
        const recent = sinceMs > 0 && info.mtimeMs >= sinceMs;
        if (named || recent) found.push({ full, mtimeMs: info.mtimeMs, named });
      } catch {
        /* vanished mid-scan */
      }
    }
  };
  await walk(resolve(dir), depth);

  const ranked = found.sort((a, b) => (b.named - a.named) || (b.mtimeMs - a.mtimeMs));
  for (const candidate of ranked) {
    const buffer = await readFile(candidate.full).catch(() => null);
    if (!buffer) continue;
    const ext = identify(buffer);
    if (!ext) continue;
    const saved = await writeImage(outPath, buffer, ext);
    return {
      path: saved,
      bytes: buffer.length,
      sourcePath: candidate.full,
      via: candidate.named ? "named-in-reply" : "watch-dir",
    };
  }
  return null;
}

/** Fallback: have the renderer fetch its own <img> with its own session and hand back base64. */
async function saveFromRenderer(live, outPath) {
  const payload = await live.client.evaluate(`(async () => {
    const articles = [...document.querySelectorAll('${SEL.agentResponse}')];
    const last = articles.at(-1);
    if (!last) return null;
    const sources = [...last.querySelectorAll('img')]
      .map((img) => img.currentSrc || img.src)
      .filter(Boolean);
    if (!sources.length) return null;
    const url = sources[sources.length - 1];
    const response = await fetch(url);
    if (!response.ok) return { error: 'HTTP ' + response.status, url };
    const bytes = new Uint8Array(await response.arrayBuffer());
    let binary = '';
    const chunk = 0x8000;
    for (let i = 0; i < bytes.length; i += chunk) {
      binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
    }
    return { url, mime: response.headers.get('content-type') || '', base64: btoa(binary) };
  })()`, { timeoutMs: 60000 });

  if (!payload || payload.error || !payload.base64) return null;
  const buffer = Buffer.from(payload.base64, "base64");
  const ext = identify(buffer);
  if (!ext) return null;
  const saved = await writeImage(outPath, buffer, ext);
  return { path: saved, bytes: buffer.length, sourceUrl: payload.url, via: "renderer-fetch" };
}

/**
 * Try every capture route, cheapest and most specific first:
 *   1. network buffer   - Antigravity served an inline artifact
 *   2. workspace file   - agent mode wrote a real file and linked it
 *   3. renderer fetch   - the img is a reachable http/blob/data URL
 *   4. watch dir        - the agent wrote a file it never linked
 */
async function captureImage(live, outPath, { sinceSeq, sinceMs, watchDir, replyText = "" }) {
  const dir = watchDir || process.env.ANTIGRAVITY_WATCH_DIR || process.cwd();
  return (await saveFromNetwork(live, outPath, sinceSeq))
    || (await saveFromWorkspaceFile(live, outPath))
    || (await saveFromRenderer(live, outPath))
    || (await saveFromWatchDir(dir, sinceMs, outPath, { replyText }));
}

export async function generateImage(prompt, outPath, {
  newChat = true,
  timeoutSeconds = 900,
  expectModel = DEFAULT_MODEL,
  settleMs = 2500,
  watchDir = null,
} = {}) {
  if (!String(outPath || "").trim()) throw new Error("out_path is required");
  return withSession(async (live) => {
    const startSeq = live.seq;
    const startedAt = Date.now() - 1000; // small skew allowance for mtime comparisons
    const sent = await sendPrompt(live, prompt, { newChat, expectModel });
    const done = await waitForResponse(live, { baseline: sent.baseline, timeoutSeconds });
    live.lastSend = null;

    await sleep(settleMs); // let the <img> element issue its request / the file finish landing

    const saved = await captureImage(live, outPath, {
      sinceSeq: startSeq,
      sinceMs: startedAt,
      watchDir,
      replyText: done.lastResponse,
    });

    return {
      saved: Boolean(saved),
      ...(saved || {}),
      model: sent.model,
      conversationUrl: done.url,
      imageCount: done.imageCount,
      response: done.lastResponse.slice(0, 2000),
      imageSources: (await lastResponseImageSources(live)).map((src) => src.slice(0, 200)),
      artifactUrlsSeen: [...live.artifacts.values()]
        .filter((info) => info.seq > startSeq)
        .map((info) => info.url.slice(0, 160)),
      ...(saved ? {} : {
        hint: "No image bytes were captured. Read `response` and `imageSources`: Antigravity may have replied "
          + "with text only, or written the file somewhere this tool cannot see. Passing watch_dir (the folder "
          + "Antigravity has open) lets it pick up a file the agent wrote but never linked.",
      }),
    };
  });
}

/** Save the newest image already on screen, without sending anything. */
export async function saveLastImage(outPath, { watchDir = null, sinceMs = 0 } = {}) {
  if (!String(outPath || "").trim()) throw new Error("out_path is required");
  return withSession(async (live) => {
    const current = await readState(live);
    const saved = await captureImage(live, outPath, {
      sinceSeq: -1,
      sinceMs,
      watchDir,
      replyText: current.lastResponse,
    });
    if (!saved) {
      return {
        saved: false,
        artifactsBuffered: live.artifacts.size,
        imageSources: (await lastResponseImageSources(live)).map((src) => src.slice(0, 200)),
        hint: "No image found in the network buffer, the linked workspace file, or the last agent response.",
      };
    }
    return { saved: true, ...saved };
  });
}
