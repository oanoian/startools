// Minimal MCP client that talks to server.mjs over real stdio, for end-to-end verification.
//   node test/smoke.mjs              handshake + tools/list + antigravity_status
//   node test/smoke.mjs --ask        also sends a live probe prompt to Antigravity
//   node test/smoke.mjs --image PATH also generates an image to PATH
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const serverPath = join(here, "..", "server.mjs");

const child = spawn(process.execPath, [serverPath], { stdio: ["pipe", "pipe", "pipe"] });
child.stderr.on("data", (d) => process.stderr.write(`  server| ${d}`));

let nextId = 0;
const pending = new Map();
let buffer = "";

child.stdout.on("data", (chunk) => {
  buffer += chunk.toString();
  let index;
  while ((index = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, index).trim();
    buffer = buffer.slice(index + 1);
    if (!line) continue;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      console.error("NON-JSON ON STDOUT (protocol violation):", line.slice(0, 300));
      continue;
    }
    const waiter = pending.get(message.id);
    if (!waiter) continue;
    pending.delete(message.id);
    message.error ? waiter.reject(new Error(JSON.stringify(message.error))) : waiter.resolve(message.result);
  }
});

const rpc = (method, params, timeoutMs = 1_800_000) => new Promise((resolve, reject) => {
  const id = ++nextId;
  const timer = setTimeout(() => {
    pending.delete(id);
    reject(new Error(`${method} timed out`));
  }, timeoutMs);
  pending.set(id, {
    resolve: (v) => { clearTimeout(timer); resolve(v); },
    reject: (e) => { clearTimeout(timer); reject(e); },
  });
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
});

const notify = (method, params) =>
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method, params })}\n`);

const call = async (name, args = {}) => {
  const result = await rpc("tools/call", { name, arguments: args });
  const text = result.content.filter((c) => c.type === "text").map((c) => c.text).join("\n");
  const images = result.content.filter((c) => c.type === "image").length;
  return { isError: result.isError, text, images };
};

let failures = 0;
const check = (label, ok, detail = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}${detail ? ` - ${detail}` : ""}`);
  if (!ok) failures++;
};

try {
  const init = await rpc("initialize", {
    protocolVersion: "2025-06-18",
    capabilities: {},
    clientInfo: { name: "smoke", version: "1.0.0" },
  }, 15000);
  check("initialize", init.protocolVersion === "2025-06-18" && init.serverInfo?.name === "antigravity-mcp",
    `protocol=${init.protocolVersion} server=${init.serverInfo?.name}`);
  notify("notifications/initialized", {});

  const pong = await rpc("ping", {}, 10000);
  check("ping", typeof pong === "object");

  const { tools } = await rpc("tools/list", {}, 10000);
  check("tools/list", tools.length === 9, `${tools.length} tools: ${tools.map((t) => t.name).join(", ")}`);
  const schemasOk = tools.every((t) => t.inputSchema?.type === "object" && typeof t.description === "string");
  check("tool schemas well-formed", schemasOk);

  const unknown = await rpc("tools/call", { name: "nope", arguments: {} }, 10000).catch((e) => ({ err: e }));
  check("unknown tool rejected", Boolean(unknown.err));

  const status = await call("antigravity_status");
  console.log(status.text);
  const parsed = JSON.parse(status.text);
  check("antigravity_status connected", !status.isError && parsed.connected === true, `port ${parsed.devtoolsPort}`);
  check("message input present", parsed.hasInput === true);
  check("model matches", parsed.modelMatches === true, `model=${parsed.model}`);

  const badPrompt = await call("antigravity_ask", { prompt: "   " });
  check("empty prompt is a tool error, not a crash", badPrompt.isError === true, badPrompt.text.slice(0, 80));

  if (process.argv.includes("--ask")) {
    console.log("\n-- live probe: sending a prompt to Antigravity --");
    const asked = await call("antigravity_ask", {
      prompt: "Connection probe. Do not edit or create any files. Reply with exactly: ANTIGRAVITY_MCP_READY",
      timeout_seconds: 300,
    });
    const reply = asked.isError ? asked.text : JSON.parse(asked.text).response;
    console.log(`reply: ${String(reply).slice(0, 400)}`);
    check("live ask round-trip", !asked.isError && /ANTIGRAVITY_MCP_READY/.test(String(reply)));
  }

  const imageFlag = process.argv.indexOf("--image");
  if (imageFlag >= 0) {
    const outPath = process.argv[imageFlag + 1];
    console.log("\n-- live probe: generating an image --");
    const gen = await call("antigravity_generate_image", {
      prompt: "Generate a 512x512 PNG named mcp_probe_square.png: a single flat orange square "
        + "centered on a white background. Just the image, no other files and no explanation.",
      out_path: outPath,
      timeout_seconds: 900,
    });
    console.log(gen.text.slice(0, 1600));
    const result = JSON.parse(gen.text);
    check("image saved", !gen.isError && result.saved === true, `via=${result.via} bytes=${result.bytes}`);
  }
} catch (error) {
  console.error("SMOKE ABORTED:", error.message);
  failures++;
} finally {
  child.stdin.end();
  child.kill();
}

console.log(`\n${failures === 0 ? "ALL CHECKS PASSED" : `${failures} CHECK(S) FAILED`}`);
process.exit(failures === 0 ? 0 : 1);
