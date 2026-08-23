#!/usr/bin/env node
// antigravity-mcp - drive the running Antigravity desktop app over its DevTools port.
// This is UI automation of an app you are already signed into. No Gemini API key is used,
// and no credentials are read: Antigravity performs every authenticated request itself.
import { readFile } from "node:fs/promises";
import { extname } from "node:path";
import { McpServer, json, logStderr } from "./src/mcp.mjs";
import * as ag from "./src/antigravity.mjs";

const MIME = { ".png": "image/png", ".jpg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp" };

const str = (description, extra = {}) => ({ type: "string", description, ...extra });
const bool = (description, dflt) => ({ type: "boolean", description, default: dflt });
const num = (description, dflt) => ({ type: "number", description, default: dflt });

const schema = (properties = {}, required = []) => ({
  type: "object",
  properties,
  required,
  additionalProperties: false,
});

const NEW_CONVERSATION = bool(
  'Click "New Conversation" first so the prompt starts with a clean context. Set false to continue the current thread.',
  true,
);
const EXPECT_MODEL = str(
  `Abort unless Antigravity has this model selected. Defaults to "${ag.DEFAULT_MODEL}". Pass an empty string to skip the check.`,
);

/** Attach the saved image as a viewable block when the caller asks for it. */
async function withImageBlock(result, returnImage) {
  const blocks = json(result);
  if (!returnImage || !result.saved || !result.path) return blocks;
  try {
    const bytes = await readFile(result.path);
    blocks.push({
      type: "image",
      data: bytes.toString("base64"),
      mimeType: MIME[extname(result.path).toLowerCase()] || "image/png",
    });
  } catch (error) {
    blocks.push({ type: "text", text: `(could not inline the image: ${error.message})` });
  }
  return blocks;
}

const server = new McpServer({ name: "antigravity-mcp", version: "1.0.0" });

server.tool({
  name: "antigravity_status",
  title: "Antigravity status",
  description:
    "Health check for the bridge: DevTools port, connected target, currently selected model, whether the "
    + "composer is ready, and whether a response is still streaming. Call this first when anything looks wrong.",
  inputSchema: schema(),
  handler: async () => json(await ag.status()),
});

server.tool({
  name: "antigravity_ask",
  title: "Ask Antigravity",
  description:
    "Send a prompt to Antigravity and block until the agent's reply is complete, then return its text. "
    + "This is the main tool - use it for anything where you want the answer in one step. "
    + "Long generations are fine; raise timeout_seconds rather than polling.",
  inputSchema: schema({
    prompt: str("The prompt to type into Antigravity."),
    new_conversation: NEW_CONVERSATION,
    timeout_seconds: num("How long to wait for the reply to finish.", 1200),
    expect_model: EXPECT_MODEL,
  }, ["prompt"]),
  handler: async (args) => json(await ag.ask(args.prompt, {
    newChat: args.new_conversation !== false,
    timeoutSeconds: args.timeout_seconds ?? 1200,
    expectModel: args.expect_model === undefined ? ag.DEFAULT_MODEL : args.expect_model,
  })),
});

server.tool({
  name: "antigravity_send",
  title: "Send without waiting",
  description:
    "Type a prompt and press Send, then return immediately without waiting for the reply. "
    + "Pair with antigravity_poll for very long jobs you want to check on between other work.",
  inputSchema: schema({
    prompt: str("The prompt to type into Antigravity."),
    new_conversation: NEW_CONVERSATION,
    expect_model: EXPECT_MODEL,
  }, ["prompt"]),
  handler: async (args) => json(await ag.send(args.prompt, {
    newChat: args.new_conversation !== false,
    expectModel: args.expect_model === undefined ? ag.DEFAULT_MODEL : args.expect_model,
  })),
});

server.tool({
  name: "antigravity_poll",
  title: "Poll for the reply",
  description:
    "Read the current conversation state after antigravity_send. Returns `done` plus the latest response text. "
    + "Set wait_seconds to block until the reply finishes or that budget runs out.",
  inputSchema: schema({
    wait_seconds: num("Block up to this many seconds waiting for completion. 0 returns the current state at once.", 0),
  }),
  handler: async (args) => json(await ag.poll({ waitSeconds: args.wait_seconds ?? 0 })),
});

server.tool({
  name: "antigravity_generate_image",
  title: "Generate an image",
  description:
    "Send an image-generation prompt and save the resulting picture to out_path. Real bytes, not a screenshot. "
    + "IMPORTANT: Antigravity runs as an agent, so it usually GENERATES THE IMAGE AS A FILE inside the folder "
    + "it currently has open, then links it - this tool copies that file to out_path and reports the original "
    + "in `sourcePath`. Say the filename you want in the prompt. If capture fails, pass watch_dir. "
    + "The extension of out_path is corrected to match the real format.",
  inputSchema: schema({
    prompt: str("The image-generation prompt. Naming the output file in the prompt makes capture more reliable."),
    out_path: str("Where to write the image. Relative paths resolve against the server's working directory."),
    watch_dir: str("Folder Antigravity has open. Scanned for images written during the run when the reply links no usable path. Defaults to the server working directory."),
    new_conversation: NEW_CONVERSATION,
    timeout_seconds: num("How long to wait for generation to finish. Agent-mode image jobs often take minutes.", 900),
    expect_model: EXPECT_MODEL,
    return_image: bool("Also return the image inline so it can be viewed. Costs context on large files.", false),
  }, ["prompt", "out_path"]),
  handler: async (args) => withImageBlock(
    await ag.generateImage(args.prompt, args.out_path, {
      newChat: args.new_conversation !== false,
      timeoutSeconds: args.timeout_seconds ?? 900,
      expectModel: args.expect_model === undefined ? ag.DEFAULT_MODEL : args.expect_model,
      watchDir: args.watch_dir || null,
    }),
    args.return_image === true,
  ),
});

server.tool({
  name: "antigravity_save_last_image",
  title: "Save the last image",
  description:
    "Save the most recent image already visible in Antigravity, without sending a new prompt. "
    + "Use this to recover an artifact from a generation started by hand, or from one that timed out.",
  inputSchema: schema({
    out_path: str("Where to write the image."),
    watch_dir: str("Folder Antigravity has open. Only files the reply names by filename are matched here. Defaults to the server working directory."),
    return_image: bool("Also return the image inline so it can be viewed.", false),
  }, ["out_path"]),
  handler: async (args) => withImageBlock(
    await ag.saveLastImage(args.out_path, { watchDir: args.watch_dir || null }),
    args.return_image === true,
  ),
});

server.tool({
  name: "antigravity_new_conversation",
  title: "New conversation",
  description: 'Click "New Conversation" to clear context without sending anything.',
  inputSchema: schema(),
  handler: async () => json(await ag.newConversation()),
});

server.tool({
  name: "antigravity_focus_conversation",
  title: "Focus a conversation",
  description: "Open an existing conversation from the sidebar by its exact visible title.",
  inputSchema: schema({ title: str("The conversation title, matched exactly.") }, ["title"]),
  handler: async (args) => json(await ag.focusConversation(args.title)),
});

server.tool({
  name: "antigravity_snapshot",
  title: "Snapshot the UI",
  description:
    "Dump the app's controls, recent message articles, image URLs, and visible text. "
    + "Use this to diagnose failures or to find selectors after an Antigravity update changes the UI.",
  inputSchema: schema(),
  handler: async () => json(await ag.snapshot()),
});

process.on("uncaughtException", (error) => logStderr(`uncaught: ${error.stack || error.message}`));
process.on("unhandledRejection", (error) => logStderr(`unhandled: ${error?.stack || error}`));

server.start();
