// Minimal MCP server over stdio (newline-delimited JSON-RPC 2.0). No dependencies.
// stdout carries protocol traffic only - every log line must go to stderr.
import { createInterface } from "node:readline";

const SUPPORTED_PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"];
const LATEST_PROTOCOL = SUPPORTED_PROTOCOLS[0];

export const logStderr = (...args) => process.stderr.write(`[antigravity-mcp] ${args.join(" ")}\n`);

export class McpServer {
  constructor({ name, version }) {
    this.info = { name, version };
    this.tools = new Map();
  }

  /** @param {{name:string, title?:string, description:string, inputSchema:object, handler:Function}} tool */
  tool(tool) {
    this.tools.set(tool.name, tool);
    return this;
  }

  #send(message) {
    process.stdout.write(`${JSON.stringify(message)}\n`);
  }

  #result(id, result) {
    this.#send({ jsonrpc: "2.0", id, result });
  }

  #error(id, code, message, data) {
    this.#send({ jsonrpc: "2.0", id, error: { code, message, ...(data ? { data } : {}) } });
  }

  async #handle(message) {
    const { id, method, params } = message;
    const isNotification = id === undefined || id === null;

    try {
      switch (method) {
        case "initialize": {
          const requested = params?.protocolVersion;
          const protocolVersion = SUPPORTED_PROTOCOLS.includes(requested) ? requested : LATEST_PROTOCOL;
          return this.#result(id, {
            protocolVersion,
            capabilities: { tools: { listChanged: false } },
            serverInfo: this.info,
          });
        }

        case "notifications/initialized":
        case "notifications/cancelled":
          return; // notifications get no reply

        case "ping":
          return this.#result(id, {});

        case "tools/list":
          return this.#result(id, {
            tools: [...this.tools.values()].map(({ name, title, description, inputSchema }) => ({
              name,
              ...(title ? { title } : {}),
              description,
              inputSchema,
            })),
          });

        case "tools/call": {
          const tool = this.tools.get(params?.name);
          if (!tool) return this.#error(id, -32602, `Unknown tool: ${params?.name}`);
          try {
            const content = await tool.handler(params.arguments || {});
            return this.#result(id, {
              content: Array.isArray(content) ? content : [{ type: "text", text: String(content) }],
              isError: false,
            });
          } catch (error) {
            // Tool failures are results, not protocol errors - the model needs to read them.
            logStderr(`tool ${params?.name} failed: ${error.message}`);
            return this.#result(id, {
              content: [{ type: "text", text: `ERROR: ${error.message}` }],
              isError: true,
            });
          }
        }

        // Advertised as unsupported, but some clients probe anyway.
        case "resources/list":
          return this.#result(id, { resources: [] });
        case "prompts/list":
          return this.#result(id, { prompts: [] });

        default:
          if (isNotification) return;
          return this.#error(id, -32601, `Method not found: ${method}`);
      }
    } catch (error) {
      logStderr(`handler error on ${method}: ${error.stack || error.message}`);
      if (!isNotification) this.#error(id, -32603, error.message);
    }
  }

  start() {
    process.stdin.setEncoding("utf8");
    const lines = createInterface({ input: process.stdin });
    lines.on("line", (line) => {
      const text = line.trim();
      if (!text) return;
      let message;
      try {
        message = JSON.parse(text);
      } catch {
        logStderr(`dropped malformed JSON-RPC line (${text.length} chars)`);
        return;
      }
      if (Array.isArray(message)) {
        for (const entry of message) this.#handle(entry);
      } else {
        this.#handle(message);
      }
    });
    lines.on("close", () => process.exit(0));
    logStderr(`${this.info.name} v${this.info.version} ready on stdio (${this.tools.size} tools)`);
  }
}

/** Standard JSON payload result block. */
export const json = (value) => [{ type: "text", text: JSON.stringify(value, null, 2) }];
