# antigravity-mcp

An MCP server that drives the **running Antigravity desktop app** through its Chrome DevTools
Protocol port. It is UI automation of an app you are already signed into — **no Gemini API key is
involved anywhere**, and the bridge never reads or handles your credentials. Antigravity performs
every authenticated request itself.

Zero dependencies. Node 20+.

## How it works

Antigravity is an Electron app, so it exposes a CDP endpoint on localhost and writes the port to:

```
%APPDATA%\Antigravity\DevToolsActivePort
```

The server then:

1. **Discovers** — reads that port file, `GET http://127.0.0.1:<port>/json/list`, picks the page
   target and its WebSocket debugger URL.
2. **Connects** — opens one long-lived WebSocket and keeps it alive across tool calls,
   reconnecting automatically if Antigravity restarts on a new port.
3. **Drives the UI** — `Runtime.evaluate` to find the composer, click *New Conversation*, and read
   the model; `Input.insertText` to type; a click on *Send message*; then polls the DOM until the
   reply settles.
4. **Captures images** — `Network.enable` + `Network.getResponseBody`, plus the workspace-file
   routes described below.

Authentication stays entirely inside Antigravity. Whatever Gemini access your signed-in session
has is what you get.

## Important: Antigravity generates images as *files*

This was the key finding while building and testing this server, and it changes how you prompt.

Antigravity runs as an **agent**, not a chat that returns inline pictures. Asked for an image, it
**writes a real file into the folder it currently has open** and its reply is just a work summary
like `Worked for 21s\n\nmcp_probe_square.png`. Two different renderings were observed in testing:

- the reply links the file directly, as `https://127.0.0.1:<port>/c:/Users/you/pic.png` (a URL that
  404s inside the app, but whose path is real); and
- the reply shows only a generic file **icon** (`/symbols-icons/icons/files/image.svg`) with the
  filename in the text.

So `antigravity_generate_image` tries four capture routes in order, stopping at the first success:

| Route | `via` | When it applies |
|---|---|---|
| Network response buffer | `network` | The app served an inline `/static/artifacts/...` image |
| Linked workspace file | `workspace-file` | The reply links a real local path |
| Renderer fetch of the `<img>` | `renderer-fetch` | The image is a reachable http/blob/data URL |
| File named in the reply | `named-in-reply` | The reply names a file in the watch dir |
| Newest image in the watch dir | `watch-dir` | The agent wrote a file it never named |

The result reports `via` and `sourcePath` so you always know where the bytes came from. The tool
**copies** the agent's file to your `out_path` and fixes the extension to match the real format.

**Practical tips**

- Name the output file in the prompt (`"...named hero.png"`). That enables the precise
  `named-in-reply` route.
- Image jobs run for tens of seconds to a few minutes. The default timeout is 900s.
- Use **absolute** paths for `out_path`.

## Requirements

Three things, or the bridge fails loudly rather than silently:

1. Antigravity is running.
2. **Gemini 3.7 Flash High** is the selected model (`antigravity_ask` aborts on a mismatch — pass
   `expect_model: ""` to skip the check).
3. Its DevTools port is reachable on localhost.

`antigravity_status` reports all three.

## Tools

| Tool | Purpose |
|---|---|
| `antigravity_status` | Port, target, selected model, composer readiness, streaming state |
| `antigravity_ask` | Send a prompt, block until the reply is complete, return its text |
| `antigravity_send` | Send without waiting |
| `antigravity_poll` | Read state after `antigravity_send`; optionally block for `wait_seconds` |
| `antigravity_generate_image` | Generate an image and save it to `out_path` |
| `antigravity_save_last_image` | Recover the image already on screen, no new prompt |
| `antigravity_new_conversation` | Clear context |
| `antigravity_focus_conversation` | Open a conversation by its exact sidebar title |
| `antigravity_snapshot` | Dump controls, articles, image URLs — for diagnosing UI drift |

Tool failures come back as readable `isError` results, not protocol errors, so the model can react.

## Registration

`.mcp.json` in the parent folder already registers it:

```json
{
  "mcpServers": {
    "antigravity": {
      "command": "node",
      "args": ["C:\\Users\\lordr\\Downloads\\mods\\antigravity-mcp\\server.mjs"],
      "env": {
        "ANTIGRAVITY_WATCH_DIR": "C:\\Users\\lordr\\Downloads\\mods",
        "ANTIGRAVITY_EXPECT_MODEL": "Gemini 3.7 Flash High"
      }
    }
  }
}
```

Restart Claude Code to pick it up.

### Environment variables

| Variable | Meaning |
|---|---|
| `ANTIGRAVITY_WATCH_DIR` | Folder Antigravity has open; scanned for agent-written images. Defaults to the process cwd. |
| `ANTIGRAVITY_EXPECT_MODEL` | Required model name. Defaults to `Gemini 3.7 Flash High`. |
| `ANTIGRAVITY_PORT_FILE` | Override the `DevToolsActivePort` location. |

## Tests

```bash
node test/unit.mjs
```

Pure logic, no app required — path extraction and reply/filename matching.

```bash
node test/smoke.mjs
```

Spawns the server and speaks real MCP over stdio: handshake, `tools/list`, schema validation,
unknown-tool rejection, and a live `antigravity_status`.

```bash
node test/smoke.mjs --ask
```

Adds a live prompt round-trip against the running app.

```bash
node test/smoke.mjs --image C:/tmp/probe.png
```

Adds a live image generation and capture.

## Troubleshooting

- **"port file not found" / "discovery failed"** — Antigravity is not running, or the debug port
  is not listening. This is the failure the discovery step reports first.
- **"model mismatch"** — switch the model in Antigravity, or pass `expect_model: ""`.
- **`saved: false`** — read `response` and `imageSources` in the result. The agent may have replied
  with text only, or written the file outside the watch dir; pass `watch_dir` explicitly.
- **Selectors stopped working after an Antigravity update** — run `antigravity_snapshot` and update
  the `SEL` map at the top of `src/antigravity.mjs`. Every DOM contract lives there.

## Layout

```
antigravity-mcp/
├── server.mjs              tool definitions and wiring
├── src/cdp.mjs             discovery + CDP WebSocket transport
├── src/antigravity.mjs     session, UI driving, image capture  (SEL map lives here)
├── src/mcp.mjs             minimal MCP stdio protocol server
└── test/{unit,smoke}.mjs
```
